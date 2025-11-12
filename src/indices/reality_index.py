"""
Reality Index calculation system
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

logger = logging.getLogger(__name__)

class RealityIndex:
    """Calculate Reality Index from actual performance and adoption metrics"""
    
    def __init__(self, db_manager: DatabaseManager):
        """
        Initialize Reality Index calculator
        
        Args:
            db_manager: Database manager instance
        """
        self.db_manager = db_manager
        
        # Configuration
        self.config = {
            'weights': {
                'financial_performance': 0.35,    # Stock performance, revenue
                'market_adoption': 0.30,          # User adoption, downloads
                'actual_usage': 0.20,             # Real usage metrics
                'technical_validation': 0.15      # Benchmark results, peer review
            },
            'normalization': 'z_score',
            'time_window_days': 180,
            # Relaxed so that any available data can be used to form a daily point
            'min_data_points': 1,
            'smoothing_window': 14
        }
        
        logger.info("Reality Index calculator initialized")
    
    def calculate_index(self, entity_id: int = 1, 
                       start_date: Optional[datetime] = None,
                       end_date: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Calculate Reality Index for an entity
        
        Args:
            entity_id: Entity ID to calculate index for
            start_date: Start date for calculation
            end_date: End date for calculation
            
        Returns:
            Dictionary with Reality Index calculation results
        """
        try:
            logger.info(f"Calculating Reality Index for entity {entity_id}")
            
            # Set default date range
            if not end_date:
                end_date = datetime.now()
            if not start_date:
                start_date = end_date - timedelta(days=self.config['time_window_days'])
            
            # Get data for calculation
            reality_data = self._get_reality_data(entity_id, start_date, end_date)
            
            # Log data availability for debugging
            logger.info(f"Reality data retrieved: {len(reality_data)} records for entity_id={entity_id}, "
                       f"date_range={start_date.date()} to {end_date.date()}")
            
            if len(reality_data) < self.config['min_data_points']:
                # Try to get more diagnostic info
                if len(reality_data) == 0:
                    # Check if there's ANY data for this entity (or all if entity_id=None)
                    if entity_id is None:
                        check_query = "SELECT COUNT(*) as total_count FROM fact_reality_signals"
                        total_check = self.db_manager.execute_query(check_query)
                    else:
                        check_query = """
                        SELECT COUNT(*) as total_count
                        FROM fact_reality_signals rs
                        WHERE rs.entity_id = ?
                        """
                        total_check = self.db_manager.execute_query(check_query, (entity_id,))
                    total_count = total_check['total_count'].iloc[0] if not total_check.empty else 0
                    logger.warning(f"Insufficient data for Reality Index calculation: {len(reality_data)} points "
                                 f"(total records for entity_id={entity_id}: {total_count})")
                else:
                    logger.warning(f"Insufficient data for Reality Index calculation: {len(reality_data)} points "
                                 f"(minimum required: {self.config['min_data_points']})")
                return {
                    'reality_index': None,
                    'confidence': 0.0,
                    'data_points': len(reality_data),
                    'status': 'insufficient_data'
                }
            
            # Calculate component scores
            component_scores = self._calculate_component_scores(reality_data)
            
            # Calculate weighted Reality Index
            reality_score = self._calculate_weighted_score(component_scores)
            
            # Apply normalization
            normalized_score = self._normalize_score(reality_score, component_scores)
            
            # Calculate confidence
            confidence = self._calculate_confidence(reality_data, component_scores)
            
            # Apply temporal smoothing
            smoothed_score = self._apply_smoothing(normalized_score, reality_data)
            
            result = {
                'reality_index': smoothed_score,
                'raw_score': reality_score,
                'normalized_score': normalized_score,
                'confidence': confidence,
                'data_points': len(reality_data),
                'component_breakdown': component_scores,
                'calculation_details': {
                    'entity_id': entity_id,
                    'start_date': start_date.isoformat(),
                    'end_date': end_date.isoformat(),
                    'time_window_days': (end_date - start_date).days,
                    'weights_used': self.config['weights'],
                    'calculation_method': 'weighted_average'
                },
                'status': 'success'
            }
            
            logger.info(f"Reality Index calculated: {smoothed_score:.2f} (confidence: {confidence:.2f})")
            return result
            
        except Exception as e:
            logger.error(f"Error calculating Reality Index: {e}")
            return {
                'reality_index': None,
                'confidence': 0.0,
                'error': str(e),
                'status': 'failed'
            }
    
    def _get_reality_data(self, entity_id: Optional[int], start_date: datetime,
                         end_date: datetime) -> pd.DataFrame:
        """
        Get data for Reality Index calculation.

        Primary: fact_reality_signals.
        If that is empty, we will later fall back to fact_indices at the trend level.
        """
        try:
            # Build query dynamically to support entity_id=None (aggregate across all entities)
            # Use created_timestamp directly because dim_time joins are missing in data
            where_clauses = [
                "rs.created_timestamp BETWEEN ? AND ?"
            ]
            params: List[Any] = [start_date, end_date]
            if entity_id is not None:
                where_clauses.insert(0, "rs.entity_id = ?")
                params.insert(0, entity_id)

            query = f"""
            SELECT
                rs.reality_signal_id,
                rs.time_id,
                rs.metric_name,
                rs.metric_value,
                rs.created_timestamp,
                DATE(rs.created_timestamp) as signal_date
            FROM fact_reality_signals rs
            WHERE {' AND '.join(where_clauses)}
            ORDER BY rs.created_timestamp ASC
            """

            result = self.db_manager.execute_query(query, tuple(params))

            logger.info(f"Retrieved {len(result)} reality signals for calculation")
            return result

        except Exception as e:
            logger.error(f"Error retrieving reality data: {e}")
            return pd.DataFrame()
    
    def _calculate_component_scores(self, data: pd.DataFrame) -> Dict[str, float]:
        """Calculate component scores for each category"""
        
        component_scores = {}
        weights = self.config['weights']
        
        try:
            # Check if source_type column exists, otherwise use metric_name for categorization
            has_source_type = 'source_type' in data.columns
            
            # Financial Performance Score (Yahoo Finance, market data)
            if has_source_type:
                financial_data = data[data['source_type'].isin(['financial'])]
            else:
                # Filter by metric_name patterns for financial metrics
                financial_metrics = ['stock_return', 'revenue_growth', 'market_cap', 'price_change', 'volume']
                financial_data = data[data['metric_name'].str.contains('|'.join(financial_metrics), case=False, na=False)]
            if not financial_data.empty:
                financial_score = 0
                
                # Stock performance metrics - filter by metric_name and use metric_value
                stock_returns = financial_data[
                    (financial_data['metric_name'].str.contains('stock_return|return|price_change', case=False, na=False)) &
                    (financial_data['metric_value'].notna())
                ]['metric_value']
                if len(stock_returns) > 0:
                    stock_returns = pd.to_numeric(stock_returns, errors='coerce').dropna()
                    # Positive returns indicate actual performance
                    positive_returns = stock_returns[stock_returns > 0]
                    if len(positive_returns) > 0:
                        financial_score += min(positive_returns.mean() * 100, 40)
                
                # Revenue growth indicators
                revenue_growth = financial_data[
                    (financial_data['metric_name'].str.contains('revenue_growth|revenue', case=False, na=False)) &
                    (financial_data['metric_value'].notna())
                ]['metric_value']
                if len(revenue_growth) > 0:
                    revenue_growth = pd.to_numeric(revenue_growth, errors='coerce').dropna()
                    if len(revenue_growth) > 0:
                        financial_score += min(revenue_growth.mean() * 20, 30)
                
                # Market cap and valuation metrics
                market_cap = financial_data[
                    (financial_data['metric_name'].str.contains('market_cap|valuation', case=False, na=False)) &
                    (financial_data['metric_value'].notna())
                ]['metric_value']
                if len(market_cap) > 0:
                    market_cap = pd.to_numeric(market_cap, errors='coerce').dropna()
                    if len(market_cap) > 0:
                        financial_score += min(market_cap.mean() * 15, 30)
                
                # If no specific metrics found, use general metric_value
                if financial_score == 0 and 'metric_value' in financial_data.columns:
                    values = pd.to_numeric(financial_data['metric_value'], errors='coerce').dropna()
                    if len(values) > 0:
                        financial_score = min(values.mean() * 10, 50)
                
                component_scores['financial_performance'] = max(0, min(100, financial_score))
            else:
                component_scores['financial_performance'] = 0.0
            
            # Market Adoption Score (downloads, user metrics)
            if has_source_type:
                adoption_data = data[data['source_type'].isin(['adoption'])]
            else:
                # Filter by metric_name patterns for adoption metrics
                adoption_metrics = ['user_count', 'downloads', 'adoption', 'users', 'installs']
                adoption_data = data[data['metric_name'].str.contains('|'.join(adoption_metrics), case=False, na=False)]
            if not adoption_data.empty:
                adoption_score = 0
                
                # Use metric_value for all adoption metrics
                if 'metric_value' in adoption_data.columns:
                    values = pd.to_numeric(adoption_data['metric_value'], errors='coerce').dropna().astype(float)
                    if len(values) > 0:
                        # Log-scale adoption score
                        adoption_score = min(float(np.log1p(np.abs(values).mean())) * 10, 100)
                
                component_scores['market_adoption'] = max(0, min(100, adoption_score))
            else:
                component_scores['market_adoption'] = 0.0
            
            # Actual Usage Score (real usage data)
            if has_source_type:
                usage_data = data[data['source_type'].isin(['usage'])]
            else:
                # Filter by metric_name patterns for usage metrics
                usage_metrics = ['active_users', 'session', 'usage', 'engagement', 'feature_usage']
                usage_data = data[data['metric_name'].str.contains('|'.join(usage_metrics), case=False, na=False)]
            if not usage_data.empty:
                usage_score = 0
                
                # Use metric_value for all usage metrics
                if 'metric_value' in usage_data.columns:
                    values = pd.to_numeric(usage_data['metric_value'], errors='coerce').dropna().astype(float)
                    if len(values) > 0:
                        # Normalize usage metrics
                        usage_score = min(float(np.log1p(np.abs(values).mean())) * 8, 100)
                
                component_scores['actual_usage'] = max(0, min(100, usage_score))
            else:
                component_scores['actual_usage'] = 0.0
            
            # Technical Validation Score (benchmarks, peer review)
            if has_source_type:
                validation_data = data[data['source_type'].isin(['validation'])]
            else:
                # Filter by metric_name patterns for validation metrics
                validation_metrics = ['benchmark', 'peer_review', 'citation', 'validation', 'score']
                validation_data = data[data['metric_name'].str.contains('|'.join(validation_metrics), case=False, na=False)]
            if not validation_data.empty:
                validation_score = 0
                
                # Use metric_value for all validation metrics
                if 'metric_value' in validation_data.columns:
                    values = pd.to_numeric(validation_data['metric_value'], errors='coerce').dropna()
                    if len(values) > 0:
                        # Normalize validation metrics (assuming scores are 0-1 or similar)
                        validation_score = min(values.mean() * 100, 100)
                
                component_scores['technical_validation'] = max(0, min(100, validation_score))
            else:
                component_scores['technical_validation'] = 0.0
            
            logger.info(f"Component scores calculated: {component_scores}")
            return component_scores
            
        except Exception as e:
            logger.error(f"Error calculating component scores: {e}")
            return {key: 0.0 for key in weights.keys()}
    
    def _calculate_weighted_score(self, component_scores: Dict[str, float]) -> float:
        """Calculate weighted average of component scores"""
        
        weights = self.config['weights']
        total_weighted_score = 0.0
        total_weight = 0.0
        
        for component, score in component_scores.items():
            if component in weights and score > 0:
                weight = weights[component]
                total_weighted_score += score * weight
                total_weight += weight
        
        if total_weight > 0:
            return total_weighted_score / total_weight
        else:
            return 0.0
    
    def _normalize_score(self, score: float, component_scores: Dict[str, float]) -> float:
        """Normalize the score using configured method"""
        
        if self.config['normalization'] == 'z_score':
            # Z-score normalization
            scores = list(component_scores.values())
            if len(scores) > 1 and np.std(scores) > 0:
                normalized = (score - np.mean(scores)) / np.std(scores)
                # Convert to 0-100 scale
                return max(0, min(100, 50 + normalized * 20))
            else:
                return max(0, min(100, score))
        
        elif self.config['normalization'] == 'min_max':
            # Min-max normalization
            return max(0, min(100, score))
        
        else:
            # No normalization
            return score
    
    def _calculate_confidence(self, data: pd.DataFrame, 
                            component_scores: Dict[str, float]) -> float:
        """Calculate confidence score for the calculation"""
        
        try:
            confidence_factors = []
            
            # Data availability factor
            data_coverage = len(data) / self.config['min_data_points']
            confidence_factors.append(min(data_coverage, 1.0))
            
            # Source diversity factor (reality signals don't have source info in our schema)
            source_diversity = 0.5  # Default moderate diversity for reality signals
            confidence_factors.append(source_diversity)
            
            # Component completeness factor
            non_zero_components = sum(1 for score in component_scores.values() if score > 0)
            component_completeness = non_zero_components / len(component_scores)
            confidence_factors.append(component_completeness)
            
            # Data recency factor
            if 'created_timestamp' in data.columns:
                data_ages = (datetime.now() - pd.to_datetime(data['created_timestamp'])).dt.days
                avg_age = data_ages.mean()
                recency_factor = max(0, 1 - avg_age / 30)  # Penalty for old data
                confidence_factors.append(recency_factor)
            
            # Calculate overall confidence
            overall_confidence = np.mean(confidence_factors)
            return max(0, min(1, overall_confidence))
            
        except Exception as e:
            logger.warning(f"Error calculating confidence: {e}")
            return 0.5  # Default confidence
    
    def _apply_smoothing(self, score: float, data: pd.DataFrame) -> float:
        """Apply temporal smoothing to the score using exponential moving average"""
        
        try:
            smoothing_window = self.config['smoothing_window']
            if smoothing_window > 1:
                # Use exponential moving average for smoothing
                # This will reduce the sensitivity of day-to-day variations
                alpha = 2.0 / (smoothing_window + 1)
                # In a real implementation, you'd maintain a history of scores
                # For now, we'll apply a simple dampening factor
                smoothed_score = score * alpha + 50.0 * (1 - alpha)  # 50.0 as base/reference
                return max(0, min(100, smoothed_score))
            
            return score
            
        except Exception as e:
            logger.warning(f"Error applying smoothing: {e}")
            return score
    
    def calculate_trend(self, entity_id: int, days: int = 30) -> Dict[str, Any]:
        """
        Calculate Reality Index trend over time with one point per day.

        Returns daily scores for the specified period, ensuring one point per day.
        """
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)

            # Get all reality signals for the period
            window_data = self._get_reality_data(entity_id, start_date, end_date)
            if not window_data.empty and 'created_timestamp' in window_data.columns:
                window_data['signal_date'] = pd.to_datetime(window_data['created_timestamp']).dt.date

            # Create a list of all dates in the range
            date_range = []
            current_date = start_date.date()
            while current_date <= end_date.date():
                date_range.append(current_date)
                current_date += timedelta(days=1)

            # Calculate scores for each day
            daily_scores = []
            for date in date_range:
                # Filter data for this specific day
                if not window_data.empty and 'signal_date' in window_data.columns:
                    day_data = window_data[window_data['signal_date'] == date]
                else:
                    day_data = pd.DataFrame()

                if not day_data.empty:
                    # Calculate index for this day
                    component_scores = self._calculate_component_scores(day_data)
                    if any(score > 0 for score in component_scores.values()):
                        reality_score = self._calculate_weighted_score(component_scores)
                        normalized_score = self._normalize_score(reality_score, component_scores)
                        confidence = self._calculate_confidence(day_data, component_scores)
                        smoothed_score = self._apply_smoothing(normalized_score, day_data)

                        daily_scores.append({
                            'date': date,
                            'reality_index': float(smoothed_score),
                            'confidence': float(confidence),
                            'data_points': int(len(day_data)),
                            'source': 'reality_signals',
                        })
                    else:
                        # If no components have scores, use a default value
                        daily_scores.append({
                            'date': date,
                            'reality_index': 50.0,
                            'confidence': 0.1,
                            'data_points': 0,
                            'source': 'default',
                        })
                else:
                    # No data for this day, use default value
                    # Use neutral value for days with no data
                    daily_scores.append({
                        'date': date,
                        'reality_index': 50.0,
                        'confidence': 0.1,
                        'data_points': 0,
                        'source': 'default',
                    })

            # Calculate trend based on scores
            scores = [s['reality_index'] for s in daily_scores]
            if len(scores) >= 2:
                x = np.arange(len(scores))
                slope, _, r_value, _, _ = stats.linregress(x, scores)
                if slope > 0.2:
                    trend = 'increasing'
                elif slope < -0.2:
                    trend = 'decreasing'
                else:
                    trend = 'stable'
            else:
                trend = 'insufficient_data'

            return {
                'trend': trend,
                'scores': daily_scores,
                'latest_score': scores[-1] if scores else 50.0,
                'average_score': float(np.mean(scores)) if scores else 50.0,
                'volatility': float(np.std(scores)) if len(scores) > 1 else 0.0,
                'analysis_period_days': days,
            }

        except Exception as e:
            logger.error(f"Error calculating Reality Index trend: {e}")
            # Return default data to prevent app from crashing
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)
            date_range = []
            current_date = start_date.date()
            while current_date <= end_date.date():
                date_range.append(current_date)
                current_date += timedelta(days=1)
            
            default_scores = [
                {
                    'date': date,
                    'reality_index': 40.0,
                    'confidence': 0.1,
                    'data_points': 0,
                    'source': 'default',
                }
                for date in date_range
            ]
            
            return {
                'trend': 'error',
                'scores': default_scores,
                'latest_score': 50.0,
                'average_score': 50.0,
                'volatility': 0.0,
                'analysis_period_days': days,
                'error': str(e)
            }

    def _infer_trend_from_scores(self, scores: List[float]) -> str:
        """
        Infer trend label ('increasing', 'decreasing', 'stable') from a
        sequence of daily scores using linear regression when possible.
        """
        if not scores:
            return 'insufficient_data'

        if len(scores) >= 3:
            x = np.arange(len(scores))
            slope, intercept, r_value, p_value, std_err = stats.linregress(x, scores)

            if slope > 0.5:
                return 'increasing'
            elif slope < -0.5:
                return 'decreasing'
            else:
                return 'stable'
        else:
            # Simple end-to-start comparison
            if scores[-1] > scores[0] + 5:
                return 'increasing'
            elif scores[-1] < scores[0] - 5:
                return 'decreasing'
            else:
                return 'stable'

    def get_component_weights(self) -> Dict[str, float]:
        """Get current component weights"""
        return self.config['weights'].copy()
    
    def update_weights(self, new_weights: Dict[str, float]):
        """Update component weights"""
        for component, weight in new_weights.items():
            if component in self.config['weights']:
                self.config['weights'][component] = weight
                logger.info(f"Updated {component} weight to {weight}")
    
    def benchmark_calculation(self) -> Dict[str, Any]:
        """
        Run a benchmark calculation to test the system
        
        Returns:
            Benchmark results
        """
        try:
            logger.info("Running Reality Index benchmark")
            
            start_time = datetime.now()
            result = self.calculate_index(entity_id=1)
            end_time = datetime.now()
            
            benchmark_result = {
                'calculation_time_ms': (end_time - start_time).total_seconds() * 1000,
                'status': result['status'],
                'reality_index': result.get('reality_index'),
                'confidence': result.get('confidence', 0),
                'components_calculated': len(result.get('component_breakdown', {})),
                'data_points_used': result.get('data_points', 0)
            }
            
            logger.info(f"Benchmark completed in {benchmark_result['calculation_time_ms']:.2f}ms")
            return benchmark_result
            
        except Exception as e:
            logger.error(f"Benchmark failed: {e}")
            return {'status': 'failed', 'error': str(e)}