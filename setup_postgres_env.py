"""
Helper script to set up Postgres environment variables
Run this before running other scripts, or set environment variables manually
"""
import os
import sys

def setup_postgres_env():
    """Interactive setup for Postgres environment variables"""
    
    print("=" * 60)
    print("Postgres Connection Setup")
    print("=" * 60)
    print()
    print("This script will help you set Postgres connection environment variables.")
    print("You can also set these manually in your shell or create a .env file.")
    print()
    
    # Get current values or defaults
    current_host = os.getenv("PG_HOST", "localhost")
    current_port = os.getenv("PG_PORT", "5432")
    current_user = os.getenv("PG_USER", "postgres")
    current_password = os.getenv("PG_PASSWORD", "")
    current_db = os.getenv("PG_DB_WAREHOUSE", "db_warehouse")
    current_schema = os.getenv("PG_SCHEMA", "public")
    
    print(f"Current settings:")
    print(f"  PG_HOST: {current_host}")
    print(f"  PG_PORT: {current_port}")
    print(f"  PG_USER: {current_user}")
    print(f"  PG_PASSWORD: {'*' * len(current_password) if current_password else '(not set)'}")
    print(f"  PG_DB_WAREHOUSE: {current_db}")
    print(f"  PG_SCHEMA: {current_schema}")
    print()
    
    # Ask if user wants to set new values
    response = input("Do you want to set new values? (y/n): ").strip().lower()
    
    if response != 'y':
        print("\nTo set environment variables manually, use:")
        print("\nWindows PowerShell:")
        print('  $env:PG_HOST="localhost"')
        print('  $env:PG_PORT="5432"')
        print('  $env:PG_USER="postgres"')
        print('  $env:PG_PASSWORD="your_password"')
        print('  $env:PG_DB_WAREHOUSE="db_warehouse"')
        print('  $env:PG_SCHEMA="public"')
        print("\nWindows CMD:")
        print('  set PG_HOST=localhost')
        print('  set PG_PORT=5432')
        print('  set PG_USER=postgres')
        print('  set PG_PASSWORD=your_password')
        print('  set PG_DB_WAREHOUSE=db_warehouse')
        print('  set PG_SCHEMA=public')
        print("\nLinux/Mac:")
        print('  export PG_HOST=localhost')
        print('  export PG_PORT=5432')
        print('  export PG_USER=postgres')
        print('  export PG_PASSWORD=your_password')
        print('  export PG_DB_WAREHOUSE=db_warehouse')
        print('  export PG_SCHEMA=public')
        return
    
    # Get new values
    print("\nEnter new values (press Enter to keep current value):")
    
    new_host = input(f"PG_HOST [{current_host}]: ").strip() or current_host
    new_port = input(f"PG_PORT [{current_port}]: ").strip() or current_port
    new_user = input(f"PG_USER [{current_user}]: ").strip() or current_user
    new_password = input(f"PG_PASSWORD [{'*' * len(current_password) if current_password else 'not set'}]: ").strip()
    if not new_password and current_password:
        new_password = current_password
    new_db = input(f"PG_DB_WAREHOUSE [{current_db}]: ").strip() or current_db
    new_schema = input(f"PG_SCHEMA [{current_schema}]: ").strip() or current_schema
    
    # Set environment variables for current session
    os.environ["PG_HOST"] = new_host
    os.environ["PG_PORT"] = new_port
    os.environ["PG_USER"] = new_user
    if new_password:
        os.environ["PG_PASSWORD"] = new_password
    os.environ["PG_DB_WAREHOUSE"] = new_db
    os.environ["PG_SCHEMA"] = new_schema
    
    print("\n✅ Environment variables set for this session!")
    print("\nTo make these permanent, set them in your shell profile or use a .env file.")
    print("\nPowerShell commands to run:")
    print(f'  $env:PG_HOST="{new_host}"')
    print(f'  $env:PG_PORT="{new_port}"')
    print(f'  $env:PG_USER="{new_user}"')
    print(f'  $env:PG_PASSWORD="{new_password}"')
    print(f'  $env:PG_DB_WAREHOUSE="{new_db}"')
    print(f'  $env:PG_SCHEMA="{new_schema}"')
    
    # Test connection
    print("\nTesting connection...")
    try:
        from src.database.connection import DatabaseManager
        db = DatabaseManager()
        db.connect()
        print("✅ Connection successful!")
        db.disconnect()
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        print("\nPlease check:")
        print("  1. Postgres is running")
        print("  2. Database exists (create it if needed)")
        print("  3. User has proper permissions")
        print("  4. Password is correct")

if __name__ == "__main__":
    setup_postgres_env()

