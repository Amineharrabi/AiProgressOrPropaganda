"""
Tests for HypeIndex calculation
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.indices.hype_index import HypeIndex
from src.database.connection import DatabaseManager

class TestHypeIndex:
    """Test HypeIndex calculation functionality"""
    
    @pytest.fixture
    def mock_db_manager(self):
        """Create mock database manager"""
        mock_db = Mock(spec=DatabaseManager)
        
        # Mock execute_query to return sample data
        sample_data = pd.DataFrame({
            'signal_id': [1, 2, 3, 4, 5],
            'time_id': [1, 2, 3, 4, 5],
            'source_id': [1, 2, 3, 4, 5],
            'signal_type': ['social', 'news', 'research', 'code', 'model_hub'],
            'metric_name': ['sentiment_score', 'coverage_count', 'paper_count', 'stars', 'downloads'],
            'metric_value': [0.8, 25, 5, 150, 2000],
            'raw_text': ['AI is amazing', 'AI breakthrough', 'Neural networks', 'ML project', 'AI model'],
            'created_timestamp': [datetime.now() - timedelta(days=i) for i in range(5)],
            'signal_date': [datetime.now().date() - timedelta(days=i) for i in range(5)],
            'source_name': ['reddit', 'news', 'arxiv', 'github', 'huggingface'],
            'source_type': ['social', 'news', 'research', 'code', 'model_hub'],
            'sentiment_compound': [0.8, 0.6, 0.0, 0.2, 0.4]
        })
        
        mock_db.execute_query.return_value = sample_data
        return mock_db
    
    @pytest.fixture
    def hype_index(self, mock_db_manager):
        """Create HypeIndex instance for testing"""
        return HypeIndex(mock_db_manager)
    
    def test_initialization(self, hype_index):
        """Test HypeIndex initialization"""
        assert hype_index.db_manager is not None
        assert hype_index.config is not None
        assert 'weights' in hype_index.config
        assert 'social_sentiment' in hype_index.config['weights']
    
    def test_calculate_index_success(self, hype_index):
        """Test successful index calculation"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        result = hype_index.calculate_index(entity_id=1, start_date=start_date, end_date=end_date)
        
        assert result['status'] == 'success'
        assert 'hype_index' in result
        assert 'confidence' in result
        assert 'component_breakdown' in result
        assert isinstance(result['hype_index'], (int, float))
        assert 0 <= result['hype_index'] <= 100
    
    def test_calculate_index_insufficient_data(self, hype_index, mock_db_manager):
        """Test calculation with insufficient data"""
        # Mock empty dataframe
        mock_db_manager.execute_query.return_value = pd.DataFrame()
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        result = hype_index.calculate_index(entity_id=1, start_date=start_date, end_date=end_date)
        
        assert result['status'] == 'insufficient_data'
        assert result['hype_index'] is None
        assert result['confidence'] == 0.0
    
    def test_calculate_component_scores(self, hype_index):
        """Test component score calculation"""
        sample_data = pd.DataFrame({
            'source_type': ['social', 'news', 'research', 'code', 'model_hub'],
            'metric_value': [0.8, 25, 5, 150, 2000],
            'sentiment_compound': [0.8, 0.6, 0.0, 0.2, 0.4],
            'stars': [None, None, None, 150, None],
            'downloads': [None, None, None, None, 2000]
        })
        
        component_scores = hype_index._calculate_component_scores(sample_data)
        
        assert isinstance(component_scores, dict)
        assert 'social_sentiment' in component_scores
        assert 'news_coverage' in component_scores
        assert 'research_activity' in component_scores
        assert 'developer_activity' in component_scores
        assert 'model_adoption' in component_scores
        
        # All scores should be between 0 and 100
        for score in component_scores.values():
            assert 0 <= score <= 100
    
    def test_calculate_weighted_score(self, hype_index):
        """Test weighted score calculation"""
        component_scores = {
            'social_sentiment': 80,
            'news_coverage': 60,
            'research_activity': 40,
            'developer_activity': 70,
            'model_adoption': 30
        }
        
        weighted_score = hype_index._calculate_weighted_score(component_scores)
        
        assert isinstance(weighted_score, float)
        assert 0 <= weighted_score <= 100
    
    def test_calculate_confidence(self, hype_index):
        """Test confidence calculation"""
        sample_data = pd.DataFrame({
            'source_name': ['reddit', 'news', 'arxiv'],
            'created_timestamp': [datetime.now() - timedelta(days=i) for i in range(3)]
        })
        
        component_scores = {
            'social_sentiment': 80,
            'news_coverage': 60,
            'research_activity': 40,
            'developer_activity': 0,
            'model_adoption': 0
        }
        
        confidence = hype_index._calculate_confidence(sample_data, component_scores)
        
        assert isinstance(confidence, float)
        assert 0 <= confidence <= 1
    
    def test_calculate_trend(self, hype_index):
        """Test trend calculation"""
        result = hype_index.calculate_trend(entity_id=1, days=30)
        
        assert 'trend' in result
        assert 'scores' in result
        assert result['trend'] in ['increasing', 'decreasing', 'stable', 'insufficient_data', 'error']
        assert isinstance(result['scores'], list)
    
    def test_benchmark_calculation(self, hype_index):
        """Test benchmark calculation"""
        result = hype_index.benchmark_calculation()
        
        assert 'calculation_time_ms' in result
        assert 'status' in result
        assert isinstance(result['calculation_time_ms'], (int, float))
    
    def test_component_weights_getter(self, hype_index):
        """Test getting component weights"""
        weights = hype_index.get_component_weights()
        
        assert isinstance(weights, dict)
        assert all(key in weights for key in [
            'social_sentiment', 'news_coverage', 'research_activity', 
            'developer_activity', 'model_adoption'
        ])
    
    def test_component_weights_updater(self, hype_index):
        """Test updating component weights"""
        original_weights = hype_index.get_component_weights()
        new_weights = {'social_sentiment': 0.4, 'news_coverage': 0.3}
        
        hype_index.update_weights(new_weights)
        updated_weights = hype_index.get_component_weights()
        
        assert updated_weights['social_sentiment'] == 0.4
        assert updated_weights['news_coverage'] == 0.3
        # Other weights should remain unchanged
        assert 'research_activity' in updated_weights
    
    def test_error_handling(self, hype_index, mock_db_manager):
        """Test error handling in calculation"""
        # Mock database error
        mock_db_manager.execute_query.side_effect = Exception("Database error")
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        result = hype_index.calculate_index(entity_id=1, start_date=start_date, end_date=end_date)
        
        assert result['status'] == 'failed'
        assert 'error' in result
        assert result['hype_index'] is None
        assert result['confidence'] == 0.0