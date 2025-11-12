"""
Reddit data connector for social media sentiment analysis
"""

import requests
import pandas as pd
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging
import time
import os
from pathlib import Path
from .base import BaseDataSource, DataSourceError

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    # Find .env file in project root
    env_path = Path(__file__).parent.parent.parent / '.env'
    load_dotenv(dotenv_path=env_path)
    logger = logging.getLogger(__name__)
    logger.info(f"Loaded .env from: {env_path}")
except ImportError:
    logging.warning("python-dotenv not installed. Environment variables must be set manually.")

try:
    import praw
    PRAW_AVAILABLE = True
except ImportError:
    PRAW_AVAILABLE = False
    logging.warning("PRAW not available. Install with: pip install praw")

logger = logging.getLogger(__name__)

class RedditConnector(BaseDataSource):
    """Reddit data source connector for social sentiment"""

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.subreddits = config.get('subreddits', [
            'ArtificialInteligence', 'MachineLearning', 'technology', 'stocks',
            'deeplearning', 'neuralnetworks', 'ChatGPT', 'OpenAI',
            'NVIDIA', 'googleAI', 'microsoftAI', 'anthropic', 'artificial'
        ])
        self.keywords = config.get('keywords', ['AI', 'artificial intelligence', 'machine learning', 'neural', 'GPU', 'LLM', 'GPT'])

        # API credentials from environment
        self.client_id = os.getenv('REDDIT_CLIENT_ID')
        self.client_secret = os.getenv('REDDIT_CLIENT_SECRET')
        self.user_agent = os.getenv('REDDIT_USER_AGENT', 'AIHypeDetector/1.0')

        # Debug: Log what we found
        logger.info(f"REDDIT_CLIENT_ID found: {bool(self.client_id)}")
        logger.info(f"REDDIT_CLIENT_SECRET found: {bool(self.client_secret)}")
        logger.info(f"REDDIT_USER_AGENT: {self.user_agent}")

        # Initialize PRAW if available and credentials are provided
        self.reddit = None
        if PRAW_AVAILABLE and self.client_id and self.client_secret:
            try:
                self.reddit = praw.Reddit(
                    client_id=self.client_id,
                    client_secret=self.client_secret,
                    user_agent=self.user_agent,
                    ratelimit_seconds=5,  # Wait between requests if we hit rate limit
                    timeout=30
                )
                # Test the connection
                self.reddit.read_only = True
                test_sub = self.reddit.subreddit('test')
                next(test_sub.new(limit=1), None)
                logger.info("✓ Reddit connector initialized with PRAW successfully")
            except Exception as e:
                logger.error(f"✗ Failed to initialize PRAW: {e}")
                logger.error(f"  Client ID length: {len(self.client_id) if self.client_id else 0}")
                logger.error(f"  Client Secret length: {len(self.client_secret) if self.client_secret else 0}")
                self.reddit = None
        else:
            if not PRAW_AVAILABLE:
                logger.warning("✗ PRAW not installed. Run: pip install praw")
            if not self.client_id:
                logger.warning("✗ REDDIT_CLIENT_ID not found in environment")
            if not self.client_secret:
                logger.warning("✗ REDDIT_CLIENT_SECRET not found in environment")

        self.base_url = "https://www.reddit.com"
        
    def extract(self, start_date: Optional[datetime] = None, 
                end_date: Optional[datetime] = None,
                **kwargs) -> pd.DataFrame:
        """Extract data from Reddit"""
        
        if not start_date:
            start_date = datetime.now() - timedelta(days=180)
        if not end_date:
            end_date = datetime.now()
        
        # Check if Reddit API is available
        if not self.reddit:
            logger.warning("Reddit API not configured. Skipping Reddit data extraction.")
            return self._get_empty_dataframe()
            
        try:
            logger.info(f"Extracting Reddit data from {start_date.date()} to {end_date.date()}")
            
            all_posts = []
            
            # Search for posts in each subreddit (both top and recent)
            for subreddit in self.subreddits:
                try:
                    # Fetch both top and new posts
                    top_posts = self._search_praw(subreddit, start_date, end_date, post_type='top', limit=80)
                    new_posts = self._search_praw(subreddit, start_date, end_date, post_type='new', limit=500)
                    
                    # Combine and deduplicate by post ID
                    combined_posts = {post['id']: post for post in top_posts + new_posts}.values()
                    posts = list(combined_posts)

                    if posts:
                        all_posts.extend(posts)
                        logger.info(f"✓ Retrieved {len(posts)} posts from r/{subreddit} (top: {len(top_posts)}, new: {len(new_posts)})")
                    else:
                        logger.debug(f"No posts found in r/{subreddit}")
                    
                    time.sleep(1)  # Rate limiting

                except Exception as e:
                    logger.error(f"✗ Error searching r/{subreddit}: {e}")
                    continue
            
            if not all_posts:
                logger.warning("No Reddit data retrieved from any subreddit")
                return self._get_empty_dataframe()
            
            # Convert to DataFrame
            df = pd.DataFrame(all_posts)

            # Save RAW snapshot to data lake before derived features
            try:
                self._save_raw_to_datalake(df.copy(), table_name='raw_reddit')
            except Exception as e:
                logger.warning(f"Could not save raw_reddit: {e}")
            
            # Add derived features
            df = self._add_derived_features(df)
            
            logger.info(f"✓ Extracted {len(df)} total Reddit posts")
            return df
            
        except Exception as e:
            logger.error(f"✗ Error in Reddit extraction: {e}")
            return self._get_empty_dataframe()
    
    def _get_empty_dataframe(self) -> pd.DataFrame:
        """Return empty DataFrame with correct schema"""
        return pd.DataFrame(columns=[
            'id', 'title', 'selftext', 'author', 'created_utc', 'score',
            'num_comments', 'upvote_ratio', 'subreddit', 'url', 'permalink',
            'is_self', 'over_18', 'full_text', 'text_length', 'has_link',
            'is_question', 'exclamation_count', 'engagement_score'
        ])
    
    def _search_praw(self, subreddit: str, start_date: datetime,
                     end_date: datetime, post_type: str = 'new', 
                     limit: int = 100) -> List[Dict]:
        """Search using PRAW API for both top and new posts"""

        posts = []

        try:
            subreddit_obj = self.reddit.subreddit(subreddit)

            # Select the appropriate iterator based on post_type
            if post_type == 'top':
                post_iterator = subreddit_obj.top(limit=limit, time_filter='all')
            else:  # 'new'
                post_iterator = subreddit_obj.new(limit=limit)

            # Process submissions in the date range
            for submission in post_iterator:
                try:
                    # Convert submission timestamp to datetime
                    created_time = datetime.fromtimestamp(submission.created_utc)

                    # Check if within date range
                    if start_date <= created_time <= end_date:
                        post_data = {
                            'id': submission.id,
                            'title': submission.title,
                            'selftext': submission.selftext,
                            'author': str(submission.author) if submission.author else 'deleted',
                            'created_utc': submission.created_utc,
                            'score': submission.score,
                            'num_comments': submission.num_comments,
                            'upvote_ratio': submission.upvote_ratio,
                            'subreddit': subreddit,
                            'url': submission.url,
                            'permalink': submission.permalink,
                            'is_self': submission.is_self,
                            'over_18': submission.over_18,
                            'post_type': post_type  # Track whether it's top or new
                        }
                        posts.append(post_data)

                except Exception as e:
                    logger.debug(f"Error processing individual post in r/{subreddit}: {e}")
                    continue

        except Exception as e:
            logger.warning(f"Error using PRAW for r/{subreddit} ({post_type}): {e}")

        return posts
    
    def _add_derived_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add derived features for sentiment analysis"""
        
        # Combine title and text for analysis
        df['full_text'] = df['title'].fillna('') + ' ' + df['selftext'].fillna('')
        df['text_length'] = df['full_text'].str.len()
        df['has_link'] = df['url'].str.contains('http', na=False).astype(int)
        df['is_question'] = df['title'].str.contains(r'\?', na=False).astype(int)
        df['exclamation_count'] = df['title'].str.count('!')
        
        # AI keyword mentions for better tracking
        ai_keywords = ['AI', 'artificial intelligence', 'machine learning', 'neural', 'GPU', 'LLM', 'GPT']
        df['ai_mentions'] = df['full_text'].apply(
            lambda text: sum(1 for keyword in ai_keywords if keyword.lower() in text.lower())
        )
        
        # Engagement metrics
        df['engagement_score'] = (df['score'] + df['num_comments'] * 2) / (df['text_length'] + 1)
        df['engagement_rate'] = df['engagement_score'] / (df['score'] + 1)
        
        return df
    
    def get_required_columns(self) -> List[str]:
        """Return required columns for Reddit data"""
        return [
            'id', 'title', 'selftext', 'author', 'created_utc', 'score', 
            'num_comments', 'upvote_ratio', 'subreddit', 'full_text'
        ]
    
    def get_data_types(self) -> Dict[str, str]:
        """Return data type mapping"""
        return {
            'id': 'string',
            'title': 'string',
            'selftext': 'string',
            'author': 'string',
            'created_utc': 'numeric',
            'score': 'numeric',
            'num_comments': 'numeric',
            'upvote_ratio': 'numeric',
            'subreddit': 'string',
            'full_text': 'string'
        }
    
    def get_column_mapping(self) -> Dict[str, str]:
        """Return column mapping to standard format"""
        return {
            'created_utc': 'timestamp',
            'subreddit': 'source_channel',
            'title': 'text_content',
            'score': 'engagement_score',
            'num_comments': 'comment_count'
        }