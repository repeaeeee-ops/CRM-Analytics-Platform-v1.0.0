"""Fix database - recreate with proper UTF-8 encoding"""
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

def fix_database():
    """Recreate database with proper encoding"""
    print("=" * 60)
    print("FIXING DATABASE - RECREATING WITH UTF-8")
    print("=" * 60)
    
    try:
        # Connect to postgres database (not crm_analytics)
        print("\n[1] Connecting to PostgreSQL...")
        conn = psycopg2.connect(
            host="localhost",
            database="postgres",
            user="user",
            password="password",
            port=5432
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        print("    OK - Connected to PostgreSQL")
        
        # Terminate existing connections
        print("\n[2] Terminating existing connections to crm_analytics...")
        try:
            cursor.execute("""
                SELECT pg_terminate_backend(pg_stat_activity.pid)
                FROM pg_stat_activity
                WHERE pg_stat_activity.datname = 'crm_analytics'
                AND pid <> pg_backend_pid()
            """)
            print("    OK - Connections terminated")
        except Exception as e:
            print(f"    Warning: {e}")
        
        # Drop database
        print("\n[3] Dropping old database...")
        try:
            cursor.execute("DROP DATABASE IF EXISTS crm_analytics")
            print("    OK - Old database dropped")
        except Exception as e:
            print(f"    Warning: {e}")
        
        # Create new database with UTF-8
        print("\n[4] Creating new database with UTF-8 encoding...")
        cursor.execute("""
            CREATE DATABASE crm_analytics
            WITH 
                ENCODING = 'UTF8'
                LC_COLLATE = 'C'
                LC_CTYPE = 'C'
                TEMPLATE = template0
        """)
        print("    OK - New database created with UTF-8")
        
        cursor.close()
        conn.close()
        
        print("\n" + "=" * 60)
        print("SUCCESS! Database recreated with UTF-8")
        print("=" * 60)
        print("\nNext steps:")
        print("1. Restart backend")
        print("2. Run: python sync_data.py")
        print("3. Check: python check_database.py")
        
        return True
        
    except psycopg2.OperationalError as e:
        print(f"\nERROR: Cannot connect to PostgreSQL")
        print(f"Details: {e}")
        print("\nPlease check:")
        print("1. PostgreSQL is running")
        print("2. User: user, Password: password")
        print("3. Port: 5432")
        return False
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    fix_database()

