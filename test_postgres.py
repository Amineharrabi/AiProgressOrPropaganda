#!/usr/bin/env python3
"""
Test script to debug PostgreSQL connection issues
"""
import psycopg2
import os

def test_postgres_connection():
    """Test direct PostgreSQL connection"""
    try:
        # Test connection parameters
        conn_params = {
            'host': 'localhost',
            'port': 5432,
            'database': 'postgres',  # Default database
            'user': 'postgres',
            'password': 'admin'
        }
        
        print("Testing PostgreSQL connection...")
        print(f"Host: {conn_params['host']}")
        print(f"Port: {conn_params['port']}")
        print(f"User: {conn_params['user']}")
        print(f"Database: {conn_params['database']}")
        
        # Try to connect
        conn = psycopg2.connect(**conn_params)
        print("✓ Connection successful!")
        
        # Test a simple query
        cursor = conn.cursor()
        cursor.execute("SELECT version();")
        version = cursor.fetchone()
        print(f"PostgreSQL version: {version[0]}")
        
        cursor.close()
        conn.close()
        
    except psycopg2.OperationalError as e:
        print(f"✗ Connection failed: {e}")
        print("\nPossible solutions:")
        print("1. Ensure PostgreSQL service is running")
        print("2. Check if PostgreSQL is listening on port 5432")
        print("3. Verify username and password are correct")
        print("4. Check if the database exists")
        
    except Exception as e:
        print(f"✗ Unexpected error: {e}")

if __name__ == "__main__":
    test_postgres_connection()
