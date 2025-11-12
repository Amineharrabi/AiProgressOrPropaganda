"""
Hacker News data connector for tech community sentiment
"""

import feedparser
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging
import requests
import time
import re
from .base import BaseDataSource, DataSourceError

logger = logging.getLogger(__name__)

class HackerNewsConnector(BaseDataSource):
    """Hacker News data source connector for tech sentiment"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.feed_url = config.get('feed_url', 'https://hnrss.org/frontpage')
        self.search_url = "https://hn.algolia.com/api/v1/search"
        
    def extract(self, start_date: Optional[datetime] = None, 
                end_date: Optional[datetime] = None,
                **kwargs) -> pd.DataFrame:
        """Extract data from Hacker News"""
        
        if not start_date:
            start_date = datetime.now() - timedelta(days=180)
        if not end_date:
            end_date = datetime.now()
            
        try:
            logger.info(f"Extracting Hacker News data from {start_date.date()} to {end_date.date()}")
            
            all_stories = []
            
            # Get stories using Algolia API
            stories = self._get_stories_algolia(start_date, end_date)
            if stories:
                all_stories.extend(stories)
            
            # Get top stories using RSS
            rss_stories = self._get_rss_stories()
            if rss_stories:
                all_stories.extend(rss_stories)
            
            if not all_stories:
                raise DataSourceError("No Hacker News data retrieved")
            
            # Convert to DataFrame
            df = pd.DataFrame(all_stories)

            # Save RAW snapshot to data lake before derived features
            try:
                self._save_raw_to_datalake(df.copy(), table_name='raw_hackernews')
            except Exception as e:
                logger.warning(f"Could not save raw_hackernews: {e}")
            
            # Add derived features
            df = self._add_derived_features(df)
            
            logger.info(f"Extracted {len(df)} total Hacker News stories")
            return df
            
        except Exception as e:
            # Best-effort: log and return empty DataFrame instead of bubbling fatal error
            logger.error(f"Error in Hacker News extraction: {e}")
            return pd.DataFrame()
    
    def _get_stories_algolia(self, start_date: datetime, end_date: datetime) -> List[Dict]:
        """Get stories using Algolia API"""
        
        stories = []
        
        # Search for AI-related stories
        ai_keywords = ['AI', 'artificial intelligence', 'machine learning', 'GPT', 'neural network']
        
        for keyword in ai_keywords[:3]:  # Limit to first 3 keywords
            try:
                params = {
                    'query': keyword,
                    'tags': 'story',
                    'numericFilters': f'created_at_i>={int(start_date.timestamp())},created_at_i<={int(end_date.timestamp())}',
                    'hitsPerPage': 50
                }
                
                response = requests.get(self.search_url, params=params, timeout=30)
                
                if response.status_code == 200:
                    data = response.json()
                    hits = data.get('hits', [])
                    
                    for hit in hits:
                        # Clean UTF-8 issues in text fields
                        title = hit.get('title', '')
                        url = hit.get('url', '')
                        author = hit.get('author', 'unknown')
                        story_text = hit.get('story_text', '')
                        
                        story = {
                            'id': hit.get('objectID'),
                            'title': self._clean_utf8_string(title) if isinstance(title, (str, bytes)) else title,
                            'url': self._clean_utf8_string(url) if isinstance(url, (str, bytes)) else url,
                            'points': hit.get('points', 0),
                            'num_comments': hit.get('num_comments', 0),
                            'author': self._clean_utf8_string(author) if isinstance(author, (str, bytes)) else author,
                            'created_at': hit.get('created_at', ''),
                            'created_at_i': hit.get('created_at_i', 0),
                            'story_text': self._clean_utf8_string(story_text) if isinstance(story_text, (str, bytes)) else story_text,
                            '_tags': hit.get('_tags', []),
                            'search_keyword': keyword
                        }
                        stories.append(story)
                
                time.sleep(1)  # Rate limiting
                
            except Exception as e:
                logger.warning(f"Error searching with keyword '{keyword}': {e}")
                continue
        
        return stories
    
    def _get_rss_stories(self) -> List[Dict]:
        """Get stories from RSS feed"""
        
        stories = []
        
        try:
            feed = feedparser.parse(self.feed_url)
            
            for entry in feed.entries[:50]:  # Limit to first 50 entries
                story = {
                    'id': entry.get('id', ''),
                    'title': entry.get('title', ''),
                    'url': entry.get('link', ''),
                    'summary': entry.get('summary', ''),
                    'published': entry.get('published', ''),
                    'published_parsed': entry.get('published_parsed', None),
                    'author': entry.get('author', 'unknown'),
                    'tags': [tag.get('term', '') for tag in entry.get('tags', [])]
                }
                stories.append(story)
                
        except Exception as e:
            logger.warning(f"Error parsing RSS feed: {e}")
        
        return stories
    
    
    def _add_derived_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add derived features for analysis"""
        
        # Combine text fields
        df['full_text'] = (
            df['title'].fillna('') + ' ' +
            df.get('summary', pd.Series('', index=df.index)).fillna('') + ' ' +
            df.get('story_text', pd.Series('', index=df.index)).fillna('')
        )
        df['text_length'] = df['full_text'].str.len()
        
        # Calculate engagement score
        df['engagement_score'] = (df.get('points', 0) + df.get('num_comments', 0) * 2) / (df['text_length'] + 1)
        
        # Time-based features
        if 'created_at' in df.columns:
            df['created_date'] = pd.to_datetime(df['created_at'], errors='coerce')
        elif 'published' in df.columns:
            df['created_date'] = pd.to_datetime(df['published'], errors='coerce')
        
        # AI-related keywords detection
        ai_keywords = ['AI', 'artificial intelligence', 'machine learning', 'GPT', 'ChatGPT', 'neural network', 'deep learning']
        df['ai_mentions'] = df['full_text'].str.count('|'.join(ai_keywords), flags=re.IGNORECASE)
        
        # Sentiment indicators
        positive_words = ['amazing', 'great', 'excellent', 'breakthrough', 'innovative']
        negative_words = ['bad', 'terrible', 'failed', 'overhyped', 'disappointing']
        
        df['positive_sentiment'] = df['full_text'].str.count('|'.join(positive_words), flags=re.IGNORECASE)
        df['negative_sentiment'] = df['full_text'].str.count('|'.join(negative_words), flags=re.IGNORECASE)
        df['sentiment_score'] = df['positive_sentiment'] - df['negative_sentiment']
        
        return df
    
    def get_required_columns(self) -> List[str]:
        """Return required columns for Hacker News data"""
        return [
            'id', 'title', 'url', 'points', 'num_comments', 
            'author', 'created_at', 'full_text'
        ]
    
    def get_data_types(self) -> Dict[str, str]:
        """Return data type mapping"""
        return {
            'id': 'string',
            'title': 'string',
            'url': 'string',
            'points': 'numeric',
            'num_comments': 'numeric',
            'author': 'string',
            'created_at': 'string',
            'full_text': 'string'
        }
    
    def get_column_mapping(self) -> Dict[str, str]:
        """Return column mapping to standard format"""
        return {
            'created_at': 'date',
            'points': 'engagement_score',
            'num_comments': 'comment_count',
            'title': 'text_content'
        }