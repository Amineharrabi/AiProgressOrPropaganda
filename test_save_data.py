#!/usr/bin/env python3
"""
Test script to test data saving functionality
"""
import os
import sys
import pandas as pd
sys.path.append('src')

from database.db_utils import DatabaseLoader

def test_save_data():
    """Test saving sample data to database"""
    
    # Create sample data similar to what would be extracted
    sample_data = {
        'id': ['test1', 'test2', 'test3'],
        'title': ['Test Article 1', 'Test Article 2', 'Test Article 3'],
        'content': ['This is test content 1', 'This is test content 2', 'This is test content 3'],
        'source': ['test_source', 'test_source', 'test_source'],
        'published_date': ['2024-01-01', '2024-01-02', '2024-01-03'],
        'url': ['http://test1.com', 'http://test2.com', 'http://test3.com']
    }
    
    df = pd.DataFrame(sample_data)
    
    loader = DatabaseLoader()
    
    print("Testing data save functionality...")
    print(f"Sample data shape: {df.shape}")
    print("Sample data:")
    print(df.head())
    
    try:
        # Test saving to raw_gdelt table (as an example)
        rows_saved = loader.save_to_db(df, 'raw_gdelt_test')
        print(f"✓ Successfully saved {rows_saved} rows to raw_gdelt_test")
        
        # Verify the data was saved
        engine = loader.get_engine()
        from sqlalchemy import text
        
        with engine.connect() as conn:
            result = conn.execute(text("SELECT COUNT(*) as count FROM raw_gdelt_test"))
            count = result.scalar()
            print(f"✓ Verified {count} rows in database")
            
            # Show first few rows
            result = conn.execute(text("SELECT * FROM raw_gdelt_test LIMIT 3"))
            rows = result.fetchall()
            print("First few saved rows:")
            for row in rows:
                print(row)
                
    except Exception as e:
        print(f"✗ Failed to save data: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_save_data()
