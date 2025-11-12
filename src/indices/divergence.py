"""
Divergence analysis system for AI Hype Detection
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from scipy import stats
from sklearn.preprocessing import StandardScaler
import warnings
warnings.filterwarnings('ignore')

from src.database.connection import DatabaseManager
from src.indices.hype_index import HypeIndex
from src.indices.reality_index import RealityIndex

logger = logging.getLogger(__name__)

class DivergenceAnalyzer:
    """Analyze divergence between Hype and Reality indices to detect hype cycles"""
    
    def __init__(self, db_manager: DatabaseManager):
        """
        Initialize Divergence Analyzer
        
        Args:
            db_manager: Database manager instance
        """
        self.db_manager = db_manager
        self.hype_index_calculator = HypeIndex(db_manager)
        self.reality_index_calculator = RealityIndex(db_manager)
        
        # Configuration
        self.config = {
            'alert_thresholds': {
                'minor_divergence': 20,    # Alert threshold for minor divergence
                'major_divergence': 35,    # Alert threshold for major divergence
                'extreme_divergence': 50   # Alert threshold for extreme divergence
            },
            'analysis_window_days': 180,
            'baseline_window_days': 180,
            'smoothing_window': 14,
            'minimum_data_points': 20,
            'statistical_significance': 0.05
        }
        
        logger.info("Divergence Analyzer initialized")
    
    def calculate_divergence(self, entity_id: int = 1,
                           start_date: Optional[datetime] = None,
                           end_date: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Calculate divergence between Hype and Reality indices
        
        Args:
            entity_id: Entity ID to analyze
            start_date: Start date for analysis
            end_date: End date for analysis
            
        Returns:
            Dictionary with divergence analysis results
        """
        try:
            logger.info(f"Calculating divergence for entity {entity_id}")
            
            # Set default date range
            if not end_date:
                end_date = datetime.now()
            if not start_date:
                start_date = end_date - timedelta(days=self.config['analysis_window_days'])
            
            # Calculate both indices
            hype_result = self.hype_index_calculator.calculate_index(
                entity_id=entity_id, start_date=start_date, end_date=end_date
            )
            
            reality_result = self.reality_index_calculator.calculate_index(
                entity_id=entity_id, start_date=start_date, end_date=end_date
            )
            
            # Check if both calculations were successful
            if (hype_result['status'] != 'success' or 
                reality_result['status'] != 'success'):
                return {
                    'divergence': None,
                    'hype_index': hype_result.get('hype_index'),
                    'reality_index': reality_result.get('reality_index'),
                    'status': 'insufficient_data',
                    'confidence': 0.0
                }
            
            # Handle case where indices might be None but status is success
            hype_score = hype_result.get('hype_index', 50.0)  # Default to 50 if None
            reality_score = reality_result.get('reality_index', 50.0)  # Default to 50 if None
            
            # Ensure we have numeric values
            if hype_score is None:
                hype_score = 50.0
            if reality_score is None:
                reality_score = 50.0
            
            # Calculate divergence
            raw_divergence = hype_score - reality_score
            
            # Normalize divergence
            normalized_divergence = self._normalize_divergence(raw_divergence, hype_result, reality_result)
            
            # Calculate statistical significance
            significance = self._calculate_statistical_significance(
                hype_result, reality_result, entity_id, start_date, end_date
            )
            
            # Determine alert level
            alert_level = self._determine_alert_level(abs(normalized_divergence))
            
            # Calculate confidence
            hype_conf = hype_result.get('confidence', 0.5)
            reality_conf = reality_result.get('confidence', 0.5)
            confidence = min(hype_conf, reality_conf) * (1 - significance['p_value'] if significance['is_significant'] else 0.7)
            
            result = {
                'divergence': normalized_divergence,
                'raw_divergence': raw_divergence,
                'hype_index': hype_score,
                'reality_index': reality_score,
                'hype_confidence': hype_conf,
                'reality_confidence': reality_conf,
                'confidence': confidence,
                'alert_level': alert_level,
                'significance': significance,
                'analysis_details': {
                    'entity_id': entity_id,
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat(),
                    'analysis_window_days': (end_date - start_date).days,
                    'hype_components': hype_result.get('component_breakdown', {}),
                    'reality_components': reality_result.get('component_breakdown', {})
                },
                'status': 'success'
            }
            
            logger.info(f"Divergence calculated: {normalized_divergence:.2f} (alert: {alert_level})")
            return result
            
        except Exception as e:
            logger.error(f"Error calculating divergence: {e}")
            return {
                'divergence': None,
                'error': str(e),
                'status': 'failed'
            }
    
    def _normalize_divergence(self, raw_divergence: float, 
                             hype_result: Dict, reality_result: Dict) -> float:
        """Normalize divergence score"""
        
        try:
            # Get historical divergence for normalization
            historical_divergences = self._get_historical_divergences(
                hype_result.get('entity_id', 1),
                days=self.config['baseline_window_days']
            )
            
            if len(historical_divergences) > 5:
                # Z-score normalization based on historical data
                mean_div = np.mean(historical_divergences)
                std_div = np.std(historical_divergences)
                
                if std_div > 0:
                    normalized = (raw_divergence - mean_div) / std_div
                    # Convert to percentage scale
                    return max(-100, min(100, normalized * 20))
                else:
                    return raw_divergence
            else:
                # Simple normalization if insufficient historical data
                return max(-100, min(100, raw_divergence))
                
        except Exception as e:
            logger.warning(f"Error normalizing divergence: {e}")
            return raw_divergence
    
    def _calculate_statistical_significance(self, hype_result: Dict, reality_result: Dict,
                                          entity_id: int, start_date: datetime, 
                                          end_date: datetime) -> Dict[str, Any]:
        """Calculate statistical significance of divergence"""
        
        try:
            # Get time series data for statistical testing
            hype_data = self._get_hype_timeseries(entity_id, start_date, end_date)
            reality_data = self._get_reality_timeseries(entity_id, start_date, end_date)
            
            if len(hype_data) < 10 or len(reality_data) < 10:
                return {
                    'is_significant': False,
                    'p_value': 1.0,
                    'test_type': 'insufficient_data',
                    'effect_size': 0.0
                }
            
            # Perform paired t-test
            if len(hype_data) == len(reality_data):
                # Paired t-test
                t_stat, p_value = stats.ttest_rel(hype_data, reality_data)
                test_type = 'paired_t_test'
            else:
                # Independent t-test
                t_stat, p_value = stats.ttest_ind(hype_data, reality_data)
                test_type = 'independent_t_test'
            
            # Calculate effect size (Cohen's d)
            if len(hype_data) > 1 and len(reality_data) > 1:
                pooled_std = np.sqrt(((len(hype_data) - 1) * np.var(hype_data) + 
                                    (len(reality_data) - 1) * np.var(reality_data)) / 
                                   (len(hype_data) + len(reality_data) - 2))
                effect_size = abs(np.mean(hype_data) - np.mean(reality_data)) / pooled_std
            else:
                effect_size = 0.0
            
            return {
                'is_significant': p_value < self.config['statistical_significance'],
                'p_value': p_value,
                't_statistic': t_stat,
                'test_type': test_type,
                'effect_size': effect_size,
                'sample_size_hype': len(hype_data),
                'sample_size_reality': len(reality_data)
            }
            
        except Exception as e:
            logger.warning(f"Error calculating statistical significance: {e}")
            return {
                'is_significant': False,
                'p_value': 1.0,
                'test_type': 'error',
                'effect_size': 0.0
            }
    
    def _get_historical_divergences(self, entity_id: int, days: int) -> List[float]:
        """Get historical divergence values for normalization"""
        
        try:
            # Get historical index calculations
            query = """
            SELECT 
                hype_index,
                reality_index,
                divergence,
                calculation_timestamp
            FROM fact_indices
            WHERE entity_id = ?
            AND calculation_timestamp >= ?
            AND hype_index IS NOT NULL
            AND reality_index IS NOT NULL
            ORDER BY calculation_timestamp DESC
            """
            
            cutoff_date = datetime.now() - timedelta(days=days)
            result = self.db_manager.execute_query(
                query, 
                (entity_id, cutoff_date)
            )
            
            if not result.empty:
                # Use calculated divergence if available, otherwise compute
                divergences = result['divergence'].dropna().tolist()
                if not divergences:
                    # Calculate from individual indices
                    divergences = (result['hype_index'] - result['reality_index']).tolist()
                return divergences
            else:
                return []
                
        except Exception as e:
            logger.warning(f"Error getting historical divergences: {e}")
            return []
    
    def _get_hype_timeseries(self, entity_id: int, start_date: datetime, 
                           end_date: datetime) -> List[float]:
        """Get hype index time series for statistical analysis"""
        
        try:
            # Query historical hype data
            query = """
            SELECT 
                hs.metric_value,
                dt.date
            FROM fact_hype_signals hs
            JOIN dim_time dt ON hs.time_id = dt.time_id
            WHERE hs.entity_id = ?
            AND dt.date BETWEEN ? AND ?
            AND hs.metric_name = 'hype_score'
            AND hs.metric_value IS NOT NULL
            ORDER BY dt.date
            """
            
            result = self.db_manager.execute_query(
                query,
                (entity_id, start_date.date(), end_date.date())
            )
            
            return result['metric_value'].tolist() if not result.empty else []
            
        except Exception as e:
            logger.warning(f"Error getting hype time series: {e}")
            return []
    
    def _get_reality_timeseries(self, entity_id: int, start_date: datetime,
                              end_date: datetime) -> List[float]:
        """Get reality index time series for statistical analysis"""
        
        try:
            # Query historical reality data
            query = """
            SELECT 
                rs.metric_value,
                dt.date
            FROM fact_reality_signals rs
            JOIN dim_time dt ON rs.time_id = dt.time_id
            WHERE rs.entity_id = ?
            AND dt.date BETWEEN ? AND ?
            AND rs.metric_name = 'reality_score'
            AND rs.metric_value IS NOT NULL
            ORDER BY dt.date
            """
            
            result = self.db_manager.execute_query(
                query,
                (entity_id, start_date.date(), end_date.date())
            )
            
            return result['metric_value'].tolist() if not result.empty else []
            
        except Exception as e:
            logger.warning(f"Error getting reality time series: {e}")
            return []
    
    def _determine_alert_level(self, absolute_divergence: float) -> str:
        """Determine alert level based on divergence magnitude"""
        
        thresholds = self.config['alert_thresholds']
        
        if absolute_divergence >= thresholds['extreme_divergence']:
            return 'extreme_alert'
        elif absolute_divergence >= thresholds['major_divergence']:
            return 'major_alert'
        elif absolute_divergence >= thresholds['minor_divergence']:
            return 'minor_alert'
        else:
            return 'normal'
    
    def detect_hype_cycle(self, entity_id: int = 1, days: int = 90) -> Dict[str, Any]:
        """
        Detect potential AI hype cycle patterns
        
        Args:
            entity_id: Entity ID to analyze
            days: Number of days to analyze
            
        Returns:
            Dictionary with hype cycle analysis
        """
        try:
            logger.info(f"Detecting hype cycle for entity {entity_id} over {days} days")
            
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)
            
            # Calculate daily divergence
            daily_divergences = []
            current_date = start_date.date()
            
            while current_date <= end_date.date():
                daily_result = self.calculate_divergence(
                    entity_id=entity_id,
                    start_date=datetime.combine(current_date, datetime.min.time()),
                    end_date=datetime.combine(current_date, datetime.max.time())
                )
                
                if daily_result['status'] == 'success' and daily_result['divergence'] is not None:
                    daily_divergences.append({
                        'date': current_date,
                        'divergence': daily_result['divergence'],
                        'hype_index': daily_result['hype_index'],
                        'reality_index': daily_result['reality_index'],
                        'alert_level': daily_result['alert_level']
                    })
                
                current_date += timedelta(days=1)
            
            if len(daily_divergences) < 10:
                return {
                    'hype_cycle_detected': False,
                    'status': 'insufficient_data',
                    'data_points': len(daily_divergences)
                }
            
            # Analyze patterns
            cycle_analysis = self._analyze_hype_patterns(daily_divergences)
            
            # Detect cycle phases
            phase_analysis = self._detect_cycle_phases(daily_divergences)
            
            # Calculate cycle metrics
            cycle_metrics = self._calculate_cycle_metrics(daily_divergences)
            
            result = {
                'hype_cycle_detected': cycle_analysis['cycle_detected'],
                'cycle_phase': phase_analysis['current_phase'],
                'cycle_strength': cycle_analysis['cycle_strength'],
                'daily_data': daily_divergences,
                'cycle_analysis': cycle_analysis,
                'phase_analysis': phase_analysis,
                'cycle_metrics': cycle_metrics,
                'status': 'success'
            }
            
            logger.info(f"Hype cycle analysis: {result['hype_cycle_detected']} (phase: {result['cycle_phase']})")
            return result
            
        except Exception as e:
            logger.error(f"Error detecting hype cycle: {e}")
            return {
                'hype_cycle_detected': False,
                'error': str(e),
                'status': 'failed'
            }
    
    def _analyze_hype_patterns(self, daily_divergences: List[Dict]) -> Dict[str, Any]:
        """Analyze patterns in daily divergence data"""
        
        try:
            divergences = [d['divergence'] for d in daily_divergences]
            hype_scores = [d['hype_index'] for d in daily_divergences]
            reality_scores = [d['reality_index'] for d in daily_divergences]
            
            # Calculate trend
            if len(divergences) >= 3:
                # Trend analysis
                x = np.arange(len(divergences))
                slope_div, _, r_div, p_div, _ = stats.linregress(x, divergences)
                slope_hype, _, r_hype, p_hype, _ = stats.linregress(x, hype_scores)
                slope_reality, _, r_reality, p_reality, _ = stats.linregress(x, reality_scores)
                
                # Pattern detection
                increasing_hype = slope_hype > 0.1 and r_hype > 0.3
                stable_reality = abs(slope_reality) < 0.1 and r_reality < 0.3
                increasing_divergence = slope_div > 0.2 and r_div > 0.3
                
                cycle_detected = increasing_hype and stable_reality and increasing_divergence
                
                return {
                    'cycle_detected': cycle_detected,
                    'trend_analysis': {
                        'hype_trend': 'increasing' if slope_hype > 0.1 else 'decreasing' if slope_hype < -0.1 else 'stable',
                        'reality_trend': 'increasing' if slope_reality > 0.1 else 'decreasing' if slope_reality < -0.1 else 'stable',
                        'divergence_trend': 'increasing' if slope_div > 0.2 else 'decreasing' if slope_div < -0.2 else 'stable'
                    },
                    'correlation_analysis': {
                        'hype_correlation': r_hype,
                        'reality_correlation': r_reality,
                        'divergence_correlation': r_div
                    },
                    'statistical_significance': {
                        'hype_significant': p_hype < 0.05,
                        'reality_significant': p_reality < 0.05,
                        'divergence_significant': p_div < 0.05
                    }
                }
            else:
                return {
                    'cycle_detected': False,
                    'trend_analysis': {'insufficient_data': True},
                    'correlation_analysis': {},
                    'statistical_significance': {}
                }
                
        except Exception as e:
            logger.warning(f"Error analyzing hype patterns: {e}")
            return {'cycle_detected': False, 'error': str(e)}
    
    def _detect_cycle_phases(self, daily_divergences: List[Dict]) -> Dict[str, Any]:
        """Detect current cycle phase"""
        
        try:
            if len(daily_divergences) < 5:
                return {'current_phase': 'insufficient_data'}
            
            recent_divergences = [d['divergence'] for d in daily_divergences[-7:]]  # Last 7 days
            recent_alerts = [d['alert_level'] for d in daily_divergences[-7:]]
            
            avg_recent_div = np.mean(recent_divergences)
            trend_direction = self._calculate_trend(recent_divergences)
            
            # Phase determination
            if avg_recent_div > 30:
                current_phase = 'peak_hype'
                cycle_strength = 'strong'
            elif avg_recent_div > 20:
                current_phase = 'elevated_hype'
                cycle_strength = 'moderate'
            elif avg_recent_div > 10:
                current_phase = 'building_hype'
                cycle_strength = 'weak'
            elif trend_direction > 0.1 and avg_recent_div > 5:
                current_phase = 'emerging_hype'
                cycle_strength = 'developing'
            elif avg_recent_div < -10:
                current_phase = 'reality_check'
                cycle_strength = 'correction'
            else:
                current_phase = 'normal_market'
                cycle_strength = 'baseline'
            
            return {
                'current_phase': current_phase,
                'cycle_strength': cycle_strength,
                'recent_average_divergence': avg_recent_div,
                'trend_direction': trend_direction,
                'alert_frequency': recent_alerts.count('major_alert') + recent_alerts.count('extreme_alert')
            }
            
        except Exception as e:
            logger.warning(f"Error detecting cycle phases: {e}")
            return {'current_phase': 'error', 'error': str(e)}
    
    def _calculate_trend(self, data: List[float]) -> float:
        """Calculate trend direction (-1 to 1)"""
        
        if len(data) < 2:
            return 0.0
        
        try:
            x = np.arange(len(data))
            slope, _, r_value, _, _ = stats.linregress(x, data)
            
            # Normalize slope by data range
            data_range = max(data) - min(data) if max(data) != min(data) else 1
            normalized_slope = slope / data_range * len(data)
            
            return max(-1, min(1, normalized_slope))
            
        except Exception:
            return 0.0
    
    def _calculate_cycle_metrics(self, daily_divergences: List[Dict]) -> Dict[str, Any]:
        """Calculate comprehensive cycle metrics"""
        
        try:
            divergences = [d['divergence'] for d in daily_divergences]
            hype_scores = [d['hype_index'] for d in daily_divergences]
            reality_scores = [d['reality_index'] for d in daily_divergences]
            
            metrics = {
                'divergence_statistics': {
                    'mean': np.mean(divergences),
                    'std': np.std(divergences),
                    'min': min(divergences),
                    'max': max(divergences),
                    'median': np.median(divergences)
                },
                'hype_statistics': {
                    'mean': np.mean(hype_scores),
                    'std': np.std(hype_scores),
                    'trend': self._calculate_trend(hype_scores)
                },
                'reality_statistics': {
                    'mean': np.mean(reality_scores),
                    'std': np.std(reality_scores),
                    'trend': self._calculate_trend(reality_scores)
                },
                'volatility': {
                    'divergence_volatility': np.std(divergences),
                    'hype_volatility': np.std(hype_scores),
                    'reality_volatility': np.std(reality_scores)
                }
            }
            
            # Calculate cycle duration estimate
            high_divergence_periods = [d for d in daily_divergences if abs(d['divergence']) > 20]
            if len(high_divergence_periods) > 0:
                metrics['cycle_duration_estimate'] = len(high_divergence_periods)
            else:
                metrics['cycle_duration_estimate'] = None
            
            return metrics
            
        except Exception as e:
            logger.warning(f"Error calculating cycle metrics: {e}")
            return {'error': str(e)}
    
    def generate_alert(self, divergence_result: Dict[str, Any], 
                      entity_id: int = 1) -> Dict[str, Any]:
        """
        Generate alert based on divergence analysis
        
        Args:
            divergence_result: Result from calculate_divergence
            entity_id: Entity ID for the alert
            
        Returns:
            Alert information
        """
        try:
            if divergence_result['status'] != 'success':
                return {'alert_level': 'no_alert', 'reason': 'insufficient_data'}
            
            alert_level = divergence_result['alert_level']
            divergence = divergence_result['divergence']
            confidence = divergence_result['confidence']
            
            # Only generate alerts for significant divergences
            if alert_level == 'normal' or confidence < 0.3:
                return {
                    'alert_level': 'no_alert',
                    'reason': 'normal_divergence_or_low_confidence'
                }
            
            # Alert message generation
            if alert_level == 'extreme_alert':
                alert_message = f"EXTREME: AI hype divergence detected (divergence: {divergence:.1f}). Potential bubble risk."
                priority = 'high'
            elif alert_level == 'major_alert':
                alert_message = f"MAJOR: Significant AI hype divergence (divergence: {divergence:.1f}). Monitor closely."
                priority = 'medium'
            elif alert_level == 'minor_alert':
                alert_message = f"MINOR: Elevated AI hype signal (divergence: {divergence:.1f})."
                priority = 'low'
            else:
                return {'alert_level': 'no_alert'}
            
            alert = {
                'alert_id': f"alert_{entity_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                'entity_id': entity_id,
                'alert_level': alert_level,
                'priority': priority,
                'message': alert_message,
                'divergence_value': divergence,
                'confidence': confidence,
                'timestamp': datetime.now().isoformat(),
                'status': 'active',
                'metadata': {
                    'hype_index': divergence_result['hype_index'],
                    'reality_index': divergence_result['reality_index'],
                    'statistical_significance': divergence_result['significance']
                }
            }
            
            logger.info(f"Alert generated: {alert_level} - {alert_message}")
            return alert
            
        except Exception as e:
            logger.error(f"Error generating alert: {e}")
            return {'alert_level': 'error', 'error': str(e)}
    
    def get_divergence_history(self, entity_id: int = 1, days: int = 90) -> Dict[str, Any]:
        """
        Get historical divergence data for trend analysis
        
        Args:
            entity_id: Entity ID
            days: Number of days of history
            
        Returns:
            Historical divergence data
        """
        try:
            query = """
            SELECT 
                time_id,
                entity_id,
                hype_index,
                reality_index,
                divergence,
                confidence_score,
                calculation_timestamp
            FROM fact_indices
            WHERE entity_id = ?
            AND calculation_timestamp >= ?
            ORDER BY calculation_timestamp DESC
            """
            
            cutoff_date = datetime.now() - timedelta(days=days)
            result = self.db_manager.execute_query(
                query,
                (entity_id, cutoff_date)
            )
            
            if result.empty:
                return {'status': 'no_data'}
            
            # Convert to list of dictionaries
            history = []
            for _, row in result.iterrows():
                history.append({
                    'timestamp': row['calculation_timestamp'],
                    'hype_index': row['hype_index'],
                    'reality_index': row['reality_index'],
                    'divergence': row['divergence'],
                    'confidence': row['confidence_score']
                })
            
            return {
                'status': 'success',
                'history': history,
                'summary': {
                    'total_records': len(history),
                    'date_range': f"{cutoff_date.date()} to {datetime.now().date()}",
                    'average_divergence': np.mean([h['divergence'] for h in history if h['divergence'] is not None]),
                    'max_divergence': max([h['divergence'] for h in history if h['divergence'] is not None], default=0),
                    'min_divergence': min([h['divergence'] for h in history if h['divergence'] is not None], default=0)
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting divergence history: {e}")
            return {'status': 'error', 'error': str(e)}