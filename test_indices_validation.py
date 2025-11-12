#!/usr/bin/env python3
"""
Comprehensive test script for indices calculation validation
Tests all index calculation scripts to ensure they work with the database
"""

import sys
import os
import logging
from datetime import datetime, timedelta
import pandas as pd

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.database.connection import DatabaseManager
from src.indices.hype_index import HypeIndex
from src.indices.reality_index import RealityIndex
from src.indices.divergence import DivergenceAnalyzer
from src.indices.ai_scoring import AIScoringSystem
from src.logging_config import setup_logging

def test_hype_index():
    """Test Hype Index calculation"""
    print("Testing Hype Index calculation...")
    
    db_manager = DatabaseManager("data/ai_hype_detector.duckdb")
    hype_index = HypeIndex(db_manager)
    
    try:
        # Test basic calculation
        result = hype_index.calculate_index(entity_id=1)
        
        if result['status'] == 'success':
            print("✓ Hype Index calculation successful")
            print(f"  - Hype Index: {result.get('hype_index', 'N/A')}")
            print(f"  - Confidence: {result.get('confidence', 'N/A')}")
            print(f"  - Data Points: {result.get('data_points', 'N/A')}")
            print(f"  - Components: {len(result.get('component_breakdown', {}))}")
            return True
        else:
            print(f"✗ Hype Index calculation failed: {result.get('error', 'Unknown error')}")
            return False
            
    except Exception as e:
        print(f"✗ Hype Index test error: {e}")
        return False
    finally:
        db_manager.disconnect()

def test_reality_index():
    """Test Reality Index calculation"""
    print("\nTesting Reality Index calculation...")
    
    db_manager = DatabaseManager("data/ai_hype_detector.duckdb")
    reality_index = RealityIndex(db_manager)
    
    try:
        # Test basic calculation
        result = reality_index.calculate_index(entity_id=1)
        
        if result['status'] == 'success':
            print("✓ Reality Index calculation successful")
            print(f"  - Reality Index: {result.get('reality_index', 'N/A')}")
            print(f"  - Confidence: {result.get('confidence', 'N/A')}")
            print(f"  - Data Points: {result.get('data_points', 'N/A')}")
            print(f"  - Components: {len(result.get('component_breakdown', {}))}")
            return True
        else:
            print(f"✗ Reality Index calculation failed: {result.get('error', 'Unknown error')}")
            return False
            
    except Exception as e:
        print(f"✗ Reality Index test error: {e}")
        return False
    finally:
        db_manager.disconnect()

def test_divergence_analyzer():
    """Test Divergence Analyzer"""
    print("\nTesting Divergence Analyzer...")
    
    db_manager = DatabaseManager("data/ai_hype_detector.duckdb")
    divergence_analyzer = DivergenceAnalyzer(db_manager)
    
    try:
        # Test basic divergence calculation
        result = divergence_analyzer.calculate_divergence(entity_id=1)
        
        if result['status'] == 'success':
            print("✓ Divergence calculation successful")
            print(f"  - Divergence: {result.get('divergence', 'N/A')}")
            print(f"  - Hype Index: {result.get('hype_index', 'N/A')}")
            print(f"  - Reality Index: {result.get('reality_index', 'N/A')}")
            print(f"  - Alert Level: {result.get('alert_level', 'N/A')}")
            print(f"  - Confidence: {result.get('confidence', 'N/A')}")
            return True
        else:
            print(f"✗ Divergence calculation failed: {result.get('error', 'Unknown error')}")
            return False
            
    except Exception as e:
        print(f"✗ Divergence Analyzer test error: {e}")
        return False
    finally:
        db_manager.disconnect()

def test_ai_scoring_system():
    """Test AI Scoring System"""
    print("\nTesting AI Scoring System...")
    
    try:
        ai_scorer = AIScoringSystem()
        
        # Create sample data for testing
        sample_data = {
            'reddit': pd.DataFrame({
                'title': ['AI breakthrough announced', 'Machine learning advances'],
                'sentiment_compound': [0.8, 0.6],
                'confidence_score': [0.9, 0.8]
            }),
            'yahoo_finance': pd.DataFrame({
                'DailyReturn': [0.05, 0.03],
                'Volume': [1000000, 800000]
            })
        }
        
        # Test AI score calculation
        result = ai_scorer.calculate_ai_score(sample_data)
        
        if 'overall_ai_score' in result:
            print("✓ AI Scoring System calculation successful")
            print(f"  - Overall AI Score: {result.get('overall_ai_score', 'N/A')}")
            print(f"  - Confidence Level: {result.get('confidence_level', 'N/A')}")
            print(f"  - Hype Classification: {result.get('hype_classification', 'N/A')}")
            print(f"  - Available Sources: {len(result.get('available_sources', []))}")
            return True
        else:
            print(f"✗ AI Scoring System calculation failed: {result.get('error', 'Unknown error')}")
            return False
            
    except Exception as e:
        print(f"✗ AI Scoring System test error: {e}")
        return False

