"""Check real database state"""
import sys
sys.path.insert(0, 'C:\\Users\\Desctop\\Desktop\\crm-analytics-platform\\backend')

from app.database import SessionLocal, engine
from sqlalchemy import text

def check_database():
    """Check what's actually in the database"""
    print("=" * 60)
    print("DATABASE ANALYSIS")
    print("=" * 60)
    
    db = SessionLocal()
    try:
        # Check if we can connect
        print("\n[1] Testing database connection...")
        try:
            result = db.execute(text("SELECT 1"))
            print("    ✓ Database connection: OK")
        except Exception as e:
            print(f"    ✗ Database connection: FAILED - {e}")
            return
        
        # Check if tables exist
        print("\n[2] Checking tables...")
        try:
            result = db.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
            """))
            tables = [row[0] for row in result]
            print(f"    ✓ Tables found: {len(tables)}")
            for table in tables:
                print(f"      - {table}")
        except Exception as e:
            print(f"    ✗ Error checking tables: {e}")
        
        # Check amo_events table specifically
        print("\n[3] Checking amo_events table...")
        try:
            result = db.execute(text("SELECT COUNT(*) FROM amo_events"))
            count = result.scalar()
            print(f"    ✓ Total events in amo_events: {count}")
            
            if count > 0:
                # Get sample data
                result = db.execute(text("SELECT event_id, lead_id, event_type FROM amo_events LIMIT 5"))
                print("    Sample events:")
                for row in result:
                    print(f"      - Event ID: {row[0]}, Lead ID: {row[1]}, Type: {row[2]}")
            else:
                print("    ⚠️  TABLE IS EMPTY - No data found!")
        except Exception as e:
            print(f"    ✗ Error checking amo_events: {e}")
            print(f"    ⚠️  Table might not exist or have wrong structure")
        
        # Check other tables
        print("\n[4] Checking other tables...")
        tables_to_check = ['deals', 'deal_events', 'branches', 'users', 'sources']
        for table in tables_to_check:
            try:
                result = db.execute(text(f"SELECT COUNT(*) FROM {table}"))
                count = result.scalar()
                print(f"    - {table}: {count} records")
            except Exception as e:
                print(f"    - {table}: ERROR - {e}")
        
        print("\n" + "=" * 60)
        print("ANALYSIS COMPLETE")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ CRITICAL ERROR: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    check_database()

