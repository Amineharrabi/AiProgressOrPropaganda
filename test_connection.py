#!/usr/bin/env python3
"""
Test script to debug PostgreSQL connection issues
"""
import os
import sys
sys.path.append('src')

from database.db_utils import DatabaseLoader

def test_connection():
    loader = DatabaseLoader()
    
    print("Connection parameters:")
    print(f"Host: {loader.default_host}")
    print(f"Port: {loader.default_port}")
    print(f"User: {loader.default_user}")
    print(f"Password: {repr(loader.default_password)}")
    print(f"Raw DB: {loader.raw_db_name}")
    
    url = loader._build_connection_url(loader.raw_db_name)
    print(f"Connection URL: {repr(url)}")
    
    # Try to create engine
    try:
        engine = loader.get_engine()
        print("Engine created successfully")
        
        # Test connection
        with engine.connect() as conn:
            result = conn.execute("SELECT 1")
            print("Connection test successful")
            
    except Exception as e:
        print(f"Connection failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_connection()
