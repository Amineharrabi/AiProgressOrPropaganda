"""
Check raw data dates in the database
"""
import os
import sys
from datetime import datetime, timedelta
import pandas as pd

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

# Try to load .env file if it exists
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv not installed, that's okay

from src.database.connection import DatabaseManager

def check_raw_data_dates():
    """Check what raw data exists in the database by date"""
    db_manager = DatabaseManager()
    
    print("=" * 60)
    print("RAW DATA DATE DIAGNOSTICS")
    print("=" * 60)
    
    # Check raw reddit data
    print("1. Checking raw reddit data...")
    try:
        reddit_query = """
SELECT 
    DATE(created_utc) as created_date,
    COUNT(*) as count
FROM raw_reddit
GROUP BY DATE(created_utc)
ORDER BY created_date
"""
        reddit_stats = db_manager.execute_query(reddit_query)
        if not reddit_stats.empty:
            print(f"   Found {len(reddit_stats)} dates of raw reddit data:")
            print(reddit_stats.to_string())
        else:
            print("   No raw reddit data found!")
    except Exception as e:
        print(f"   Error: {e}")
    print()
    
    # Check raw github data
    print("2. Checking raw github data...")
    try:
        github_query = """
SELECT 
    DATE(created_at) as created_date,
    COUNT(*) as count
FROM raw_github
GROUP BY DATE(created_at)
ORDER BY created_date
"""
        github_stats = db_manager.execute_query(github_query)
        if not github_stats.empty:
            print(f"   Found {len(github_stats)} dates of raw github data:")
            print(github_stats.to_string())
        else:
            print("   No raw github data found!")
    except Exception as e:
        print(f"   Error: {e}")
    print()
    
    print("=" * 60)

if __name__ == "__main__":
    check_raw_data_dates()
