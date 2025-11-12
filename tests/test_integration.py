"""
Integration tests for AI Hype Detection System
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
from src.indices.reality_index import RealityIndex
from src.indices.divergence import DivergenceAnalyzer
from src.database.connection import DatabaseManager
from src.dashboard.components import DashboardComponents
from src.dashboard.visualizations import ChartBuilder
from src.dashboard.utils import DashboardUtils
from src.dashboard.styles import DashboardStyles

class TestIntegration:
    """Integration tests for the complete system"""
    
    @pytest.fixture
    def mock_db_manager(self):
        """Create mock database manager for integration tests"""
        mock_db = Mock(spec=DatabaseManager)
        
        # Mock comprehensive sample data
        sample_data = pd.DataFrame({
            'signal_id': range(1, 101),
            'time_id': range(1, 101),
            'source_id': range(1, 101),
            'signal_type': np.random.choice(['social', 'news', 'research', 'code', 'model_hub', 'financial', 'adoption', 'usage', 'validation'], 100),
            'metric_name': ['sentiment_score', 'coverage_count', 'paper_count', 'stars', 'downloads', 'stock_return', 'user_count', 'active_users', 'benchmark_score'] * 11 + ['sentiment_score'],
            'metric_value': np.random.uniform(0, 100, 100),
            'raw_text': [f"AI content {i}" for i in range(100)],
            'created_timestamp': [datetime.now() - timedelta(days=np.random.randint(0, 30)) for _ in range(100)],
            'signal_date': [datetime.now().date() - timedelta(days=np.random.randint(0, 30)) for _ in range(100)],
            'source_name': np.random.choice(['reddit', 'news', 'arxiv', 'github', 'huggingface', 'yahoo_finance', 'company_metrics'], 100),
            'source_type': np.random.choice(['social', 'news', 'research', 'code', 'model_hub', 'financial', 'adoption', 'usage', 'validation'], 100),
            'sentiment_compound': np.random.uniform(-1, 1, 100),
            'stars': np.random.randint(0, 1000, 100),
            'downloads': np.random.randint(0, 10000, 100),
            'stock_return': np.random.uniform(-0.2, 0.3, 100),
            'user_count': np.random.randint(1000, 1000000, 100),
            'active_users': np.random.randint(500, 500000, 100),
            'benchmark_score': np.random.uniform(0, 1, 100)
        })
        
        mock_db.execute_query.return_value = sample_data
        return mock_db
    
    def test_end_to_end_calculation_flow(self, mock_db_manager):
        """Test the complete calculation flow from data to results"""
        
        # Initialize components
        hype_index = HypeIndex(mock_db_manager)
        reality_index = RealityIndex(mock_db_manager)
        divergence_analyzer = DivergenceAnalyzer(mock_db_manager)
        
        # Set up date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        entity_id = 1
        
        # Step 1: Calculate Hype Index
        hype_result = hype_index.calculate_index(entity_id=entity_id, start_date=start_date, end_date=end_date)
        
        assert hype_result['status'] == 'success'
        assert hype_result['hype_index'] is not None
        assert 0 <= hype_result['hype_index'] <= 100
        assert 'component_breakdown' in hype_result
        
        # Step 2: Calculate Reality Index
        reality_result = reality_index.calculate_index(entity_id=entity_id, start_date=start_date, end_date=end_date)
        
        assert reality_result['status'] == 'success'
        assert reality_result['reality_index'] is not None
        assert 0 <= reality_result['reality_index'] <= 100
        assert 'component_breakdown' in reality_result
        
        # Step 3: Calculate Divergence
        divergence_result = divergence_analyzer.calculate_divergence(entity_id=entity_id, start_date=start_date, end_date=end_date)
        
        assert divergence_result['status'] == 'success'
        assert divergence_result['divergence'] is not None
        assert 'alert_level' in divergence_result
        assert divergence_result['alert_level'] in ['normal', 'minor_alert', 'major_alert', 'extreme_alert']
        
        # Step 4: Verify divergence calculation
        expected_divergence = hype_result['hype_index'] - reality_result['reality_index']
        assert abs(divergence_result['divergence'] - expected_divergence) < 0.1
        
        # Step 5: Test trend calculations
        hype_trend = hype_index.calculate_trend(entity_id=entity_id, days=30)
        reality_trend = reality_index.calculate_trend(entity_id=entity_id, days=30)
        
        assert hype_trend['trend'] in ['increasing', 'decreasing', 'stable', 'insufficient_data']
        assert reality_trend['trend'] in ['increasing', 'decreasing', 'stable', 'insufficient_data']
    
    def test_dashboard_integration(self, mock_db_manager):
        """Test dashboard components integration"""
        
        # Initialize dashboard components
        dashboard_components = DashboardComponents()
        chart_builder = ChartBuilder()
        dashboard_utils = DashboardUtils()
        dashboard_styles = DashboardStyles()
        
        # Test utility functions
        sample_data = dashboard_utils.generate_sample_data(days=30)
        
        assert len(sample_data['dates']) == 30
        assert len(sample_data['hype_values']) == 30
        assert len(sample_data['reality_values']) == 30
        assert len(sample_data['divergence_values']) == 30
        
        # Test chart building
        dates = sample_data['dates']
        hype_values = sample_data['hype_values']
        reality_values = sample_data['reality_values']
        
        trend_chart = chart_builder.create_index_trend_chart(dates, hype_values, reality_values)
        assert trend_chart is not None
        assert len(trend_chart.data) == 3  # Hype, Reality, and Divergence lines
        
        divergence_chart = chart_builder.create_divergence_analysis_chart(dates, sample_data['divergence_values'])
        assert divergence_chart is not None
        assert len(divergence_chart.data) >= 1
        
        # Test component rendering functions (mock test)
        with patch('streamlit.markdown') as mock_markdown:
            dashboard_components.render_alert_box("Test alert", "warning")
            assert mock_markdown.called
        
        with patch('streamlit.columns') as mock_columns:
            mock_cols = [Mock(), Mock(), Mock()]
            mock_columns.return_value = mock_cols
            
            dashboard_components.render_index_display(75.0, 45.0, 30.0, 0.8)
            # This would normally render 3 metrics
    
    def test_data_flow_integration(self, mock_db_manager):
        """Test data flow between components"""
        
        # Test that components can work together
        hype_index = HypeIndex(mock_db_manager)
        reality_index = RealityIndex(mock_db_manager)
        divergence_analyzer = DivergenceAnalyzer(mock_db_manager)
        
        # Get Hype Index with component breakdown
        hype_result = hype_index.calculate_index(entity_id=1)
        assert 'component_breakdown' in hype_result
        
        # Get Reality Index with component breakdown
        reality_result = reality_index.calculate_index(entity_id=1)
        assert 'component_breakdown' in reality_result
        
        # Test that divergence analyzer uses the results correctly
        divergence_result = divergence_analyzer.calculate_divergence(entity_id=1)
        assert 'analysis_details' in divergence_result
        assert 'hype_components' in divergence_result['analysis_details']
        assert 'reality_components' in divergence_result['analysis_details']
        
        # Verify component data is passed through
        assert len(divergence_result['analysis_details']['hype_components']) > 0
        assert len(divergence_result['analysis_details']['reality_components']) > 0
    
    def test_error_propagation_integration(self, mock_db_manager):
        """Test error handling across the system"""
        
        # Simulate database error
        mock_db_manager.execute_query.side_effect = Exception("Database connection failed")
        
        hype_index = HypeIndex(mock_db_manager)
        reality_index = RealityIndex(mock_db_manager)
        divergence_analyzer = DivergenceAnalyzer(mock_db_manager)
        
        # Test that errors are handled gracefully
        hype_result = hype_index.calculate_index(entity_id=1)
        assert hype_result['status'] == 'failed'
        assert 'error' in hype_result
        
        reality_result = reality_index.calculate_index(entity_id=1)
        assert reality_result['status'] == 'failed'
        assert 'error' in reality_result
        
        divergence_result = divergence_analyzer.calculate_divergence(entity_id=1)
        assert divergence_result['status'] == 'failed'
        assert 'error' in divergence_result
    
    def test_configuration_consistency(self, mock_db_manager):
        """Test configuration consistency across components"""
        
        hype_index = HypeIndex(mock_db_manager)
        reality_index = RealityIndex(mock_db_manager)
        divergence_analyzer = DivergenceAnalyzer(mock_db_manager)
        
        # Test that weights are properly configured
        hype_weights = hype_index.get_component_weights()
        reality_weights = reality_index.get_component_weights()
        
        # Verify all weights sum to approximately 1
        assert abs(sum(hype_weights.values()) - 1.0) < 0.01
        assert abs(sum(reality_weights.values()) - 1.0) < 0.01
        
        # Test weight updates
        new_hype_weights = {'social_sentiment': 0.4, 'news_coverage': 0.3}
        hype_index.update_weights(new_hype_weights)
        updated_hype_weights = hype_index.get_component_weights()
        
        assert updated_hype_weights['social_sentiment'] == 0.4
        assert updated_hype_weights['news_coverage'] == 0.3
    
    def test_benchmark_integration(self, mock_db_manager):
        """Test benchmark functionality across components"""
        
        hype_index = HypeIndex(mock_db_manager)
        reality_index = RealityIndex(mock_db_manager)
        
        # Run benchmarks
        hype_benchmark = hype_index.benchmark_calculation()
        reality_benchmark = reality_index.benchmark_calculation()
        
        # Verify benchmark results
        assert 'calculation_time_ms' in hype_benchmark
        assert 'status' in hype_benchmark
        assert hype_benchmark['status'] == 'success'
        
        assert 'calculation_time_ms' in reality_benchmark
        assert 'status' in reality_benchmark
        assert reality_benchmark['status'] == 'success'
        
        # Verify timing is reasonable (should be fast for mock data)
        assert hype_benchmark['calculation_time_ms'] < 1000
        assert reality_benchmark['calculation_time_ms'] < 1000
    
    def test_alert_system_integration(self, mock_db_manager):
        """Test alert system end-to-end"""
        
        divergence_analyzer = DivergenceAnalyzer(mock_db_manager)
        dashboard_utils = DashboardUtils()
        
        # Test alert generation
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
        
        # Verify alert structure
        assert 'alert_id' in alert
        assert 'alert_level' in alert
        assert 'priority' in alert
        assert 'message' in alert
        assert 'timestamp' in alert
        
        # Test alert message
        alert_message = dashboard_utils.create_alert_message('major_alert', 25.0, 0.8)
        assert 'MAJOR' in alert_message
        assert '25.0' in alert_message
        
        # Test recommended actions
        actions = dashboard_utils.get_recommended_actions('major_alert', 25.0)
        assert isinstance(actions, list)
        assert len(actions) > 0
        assert any('monitor' in action.lower() for action in actions)
    
    def test_data_quality_assessment_integration(self, mock_db_manager):
        """Test data quality assessment across the system"""
        
        dashboard_utils = DashboardUtils()
        
        # Create test data with known quality issues
        test_data = pd.DataFrame({
            'complete_column': range(100),
            'partial_column': [i if i < 50 else None for i in range(100)],
            'date_column': [datetime.now() - timedelta(days=i) if i < 80 else None for i in range(100)]
        })
        
        quality_metrics = dashboard_utils.validate_data_quality(test_data)
        
        # Verify quality assessment
        assert 'status' in quality_metrics
        assert 'record_count' in quality_metrics
        assert 'completeness' in quality_metrics
        assert 'freshness' in quality_metrics
        
        # Completeness should be less than 1.0 due to missing values
        assert quality_metrics['completeness'] < 1.0
        assert quality_metrics['completeness'] > 0.5  # But still reasonable
        
        # Freshness should be reasonable (not too old)
        assert 0 <= quality_metrics['freshness'] <= 1