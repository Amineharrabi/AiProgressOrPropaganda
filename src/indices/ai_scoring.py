"""
AI scoring system for different data source types
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class AIScoringSystem:
    """AI scoring system for different data source types"""
    
    def __init__(self):
        self.vader_sources = ['google_news', 'gdelt', 'hackernews', 'reddit', 'semantic_scholar']
        self.algorithm_sources = ['yahoo_finance', 'github', 'huggingface', 'arxiv']
        
        # Define scoring weights for each source
        self.source_weights = {
            'reddit': 0.25,           # Social sentiment
            'hackernews': 0.20,       # Tech community
            'google_news': 0.20,      # Mainstream media
            'gdelt': 0.15,            # Global news
            'semantic_scholar': 0.10, # Academic research
            'yahoo_finance': 0.05,    # Market data
            'github': 0.03,           # Developer activity
            'huggingface': 0.01,      # Model popularity
            'arxiv': 0.01             # Research output
        }
        
        # VADER sentiment sources use text analysis
        self.vader_confidence_threshold = 0.7
    
    def calculate_ai_score(self, source_data: Dict[str, pd.DataFrame], 
                          sentiment_data: Optional[Dict[str, pd.DataFrame]] = None) -> Dict[str, Any]:
        """
        Calculate overall AI score from all data sources
        
        Args:
            source_data: Dictionary with source_name -> DataFrame
            sentiment_data: Dictionary with VADER sentiment analysis results
            
        Returns:
            Dictionary with calculated AI scores and metrics
        """
        try:
            results = {
                'overall_ai_score': 0.0,
                'component_scores': {},
                'sentiment_analysis': {},
                'metric_analysis': {},
                'confidence_level': 0.0,
                'data_quality': {},
                'last_updated': datetime.now().isoformat()
            }
            
            total_weighted_score = 0.0
            total_weights = 0.0
            available_sources = []
            
            # Process VADER sentiment sources
            for source in self.vader_sources:
                if source in source_data:
                    df = source_data[source]
                    if not df.empty:
                        score_info = self._calculate_sentiment_score(source, df, sentiment_data)
                        if score_info['score'] is not None:
                            weight = self.source_weights.get(source, 0.1)
                            total_weighted_score += score_info['score'] * weight
                            total_weights += weight
                            available_sources.append(source)
                            results['sentiment_analysis'][source] = score_info
            
            # Process algorithm-based sources
            for source in self.algorithm_sources:
                if source in source_data:
                    df = source_data[source]
                    if not df.empty:
                        score_info = self._calculate_metric_score(source, df)
                        if score_info['score'] is not None:
                            weight = self.source_weights.get(source, 0.1)
                            total_weighted_score += score_info['score'] * weight
                            total_weights += weight
                            available_sources.append(source)
                            results['metric_analysis'][source] = score_info
            
            # Calculate overall score
            if total_weights > 0:
                results['overall_ai_score'] = total_weighted_score / total_weights
                results['confidence_level'] = min(len(available_sources) / 6, 1.0)  # Normalize to 6 sources
                results['available_sources'] = available_sources
                
                # Determine hype level classification
                results['hype_classification'] = self._classify_hype_level(results['overall_ai_score'])
                results['data_quality'] = self._assess_data_quality(source_data, available_sources)
                
                logger.info(f"AI Score calculated: {results['overall_ai_score']:.3f} from {len(available_sources)} sources")
            else:
                results['hype_classification'] = 'insufficient_data'
                logger.warning("No data available for AI score calculation")
            
            return results
            
        except Exception as e:
            logger.error(f"Error calculating AI score: {e}")
            return {
                'overall_ai_score': 0.0,
                'error': str(e),
                'last_updated': datetime.now().isoformat()
            }
    
    def _calculate_sentiment_score(self, source: str, df: pd.DataFrame, 
                                  sentiment_data: Optional[Dict[str, pd.DataFrame]] = None) -> Dict[str, Any]:
        """Calculate sentiment-based score for VADER sources"""
        
        try:
            if sentiment_data and source in sentiment_data:
                sentiment_df = sentiment_data[source]
            else:
                sentiment_df = df  # Use original data if no sentiment analysis
            
            # Find sentiment column
            sentiment_col = None
            confidence_col = None
            
            for col in sentiment_df.columns:
                if 'sentiment_compound' in col:
                    sentiment_col = col
                elif 'sentiment_confidence' in col:
                    confidence_col = col
            
            if sentiment_col is None:
                # Fallback: calculate simple sentiment from text content
                sentiment_col = self._calculate_fallback_sentiment(sentiment_df)
                confidence_col = f'{sentiment_col}_confidence'
            
            if sentiment_col is None:
                return {'score': None, 'message': 'No sentiment data available'}
            
            # Calculate weighted sentiment score
            scores = sentiment_df[sentiment_col].fillna(0)
            confidence_scores = sentiment_df.get(confidence_col, pd.Series([0.5] * len(sentiment_df)))
            
            # Weight by confidence
            weighted_scores = scores * confidence_scores
            valid_scores = weighted_scores.dropna()
            
            if len(valid_scores) == 0:
                return {'score': None, 'message': 'No valid sentiment scores'}
            
            # Normalize to 0-100 scale with bias toward AI relevance
            base_score = valid_scores.mean()
            
            # Add AI-specific boost based on source characteristics
            ai_boost = self._get_ai_sentiment_boost(source, sentiment_df)
            
            # Convert to 0-100 scale and apply boost
            final_score = ((base_score + 1) / 2 * 50) + (ai_boost * 25)  # 0-100 scale
            final_score = max(0, min(100, final_score))
            
            return {
                'score': final_score,
                'raw_sentiment': base_score,
                'sample_count': len(valid_scores),
                'confidence': confidence_scores.mean(),
                'ai_boost': ai_boost,
                'sentiment_distribution': {
                    'positive': (scores > 0.05).sum() / len(scores),
                    'neutral': ((scores >= -0.05) & (scores <= 0.05)).sum() / len(scores),
                    'negative': (scores < -0.05).sum() / len(scores)
                }
            }
            
        except Exception as e:
            logger.error(f"Error calculating sentiment score for {source}: {e}")
            return {'score': None, 'error': str(e)}
    
    def _calculate_metric_score(self, source: str, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate metric-based score for non-VADER sources"""
        
        try:
            if source == 'yahoo_finance':
                return self._calculate_finance_score(df)
            elif source == 'github':
                return self._calculate_github_score(df)
            elif source == 'huggingface':
                return self._calculate_huggingface_score(df)
            elif source == 'arxiv':
                return self._calculate_arxiv_score(df)
            else:
                return {'score': None, 'message': f'Unknown source: {source}'}
                
        except Exception as e:
            logger.error(f"Error calculating metric score for {source}: {e}")
            return {'score': None, 'error': str(e)}
    
    def _calculate_finance_score(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate AI score from Yahoo Finance data"""
        
        # Key metrics for AI hype detection
        price_metrics = []
        volume_metrics = []
        volatility_metrics = []
        
        for _, row in df.iterrows():
            # Price momentum (daily returns)
            if 'DailyReturn' in df.columns and not pd.isna(row.get('DailyReturn', np.nan)):
                daily_return = abs(row['DailyReturn'])  # Use absolute value for hype detection
                price_metrics.append(daily_return * 100)  # Convert to percentage
            
            # Volume analysis
            if 'Volume' in df.columns and not pd.isna(row.get('Volume', np.nan)):
                volume = row['Volume']
                # Normalize volume (higher volume = more activity = potential hype)
                volume_norm = min(volume / 1000000, 10)  # Cap at 10M shares
                volume_metrics.append(volume_norm)
            
            # Volatility (higher volatility = more speculative activity)
            if 'Volatility' in df.columns and not pd.isna(row.get('Volatility', np.nan)):
                volatility = row['Volatility'] * 100  # Convert to percentage
                volatility_metrics.append(volatility)
        
        # Combine metrics
        if not price_metrics and not volume_metrics and not volatility_metrics:
            return {'score': None, 'message': 'No financial metrics available'}
        
        avg_return = np.mean(price_metrics) if price_metrics else 0
        avg_volume = np.mean(volume_metrics) if volume_metrics else 0
        avg_volatility = np.mean(volatility_metrics) if volatility_metrics else 0
        
        # Weight the components
        final_score = (avg_return * 0.4 + avg_volume * 0.3 + avg_volatility * 0.3)
        
        # Normalize to 0-100 scale (hype typically shows elevated activity)
        normalized_score = min(final_score * 10, 100)  # Scale and cap
        
        return {
            'score': normalized_score,
            'components': {
                'return_intensity': avg_return,
                'volume_intensity': avg_volume,
                'volatility': avg_volatility
            },
            'sample_count': len(df)
        }
    
    def _calculate_github_score(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate AI score from GitHub data"""
        
        activity_scores = []
        
        for _, row in df.iterrows():
            # Repository activity indicators
            stars = row.get('stars', 0)
            forks = row.get('forks', 0)
            issues = row.get('open_issues', 0)
            days_since_update = row.get('days_since_update', 365)
            
            # Activity score: combination of engagement and recency
            engagement = stars + (forks * 2) + (issues * 0.5)
            recency_factor = max(0, 1 - days_since_update / 365)  # Recent activity gets higher score
            activity_score = engagement * recency_factor / 1000  # Normalize
            
            activity_scores.append(min(activity_score, 10))  # Cap at 10
        
        if not activity_scores:
            return {'score': None, 'message': 'No GitHub activity data'}
        
        # Average activity and convert to 0-100 scale
        avg_activity = np.mean(activity_scores)
        final_score = avg_activity * 10  # Scale to 0-100
        
        return {
            'score': final_score,
            'components': {
                'avg_activity': avg_activity,
                'total_repos': len(df),
                'activity_distribution': {
                    'high_activity': sum(1 for s in activity_scores if s > 7),
                    'medium_activity': sum(1 for s in activity_scores if 3 <= s <= 7),
                    'low_activity': sum(1 for s in activity_scores if s < 3)
                }
            }
        }
    
    def _calculate_huggingface_score(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate AI score from HuggingFace data"""
        
        popularity_scores = []
        
        for _, row in df.iterrows():
            # Model popularity indicators
            downloads = row.get('downloads', 0)
            likes = row.get('likes', 0)
            ai_keywords = row.get('ai_keyword_count', 0)
            
            # Popularity score: downloads weighted by likes and AI relevance
            popularity = (downloads / 1000) + (likes * 2) + (ai_keywords * 3)
            popularity_scores.append(min(popularity, 50))  # Cap at 50
        
        if not popularity_scores:
            return {'score': None, 'message': 'No HuggingFace popularity data'}
        
        # Average popularity and convert to 0-100 scale
        avg_popularity = np.mean(popularity_scores)
        final_score = min(avg_popularity * 2, 100)  # Scale to 0-100
        
        return {
            'score': final_score,
            'components': {
                'avg_popularity': avg_popularity,
                'total_models': len(df),
                'top_downloads': df['downloads'].nlargest(5).tolist() if 'downloads' in df.columns else []
            }
        }
    
    def _calculate_arxiv_score(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate AI score from arXiv research data"""
        
        research_scores = []
        
        for _, row in df.iterrows():
            # Research activity indicators
            ai_keywords = row.get('ai_keyword_count', 0)
            text_length = row.get('text_length', 0)
            
            # Research score: AI keyword density in research papers
            keyword_density = ai_keywords / max(text_length / 100, 1)  # Keywords per 100 chars
            research_score = keyword_density * 10  # Scale up
            
            research_scores.append(min(research_score, 20))  # Cap at 20
        
        if not research_scores:
            return {'score': None, 'message': 'No arXiv research data'}
        
        # Average research activity and convert to 0-100 scale
        avg_research = np.mean(research_scores)
        final_score = min(avg_research * 5, 100)  # Scale to 0-100
        
        return {
            'score': final_score,
            'components': {
                'avg_research_intensity': avg_research,
                'total_papers': len(df),
                'ai_keyword_density': df['ai_keyword_count'].sum() / len(df) if 'ai_keyword_count' in df.columns else 0
            }
        }
    
    def _get_ai_sentiment_boost(self, source: str, df: pd.DataFrame) -> float:
        """Get AI-specific sentiment boost for different sources"""
        
        boost = 0.0
        
        if 'ai_keyword_count' in df.columns:
            # Boost based on AI keyword frequency
            avg_ai_keywords = df['ai_keyword_count'].mean()
            boost = min(avg_ai_keywords / 10, 1.0)  # Max 1.0 boost
        
        # Source-specific adjustments
        source_boosts = {
            'reddit': 0.1,        # Social media discussions
            'hackernews': 0.15,   # Tech-savvy community
            'google_news': 0.05,  # Mainstream coverage
            'gdelt': 0.05,        # Global coverage
            'semantic_scholar': 0.2  # Academic research (highest boost)
        }
        
        boost += source_boosts.get(source, 0)
        return min(boost, 1.0)  # Cap at 1.0
    
    def _calculate_fallback_sentiment(self, df: pd.DataFrame) -> Optional[str]:
        """Calculate fallback sentiment when VADER is not available"""
        
        text_columns = ['title', 'text_content', 'full_text', 'summary']
        
        for col in text_columns:
            if col in df.columns:
                # Create simple sentiment score
                sentiment_col = f'{col}_simple_sentiment'
                df[sentiment_col] = df[col].fillna('').str.lower().apply(self._simple_sentiment_score)
                return sentiment_col
        
        return None
    
    def _simple_sentiment_score(self, text: str) -> float:
        """Simple rule-based sentiment scoring"""
        if not text:
            return 0.0
        
        positive_words = ['amazing', 'great', 'excellent', 'breakthrough', 'innovative', 'revolutionary']
        negative_words = ['bad', 'terrible', 'concern', 'risk', 'danger', 'replacement']
        
        text_lower = text.lower()
        pos_count = sum(1 for word in positive_words if word in text_lower)
        neg_count = sum(1 for word in negative_words if word in text_lower)
        
        return (pos_count - neg_count) / max(len(text.split()), 1)
    
    def _classify_hype_level(self, ai_score: float) -> str:
        """Classify hype level based on AI score"""
        
        if ai_score >= 80:
            return 'extreme_hype'
        elif ai_score >= 60:
            return 'high_hype'
        elif ai_score >= 40:
            return 'moderate_hype'
        elif ai_score >= 20:
            return 'low_hype'
        else:
            return 'no_hype'
    
    def _assess_data_quality(self, source_data: Dict[str, pd.DataFrame], 
                           available_sources: List[str]) -> Dict[str, Any]:
        """Assess overall data quality"""
        
        quality_metrics = {}
        
        for source in available_sources:
            if source in source_data:
                df = source_data[source]
                quality_metrics[source] = {
                    'record_count': len(df),
                    'completeness': self._calculate_completeness(df),
                    'freshness': self._assess_freshness(df)
                }
        
        # Overall quality score
        if quality_metrics:
            avg_completeness = np.mean([q['completeness'] for q in quality_metrics.values()])
            avg_freshness = np.mean([q['freshness'] for q in quality_metrics.values()])
            
            quality_score = (avg_completeness * 0.6 + avg_freshness * 0.4) * 100
        else:
            quality_score = 0.0
        
        return {
            'overall_quality_score': quality_score,
            'source_quality': quality_metrics,
            'data_availability': len(available_sources)
        }
    
    def _calculate_completeness(self, df: pd.DataFrame) -> float:
        """Calculate data completeness score"""
        if df.empty:
            return 0.0
        
        # Count non-null values in key columns
        key_columns = ['title', 'text_content', 'full_text', 'created_at', 'published_date']
        available_columns = [col for col in key_columns if col in df.columns]
        
        if not available_columns:
            return 0.5  # Default if no key columns
        
        total_cells = len(df) * len(available_columns)
        non_null_cells = df[available_columns].count().sum()
        
        return non_null_cells / total_cells if total_cells > 0 else 0.0
    
    def _assess_freshness(self, df: pd.DataFrame) -> float:
        """Assess data freshness"""
        date_columns = ['created_at', 'published_date', 'date', 'last_modified']
        
        for col in date_columns:
            if col in df.columns:
                try:
                    dates = pd.to_datetime(df[col], errors='coerce')
                    latest_date = dates.max()
                    
                    if pd.isna(latest_date):
                        continue
                    
                    days_old = (datetime.now() - latest_date).days
                    # Freshness score: 1.0 for same day, 0.0 for >30 days old
                    freshness = max(0, 1 - days_old / 30)
                    return freshness
                    
                except Exception:
                    continue
        
        return 0.5  # Default if no valid dates