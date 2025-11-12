"""
Tests for RealityIndex calculation
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.indices.reality_index import RealityIndex
from src.database.connection import DatabaseManager

class TestRealityIndex:
    """Test RealityIndex calculation functionality"""
    
    @pytest.fixture
    def mock_db_manager(self):
        """Create mock database manager"""
        mock_db = Mock(spec=DatabaseManager)
        
        # Mock execute_query to return sample data
        sample_data = pd.DataFrame({
            'signal_id': [1, 2, 3, 4, 5],
            'time_id': [1, 2, 3, 4, 5],
            'source_id': [1, 2, 3, 4, 5],
            'signal_type': ['financial', 'adoption', 'usage', 'validation', 'financial'],
            'metric_name': ['stock_return', 'user_count', 'active_users', 'benchmark_score', 'revenue_growth'],
            'metric_value': [0.15, 100000, 75000, 0.85, 0.12],
            'created_timestamp': [datetime.now() - timedelta(days=i) for i in range(5)],
            'signal_date': [datetime.now().date() - timedelta(days=i) for i in range(5)],
            'source_name': ['yahoo_finance', 'company_metrics', 'usage_analytics', 'benchmark_suite', 'financial_reports'],
            'source_type': ['financial', 'adoption', 'usage', 'validation', 'financial'],
            'stock_return': [0.15, 0.08, -0.02, 0.12, 0.18],
            'user_count': [100000, 125000, 98000, 110000, 135000],
            'active_users': [75000, 82000, 71000, 78000, 85000],
            'benchmark_score': [0.85, 0.78, 0.92, 0.81, 0.87]
        })
        
        mock_db.execute_query.return_value = sample_data
        return mock_db
    
    @pytest.fixture
    def reality_index(self, mock_db_manager):
        """Create RealityIndex instance for testing"""
        return RealityIndex(mock_db_manager)
    
    def test_initialization(self, reality_index):
        """Test RealityIndex initialization"""
        assert reality_index.db_manager is not None
        assert reality_index.config is not None
        assert 'weights' in reality_index.config
        assert 'financial_performance' in reality_index.config['weights']
    
    def test_calculate_index_success(self, reality_index):
        """Test successful index calculation"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        result = reality_index.calculate_index(entity_id=1, start_date=start_date, end_date=end_date)
        
        assert result['status'] == 'success'
        assert 'reality_index' in result
        assert 'confidence' in result
        assert 'component_breakdown' in result
        assert isinstance(result['reality_index'], (int, float))
        assert 0 <= result['reality_index'] <= 100
    
    def test_calculate_index_insufficient_data(self, reality_index, mock_db_manager):
        """Test calculation with insufficient data"""
        # Mock empty dataframe
        mock_db_manager.execute_query.return_value = pd.DataFrame()
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        result = reality_index.calculate_index(entity_id=1, start_date=start_date, end_date=end_date)
        
        assert result['status'] == 'insufficient_data'
        assert result['reality_index'] is None
        assert result['confidence'] == 0.0
    
    def test_calculate_component_scores(self, reality_index):
        """Test component score calculation"""
        sample_data = pd.DataFrame({
            'source_type': ['financial', 'adoption', 'usage', 'validation'],
            'metric_value': [0.15, 100000, 75000, 0.85],
            'stock_return': [0.15, 0.08, 0.12, 0.18],
            'user_count': [100000, 125000, 98000, 110000],
            'active_users': [75000, 82000, 71000, 78000],
            'benchmark_score': [0.85, 0.78, 0.92, 0.81],
            'revenue_growth': [0.12, 0.08, 0.15, 0.10]
        })
        
        component_scores = reality_index._calculate_component_scores(sample_data)
        
        assert isinstance(component_scores, dict)
        assert 'financial_performance' in component_scores
        assert 'market_adoption' in component_scores
        assert 'actual_usage' in component_scores
        assert 'technical_validation' in component_scores
        
        # All scores should be between 0 and 100
        for score in component_scores.values():
            assert 0 <= score <= 100
    
    def test_calculate_weighted_score(self, reality_index):
        """Test weighted score calculation"""
        component_scores = {
            'financial_performance': 75,
            'market_adoption': 60,
            'actual_usage': 80,
            'technical_validation': 70
        }
        
        weighted_score = reality_index._calculate_weighted_score(component_scores)
        
        assert isinstance(weighted_score, float)
        assert 0 <= weighted_score <= 100
    
    def test_calculate_confidence(self, reality_index):
        """Test confidence calculation"""
        sample_data = pd.DataFrame({
            'source_name': ['yahoo_finance', 'company_metrics', 'usage_analytics'],
            'created_timestamp': [datetime.now() - timedelta(days=i) for i in range(3)]
        })
        
        component_scores = {
            'financial_performance': 75,
            'market_adoption': 60,
            'actual_usage': 80,
            'technical_validation': 0
        }
        
        confidence = reality_index._calculate_confidence(sample_data, component_scores)
        
        assert isinstance(confidence, float)
        assert 0 <= confidence <= 1
    
    def test_calculate_trend(self, reality_index):
        """Test trend calculation"""
        result = reality_index.calculate_trend(entity_id=1, days=30)
        
        assert 'trend' in result
        assert 'scores' in result
        assert result['trend'] in ['increasing', 'decreasing', 'stable', 'insufficient_data', 'error']
        assert isinstance(result['scores'], list)
    
    def test_benchmark_calculation(self, reality_index):
        """Test benchmark calculation"""
        result = reality_index.benchmark_calculation()
        
        assert 'calculation_time_ms' in result
        assert 'status' in result
        assert isinstance(result['calculation_time_ms'], (int, float))
    
    def test_component_weights_getter(self, reality_index):
        """Test getting component weights"""
        weights = reality_index.get_component_weights()
        
        assert isinstance(weights, dict)
        assert all(key in weights for key in [
            'financial_performance', 'market_adoption', 
            'actual_usage', 'technical_validation'
        ])
    
    def test_component_weights_updater(self, reality_index):
        """Test updating component weights"""
        original_weights = reality_index.get_component_weights()
        new_weights = {'financial_performance': 0.5, 'market_adoption': 0.4}
        
        reality_index.update_weights(new_weights)
        updated_weights = reality_index.get_component_weights()
        
        assert updated_weights['financial_performance'] == 0.5
        assert updated_weights['market_adoption'] == 0.4
        # Other weights should remain unchanged
        assert 'actual_usage' in updated_weights
    
    def test_error_handling(self, reality_index, mock_db_manager):
        """Test error handling in calculation"""
        # Mock database error
        mock_db_manager.execute_query.side_effect = Exception("Database error")
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        result = reality_index.calculate_index(entity_id=1, start_date=start_date, end_date=end_date)
        
        assert result['status'] == 'failed'
        assert 'error' in result
        assert result['reality_index'] is None
        assert result['confidence'] == 0.0