"""
SQLite Utilities - Batch operations and performance optimizations
Handles batching, PRAGMA settings, and transaction management for sync operations
Single writer with queue for maximum performance
"""
from typing import List, Dict, Any, Optional, Callable
from sqlalchemy.orm import Session
from sqlalchemy import text
from loguru import logger
import time
import asyncio
from collections import deque


class SQLiteBatchWriter:
    """
    Batch writer for SQLite operations
    Accumulates operations and commits in batches for better performance
    """
    
    def __init__(self, db: Session, batch_size: int = 5000, auto_commit: bool = True):
        """
        Initialize batch writer
        
        Args:
            db: SQLAlchemy session
            batch_size: Number of operations before auto-commit (default: 5000)
            auto_commit: Whether to auto-commit when batch_size is reached
        """
        self.db = db
        self.batch_size = batch_size
        self.auto_commit = auto_commit
        self._pending_operations = []
        self._operation_count = 0
        self._total_committed = 0
        self._start_time = time.time()
        
    def add(self, operation: Callable[[], None]) -> None:
        """
        Add an operation to the batch
        
        Args:
            operation: Callable that performs the operation (e.g., lambda: db.add(obj))
        """
        self._pending_operations.append(operation)
        self._operation_count += 1
        
        if self.auto_commit and len(self._pending_operations) >= self.batch_size:
            self.commit()
    
    def commit(self) -> int:
        """
        Execute all pending operations and commit
        
        Returns:
            Number of operations committed
        """
        if not self._pending_operations:
            return 0
        
        try:
            # Execute all pending operations
            for op in self._pending_operations:
                op()
            
            # Commit batch
            self.db.commit()
            committed = len(self._pending_operations)
            self._total_committed += committed
            self._pending_operations.clear()
            
            return committed
            
        except Exception as e:
            logger.error(f"❌ Error committing batch: {e}")
            self.db.rollback()
            self._pending_operations.clear()
            raise
    
    def flush(self) -> int:
        """
        Flush all pending operations (alias for commit)
        """
        return self.commit()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get batch writer statistics"""
        elapsed = time.time() - self._start_time
        ops_per_sec = self._total_committed / elapsed if elapsed > 0 else 0
        return {
            'total_committed': self._total_committed,
            'pending_operations': len(self._pending_operations),
            'elapsed_seconds': elapsed,
            'operations_per_second': ops_per_sec,
            'batch_size': self.batch_size
        }


class SQLiteQueueWriter:
    """
    Single-threaded queue-based writer for maximum SQLite performance
    Uses asyncio queue to separate fetch/transform from write operations
    """
    
    def __init__(
        self, 
        db: Session, 
        batch_size: int = 5000,
        commit_interval_sec: float = 1.0
    ):
        """
        Initialize queue writer
        
        Args:
            db: SQLAlchemy session
            batch_size: Max operations per batch (default: 5000)
            commit_interval_sec: Commit interval in seconds (default: 1.0)
        """
        self.db = db
        self.batch_size = batch_size
        self.commit_interval_sec = commit_interval_sec
        self._queue: asyncio.Queue = asyncio.Queue()
        self._writer_task: Optional[asyncio.Task] = None
        self._stop_event = asyncio.Event()
        self._total_committed = 0
        self._start_time = time.time()
        self._queue_size = 0
        
    async def start(self) -> None:
        """Start the writer task"""
        if self._writer_task is None or self._writer_task.done():
            self._stop_event.clear()
            self._writer_task = asyncio.create_task(self._writer_loop())
            logger.debug("✅ SQLite queue writer started")
    
    async def stop(self) -> None:
        """Stop the writer task and flush remaining operations"""
        self._stop_event.set()
        if self._writer_task:
            await self._writer_task
        # Flush remaining
        await self._flush_queue()
        logger.debug("✅ SQLite queue writer stopped")
    
    async def add(self, operation: Callable[[], None]) -> None:
        """
        Add operation to queue (non-blocking)
        
        Args:
            operation: Callable that performs the operation
        """
        await self._queue.put(operation)
        self._queue_size = self._queue.qsize()
    
    async def _writer_loop(self) -> None:
        """Main writer loop - runs in background"""
        batch = []
        last_commit_time = time.time()
        
        while not self._stop_event.is_set() or not self._queue.empty():
            try:
                # Get operation with timeout
                timeout = self.commit_interval_sec if batch else 0.1
                try:
                    operation = await asyncio.wait_for(
                        self._queue.get(), 
                        timeout=timeout
                    )
                    batch.append(operation)
                except asyncio.TimeoutError:
                    # Timeout - commit if we have operations
                    if batch:
                        await self._commit_batch(batch)
                        batch = []
                        last_commit_time = time.time()
                    continue
                
                # Check if we should commit
                should_commit = (
                    len(batch) >= self.batch_size or
                    (time.time() - last_commit_time) >= self.commit_interval_sec
                )
                
                if should_commit:
                    await self._commit_batch(batch)
                    batch = []
                    last_commit_time = time.time()
                    
            except Exception as e:
                logger.error(f"❌ Error in writer loop: {e}", exc_info=True)
                # Clear batch on error
                batch = []
        
        # Flush remaining
        if batch:
            await self._commit_batch(batch)
    
    async def _commit_batch(self, batch: List[Callable[[], None]]) -> None:
        """Commit a batch of operations"""
        if not batch:
            return
        
        try:
            # Execute all operations
            for op in batch:
                op()
            
            # Commit
            self.db.commit()
            self._total_committed += len(batch)
            
        except Exception as e:
            logger.error(f"❌ Error committing batch: {e}")
            self.db.rollback()
            raise
    
    async def _flush_queue(self) -> None:
        """Flush all remaining operations from queue"""
        batch = []
        while not self._queue.empty():
            try:
                operation = self._queue.get_nowait()
                batch.append(operation)
            except asyncio.QueueEmpty:
                break
        
        if batch:
            await self._commit_batch(batch)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get writer statistics"""
        elapsed = time.time() - self._start_time
        ops_per_sec = self._total_committed / elapsed if elapsed > 0 else 0
        return {
            'total_committed': self._total_committed,
            'queue_size': self._queue.qsize(),
            'elapsed_seconds': elapsed,
            'operations_per_second': ops_per_sec,
            'batch_size': self.batch_size,
            'commit_interval_sec': self.commit_interval_sec
        }


