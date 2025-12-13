"""Reset database script"""
from sqlalchemy import create_engine, text
from app.database import DATABASE_URL, Base, engine
from app.models import amo_event, branch, user, source, deal, deal_event

def reset_database():
    """Drop all tables and recreate them"""
    print("Dropping all tables...")
    Base.metadata.drop_all(bind=engine)
    print("✅ Tables dropped")
    
    print("\nCreating tables...")
    Base.metadata.create_all(bind=engine)
    print("✅ Tables created")
    
    print("\n✅ Database reset complete!")

if __name__ == "__main__":
    reset_database()

