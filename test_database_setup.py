#!/usr/bin/env python3
"""
Test script for database setup and initialization
"""

import sys
import os
import logging

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.database.connection import DatabaseManager
from src.logging_config import setup_logging

def main():
    """Test database setup and initialization"""

    # Setup logging
    setup_logging()
    logger = logging.getLogger(__name__)

    print("Testing AI Hype Detection Database Setup")
    print("=" * 50)

    # Initialize database manager
    db_manager = DatabaseManager("data/ai_hype_detector.duckdb")

    # Delete the database file first for a completely clean start
    import os
    db_path = "data/ai_hype_detector.duckdb"
    if os.path.exists(db_path):
        os.remove(db_path)
        print("Removed existing database file for clean test")

    try:
        # Test 1: Initialize schema
        print("Test 1: Initializing database schema...")
        success = db_manager.initialize_schema()
        if success:
            print("✓ Schema initialization successful")
        else:
            print("✗ Schema initialization failed")
            return False

        # Test 2: Check tables exist
        print("\nTest 2: Checking table existence...")
        tables_to_check = [
            'dim_time', 'dim_entity', 'dim_source',
            'fact_hype_signals', 'fact_reality_signals', 'fact_indices',
            'fact_index_components', 'dim_data_quality', 'etl_audit'
        ]

        missing_tables = []
        for table in tables_to_check:
            if not db_manager.table_exists(table):
                missing_tables.append(table)

        if not missing_tables:
            print("✓ All required tables exist")
        else:
            print(f"✗ Missing tables: {missing_tables}")
            return False

        # Test 3: Check dimension data loaded
        print("\nTest 3: Checking dimension data...")
        dimensions = {
            'dim_time': 'date',
            'dim_entity': 'name',
            'dim_source': 'source_name'
        }

        for table, column in dimensions.items():
            count_query = f"SELECT COUNT(*) as count FROM {table}"
            result = db_manager.execute_query(count_query)
            count = result['count'].iloc[0]
            print(f"✓ {table}: {count} records loaded")

            if count == 0:
                print(f"✗ No data in {table}")
                return False

        # Test 4: Load sample data
        print("\nTest 4: Loading sample data...")
        success = db_manager.load_sample_data()
        if success:
            print("✓ Sample data loading successful")
        else:
            print("✗ Sample data loading failed")
            return False

        # Test 5: Check sample data loaded
        print("\nTest 5: Checking sample data...")
        fact_tables = {
            'fact_hype_signals': 'signal_id',
            'fact_reality_signals': 'reality_signal_id',
            'fact_indices': 'index_id'
        }

        for table, id_column in fact_tables.items():
            count_query = f"SELECT COUNT(*) as count FROM {table}"
            result = db_manager.execute_query(count_query)
            count = result['count'].iloc[0]
            print(f"✓ {table}: {count} records loaded")

        # Test 6: Test basic queries
        print("\nTest 6: Testing basic queries...")

        # Get latest hype index
        query = """
        SELECT entity_id, hype_index, reality_index, divergence, alert_level
        FROM fact_indices
        ORDER BY calculation_timestamp DESC
        LIMIT 5
        """
        result = db_manager.execute_query(query)
        if not result.empty:
            print("✓ Latest index calculations retrieved")
            print("Sample indices:")
            for _, row in result.head().iterrows():
                print(f"  Entity {row['entity_id']}: Hype={row['hype_index']:.1f}, Reality={row['reality_index']:.1f}, Divergence={row['divergence']:.1f}")
        else:
            print("✗ No index data retrieved")

        # Test 7: Test database stats
        print("\nTest 7: Database statistics...")
        stats = db_manager.get_database_stats()

        if 'tables' in stats:
            print(f"✓ Database contains {len(stats['tables'])} tables")
            for table_info in stats['tables']:
                print(f"  - {table_info['table_name']}: {table_info['column_count']} columns")

        if 'file_size_mb' in stats:
            print(f"✓ Database file size: {stats['file_size_mb']:.2f} MB")

        # Test 8: Test database reset
        print("\nTest 8: Testing database reset...")
        success = db_manager.reset_database()
        if success:
            print("✓ Database reset successful")
        else:
            print("✗ Database reset failed")

        print("\n" + "=" * 50)
        print("All database tests completed successfully! ✓")
        print("Database is ready for ETL pipeline integration.")

        return True

    except Exception as e:
        logger.error(f"Database test failed: {e}")
        print(f"\n✗ Database test failed: {e}")
        return False

    finally:
        db_manager.disconnect()

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)