def optimize_sqlite_for_sync(db: Session, cache_size_mb: int = 128) -> None:
    """
    Apply SQLite PRAGMA optimizations for sync operations
    These settings improve write performance during bulk operations
    
    WARNING: These settings reduce durability. Use only during sync operations.
    After sync, consider resetting to safer defaults for production use.
    
    Args:
        db: SQLAlchemy session
        cache_size_mb: Cache size in MB (default: 128)
    """
    pragmas = {
        'journal_mode': 'WAL',  # Write-Ahead Logging for better concurrency
        'synchronous': 'NORMAL',  # Faster than FULL, still safe
        'temp_store': 'MEMORY',  # Use memory for temp tables
        'cache_size': f'-{cache_size_mb * 1024}',  # Cache in KB (negative = KB)
        'page_size': '4096',  # 4KB pages (default, but explicit)
        'locking_mode': 'NORMAL',  # Allow concurrent reads
    }
    
    logger.info("🔧 Applying SQLite optimizations for sync...")
    for pragma, value in pragmas.items():
        try:
            db.execute(text(f"PRAGMA {pragma} = {value}"))
            db.commit()
            logger.debug(f"  PRAGMA {pragma} = {value}")
        except Exception as e:
            logger.warning(f"⚠️  Failed to set PRAGMA {pragma}: {e}")
    
    logger.info("✅ SQLite optimizations applied")


def reset_sqlite_to_safe(db: Session) -> None:
    """
    Reset SQLite PRAGMA settings to safer defaults
    Use after sync operations for production safety
    
    Args:
        db: SQLAlchemy session
    """
    pragmas = {
        'synchronous': 'FULL',  # Full durability
    }
    
    logger.info("🔧 Resetting SQLite to safe defaults...")
    for pragma, value in pragmas.items():
        try:
            db.execute(text(f"PRAGMA {pragma} = {value}"))
            db.commit()
            logger.debug(f"  PRAGMA {pragma} = {value}")
        except Exception as e:
            logger.warning(f"⚠️  Failed to reset PRAGMA {pragma}: {e}")
    
    logger.info("✅ SQLite reset to safe defaults")


def get_sqlite_stats(db: Session) -> Dict[str, Any]:
    """
    Get SQLite database statistics
    
    Args:
        db: SQLAlchemy session
        
    Returns:
        Dictionary with database statistics
    """
    stats = {}
    
    try:
        # Get page count
        result = db.execute(text("PRAGMA page_count"))
        stats['page_count'] = result.scalar()
        
        # Get page size
        result = db.execute(text("PRAGMA page_size"))
        stats['page_size'] = result.scalar()
        
        # Calculate approximate size
        stats['approximate_size_mb'] = (stats['page_count'] * stats['page_size']) / (1024 * 1024)
        
        # Get journal mode
        result = db.execute(text("PRAGMA journal_mode"))
        stats['journal_mode'] = result.scalar()
        
        # Get synchronous setting
        result = db.execute(text("PRAGMA synchronous"))
        sync_value = result.scalar()
        sync_map = {0: 'OFF', 1: 'NORMAL', 2: 'FULL', 3: 'EXTRA'}
        stats['synchronous'] = sync_map.get(sync_value, f'UNKNOWN({sync_value})')
        
    except Exception as e:
        logger.warning(f"⚠️  Failed to get SQLite stats: {e}")
        stats['error'] = str(e)
    
    return stats

