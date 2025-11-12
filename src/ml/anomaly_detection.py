"""
Anomaly detection module for AI Hype Detection
"""

import logging
import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional, Tuple
from scipy import stats

logger = logging.getLogger(__name__)

class AnomalyDetector:
    """
    Anomaly detection utilities for identifying unusual patterns
    """
    
    def __init__(self, method: str = 'zscore'):
        """
        Initialize anomaly detector
        
        Args:
            method: Detection method ('zscore', 'iqr', 'isolation_forest')
        """
        self.method = method
        logger.info(f"Anomaly detector initialized with method: {method}")
    
    def detect_anomalies(self, data: np.ndarray, threshold: float = 2.5) -> Dict[str, Any]:
        """
        Detect anomalies in data
        
        Args:
            data: Data to analyze
            threshold: Threshold for anomaly detection
            
        Returns:
            Dictionary with anomaly information
        """
        if len(data) < 3:
            return {'anomalies': [], 'count': 0, 'method': self.method}
        
        if self.method == 'zscore':
            return self._zscore_anomaly_detection(data, threshold)
        elif self.method == 'iqr':
            return self._iqr_anomaly_detection(data)
        else:
            return self._zscore_anomaly_detection(data, threshold)
    
    def _zscore_anomaly_detection(self, data: np.ndarray, threshold: float) -> Dict[str, Any]:
        """Z-score based anomaly detection"""
        mean = np.mean(data)
        std = np.std(data)
        
        if std == 0:
            return {'anomalies': [], 'count': 0, 'method': 'zscore'}
        
        z_scores = np.abs((data - mean) / std)
        anomaly_indices = np.where(z_scores > threshold)[0]
        
        return {
            'anomalies': anomaly_indices.tolist(),
            'count': len(anomaly_indices),
            'method': 'zscore',
            'threshold': threshold,
            'z_scores': z_scores.tolist(),
            'anomaly_values': data[anomaly_indices].tolist()
        }
    
    def _iqr_anomaly_detection(self, data: np.ndarray) -> Dict[str, Any]:
        """IQR based anomaly detection"""
        q1 = np.percentile(data, 25)
        q3 = np.percentile(data, 75)
        iqr = q3 - q1
        
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr
        
        anomaly_mask = (data < lower_bound) | (data > upper_bound)
        anomaly_indices = np.where(anomaly_mask)[0]
        
        return {
            'anomalies': anomaly_indices.tolist(),
            'count': len(anomaly_indices),
            'method': 'iqr',
            'lower_bound': lower_bound,
            'upper_bound': upper_bound,
            'anomaly_values': data[anomaly_indices].tolist()
        }
    
    def detect_time_series_anomalies(self, data: np.ndarray, window: int = 5) -> Dict[str, Any]:
        """
        Detect anomalies in time series data using rolling statistics
        
        Args:
            data: Time series data
            window: Window size for rolling statistics
            
        Returns:
            Dictionary with time series anomaly information
        """
        if len(data) < window * 2:
            return {'anomalies': [], 'count': 0, 'method': 'rolling_stats'}
        
        rolling_mean = pd.Series(data).rolling(window=window, center=True).mean()
        rolling_std = pd.Series(data).rolling(window=window, center=True).std()
        
        # Calculate z-scores for each point
        z_scores = np.abs((data - rolling_mean) / rolling_std)
        
        # Find anomalies (points with z-score > 2.5)
        threshold = 2.5
        anomaly_indices = np.where(z_scores > threshold)[0]
        
        return {
            'anomalies': anomaly_indices.tolist(),
            'count': len(anomaly_indices),
            'method': 'rolling_stats',
            'window': window,
            'threshold': threshold,
            'rolling_z_scores': z_scores.fillna(0).tolist(),
            'anomaly_values': data[anomaly_indices].tolist()
        }
    
    def detect_ai_hype_anomalies(self, data: np.ndarray) -> Dict[str, Any]:
        """
        Detect AI hype specific anomalies
        
        Args:
            data: Time series data
            
        Returns:
            Dictionary with AI hype anomaly information
        """
        if len(data) < 5:
            return {'anomalies': [], 'count': 0, 'type': 'insufficient_data'}
        
        # Check for sudden spikes (potential hype bursts)
        spikes = self._detect_spikes(data)
        
        # Check for unsustainable growth patterns
        growth_anomalies = self._detect_growth_anomalies(data)
        
        # Check for divergence from normal patterns
        pattern_anomalies = self._detect_pattern_anomalies(data)
        
        all_anomalies = list(set(spikes + growth_anomalies + pattern_anomalies))
        
        return {
            'anomalies': sorted(all_anomalies),
            'count': len(all_anomalies),
            'type': 'ai_hype_specific',
            'spike_anomalies': spikes,
            'growth_anomalies': growth_anomalies,
            'pattern_anomalies': pattern_anomalies
        }
    
    def _detect_spikes(self, data: np.ndarray) -> List[int]:
        """Detect sudden spikes in data"""
        if len(data) < 3:
            return []
        
        # Calculate rate of change
        rate_of_change = np.diff(data)
        
        # Find points with unusually high rate of change
        mean_roc = np.mean(np.abs(rate_of_change))
        std_roc = np.std(rate_of_change)
        
        if std_roc == 0:
            return []
        
        spike_threshold = mean_roc + 2 * std_roc
        spike_indices = np.where(np.abs(rate_of_change) > spike_threshold)[0]
        
        return spike_indices.tolist()
    
    def _detect_growth_anomalies(self, data: np.ndarray) -> List[int]:
        """Detect unsustainable growth patterns"""
        if len(data) < 5:
            return []
        
        # Calculate growth rates
        growth_rates = np.diff(data) / data[:-1]
        
        # Find points with extremely high growth rates
        mean_growth = np.mean(growth_rates)
        std_growth = np.std(growth_rates)
        
        if std_growth == 0:
            return []
        
        # Consider growth anomalous if it's more than 3 standard deviations from mean
        anomaly_threshold = mean_growth + 3 * std_growth
        growth_anomaly_indices = np.where(growth_rates > anomaly_threshold)[0]
        
        return growth_anomaly_indices.tolist()
    
    def _detect_pattern_anomalies(self, data: np.ndarray) -> List[int]:
        """Detect deviations from normal patterns"""
        if len(data) < 10:
            return []
        
        # Fit a simple linear trend
        x = np.arange(len(data))
        slope, intercept, r_value, p_value, std_err = stats.linregress(x, data)
        
        # Calculate residuals
        predicted = slope * x + intercept
        residuals = data - predicted
        
        # Find points with large residuals
        mean_residual = np.mean(residuals)
        std_residual = np.std(residuals)
        
        if std_residual == 0:
            return []
        
        residual_threshold = 2 * std_residual
        pattern_anomaly_indices = np.where(np.abs(residuals - mean_residual) > residual_threshold)[0]
        
        return pattern_anomaly_indices.tolist()
    
    def create_anomaly_report(self, data: np.ndarray, method: str = 'comprehensive') -> Dict[str, Any]:
        """
        Create a comprehensive anomaly report
        
        Args:
            data: Data to analyze
            method: Analysis method
            
        Returns:
            Comprehensive anomaly report
        """
        if method == 'comprehensive':
            zscore_result = self.detect_anomalies(data, threshold=2.5)
            iqr_result = self._iqr_anomaly_detection(data)
            time_series_result = self.detect_time_series_anomalies(data)
            hype_result = self.detect_ai_hype_anomalies(data)
            
            return {
                'method': 'comprehensive',
                'zscore_detection': zscore_result,
                'iqr_detection': iqr_result,
                'time_series_detection': time_series_result,
                'ai_hype_detection': hype_result,
                'summary': {
                    'total_data_points': len(data),
                    'data_range': f"{np.min(data):.2f} to {np.max(data):.2f}",
                    'mean': np.mean(data),
                    'std': np.std(data)
                }
            }
        else:
            return self.detect_anomalies(data)