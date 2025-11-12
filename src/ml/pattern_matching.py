"""
Pattern matching module for AI Hype Detection
"""

import logging
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from scipy import signal

logger = logging.getLogger(__name__)

class PatternMatcher:
    """
    Pattern matching utilities for identifying AI hype patterns
    """
    
    def __init__(self):
        """Initialize pattern matcher"""
        logger.info("Pattern matcher initialized")
    
    def find_spike_patterns(self, data: np.ndarray, threshold: float = 2.0) -> List[int]:
        """
        Find spike patterns in time series data
        
        Args:
            data: Time series data
            threshold: Threshold for spike detection (standard deviations)
            
        Returns:
            List of spike indices
        """
        if len(data) < 3:
            return []
        
        mean_val = np.mean(data)
        std_val = np.std(data)
        
        if std_val == 0:
            return []
        
        # Find points that are threshold standard deviations away from mean
        spikes = np.where(np.abs(data - mean_val) > threshold * std_val)[0]
        
        return spikes.tolist()
    
    def find_trend_patterns(self, data: np.ndarray, window: int = 5) -> Dict[str, Any]:
        """
        Find trend patterns in data
        
        Args:
            data: Data to analyze
            window: Window size for trend calculation
            
        Returns:
            Dictionary with trend information
        """
        if len(data) < window:
            return {'pattern': 'insufficient_data'}
        
        # Calculate moving average
        moving_avg = np.convolve(data, np.ones(window)/window, mode='valid')
        
        # Calculate trend
        if len(moving_avg) >= 2:
            x = np.arange(len(moving_avg))
            slope, intercept, r_value, p_value, std_err = np.polyfit(x, moving_avg, 1)
            
            return {
                'pattern': 'trend',
                'direction': 'increasing' if slope > 0 else 'decreasing' if slope < 0 else 'stable',
                'strength': abs(r_value),
                'slope': slope,
                'r_squared': r_value ** 2,
                'p_value': p_value
            }
        
        return {'pattern': 'trend', 'direction': 'stable', 'strength': 0}
    
    def find_seasonal_patterns(self, data: np.ndarray, period: int = 7) -> Dict[str, Any]:
        """
        Find seasonal patterns in data
        
        Args:
            data: Data to analyze
            period: Expected period of seasonality
            
        Returns:
            Dictionary with seasonal information
        """
        if len(data) < period * 2:
            return {'pattern': 'insufficient_data'}
        
        # Simple seasonal pattern detection using autocorrelation
        try:
            autocorr = np.correlate(data, data, mode='full')
            autocorr = autocorr[len(autocorr)//2:]
            
            # Find peak at the expected period
            if period < len(autocorr):
                period_correlation = autocorr[period] / autocorr[0]
                
                return {
                    'pattern': 'seasonal',
                    'period': period,
                    'strength': abs(period_correlation),
                    'correlation': period_correlation
                }
        except:
            pass
        
        return {'pattern': 'seasonal', 'strength': 0}
    
    def match_hype_patterns(self, data: np.ndarray) -> Dict[str, Any]:
        """
        Match known AI hype patterns
        
        Args:
            data: Time series data to analyze
            
        Returns:
            Dictionary with pattern matching results
        """
        if len(data) < 10:
            return {'pattern': 'insufficient_data', 'confidence': 0}
        
        patterns_found = []
        
        # Check for spike pattern (hype burst)
        spikes = self.find_spike_patterns(data, threshold=1.5)
        if len(spikes) > 0:
            patterns_found.append({
                'pattern': 'spike',
                'confidence': min(len(spikes) / len(data) * 10, 1.0),
                'positions': spikes
            })
        
        # Check for trending pattern
        trend = self.find_trend_patterns(data, window=3)
        if trend.get('strength', 0) > 0.5:
            patterns_found.append({
                'pattern': 'trend',
                'direction': trend.get('direction', 'stable'),
                'confidence': trend.get('strength', 0),
                'strength': trend.get('strength', 0)
            })
        
        # Check for explosive growth pattern (exponential-like)
        if len(data) >= 5:
            recent_data = data[-5:]
            growth_rates = np.diff(recent_data) / recent_data[:-1]
            if np.mean(growth_rates) > 0.1:  # 10% average growth
                patterns_found.append({
                    'pattern': 'explosive_growth',
                    'confidence': min(np.mean(growth_rates) * 5, 1.0),
                    'avg_growth_rate': np.mean(growth_rates)
                })
        
        return {
            'patterns': patterns_found,
            'dominant_pattern': patterns_found[0]['pattern'] if patterns_found else 'none',
            'overall_confidence': max([p['confidence'] for p in patterns_found], default=0)
        }