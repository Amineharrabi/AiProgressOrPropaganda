"""
Tests for Dashboard Components
"""

import pytest
import pandas as pd
import numpy as np
from unittest.mock import Mock, patch
import streamlit as st

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from src.dashboard.components import DashboardComponents
from src.dashboard.utils import DashboardUtils
from src.dashboard.styles import DashboardStyles

class TestDashboardComponents:
    """Test DashboardComponents functionality"""
    
    @pytest.fixture
    def dashboard_components(self):
        """Create DashboardComponents instance for testing"""
        return DashboardComponents()
    
    def test_initialization(self, dashboard_components):
        """Test DashboardComponents initialization"""
        assert dashboard_components.component_cache == {}
    
    def test_render_metric_card(self, dashboard_components):
        """Test metric card rendering (mock test since it uses streamlit)"""
        # This test just ensures the method exists and doesn't crash
        # Actual rendering is tested manually or with integration tests
        
        with patch.object(st, 'columns') as mock_columns:
            mock_col2 = Mock()
            mock_columns.return_value = [Mock(), mock_col2, Mock()]
            
            with patch.object(st, 'metric') as mock_metric:
                dashboard_components.render_metric_card(
                    title="Test Metric",
                    value="100",
                    delta="+5",
                    icon="📊"
                )
                
                # Verify metric was called
                assert mock_metric.called
    
    def test_render_alert_box(self, dashboard_components):
        """Test alert box rendering"""
        with patch.object(st, 'error') as mock_error:
            dashboard_components.render_alert_box("Error message", "error")
            mock_error.assert_called_once_with("Error message")
        
        with patch.object(st, 'warning') as mock_warning:
            dashboard_components.render_alert_box("Warning message", "warning")
            mock_warning.assert_called_once_with("Warning message")
        
        with patch.object(st, 'success') as mock_success:
            dashboard_components.render_alert_box("Success message", "success")
            mock_success.assert_called_once_with("Success message")
        
        with patch.object(st, 'info') as mock_info:
            dashboard_components.render_alert_box("Info message", "info")
            mock_info.assert_called_once_with("Info message")
    
    def test_render_index_display(self, dashboard_components):
        """Test index display rendering"""
        hype_index = 75.0
        reality_index = 45.0
        divergence = 30.0
        confidence = 0.8
        
        with patch.object(st, 'columns') as mock_columns:
            mock_cols = [Mock(), Mock(), Mock()]
            mock_columns.return_value = mock_cols
            
            with patch.object(st, 'metric') as mock_metric:
                dashboard_components.render_index_display(
                    hype_index, reality_index, divergence, confidence
                )
                
                # Should be called 3 times (one for each column)
                assert mock_metric.call_count == 3
    
    def test_render_confidence_indicator(self, dashboard_components):
        """Test confidence indicator rendering"""
        high_confidence = 0.9
        medium_confidence = 0.7
        low_confidence = 0.4
        
        with patch.object(st, 'markdown') as mock_markdown:
            # Test high confidence
            dashboard_components.render_confidence_indicator(high_confidence)
            assert mock_markdown.called
            assert "High Confidence" in mock_markdown.call_args[0][0]
            
            # Reset mock
            mock_markdown.reset_mock()
            
            # Test medium confidence
            dashboard_components.render_confidence_indicator(medium_confidence)
            assert "Medium Confidence" in mock_markdown.call_args[0][0]
            
            # Reset mock
            mock_markdown.reset_mock()
            
            # Test low confidence
            dashboard_components.render_confidence_indicator(low_confidence)
            assert "Low Confidence" in mock_markdown.call_args[0][0]
    
    def test_render_source_status(self, dashboard_components):
        """Test source status rendering"""
        source_data = {
            'reddit': {'status': 'active', 'last_update': '2 min ago', 'record_count': 1250},
            'news': {'status': 'warning', 'last_update': '5 min ago', 'record_count': 890}
        }
        
        with patch.object(st, 'columns') as mock_columns:
            mock_cols = [Mock(), Mock(), Mock()]
            mock_columns.return_value = mock_cols
            
            with patch.object(st, 'markdown') as mock_markdown:
                dashboard_components.render_source_status(source_data)
                
                # Should be called for each source
                assert mock_markdown.call_count >= len(source_data)
    
    def test_render_timeline_selector(self, dashboard_components):
        """Test timeline selector (mock test)"""
        with patch.object(st, 'sidebar') as mock_sidebar:
            mock_selectbox = Mock()
            mock_sidebar.selectbox.return_value = "Last 30 days"
            
            result = dashboard_components.render_timeline_selector()
            
            # Should return the expected format
            assert isinstance(result, tuple)
            assert len(result) == 2
    
    def test_render_entity_selector(self, dashboard_components):
        """Test entity selector (mock test)"""
        entities = ["OpenAI", "Google AI", "Microsoft AI"]
        
        with patch.object(st, 'sidebar') as mock_sidebar:
            mock_selectbox = Mock()
            mock_sidebar.selectbox.return_value = "OpenAI"
            
            result = dashboard_components.render_entity_selector(entities)
            
            # Should return the selected entity
            assert result == "OpenAI"
    
    def test_render_alert_settings(self, dashboard_components):
        """Test alert settings rendering"""
        with patch.object(st, 'sidebar') as mock_sidebar:
            mock_slider = Mock()
            mock_slider.return_value = 3.0
            
            result = dashboard_components.render_alert_settings()
            
            assert isinstance(result, dict)
            assert 'threshold' in result
            assert 'enabled' in result
            assert result['threshold'] == 3.0
    
    def test_render_refresh_settings(self, dashboard_components):
        """Test refresh settings rendering"""
        with patch.object(st, 'sidebar') as mock_sidebar:
            mock_checkbox = Mock()
            mock_checkbox.return_value = True
            mock_slider = Mock()
            mock_slider.return_value = 120
            
            result = dashboard_components.render_refresh_settings()
            
            assert isinstance(result, dict)
            assert 'enabled' in result
            assert 'interval' in result
            assert result['enabled'] is True
            assert result['interval'] == 120
    
    def test_render_data_quality_panel(self, dashboard_components):
        """Test data quality panel rendering"""
        quality_metrics = {
            'completeness': 0.94,
            'freshness': 0.89,
            'sources': {'reddit': 0.95, 'news': 0.88}
        }
        
        with patch.object(st, 'expander') as mock_expander:
            mock_context = Mock()
            mock_expander.return_value.__enter__.return_value = mock_context
            
            with patch.object(st, 'columns') as mock_columns:
                mock_cols = [Mock(), Mock()]
                mock_columns.return_value = mock_cols
                
                with patch.object(st, 'progress') as mock_progress:
                    dashboard_components.render_data_quality_panel(quality_metrics)
                    
                    # Should call progress for completeness and freshness
                    assert mock_progress.call_count >= 2
    
    def test_render_component_breakdown(self, dashboard_components):
        """Test component breakdown rendering"""
        breakdown = {
            'social_sentiment': 80,
            'news_coverage': 70,
            'research_activity': 45,
            'developer_activity': 90
        }
        
        with patch.object(st, 'subheader') as mock_subheader:
            with patch.object(st, 'bar_chart') as mock_bar_chart:
                with patch.object(st, 'dataframe') as mock_dataframe:
                    dashboard_components.render_component_breakdown(breakdown)
                    
                    assert mock_subheader.called
                    assert mock_bar_chart.called
                    assert mock_dataframe.called
    
    def test_render_historical_comparison(self, dashboard_components):
        """Test historical comparison rendering"""
        current_data = {'hype_index': 75}
        historical_data = [
            {'period': 'Last Week', 'hype_index': 70, 'reality_index': 50, 'divergence': 20, 'confidence': 0.8},
            {'period': 'Last Month', 'hype_index': 80, 'reality_index': 45, 'divergence': 35, 'confidence': 0.75}
        ]
        
        with patch.object(st, 'subheader') as mock_subheader:
            with patch.object(st, 'dataframe') as mock_dataframe:
                dashboard_components.render_historical_comparison(current_data, historical_data)
                
                assert mock_subheader.called
                assert mock_dataframe.called
    
    def test_render_system_health(self, dashboard_components):
        """Test system health rendering"""
        health_metrics = {
            'cpu_usage': 45.2,
            'memory_usage': 67.8,
            'disk_usage': 23.1,
            'database_status': 'healthy',
            'api_status': {
                'reddit_api': 'up',
                'news_api': 'degraded'
            }
        }
        
        with patch.object(st, 'subheader') as mock_subheader:
            with patch.object(st, 'columns') as mock_columns:
                mock_cols = [Mock(), Mock(), Mock()]
                mock_columns.return_value = mock_cols
                
                with patch.object(st, 'metric') as mock_metric:
                    with patch.object(st, 'success') as mock_success:
                        with patch.object(st, 'warning') as mock_warning:
                            dashboard_components.render_system_health(health_metrics)
                            
                            # Should call metric for CPU, memory, and disk
                            assert mock_metric.call_count == 3
                            # Should call success/warning for status indicators
                            assert mock_success.called or mock_warning.called

