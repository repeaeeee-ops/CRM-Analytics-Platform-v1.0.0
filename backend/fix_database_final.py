"""Final database fix - create new database with proper encoding"""
import subprocess
import sys

def run_psql_command(command):
    """Run psql command"""
    try:
        result = subprocess.run(
            ['psql', '-U', 'postgres', '-c', command],
            capture_output=True,
            text=True,
            env={'PGPASSWORD': 'your_password'}
        )
        return result.returncode == 0
    except:
        return False

def fix_database():
    """Create database using SQL commands"""
    print("[STEP 1] Creating SQL script...")
    
    sql_script = """
-- Drop old database
DROP DATABASE IF EXISTS crm_analytics;

-- Create new database with UTF8
CREATE DATABASE crm_analytics
WITH 
    ENCODING = 'UTF8'
    LC_COLLATE = 'C'
    LC_CTYPE = 'C'
    TEMPLATE = template0;
"""
    
    with open('create_db.sql', 'w', encoding='ascii') as f:
        f.write(sql_script)
    
    print("[STEP 2] Database script created: create_db.sql")
    print("[MANUAL] Please run this command manually:")
    print("")
    print("  psql -U postgres < create_db.sql")
    print("")
    print("Or use pgAdmin to:")
    print("  1. Delete database 'crm_analytics'")
    print("  2. Create new database 'crm_analytics'")
    print("  3. Set encoding to UTF8")
    print("")
    
    # Alternative: Use Python to create directly
    print("[STEP 3] Attempting automatic fix...")
    from sqlalchemy import create_engine, text
    
    try:
        # Connect to default postgres database
        admin_engine = create_engine('postgresql://user:password@localhost:5432/postgres')
        
        with admin_engine.connect() as conn:
            # Set isolation level
            conn.execution_options(isolation_level="AUTOCOMMIT")
            
            # Drop database
            print("[3.1] Dropping old database...")
            try:
                conn.execute(text("DROP DATABASE IF EXISTS crm_analytics"))
            except:
                pass
            
            # Create new database
            print("[3.2] Creating new database...")
            conn.execute(text(
                "CREATE DATABASE crm_analytics "
                "WITH ENCODING 'UTF8' "
                "LC_COLLATE = 'C' "
                "LC_CTYPE = 'C' "
                "TEMPLATE = template0"
            ))
            
        print("[SUCCESS] Database recreated!")
        return True
        
    except Exception as e:
        print(f"[ERROR] Automatic fix failed: {e}")
        print("[SOLUTION] Use manual commands above")
        return False

if __name__ == "__main__":
    fix_database()

