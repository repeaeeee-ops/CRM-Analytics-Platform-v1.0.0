"""
Database configuration and session management
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from typing import Generator
import os
from dotenv import load_dotenv

load_dotenv()

# Database configuration
# Using SQLite for now to avoid PostgreSQL encoding issues
# Can switch back to PostgreSQL later after fixing encoding
import os
DB_PATH = os.path.join(os.path.dirname(__file__), "..", "crm_analytics.db")
DATABASE_URL = f"sqlite:///{DB_PATH}"

# Create SQLAlchemy engine
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},  # SQLite specific
    echo=False  # Set to True for SQL logging
)

# Create SessionLocal class
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()


def get_db() -> Generator:
    """
    Database dependency for FastAPI routes.
    Yields a database session and ensures it's closed after use.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """
    Initialize database tables.
    Creates all tables defined in models.
    """
    try:
        from app.models import amo_event, branch, user, source, deal, deal_event, sync_state  # noqa
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        print("[OK] Database tables created successfully")
    except Exception as e:
        print(f"[WARNING] Database initialization error: {e}")
        # Try to create without dropping
        try:
            Base.metadata.create_all(bind=engine)
            print("[OK] Database tables created (recovery mode)")
        except Exception as e2:
            print(f"[ERROR] Failed to initialize database: {e2}")