def test_database_queries():
    """Test database queries that the indices use"""
    print("\nTesting database queries used by indices...")
    
    db_manager = DatabaseManager("data/ai_hype_detector.duckdb")
    
    try:
        # Test query used by HypeIndex
        hype_query = """
        SELECT 
            hs.signal_id,
            hs.time_id,
            hs.source_id,
            hs.signal_type,
            hs.metric_name,
            hs.metric_value,
            hs.raw_text,
            hs.created_timestamp,
            dt.date as signal_date,
            ds.source_name,
            ds.source_type
        FROM fact_hype_signals hs
        JOIN dim_time dt ON hs.time_id = dt.time_id
        JOIN dim_source ds ON hs.source_id = ds.source_id
        WHERE hs.entity_id = ? 
        AND dt.date BETWEEN ? AND ?
        AND hs.metric_value IS NOT NULL
        ORDER BY dt.date ASC
        """
        
        start_date = datetime.now() - timedelta(days=30)
        end_date = datetime.now()
        
        result = db_manager.execute_query(
            hype_query, 
            (1, start_date.date(), end_date.date())
        )
        
        print(f"✓ Hype signals query: {len(result)} records retrieved")
        
        # Test query used by RealityIndex
        reality_query = """
        SELECT 
            rs.reality_signal_id,
            rs.time_id,
            rs.metric_name,
            rs.metric_value,
            dt.date as signal_date
        FROM fact_reality_signals rs
        JOIN dim_time dt ON rs.time_id = dt.time_id
        WHERE rs.entity_id = ? 
        AND dt.date BETWEEN ? AND ?
        AND rs.metric_value IS NOT NULL
        ORDER BY dt.date ASC
        """
        
        result = db_manager.execute_query(
            reality_query, 
            (1, start_date.date(), end_date.date())
        )
        
        print(f"✓ Reality signals query: {len(result)} records retrieved")
        
        # Test query used by DivergenceAnalyzer
        indices_query = """
        SELECT 
            time_id,
            entity_id,
            hype_index,
            reality_index,
            divergence,
            calculation_timestamp
        FROM fact_indices
        WHERE entity_id = ?
        ORDER BY calculation_timestamp DESC
        """
        
        result = db_manager.execute_query(indices_query, (1,))
        
        print(f"✓ Indices query: {len(result)} records retrieved")
        
        return True
        
    except Exception as e:
        print(f"✗ Database query test error: {e}")
        return False
    finally:
        db_manager.disconnect()

def test_data_integrity():
    """Test data integrity and relationships"""
    print("\nTesting data integrity...")
    
    db_manager = DatabaseManager("data/ai_hype_detector.duckdb")
    
    try:
        # Check foreign key relationships work (even without constraints)
        
        # Check that all fact records have corresponding dimension records
        queries = [
            ("fact_hype_signals -> dim_time", 
             "SELECT COUNT(*) FROM fact_hype_signals hs WHERE NOT EXISTS (SELECT 1 FROM dim_time dt WHERE dt.time_id = hs.time_id)"),
            ("fact_hype_signals -> dim_entity", 
             "SELECT COUNT(*) FROM fact_hype_signals hs WHERE NOT EXISTS (SELECT 1 FROM dim_entity de WHERE de.entity_id = hs.entity_id)"),
            ("fact_hype_signals -> dim_source", 
             "SELECT COUNT(*) FROM fact_hype_signals hs WHERE NOT EXISTS (SELECT 1 FROM dim_source ds WHERE ds.source_id = hs.source_id)"),
            ("fact_reality_signals -> dim_time", 
             "SELECT COUNT(*) FROM fact_reality_signals rs WHERE NOT EXISTS (SELECT 1 FROM dim_time dt WHERE dt.time_id = rs.time_id)"),
            ("fact_reality_signals -> dim_entity", 
             "SELECT COUNT(*) FROM fact_reality_signals rs WHERE NOT EXISTS (SELECT 1 FROM dim_entity de WHERE de.entity_id = rs.entity_id)"),
        ]
        
        all_good = True
        for test_name, query in queries:
            result = db_manager.execute_query(query)
            orphaned_count = result.iloc[0, 0]
            if orphaned_count == 0:
                print(f"✓ {test_name}: No orphaned records")
            else:
                print(f"✗ {test_name}: {orphaned_count} orphaned records found")
                all_good = False
        
        # Check data ranges
        time_query = "SELECT MIN(date) as min_date, MAX(date) as max_date FROM dim_time"
        result = db_manager.execute_query(time_query)
        print(f"✓ Time dimension: {result.iloc[0]['min_date']} to {result.iloc[0]['max_date']}")
        
        entity_query = "SELECT COUNT(*) as count FROM dim_entity"
        result = db_manager.execute_query(entity_query)
        print(f"✓ Entity dimension: {result.iloc[0]['count']} entities")
        
        source_query = "SELECT COUNT(*) as count FROM dim_source"
        result = db_manager.execute_query(source_query)
        print(f"✓ Source dimension: {result.iloc[0]['count']} sources")
        
        return all_good
        
    except Exception as e:
        print(f"✗ Data integrity test error: {e}")
        return False
    finally:
        db_manager.disconnect()

def main():
    """Run all validation tests"""
    setup_logging()
    logger = logging.getLogger(__name__)

    print("AI Hype Detection - Indices Validation Tests")
    print("=" * 60)

    tests = [
        test_hype_index,
        test_reality_index, 
        test_divergence_analyzer,
        test_ai_scoring_system,
        test_database_queries,
        test_data_integrity
    ]

    passed = 0
    total = len(tests)

    for test in tests:
        try:
            if test():
                passed += 1
        except Exception as e:
            print(f"✗ Test failed with exception: {e}")
            logger.error(f"Test {test.__name__} failed: {e}")

    print("\n" + "=" * 60)
    print(f"Validation Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All validation tests passed! Database is ready for production use.")
        return True
    else:
        print("❌ Some validation tests failed. Please review the issues above.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)