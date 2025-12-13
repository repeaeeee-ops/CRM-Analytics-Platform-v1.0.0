"""Recreate database with proper UTF-8 encoding"""
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

def recreate_database():
    """Drop and recreate database with UTF-8"""
    try:
        # Connect to postgres database
        conn = psycopg2.connect(
            host="localhost",
            database="postgres",
            user="user",
            password="password"
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()
        
        print("[1/4] Terminating existing connections...")
        cursor.execute("""
            SELECT pg_terminate_backend(pg_stat_activity.pid)
            FROM pg_stat_activity
            WHERE pg_stat_activity.datname = 'crm_analytics'
            AND pid <> pg_backend_pid()
        """)
        
        print("[2/4] Dropping existing database...")
        cursor.execute("DROP DATABASE IF EXISTS crm_analytics")
        
        print("[3/4] Creating new database with UTF8 encoding...")
        cursor.execute("""
            CREATE DATABASE crm_analytics
            WITH ENCODING 'UTF8'
            LC_COLLATE = 'C'
            LC_CTYPE = 'C'
            TEMPLATE = template0
        """)
        
        cursor.close()
        conn.close()
        
        print("[4/4] Database recreated successfully!")
        print("[DONE] Now run: python sync_data.py")
        return True
        
    except Exception as e:
        print(f"[ERROR] Failed to recreate database: {e}")
        return False

if __name__ == "__main__":
    recreate_database()

