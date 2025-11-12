#!/usr/bin/env python3
"""
Test script to check if required databases exist
"""
import psycopg2
import os

def test_databases():
    """Test if required databases exist"""
    try:
        # Connect to postgres database first
        conn = psycopg2.connect(
            host='localhost',
            port=5432,
            database='postgres',
            user='postgres',
            password='admin'
        )
        
        cursor = conn.cursor()
        
        # Check if required databases exist
        databases = ['db_raw', 'db_warehouse']
        
        for db_name in databases:
            cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,))
            exists = cursor.fetchone()
            
            if exists:
                print(f"✓ Database '{db_name}' exists")
            else:
                print(f"✗ Database '{db_name}' does not exist")
                
                # Create the database
                try:
                    conn.autocommit = True
                    cursor.execute(f"CREATE DATABASE {db_name}")
                    print(f"✓ Created database '{db_name}'")
                except Exception as e:
                    print(f"✗ Failed to create database '{db_name}': {e}")
                    conn.autocommit = False
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_databases()
