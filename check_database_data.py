"""
Diagnostic script to check database data availability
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

def check_database_data():
    """Check what data exists in the database"""
    # Check if password is set
    if not os.getenv("PG_PASSWORD"):
        print("=" * 60)
        print("⚠️  POSTGRES PASSWORD NOT SET")
        print("=" * 60)
        print()
        print("Please set the PG_PASSWORD environment variable:")
        print()
        print("PowerShell:")
        print('  $env:PG_PASSWORD="your_postgres_password"')
        print()
        print("Or run: python setup_postgres_env.py")
        print()
        print("=" * 60)
        return
    
    db_manager = DatabaseManager()
    
    print("=" * 60)
    print("DATABASE DATA DIAGNOSTICS")
    print("=" * 60)
    print(f"Backend: {db_manager.backend}")
    print(f"Host: {db_manager.pg_host}:{db_manager.pg_port}")
    print(f"Database: {db_manager.pg_db}")
    print(f"User: {db_manager.pg_user}")
    print()
    
    # Check entities
    print("1. Checking entities...")
    try:
        entity_query = "SELECT entity_id, name as entity_name FROM dim_entity ORDER BY entity_id"
        entities = db_manager.execute_query(entity_query)
        print(f"   Found {len(entities)} entities:")
        if not entities.empty:
            print(entities.to_string())
        else:
            print("   No entities found!")
    except Exception as e:
        print(f"   Error: {e}")
    print()
    
    # Check hype signals
    print("2. Checking hype signals...")
    try:
        # First check if table exists and has any data
        if not db_manager.table_exists('fact_hype_signals'):
            print("   Table 'fact_hype_signals' does not exist!")
        else:
            hype_query = """
SELECT 
    COUNT(*) as total_signals,
    COUNT(DISTINCT entity_id) as entities,
    COUNT(DISTINCT source_id) as sources,
    MIN(created_timestamp) as earliest_date,
    MAX(created_timestamp) as latest_date
FROM fact_hype_signals
"""
            hype_stats = db_manager.execute_query(hype_query)
            if not hype_stats.empty and hype_stats['total_signals'].iloc[0] > 0:
                print(f"   Total signals: {hype_stats['total_signals'].iloc[0]}")
                print(f"   Entities: {hype_stats['entities'].iloc[0]}")
                print(f"   Sources: {hype_stats['sources'].iloc[0]}")
                print(f"   Date range: {hype_stats['earliest_date'].iloc[0]} to {hype_stats['latest_date'].iloc[0]}")
                
                # Check signals for entity_id=1
                end_date = datetime.now()
                start_date = end_date - timedelta(days=30)
                hype_entity_query = """
                SELECT COUNT(*) as count
                FROM fact_hype_signals
                WHERE entity_id = %s
                AND created_timestamp >= %s
                """
                hype_entity = db_manager.execute_query(
                    hype_entity_query,
                    (1, start_date.date())
                )
                if not hype_entity.empty:
                    print(f"   Signals for entity_id=1 (last 30 days): {hype_entity['count'].iloc[0]}")
            else:
                print("   Total signals: 0")
                print("   Entities: 0")
                print("   Sources: 0")
                print("   Date range: None to None")
                print("   Signals for entity_id=1 (last 30 days): 0")
    except Exception as e:
        print(f"   Error: {e}")
    print()
    
    # Check reality signals
    print("3. Checking reality signals...")
    try:
        # First check if table exists and has any data
        if not db_manager.table_exists('fact_reality_signals'):
            print("   Table 'fact_reality_signals' does not exist!")
        else:
            reality_query = """
SELECT 
    COUNT(*) as total_signals,
    COUNT(DISTINCT entity_id) as entities,
    MIN(created_timestamp) as earliest_date,
    MAX(created_timestamp) as latest_date
FROM fact_reality_signals
"""
            reality_stats = db_manager.execute_query(reality_query)
            if not reality_stats.empty and reality_stats['total_signals'].iloc[0] > 0:
                print(f"   Total signals: {reality_stats['total_signals'].iloc[0]}")
                print(f"   Entities: {reality_stats['entities'].iloc[0]}")
                print(f"   Date range: {reality_stats['earliest_date'].iloc[0]} to {reality_stats['latest_date'].iloc[0]}")
                
                # Check signals for entity_id=1
                end_date = datetime.now()
                start_date = end_date - timedelta(days=30)
                reality_entity_query = """
                SELECT COUNT(*) as count
                FROM fact_reality_signals
                WHERE entity_id = %s
                AND created_timestamp >= %s
                """
                reality_entity = db_manager.execute_query(
                    reality_entity_query,
                    (1, start_date.date())
                )
                if not reality_entity.empty:
                    print(f"   Signals for entity_id=1 (last 30 days): {reality_entity['count'].iloc[0]}")
            else:
                print("   Total signals: 0")
                print("   Entities: 0")
                print("   Date range: None to None")
                print("   Signals for entity_id=1 (last 30 days): 0")
    except Exception as e:
        print(f"   Error: {e}")
    print()
    
    # Check sources
    print("4. Checking sources...")
    try:
        source_query = "SELECT source_id, source_name, source_type FROM dim_source ORDER BY source_id"
        sources = db_manager.execute_query(source_query)
        print(f"   Found {len(sources)} sources:")
        if not sources.empty:
            print(sources.to_string())
        else:
            print("   No sources found!")
    except Exception as e:
        print(f"   Error: {e}")
    print()
    
    # Check fact_indices
    print("5. Checking fact_indices...")
    try:
        indices_query = """
        SELECT 
            COUNT(*) as total_records,
            COUNT(DISTINCT entity_id) as entities,
            AVG(hype_index) as avg_hype,
            AVG(reality_index) as avg_reality
        FROM fact_indices
        """
        indices_stats = db_manager.execute_query(indices_query)
        if not indices_stats.empty:
            print(f"   Total records: {indices_stats['total_records'].iloc[0]}")
            print(f"   Entities: {indices_stats['entities'].iloc[0]}")
            print(f"   Avg Hype Index: {indices_stats['avg_hype'].iloc[0]}")
            print(f"   Avg Reality Index: {indices_stats['avg_reality'].iloc[0]}")
        else:
            print("   No index records found!")
    except Exception as e:
        print(f"   Error: {e}")
    print()
    
    print("=" * 60)

if __name__ == "__main__":
    check_database_data()