class TestDashboardUtils:
    """Test DashboardUtils functionality"""
    
    @pytest.fixture
    def dashboard_utils(self):
        """Create DashboardUtils instance for testing"""
        return DashboardUtils()
    
    def test_initialization(self, dashboard_utils):
        """Test DashboardUtils initialization"""
        assert dashboard_utils.logger is not None
        assert dashboard_utils.cache == {}
    
    def test_format_number(self, dashboard_utils):
        """Test number formatting"""
        # Test large numbers
        assert dashboard_utils.format_number(1000000) == "1.0M"
        assert dashboard_utils.format_number(1500000) == "1.5M"
        assert dashboard_utils.format_number(1000000000) == "1.0B"
        
        # Test small numbers
        assert dashboard_utils.format_number(500) == "500.0"
        assert dashboard_utils.format_number(42.5) == "42.5"
        
        # Test with suffix
        assert dashboard_utils.format_number(1000, suffix="%") == "1.0K%"
        
        # Test NaN handling
        assert dashboard_utils.format_number(float('nan')) == "N/A"
        assert dashboard_utils.format_number(None) == "N/A"
    
    def test_format_percentage(self, dashboard_utils):
        """Test percentage formatting"""
        assert dashboard_utils.format_percentage(0.75) == "75.0%"
        assert dashboard_utils.format_percentage(0.5) == "50.0%"
        assert dashboard_utils.format_percentage(0.1234, decimals=2) == "12.34%"
        
        # Test NaN handling
        assert dashboard_utils.format_percentage(float('nan')) == "N/A"
    
    def test_calculate_moving_average(self, dashboard_utils):
        """Test moving average calculation"""
        data = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
        window = 3
        
        result = dashboard_utils.calculate_moving_average(data, window)
        
        assert len(result) == len(data)
        assert result[0] == 1  # First element unchanged
        assert result[1] == 2  # Second element unchanged
        assert abs(result[2] - 2.0) < 0.1  # Average of [1,2,3]
        assert abs(result[4] - 4.0) < 0.1  # Average of [3,4,5]
    
    def test_detect_anomalies(self, dashboard_utils):
        """Test anomaly detection"""
        data = [1, 2, 3, 4, 5, 100, 6, 7, 8]  # 100 is an anomaly
        
        # IQR method
        anomalies_iqr = dashboard_utils.detect_anomalies(data, method="iqr")
        assert len(anomalies_iqr) == len(data)
        assert anomalies_iqr[5] is True  # Index 5 should be anomaly
        
        # Z-score method
        anomalies_zscore = dashboard_utils.detect_anomalies(data, method="zscore")
        assert len(anomalies_zscore) == len(data)
        assert anomalies_zscore[5] is True  # Index 5 should be anomaly
    
    def test_calculate_trend(self, dashboard_utils):
        """Test trend calculation"""
        # Increasing trend
        increasing_data = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
        trend = dashboard_utils.calculate_trend(increasing_data)
        
        assert trend['direction'] == 'increasing'
        assert trend['slope'] > 0
        assert trend['r_squared'] > 0.8  # Should have good fit
        
        # Decreasing trend
        decreasing_data = [10, 9, 8, 7, 6, 5, 4, 3, 2, 1]
        trend = dashboard_utils.calculate_trend(decreasing_data)
        
        assert trend['direction'] == 'decreasing'
        assert trend['slope'] < 0
        
        # Stable trend
        stable_data = [5, 5, 5, 5, 5, 5, 5, 5, 5, 5]
        trend = dashboard_utils.calculate_trend(stable_data)
        
        assert trend['direction'] == 'stable'
        assert abs(trend['slope']) < 0.1
    
    def test_generate_cache_key(self, dashboard_utils):
        """Test cache key generation"""
        key1 = dashboard_utils.generate_cache_key("test", param1=123, param2="hello")
        key2 = dashboard_utils.generate_cache_key("test", param1=123, param2="hello")
        key3 = dashboard_utils.generate_cache_key("test", param1=456, param2="world")
        
        assert key1 == key2  # Same parameters should generate same key
        assert key1 != key3  # Different parameters should generate different key
        assert key1.startswith("test_")  # Should have prefix
    
    def test_get_time_range(self, dashboard_utils):
        """Test time range calculation"""
        days_back = 30
        start_date, end_date = dashboard_utils.get_time_range(days_back)
        
        assert isinstance(start_date, datetime)
        assert isinstance(end_date, datetime)
        assert (end_date - start_date).days == days_back
    
    def test_calculate_divergence(self, dashboard_utils):
        """Test divergence calculation"""
        hype_values = [70, 75, 80, 85, 90]
        reality_values = [60, 62, 64, 66, 68]
        
        divergences = dashboard_utils.calculate_divergence(hype_values, reality_values)
        
        expected = [10, 13, 16, 19, 22]
        assert divergences == expected
        
        # Test error case
        with pytest.raises(ValueError):
            dashboard_utils.calculate_divergence([1, 2], [1, 2, 3])  # Different lengths
    
    def test_calculate_volatility(self, dashboard_utils):
        """Test volatility calculation"""
        data = [1, 2, 3, 4, 5, 4, 3, 2, 1, 2]
        window = 3
        
        volatility = dashboard_utils.calculate_volatility(data, window)
        
        assert len(volatility) == len(data)
        assert volatility[0] == 0  # No volatility for first elements
        assert volatility[1] == 0  # No volatility for second element
        assert volatility[2] > 0   # Should have volatility for windowed data
    
    def test_normalize_data(self, dashboard_utils):
        """Test data normalization"""
        data = [1, 2, 3, 4, 5]
        
        # Min-max normalization
        normalized_minmax = dashboard_utils.normalize_data(data, method="min_max")
        assert min(normalized_minmax) == 0
        assert max(normalized_minmax) == 1
        
        # Z-score normalization
        normalized_zscore = dashboard_utils.normalize_data(data, method="z_score")
        assert abs(np.mean(normalized_zscore)) < 0.1  # Should be close to 0
        assert abs(np.std(normalized_zscore) - 1) < 0.1  # Should be close to 1
    
    def test_generate_sample_data(self, dashboard_utils):
        """Test sample data generation"""
        sample_data = dashboard_utils.generate_sample_data(days=30)
        
        assert 'dates' in sample_data
        assert 'hype_values' in sample_data
        assert 'reality_values' in sample_data
        assert 'divergence_values' in sample_data
        
        assert len(sample_data['dates']) == 30
        assert len(sample_data['hype_values']) == 30
        assert len(sample_data['reality_values']) == 30
        assert len(sample_data['divergence_values']) == 30
        
        # Values should be in reasonable ranges
        assert all(0 <= val <= 100 for val in sample_data['hype_values'])
        assert all(0 <= val <= 100 for val in sample_data['reality_values'])
    
    def test_create_alert_message(self, dashboard_utils):
        """Test alert message creation"""
        message = dashboard_utils.create_alert_message('extreme_alert', 45.0, 0.8)
        assert "EXTREME" in message
        assert "45.0" in message
        
        message = dashboard_utils.create_alert_message('major_alert', 25.0, 0.7)
        assert "MAJOR" in message
        assert "25.0" in message
        
        message = dashboard_utils.create_alert_message('minor_alert', 15.0, 0.6)
        assert "MINOR" in message
        assert "15.0" in message
        
        message = dashboard_utils.create_alert_message('normal', 5.0, 0.5)
        assert "NORMAL" in message
        assert "5.0" in message
    
    def test_get_recommended_actions(self, dashboard_utils):
        """Test recommended actions"""
        actions = dashboard_utils.get_recommended_actions('extreme_alert', 45.0)
        assert isinstance(actions, list)
        assert len(actions) > 0
        assert any("reducing" in action.lower() for action in actions)
        
        actions = dashboard_utils.get_recommended_actions('normal', 5.0)
        assert isinstance(actions, list)
        assert len(actions) > 0

