#!/usr/bin/env python3
"""
Test script to debug DatabaseLoader connection
"""
import os
import sys
sys.path.append('src')

from database.db_utils import DatabaseLoader

def test_loader():
    """Test DatabaseLoader connection"""
    
    # Ensure environment variables are set
    os.environ['PG_HOST'] = 'localhost'
    os.environ['PG_PORT'] = '5432'
    os.environ['PG_USER'] = 'postgres'
    os.environ['PG_PASSWORD'] = 'admin'
    
    loader = DatabaseLoader()
    
    print("DatabaseLoader configuration:")
    print(f"Host: {loader.default_host}")
    print(f"Port: {loader.default_port}")
    print(f"User: {loader.default_user}")
    print(f"Password: {repr(loader.default_password)}")
    print(f"Raw DB: {loader.raw_db_name}")
    print(f"Warehouse DB: {loader.warehouse_db_name}")
    
    # Test connection URL
    url = loader._build_connection_url('db_raw')
    print(f"Connection URL: {url}")
    
    # Test engine creation
    try:
        engine = loader.get_engine('db_raw')
        print("✓ Engine created successfully")
        
        # Test actual connection
        from sqlalchemy import text
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1"))
            print("✓ Connection test successful")
            
    except Exception as e:
        print(f"✗ Connection failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_loader()
