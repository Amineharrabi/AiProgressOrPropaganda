"""
Detailed diagnostic script to check database data by date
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

def detailed_data_check():
    """Check what data exists in the database by date"""
    db_manager = DatabaseManager()
    
    print("=" * 60)
    print("DETAILED DATABASE DATA DIAGNOSTICS")
    print("=" * 60)
    
    # Check hype signals by date
    print("1. Checking hype signals by date...")
    try:
        hype_query = """
SELECT 
    DATE(created_timestamp) as signal_date,
    COUNT(*) as count,
    COUNT(DISTINCT entity_id) as entities
FROM fact_hype_signals
GROUP BY DATE(created_timestamp)
ORDER BY signal_date
"""
        hype_stats = db_manager.execute_query(hype_query)
        if not hype_stats.empty:
            print(f"   Found data for {len(hype_stats)} dates:")
            print(hype_stats.to_string())
        else:
            print("   No hype signals found!")
    except Exception as e:
        print(f"   Error: {e}")
    print()
    
    # Check reality signals by date
    print("2. Checking reality signals by date...")
    try:
        reality_query = """
SELECT 
    DATE(created_timestamp) as signal_date,
    COUNT(*) as count,
    COUNT(DISTINCT entity_id) as entities
FROM fact_reality_signals
GROUP BY DATE(created_timestamp)
ORDER BY signal_date
"""
        reality_stats = db_manager.execute_query(reality_query)
        if not reality_stats.empty:
            print(f"   Found data for {len(reality_stats)} dates:")
            print(reality_stats.to_string())
        else:
            print("   No reality signals found!")
    except Exception as e:
        print(f"   Error: {e}")
    print()
    
    print("=" * 60)

if __name__ == "__main__":
    detailed_data_check()