class TestDashboardStyles:
    """Test DashboardStyles functionality"""
    
    @pytest.fixture
    def dashboard_styles(self):
        """Create DashboardStyles instance for testing"""
        return DashboardStyles()
    
    def test_initialization(self, dashboard_styles):
        """Test DashboardStyles initialization"""
        assert dashboard_styles.color_palette is not None
        assert 'primary' in dashboard_styles.color_palette
        assert 'hype' in dashboard_styles.color_palette
        assert 'reality' in dashboard_styles.color_palette
        assert 'divergence' in dashboard_styles.color_palette
    
    def test_get_chart_colors(self, dashboard_styles):
        """Test chart color generation"""
        colors = dashboard_styles.get_chart_colors()
        
        assert isinstance(colors, dict)
        assert 'hype' in colors
        assert 'reality' in colors
        assert 'divergence' in colors
        assert 'primary' in colors
    
    def test_get_status_colors(self, dashboard_styles):
        """Test status color generation"""
        colors = dashboard_styles.get_status_colors()
        
        assert isinstance(colors, dict)
        assert 'active' in colors
        assert 'warning' in colors
        assert 'error' in colors
        assert 'inactive' in colors
    
    def test_get_main_header_style(self, dashboard_styles):
        """Test main header style generation"""
        style = dashboard_styles.get_main_header_style()
        
        assert isinstance(style, str)
        assert '.main-header' in style
        assert 'font-size' in style
        assert 'color' in style
    
    def test_get_all_styles(self, dashboard_styles):
        """Test all styles generation"""
        styles = dashboard_styles.get_all_styles()
        
        assert isinstance(styles, str)
        assert len(styles) > 0
        assert '.main-header' in styles
        assert '.metric-container' in styles
        assert '.alert-box' in styles