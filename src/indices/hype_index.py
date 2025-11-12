"""
Hype Index calculation system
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
from src.ml.sentiment import VADERSentimentAnalyzer

logger = logging.getLogger(__name__)

class HypeIndex:
    """Calculate Hype Index from multiple data sources"""
    
    def __init__(self, db_manager: DatabaseManager):
        """
        Initialize Hype Index calculator
        
        Args:
            db_manager: Database manager instance
        """
        self.db_manager = db_manager
        self.sentiment_analyzer = VADERSentimentAnalyzer()
        
        # Configuration
        self.config = {
            'weights': {
                'social_sentiment': 0.30,      # Reddit, Hacker News
                'news_coverage': 0.25,         # Google News, GDELT
                'research_activity': 0.20,     # arXiv, Semantic Scholar
                'developer_activity': 0.15,    # GitHub
                'model_adoption': 0.10         # HuggingFace
            },
            'normalization': 'z_score',
            'time_window_days': 180,
            # Allow any available data within the rolling window to contribute a point
            'min_data_points': 1,
            'smoothing_window': 14
        }
        
        logger.info("Hype Index calculator initialized")
    
    def calculate_index(self, entity_id: Optional[int] = 1, 
                       start_date: Optional[datetime] = None,
                       end_date: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Calculate Hype Index for an entity
        
        Args:
            entity_id: Entity ID to calculate index for
            start_date: Start date for calculation
            end_date: End date for calculation
            
        Returns:
            Dictionary with Hype Index calculation results
        """
        try:
            logger.info(f"Calculating Hype Index for entity {entity_id}")
            
            # Set default date range
            if not end_date:
                end_date = datetime.now()
            if not start_date:
                start_date = end_date - timedelta(days=self.config['time_window_days'])
            
            # Get data for calculation
            hype_data = self._get_hype_data(entity_id, start_date, end_date)
            
            # Log data availability for debugging
            logger.info(f"Hype data retrieved: {len(hype_data)} records for entity_id={entity_id}, "
                       f"date_range={start_date.date()} to {end_date.date()}")
            
            if len(hype_data) < self.config['min_data_points']:
                # Try to get more diagnostic info
                if len(hype_data) == 0:
                    # Check if there's ANY data for this entity (or all if entity_id=None)
                    if entity_id is None:
                        check_query = "SELECT COUNT(*) as total_count FROM fact_hype_signals"
                        total_check = self.db_manager.execute_query(check_query)
                    else:
                        check_query = """
                        SELECT COUNT(*) as total_count
                        FROM fact_hype_signals hs
                        WHERE hs.entity_id = ?
                        """
                        total_check = self.db_manager.execute_query(check_query, (entity_id,))
                    total_count = total_check['total_count'].iloc[0] if not total_check.empty else 0
                    logger.warning(f"Insufficient data for Hype Index calculation: {len(hype_data)} points "
                                 f"(total records for entity_id={entity_id}: {total_count})")
                else:
                    logger.warning(f"Insufficient data for Hype Index calculation: {len(hype_data)} points "
                                 f"(minimum required: {self.config['min_data_points']})")
                return {
                    'hype_index': None,
                    'confidence': 0.0,
                    'data_points': len(hype_data),
                    'status': 'insufficient_data'
                }
            
            # Calculate component scores
            component_scores = self._calculate_component_scores(hype_data)
            
            # Calculate weighted Hype Index
            hype_score = self._calculate_weighted_score(component_scores)
            
            # Apply normalization
            normalized_score = self._normalize_score(hype_score, component_scores)
            
            # Calculate confidence
            confidence = self._calculate_confidence(hype_data, component_scores)
            
            # Apply temporal smoothing
            smoothed_score = self._apply_smoothing(normalized_score, hype_data)
            
            result = {
                'hype_index': smoothed_score,
                'raw_score': hype_score,
                'normalized_score': normalized_score,
                'confidence': confidence,
                'data_points': len(hype_data),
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
            
            logger.info(f"Hype Index calculated: {smoothed_score:.2f} (confidence: {confidence:.2f})")
            return result
            
        except Exception as e:
            logger.error(f"Error calculating Hype Index: {e}")
            return {
                'hype_index': None,
                'confidence': 0.0,
                'error': str(e),
                'status': 'failed'
            }
    
    def _get_hype_data(self, entity_id: Optional[int], start_date: datetime, 
                      end_date: datetime) -> pd.DataFrame:
        """Get data for Hype Index calculation"""
        
        try:
            # Query hype signals data
            base_query = """
            SELECT 
                hs.signal_id,
                hs.time_id,
                hs.source_id,
                hs.signal_type,
                hs.metric_name,
                hs.metric_value,
                hs.raw_text,
                hs.created_timestamp,
                DATE(hs.created_timestamp) as signal_date,
                ds.source_name,
                ds.source_type
            FROM fact_hype_signals hs
            JOIN dim_source ds ON hs.source_id = ds.source_id
            WHERE {entity_filter}
              AND hs.created_timestamp BETWEEN ? AND ?
            ORDER BY hs.created_timestamp ASC
            """

            if entity_id is None:
                query = base_query.format(entity_filter="1=1")
                params = (start_date, end_date)
            else:
                query = base_query.format(entity_filter="hs.entity_id = ?")
                params = (entity_id, start_date, end_date)

            result = self.db_manager.execute_query(query, params)
            
            # Add sentiment analysis if text data is available
            if not result.empty and 'raw_text' in result.columns:
                text_data = result[result['raw_text'].notna() & (result['raw_text'] != '')]
                
                if len(text_data) > 0:
                    # Apply sentiment analysis
                    sentiment_results = self.sentiment_analyzer.analyze_batch(
                        text_data['raw_text'].tolist()
                    )
                    
                    # Add sentiment scores to dataframe
                    for i, (idx, row) in enumerate(text_data.iterrows()):
                        if i < len(sentiment_results):
                            result.loc[idx, 'sentiment_compound'] = sentiment_results[i]['compound']
                            result.loc[idx, 'sentiment_positive'] = sentiment_results[i]['positive']
                            result.loc[idx, 'sentiment_neutral'] = sentiment_results[i]['neutral']
                            result.loc[idx, 'sentiment_negative'] = sentiment_results[i]['negative']
                            result.loc[idx, 'sentiment_confidence'] = sentiment_results[i]['confidence']
            
            logger.info(f"Retrieved {len(result)} hype signals for calculation")
            return result
            
        except Exception as e:
            logger.error(f"Error retrieving hype data: {e}")
            return pd.DataFrame()
    
    def _calculate_component_scores(self, data: pd.DataFrame) -> Dict[str, float]:
        """Calculate component scores for each category"""
        
        component_scores = {}
        weights = self.config['weights']
        
        try:
            # Social Sentiment Score (Reddit, Hacker News)
            # Map source_type from dim_source: 'social' maps to social sources
            # Also check signal_type from fact_hype_signals as fallback
            if 'source_type' in data.columns:
                social_data = data[data['source_type'].isin(['social'])]
            elif 'signal_type' in data.columns:
                social_data = data[data['signal_type'].str.contains('social|sentiment|community', case=False, na=False)]
            else:
                social_data = pd.DataFrame()
            if not social_data.empty:
                # Combine engagement metrics
                social_score = 0
                if 'sentiment_compound' in social_data.columns:
                    sentiment_data = social_data['sentiment_compound'].dropna()
                    if len(sentiment_data) > 0:
                        social_score += sentiment_data.mean() * 50  # Scale to 0-100
                
                # Add engagement metrics
                if 'metric_value' in social_data.columns:
                    engagement_data = pd.to_numeric(social_data['metric_value'], errors='coerce').dropna().astype(float)
                    if len(engagement_data) > 0:
                        # Normalize engagement (log scale for outliers)
                        denom = float(np.log1p(engagement_data.max())) if engagement_data.max() > 0 else 1.0
                        normalized_engagement = (np.log1p(engagement_data) / denom) if denom > 0 else 0.0
                        social_score += float(np.mean(normalized_engagement)) * 30
                
                component_scores['social_sentiment'] = max(0, min(100, social_score))
            else:
                component_scores['social_sentiment'] = 0.0
            
            # News Coverage Score (Google News, GDELT)
            if 'source_type' in data.columns:
                news_data = data[data['source_type'].isin(['news'])]
            elif 'signal_type' in data.columns:
                news_data = data[data['signal_type'].str.contains('news', case=False, na=False)]
            else:
                news_data = pd.DataFrame()
            if not news_data.empty:
                news_score = 0
                
                # Volume of news coverage
                if 'metric_value' in news_data.columns:
                    volume_score = len(news_data) * 2  # Basic volume score
                    news_score += min(volume_score, 40)
                
                # Sentiment from news (if available)
                if 'sentiment_compound' in news_data.columns:
                    sentiment_data = news_data['sentiment_compound'].dropna()
                    if len(sentiment_data) > 0:
                        news_score += (sentiment_data.mean() + 1) * 30  # Scale to 0-60
                
                component_scores['news_coverage'] = max(0, min(100, news_score))
            else:
                component_scores['news_coverage'] = 0.0
            
            # Research Activity Score (arXiv, Semantic Scholar)
            # Map 'academic' from dim_source to 'research' for component scoring
            if 'source_type' in data.columns:
                research_data = data[data['source_type'].isin(['academic', 'research'])]
            elif 'signal_type' in data.columns:
                research_data = data[data['signal_type'].str.contains('research|academic|paper', case=False, na=False)]
            else:
                research_data = pd.DataFrame()
            if not research_data.empty:
                research_score = 0
                
                # Count research papers
                paper_count = len(research_data)
                research_score += min(paper_count, 30)
                
                # Research quality indicators
                if 'citation_count' in research_data.columns:
                    citation_data = pd.to_numeric(research_data['citation_count'], errors='coerce').dropna().astype(float)
                    if len(citation_data) > 0:
                        # Log-scale citation score
                        citation_score = float(np.log1p(citation_data).mean()) * 20
                        research_score += min(citation_score, 40)
                
                # Add keyword density if available
                if 'ai_keyword_count' in research_data.columns:
                    keyword_data = research_data['ai_keyword_count'].dropna()
                    if len(keyword_data) > 0:
                        keyword_score = keyword_data.mean() * 5
                        research_score += min(keyword_score, 30)
                
                component_scores['research_activity'] = max(0, min(100, research_score))
            else:
                component_scores['research_activity'] = 0.0
            
            # Developer Activity Score (GitHub)
            # Map 'platform' from dim_source to 'code' for GitHub sources
            if 'source_type' in data.columns:
                # Check if it's GitHub by source_name or signal_type
                if 'source_name' in data.columns:
                    github_data = data[
                        (data['source_type'].isin(['platform'])) & 
                        (data['source_name'].str.contains('github', case=False, na=False))
                    ]
                else:
                    github_data = data[data['source_type'].isin(['platform'])]
            elif 'signal_type' in data.columns:
                github_data = data[data['signal_type'].str.contains('code|github|developer', case=False, na=False)]
            else:
                github_data = pd.DataFrame()
            if not github_data.empty:
                dev_score = 0
                
                # Repository activity metrics
                if 'stars' in github_data.columns:
                    stars_data = pd.to_numeric(github_data['stars'], errors='coerce').dropna().astype(float)
                    if len(stars_data) > 0:
                        # Log-scale stars score
                        stars_score = float(np.log1p(stars_data).mean()) * 20
                        dev_score += min(stars_score, 30)
                
                if 'forks' in github_data.columns:
                    forks_data = pd.to_numeric(github_data['forks'], errors='coerce').dropna().astype(float)
                    if len(forks_data) > 0:
                        forks_score = float(np.log1p(forks_data).mean()) * 15
                        dev_score += min(forks_score, 25)
                
                # Recent activity boost
                if 'days_since_update' in github_data.columns:
                    recent_data = github_data['days_since_update'].dropna()
                    if len(recent_data) > 0:
                        recent_score = (30 - recent_data.mean()) / 30 * 25  # Recent activity bonus
                        dev_score += max(0, recent_score)
                
                component_scores['developer_activity'] = max(0, min(100, dev_score))
            else:
                component_scores['developer_activity'] = 0.0
            
            # Model Adoption Score (HuggingFace)
            # Map 'platform' from dim_source to 'model_hub' for HuggingFace sources
            if 'source_type' in data.columns:
                # Check if it's HuggingFace by source_name
                if 'source_name' in data.columns:
                    model_data = data[
                        (data['source_type'].isin(['platform'])) & 
                        (data['source_name'].str.contains('huggingface|model', case=False, na=False))
                    ]
                else:
                    # If no source_name, use all platform data (might include both GitHub and HF)
                    model_data = pd.DataFrame()
            elif 'signal_type' in data.columns:
                model_data = data[data['signal_type'].str.contains('model|huggingface|adoption', case=False, na=False)]
            else:
                model_data = pd.DataFrame()
            if not model_data.empty:
                model_score = 0
                
                # Download and like metrics
                if 'downloads' in model_data.columns:
                    download_data = pd.to_numeric(model_data['downloads'], errors='coerce').dropna().astype(float)
                    if len(download_data) > 0:
                        download_score = float(np.log1p(download_data).mean()) * 25
                        model_score += min(download_score, 50)
                
                if 'likes' in model_data.columns:
                    like_data = pd.to_numeric(model_data['likes'], errors='coerce').dropna().astype(float)
                    if len(like_data) > 0:
                        like_score = float(np.log1p(like_data).mean()) * 30
                        model_score += min(like_score, 30)
                
                # AI keyword relevance
                if 'ai_keyword_count' in model_data.columns:
                    ai_data = model_data['ai_keyword_count'].dropna()
                    if len(ai_data) > 0:
                        ai_score = ai_data.mean() * 10
                        model_score += min(ai_score, 20)
                
                component_scores['model_adoption'] = max(0, min(100, model_score))
            else:
                component_scores['model_adoption'] = 0.0
            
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
            
            # Source diversity factor
            unique_sources = data['source_name'].nunique() if 'source_name' in data.columns else 1
            source_diversity = min(unique_sources / 5, 1.0)  # Normalize to 5 sources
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
        Calculate Hype Index trend over time with one point per day.

        Returns daily scores for the specified period, ensuring one point per day.
        """
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)

            # Get all hype signals for the period
            window_data = self._get_hype_data(entity_id, start_date, end_date)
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
                        hype_score = self._calculate_weighted_score(component_scores)
                        normalized_score = self._normalize_score(hype_score, component_scores)
                        confidence = self._calculate_confidence(day_data, component_scores)
                        smoothed_score = self._apply_smoothing(normalized_score, day_data)

                        daily_scores.append({
                            'date': date,
                            'hype_index': float(smoothed_score),
                            'confidence': float(confidence),
                            'data_points': int(len(day_data)),
                            'source': 'hype_signals',
                        })
                    else:
                        # If no components have scores, use a default value
                        daily_scores.append({
                            'date': date,
                            'hype_index': 50.0,
                            'confidence': 0.1,
                            'data_points': 0,
                            'source': 'default',
                        })
                else:
                    # No data for this day, use default value
                    # Use neutral value for days with no data
                    daily_scores.append({
                        'date': date,
                        'hype_index': 50.0,
                        'confidence': 0.1,
                        'data_points': 0,
                        'source': 'default',
                    })

            # Calculate trend based on scores
            scores = [s['hype_index'] for s in daily_scores]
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
            logger.error(f"Error calculating Hype Index trend: {e}")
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
                    'hype_index': 60.0,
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

            # Derive trend from scores
            if len(scores) >= 3:
                x = np.arange(len(scores))
                slope, intercept, r_value, p_value, std_err = stats.linregress(x, scores)
                if slope > 0.5:
                    trend = 'increasing'
                elif slope < -0.5:
                    trend = 'decreasing'
                else:
                    trend = 'stable'
            else:
                if scores[-1] > scores[0] + 5:
                    trend = 'increasing'
                elif scores[-1] < scores[0] - 5:
                    trend = 'decreasing'
                else:
                    trend = 'stable'

            return {
                'trend': trend,
                'scores': densified if len(densified) > 0 else daily_scores,
                'latest_score': scores[-1],
                'average_score': float(np.mean(scores)),
                'volatility': float(np.std(scores)) if len(scores) > 1 else 0.0,
                'analysis_period_days': days,
            }

        except Exception as e:
            logger.error(f"Error calculating Hype Index trend: {e}")
            return {'trend': 'error', 'error': str(e), 'scores': []}
    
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
            logger.info("Running Hype Index benchmark")
            
            start_time = datetime.now()
            result = self.calculate_index(entity_id=1)
            end_time = datetime.now()
            
            benchmark_result = {
                'calculation_time_ms': (end_time - start_time).total_seconds() * 1000,
                'status': result['status'],
                'hype_index': result.get('hype_index'),
                'confidence': result.get('confidence', 0),
                'components_calculated': len(result.get('component_breakdown', {})),
                'data_points_used': result.get('data_points', 0)
            }
            
            logger.info(f"Benchmark completed in {benchmark_result['calculation_time_ms']:.2f}ms")
            return benchmark_result
            
        except Exception as e:
            logger.error(f"Benchmark failed: {e}")
            return {'status': 'failed', 'error': str(e)}