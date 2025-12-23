"""
Sync Utilities - Rate limiting and retry logic for AmoCRM API
Thread-safe rate limiter and robust HTTP request wrapper with exponential backoff
Concurrent request pipeline with global rate limiting
"""
import asyncio
import time
import random
from typing import Optional, Dict, Any, Callable, List
from datetime import datetime
from loguru import logger
import httpx


class RateLimiter:
    """
    Thread-safe and async-safe rate limiter for API requests
    Ensures maximum RPS across all concurrent requests
    Uses token bucket algorithm for smooth rate limiting
    """
    
    def __init__(self, rps: float = 50.0):
        """
        Initialize rate limiter
        
        Args:
            rps: Requests per second (default: 50 for AmoCRM limit)
        """
        self.rps = rps
        self.min_interval = 1.0 / rps  # Minimum time between requests
        self.last_request_time = 0.0
        self.lock = asyncio.Lock()
        self._request_count = 0
        self._start_time = time.time()
        self._inflight_requests = 0  # Track concurrent requests
        
    async def wait(self) -> None:
        """
        Wait until next request is allowed
        Thread-safe and async-safe
        """
        async with self.lock:
            current_time = time.time()
            time_since_last = current_time - self.last_request_time
            
            if time_since_last < self.min_interval:
                sleep_time = self.min_interval - time_since_last
                await asyncio.sleep(sleep_time)
            
            self.last_request_time = time.time()
            self._request_count += 1
            self._inflight_requests += 1
    
    def release(self) -> None:
        """Release inflight request counter"""
        self._inflight_requests = max(0, self._inflight_requests - 1)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get current rate limiter statistics"""
        elapsed = time.time() - self._start_time
        actual_rps = self._request_count / elapsed if elapsed > 0 else 0
        return {
            'total_requests': self._request_count,
            'elapsed_seconds': elapsed,
            'actual_rps': actual_rps,
            'target_rps': self.rps,
            'inflight_requests': self._inflight_requests
        }


async def request_with_retry(
    client: httpx.AsyncClient,
    method: str,
    url: str,
    limiter: RateLimiter,
    max_attempts: int = 5,
    base_timeout: tuple = (5, 30),
    max_backoff: float = 30.0,  # Reduced from 60 to 30
    headers: Optional[Dict[str, str]] = None,
    params: Optional[Dict] = None,
    json_data: Optional[Dict] = None,
    **kwargs
) -> Optional[httpx.Response]:
    """
    Make HTTP request with retry logic, rate limiting, and proper error handling
    
    Retry strategy:
    - Retries on: 429, 500, 502, 503, 504, TimeoutError, ConnectError
    - Does NOT retry on: 4xx (except 429), 401 (handled separately)
    - Exponential backoff with jitter
    - Respects Retry-After header
    
    Args:
        client: httpx.AsyncClient instance
        method: HTTP method (GET, POST, etc.)
        url: Full URL
        limiter: RateLimiter instance
        max_attempts: Maximum retry attempts (default: 5)
        base_timeout: (connect_timeout, read_timeout) in seconds
        max_backoff: Maximum backoff time in seconds (default: 60)
        headers: Request headers
        params: Query parameters
        json_data: JSON body for POST/PUT requests
        **kwargs: Additional kwargs for httpx request
        
    Returns:
        httpx.Response or None on permanent failure
    """
    attempt = 0
    last_exception = None
    request_started = False
    
    try:
        while attempt < max_attempts:
            try:
                # Rate limiting: wait before each request
                await limiter.wait()
                request_started = True
                
                # Prepare request arguments
                # httpx.Timeout requires either default or all four parameters (connect, read, write, pool)
                if len(base_timeout) >= 2:
                    timeout_obj = httpx.Timeout(connect=base_timeout[0], read=base_timeout[1], write=base_timeout[1], pool=base_timeout[0])
                else:
                    timeout_obj = httpx.Timeout(base_timeout[0])
                request_kwargs = {
                    'timeout': timeout_obj,
                    'headers': headers or {},
                    **kwargs
                }
                
                if params:
                    request_kwargs['params'] = params
                if json_data:
                    request_kwargs['json'] = json_data
                
                # Make request
                if method.upper() == "GET":
                    response = await client.get(url, **request_kwargs)
                elif method.upper() == "POST":
                    response = await client.post(url, **request_kwargs)
                elif method.upper() == "PUT":
                    response = await client.put(url, **request_kwargs)
                elif method.upper() == "PATCH":
                    response = await client.patch(url, **request_kwargs)
                elif method.upper() == "DELETE":
                    response = await client.delete(url, **request_kwargs)
                else:
                    logger.error(f"❌ Unsupported HTTP method: {method}")
                    limiter.release()
                    return None
                
                # Handle response status codes
                status = response.status_code
                
                # Success (2xx)
                if 200 <= status < 300:
                    limiter.release()
                    return response
                
                # 401 - Unauthorized (don't retry, handled by auth service) - FATAL
                if status == 401:
                    logger.warning(f"⚠️  401 Unauthorized for {url} - token refresh required")
                    limiter.release()
                    return response  # Return response so auth service can handle it
                
                # 403 - Forbidden (don't retry) - FATAL
                if status == 403:
                    logger.error(f"❌ 403 Forbidden for {url} - fatal error")
                    limiter.release()
                    return response  # Don't retry 403
                
                # 404 - Not Found (don't retry for most cases) - FATAL
                if status == 404:
                    # Special case: tasks endpoint may return 404 normally
                    if 'tasks' in url.lower():
                        logger.debug(f"Tasks not found (404) for {url} - this is normal")
                        limiter.release()
                        return response
                    logger.warning(f"⚠️  404 Not Found for {url}")
                    limiter.release()
                    return response  # Don't retry 404
                
                # 429 - Rate Limited (retry with Retry-After)
                if status == 429:
                    retry_after = int(response.headers.get('Retry-After', 5))
                    # Cap retry_after to max_backoff
                    retry_after = min(retry_after, max_backoff)
                    logger.warning(f"⚠️  Rate limited (429) for {url}, waiting {retry_after}s (attempt {attempt + 1}/{max_attempts})")
                    limiter.release()  # Release before waiting
                    await asyncio.sleep(retry_after)
                    attempt += 1
                    continue
                
                # 5xx - Server errors (retry with smart backoff)
                if status >= 500:
                    logger.warning(f"⚠️  Server error {status} for {url} (attempt {attempt + 1}/{max_attempts})")
                    # Smart backoff: 0.2, 0.5, 1, 2, 4, 8... up to max_backoff
                    backoff_values = [0.2, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 30.0]
                    backoff = min(backoff_values[min(attempt, len(backoff_values) - 1)] + random.uniform(0, 0.1), max_backoff)
                    limiter.release()  # Release before waiting
                    await asyncio.sleep(backoff)
                    attempt += 1
                    continue
                
                # Other 4xx - Client errors (don't retry) - FATAL
                if 400 <= status < 500:
                    logger.error(f"❌ Client error {status} for {url}: {response.text[:200]}")
                    limiter.release()
                    return response  # Return response but don't retry
                
                # Unknown status code
                logger.warning(f"⚠️  Unexpected status {status} for {url}")
                limiter.release()
                return response
                
            except (httpx.TimeoutException, httpx.ConnectError, httpx.NetworkError) as e:
                last_exception = e
                logger.warning(f"⚠️  Network error for {url} (attempt {attempt + 1}/{max_attempts}): {type(e).__name__}")
                
                # Smart backoff for transient errors
                backoff_values = [0.2, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 30.0]
                backoff = min(backoff_values[min(attempt, len(backoff_values) - 1)] + random.uniform(0, 0.1), max_backoff)
                limiter.release()  # Release before waiting
                
                # After N failures, recreate client (sometimes helps)
                if attempt >= 3:
                    try:
                        await client.aclose()
                        # Client will be recreated by caller
                    except:
                        pass
                
                await asyncio.sleep(backoff)
                attempt += 1
                continue
                
            except Exception as e:
                last_exception = e
                logger.error(f"❌ Unexpected error for {url} (attempt {attempt + 1}/{max_attempts}): {e}")
                # Smart backoff for unexpected errors
                backoff_values = [0.2, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 30.0]
                backoff = min(backoff_values[min(attempt, len(backoff_values) - 1)] + random.uniform(0, 0.1), max_backoff)
                limiter.release()  # Release before waiting
                await asyncio.sleep(backoff)
                attempt += 1
                continue
        
        # All attempts exhausted
        logger.error(f"❌ Failed to get response for {url} after {max_attempts} attempts. Last error: {last_exception}")
        return None
    finally:
        # Guarantee release if request was started
        if request_started:
            limiter.release()


async def fetch_concurrent(
    tasks: List[Callable[[], Any]],
    limiter: RateLimiter,
    semaphore: asyncio.Semaphore,
    concurrency: int = 25
) -> List[Any]:
    """
    Fetch multiple items concurrently with rate limiting
    
    Args:
        tasks: List of async callables that return results
        limiter: Global rate limiter
        semaphore: Semaphore for concurrency control
        concurrency: Max concurrent requests
        
    Returns:
        List of results (None for failed tasks)
    """
    async def fetch_one(task: Callable[[], Any]) -> Any:
        async with semaphore:
            try:
                return await task()
            except Exception as e:
                logger.error(f"❌ Error in concurrent fetch: {e}")
                return None
    
    results = await asyncio.gather(*[fetch_one(task) for task in tasks], return_exceptions=True)
    return [r if not isinstance(r, Exception) else None for r in results]


def get_db_path() -> str:
    """
    Get absolute path to SQLite database file
    Useful for debugging and validation
    """
    import os
    db_path = os.path.join(os.path.dirname(__file__), "..", "crm_analytics.db")
    abs_path = os.path.abspath(db_path)
    return abs_path

