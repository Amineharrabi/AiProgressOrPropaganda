"""
Tests for DivergenceAnalyzer
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.indices.divergence import DivergenceAnalyzer
from src.indices.hype_index import HypeIndex
from src.indices.reality_index import RealityIndex
from src.database.connection import DatabaseManager

class TestDivergenceAnalyzer:
    """Test DivergenceAnalyzer functionality"""
    
    @pytest.fixture
    def mock_db_manager(self):
        """Create mock database manager"""
        mock_db = Mock(spec=DatabaseManager)
        return mock_db
    
    @pytest.fixture
    def mock_hype_index(self):
        """Create mock HypeIndex"""
        mock_hype = Mock(spec=HypeIndex)
        mock_hype.calculate_index.return_value = {
            'status': 'success',
            'hype_index': 75.0,
            'confidence': 0.8,
            'component_breakdown': {'social_sentiment': 80, 'news_coverage': 70}
        }
        mock_hype.calculate_trend.return_value = {
            'trend': 'increasing',
            'scores': [
                {'date': (datetime.now() - timedelta(days=i)).date(), 'hype_index': 70 + i, 'confidence': 0.8}
                for i in range(7)
            ]
        }
        return mock_hype
    
    @pytest.fixture
    def mock_reality_index(self):
        """Create mock RealityIndex"""
        mock_reality = Mock(spec=RealityIndex)
        mock_reality.calculate_index.return_value = {
            'status': 'success',
            'reality_index': 45.0,
            'confidence': 0.7,
            'component_breakdown': {'financial_performance': 50, 'market_adoption': 40}
        }
        mock_reality.calculate_trend.return_value = {
            'trend': 'stable',
            'scores': [
                {'date': (datetime.now() - timedelta(days=i)).date(), 'reality_index': 45, 'confidence': 0.7}
                for i in range(7)
            ]
        }
        return mock_reality
    
    @pytest.fixture
    def divergence_analyzer(self, mock_db_manager, mock_hype_index, mock_reality_index):
        """Create DivergenceAnalyzer instance for testing"""
        analyzer = DivergenceAnalyzer(mock_db_manager)
        analyzer.hype_index_calculator = mock_hype_index
        analyzer.reality_index_calculator = mock_reality_index
        return analyzer
    
    def test_initialization(self, divergence_analyzer):
        """Test DivergenceAnalyzer initialization"""
        assert divergence_analyzer.db_manager is not None
        assert divergence_analyzer.config is not None
        assert 'alert_thresholds' in divergence_analyzer.config
        assert 'minor_divergence' in divergence_analyzer.config['alert_thresholds']
    
    def test_calculate_divergence_success(self, divergence_analyzer):
        """Test successful divergence calculation"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        result = divergence_analyzer.calculate_divergence(entity_id=1, start_date=start_date, end_date=end_date)
        
        assert result['status'] == 'success'
        assert 'divergence' in result
        assert 'hype_index' in result
        assert 'reality_index' in result
        assert 'alert_level' in result
        assert 'confidence' in result
        
        # Divergence should be hype - reality
        expected_divergence = 75.0 - 45.0
        assert abs(result['divergence'] - expected_divergence) < 0.1
    
    def test_calculate_divergence_insufficient_data(self, divergence_analyzer, mock_hype_index, mock_reality_index):
        """Test calculation with insufficient data"""
        # Mock insufficient data responses
        mock_hype_index.calculate_index.return_value = {'status': 'insufficient_data', 'hype_index': None}
        mock_reality_index.calculate_index.return_value = {'status': 'insufficient_data', 'reality_index': None}
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        result = divergence_analyzer.calculate_divergence(entity_id=1, start_date=start_date, end_date=end_date)
        
        assert result['status'] == 'insufficient_data'
        assert result['divergence'] is None
        assert result['confidence'] == 0.0
    
    def test_determine_alert_level(self, divergence_analyzer):
        """Test alert level determination"""
        # Test different divergence values
        assert divergence_analyzer._determine_alert_level(10) == 'minor_alert'
        assert divergence_analyzer._determine_alert_level(20) == 'minor_alert'
        assert divergence_analyzer._determine_alert_level(25) == 'major_alert'
        assert divergence_analyzer._determine_alert_level(35) == 'major_alert'
        assert divergence_analyzer._determine_alert_level(40) == 'extreme_alert'
        assert divergence_analyzer._determine_alert_level(50) == 'extreme_alert'
        assert divergence_analyzer._determine_alert_level(5) == 'normal'
    
    def test_detect_hype_cycle(self, divergence_analyzer):
        """Test hype cycle detection"""
        result = divergence_analyzer.detect_hype_cycle(entity_id=1, days=90)
        
        assert 'hype_cycle_detected' in result
        assert 'cycle_phase' in result
        assert 'cycle_strength' in result
        assert 'daily_data' in result
        assert 'status' in result
        
        assert isinstance(result['hype_cycle_detected'], bool)
        assert isinstance(result['daily_data'], list)
    
    def test_analyze_hype_patterns(self, divergence_analyzer):
        """Test hype pattern analysis"""
        # Create sample daily divergence data
        daily_divergences = [
            {
                'date': datetime.now().date() - timedelta(days=i),
                'divergence': 20 + i * 2,  # Increasing divergence
                'hype_index': 70 + i,
                'reality_index': 45,
                'alert_level': 'minor_alert'
            }
            for i in range(10)
        ]
        
        pattern_analysis = divergence_analyzer._analyze_hype_patterns(daily_divergences)
        
        assert 'cycle_detected' in pattern_analysis
        assert 'trend_analysis' in pattern_analysis
        assert 'correlation_analysis' in pattern_analysis
        assert 'statistical_significance' in pattern_analysis
        
        assert isinstance(pattern_analysis['cycle_detected'], bool)
        assert 'hype_trend' in pattern_analysis['trend_analysis']
    
    def test_detect_cycle_phases(self, divergence_analyzer):
        """Test cycle phase detection"""
        # Create sample daily divergence data
        daily_divergences = [
            {
                'date': datetime.now().date() - timedelta(days=i),
                'divergence': 25,
                'alert_level': 'major_alert'
            }
            for i in range(7)
        ]
        
        phase_analysis = divergence_analyzer._detect_cycle_phases(daily_divergences)
        
        assert 'current_phase' in phase_analysis
        assert 'cycle_strength' in phase_analysis
        assert 'recent_average_divergence' in phase_analysis
        assert 'trend_direction' in phase_analysis
        
        assert phase_analysis['current_phase'] in [
            'peak_hype', 'elevated_hype', 'building_hype', 'emerging_hype', 
            'reality_check', 'normal_market', 'insufficient_data'
        ]
    
    def test_calculate_trend(self, divergence_analyzer):
        """Test trend calculation"""
        # Test with increasing data
        increasing_data = [10, 15, 20, 25, 30]
        trend = divergence_analyzer._calculate_trend(increasing_data)
        assert trend > 0
        
        # Test with decreasing data
        decreasing_data = [30, 25, 20, 15, 10]
        trend = divergence_analyzer._calculate_trend(decreasing_data)
        assert trend < 0
        
        # Test with stable data
        stable_data = [20, 20, 20, 20, 20]
        trend = divergence_analyzer._calculate_trend(stable_data)
        assert abs(trend) < 0.1
    
    def test_generate_alert(self, divergence_analyzer):
        """Test alert generation"""
        # Mock divergence result
        divergence_result = {
            'status': 'success',
            'alert_level': 'major_alert',
            'divergence': 25.0,
            'confidence': 0.8,
            'hype_index': 75.0,
            'reality_index': 45.0,
            'significance': {'is_significant': True, 'p_value': 0.02}
        }
        
        alert = divergence_analyzer.generate_alert(divergence_result, entity_id=1)
        
        assert 'alert_level' in alert
        assert 'priority' in alert
        assert 'message' in alert
        assert 'alert_id' in alert
        assert 'timestamp' in alert
        
        assert alert['alert_level'] == 'major_alert'
        assert 'MAJOR' in alert['message']
    
    def test_generate_alert_no_alert(self, divergence_analyzer):
        """Test alert generation for normal conditions"""
        # Mock normal divergence result
        divergence_result = {
            'status': 'success',
            'alert_level': 'normal',
            'divergence': 5.0,
            'confidence': 0.6
        }
        
        alert = divergence_analyzer.generate_alert(divergence_result, entity_id=1)
        
        assert alert['alert_level'] == 'no_alert'
        assert 'reason' in alert
    
    def test_get_divergence_history(self, divergence_analyzer, mock_db_manager):
        """Test getting divergence history"""
        # Mock historical data
        mock_db_manager.execute_query.return_value = pd.DataFrame({
            'hype_index': [70, 75, 80, 75, 70],
            'reality_index': [50, 45, 40, 45, 50],
            'divergence': [20, 30, 40, 30, 20],
            'confidence_score': [0.8, 0.75, 0.7, 0.75, 0.8],
            'calculation_timestamp': [datetime.now() - timedelta(days=i) for i in range(5)]
        })
        
        result = divergence_analyzer.get_divergence_history(entity_id=1, days=30)
        
        assert result['status'] == 'success'
        assert 'history' in result
        assert 'summary' in result
        assert len(result['history']) > 0
        
        summary = result['summary']
        assert 'total_records' in summary
        assert 'average_divergence' in summary
        assert 'max_divergence' in summary
        assert 'min_divergence' in summary
    
    def test_error_handling(self, divergence_analyzer, mock_hype_index):
        """Test error handling in calculation"""
        # Mock one of the index calculations to fail
        mock_hype_index.calculate_index.side_effect = Exception("Index calculation failed")
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        result = divergence_analyzer.calculate_divergence(entity_id=1, start_date=start_date, end_date=end_date)
        
        assert result['status'] == 'failed'
        assert 'error' in result
        assert result['divergence'] is None