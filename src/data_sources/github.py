"""
GitHub data connector for AI repository analysis
"""

import requests
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging
import time
import os
import re
from .base import BaseDataSource, DataSourceError
from pathlib import Path


try:
    from dotenv import load_dotenv
    # Find .env file in project root
    env_path = Path(__file__).parent.parent.parent / '.env'
    load_dotenv(dotenv_path=env_path)
    logger = logging.getLogger(__name__)
    logger.info(f"Loaded .env from: {env_path}")
except ImportError:
    logging.warning("python-dotenv not installed. Environment variables must be set manually.")


logger = logging.getLogger(__name__)

class GitHubConnector(BaseDataSource):
    """GitHub data source connector for AI repositories"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.api_url = "https://api.github.com"
        self.search_queries = config.get('search_queries', ['ai language:python', 'machine-learning language:python'])
        self.repos = config.get('repos', [])
        self.token = os.getenv('GITHUB_TOKEN') or config.get('github_token', None)

        if self.token:
            self.session.headers.update({'Authorization': f'token {self.token}'})
            logger.info("GitHub token configured")
        else:
            logger.warning("No GitHub token provided - API rate limits will apply")
    
    def extract(self, start_date: Optional[datetime] = None, 
                end_date: Optional[datetime] = None,
                **kwargs) -> pd.DataFrame:
        """Extract data from GitHub"""
        
        if not start_date:
            start_date = datetime.now() - timedelta(days=180)
        if not end_date:
            end_date = datetime.now()
            
        try:
            logger.info(f"Extracting GitHub data from {start_date.date()} to {end_date.date()}")
            
            all_repos = []
            
            # Search for repositories
            for query in self.search_queries:
                try:
                    repos = self._search_repositories(query, start_date, end_date)
                    if repos:
                        all_repos.extend(repos)
                        logger.debug(f"Retrieved {len(repos)} repositories for query '{query}'")
                    time.sleep(2)  # GitHub rate limit
                    
                except Exception as e:
                    logger.error(f"Error searching query '{query}': {e}")
                    continue

            # Fetch explicit repositories if provided
            if self.repos:
                logger.info(f"Fetching explicit repositories: {len(self.repos)}")
                for full_name in self.repos:
                    try:
                        repo_data = self._fetch_repository(full_name)
                        if repo_data:
                            all_repos.append(repo_data)
                        time.sleep(1)
                    except Exception as e:
                        logger.warning(f"Error fetching repo {full_name}: {e}")
                        continue
            
            if not all_repos:
                # Hybrid mode: log and return empty DataFrame instead of fatal error
                logger.warning("No GitHub repositories retrieved")
                return pd.DataFrame()
            
            # Convert to DataFrame
            df = pd.DataFrame(all_repos)

            # Save RAW snapshot to data lake before derived features
            try:
                self._save_raw_to_datalake(df.copy(), table_name='raw_github')
            except Exception as e:
                logger.warning(f"Could not save raw_github: {e}")
            
            # Add derived features
            df = self._add_derived_features(df)
            
            logger.info(f"Extracted {len(df)} total GitHub repositories")
            return df
            
        except Exception as e:
            # Hybrid mode: best-effort; log and return empty DataFrame
            logger.error(f"Error in GitHub extraction: {e}")
            return pd.DataFrame()
    
    def _search_repositories(self, query: str, start_date: datetime, 
                           end_date: datetime) -> List[Dict]:
        """Search for repositories using GitHub API"""
        
        repos = []
        
        # Format dates for GitHub API
        start_str = start_date.strftime('%Y-%m-%d')
        end_str = end_date.strftime('%Y-%m-%d')
        
        # Build search query
        search_query = f"{query} pushed:{start_str}..{end_str}"
        
        params = {
            'q': search_query,
            'sort': 'updated',
            'order': 'desc',
            'per_page': 100  # Increased limit for more data
        }
        
        try:
            response = requests.get(f"{self.api_url}/search/repositories", 
                                  params=params, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                items = data.get('items', [])
                
                for repo in items:
                    try:
                        repo_data = {
                            'id': repo.get('id'),
                            'name': repo.get('name', ''),
                            'full_name': repo.get('full_name', ''),
                            'description': repo.get('description', ''),
                            'url': repo.get('html_url', ''),
                            'created_at': repo.get('created_at', ''),
                            'updated_at': repo.get('updated_at', ''),
                            'pushed_at': repo.get('pushed_at', ''),
                            'language': repo.get('language', ''),
                            'stars': repo.get('stargazers_count', 0),
                            'forks': repo.get('forks_count', 0),
                            'open_issues': repo.get('open_issues_count', 0),
                            'size': repo.get('size', 0),
                            'license': repo.get('license', {}).get('name', '') if repo.get('license') else '',
                            'default_branch': repo.get('default_branch', ''),
                            'search_query': query
                        }
                        repos.append(repo_data)
                        
                    except Exception as e:
                        logger.warning(f"Error parsing GitHub repository: {e}")
                        continue
                        
        except Exception as e:
            logger.warning(f"Error searching GitHub repositories: {e}")
        
        return repos

    def _fetch_repository(self, full_name: str) -> Optional[Dict]:
        """Fetch a single repository by full name owner/repo."""
        try:
            url = f"{self.api_url}/repos/{full_name}"
            response = self.session.get(url, timeout=30)
            if response.status_code != 200:
                logger.warning(f"GitHub repo fetch failed for {full_name}: {response.status_code}")
                return None
            repo = response.json()
            repo_data = {
                'id': repo.get('id'),
                'name': repo.get('name', ''),
                'full_name': repo.get('full_name', ''),
                'description': repo.get('description', ''),
                'url': repo.get('html_url', ''),
                'created_at': repo.get('created_at', ''),
                'updated_at': repo.get('updated_at', ''),
                'pushed_at': repo.get('pushed_at', ''),
                'language': repo.get('language', ''),
                'stars': repo.get('stargazers_count', 0),
                'forks': repo.get('forks_count', 0),
                'open_issues': repo.get('open_issues_count', 0),
                'size': repo.get('size', 0),
                'license': repo.get('license', {}).get('name', '') if repo.get('license') else '',
                'default_branch': repo.get('default_branch', ''),
                'search_query': f"repo:{full_name}"
            }
            return repo_data
        except Exception as e:
            logger.warning(f"Exception fetching repo {full_name}: {e}")
            return None
    
    def _add_derived_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add derived features for analysis"""
        
        # Combine name, description, and language
        df['full_text'] = df['name'].fillna('') + ' ' + df['description'].fillna('') + ' ' + df['language'].fillna('')
        df['text_length'] = df['full_text'].str.len()
        
        # Parse dates
        df['created_date'] = pd.to_datetime(df['created_at'], errors='coerce')
        df['updated_date'] = pd.to_datetime(df['updated_at'], errors='coerce')
        df['pushed_date'] = pd.to_datetime(df['pushed_at'], errors='coerce')
        
        # Calculate activity metrics (guard against tz / NaT issues via numeric days)
        now = pd.Timestamp.utcnow()
        df['days_since_update'] = (now - df['updated_date']).dt.total_seconds().div(86400).fillna(0)
        df['activity_score'] = (df['stars'] + df['forks'] * 2 + df['open_issues']) / (df['days_since_update'] + 1)
        
        # AI-related analysis
        ai_keywords = ['ai', 'artificial intelligence', 'machine learning', 'deep learning', 'neural', 'gpt', 'bert', 'transformer']
        df['ai_keyword_count'] = 0
        for keyword in ai_keywords:
            df['ai_keyword_count'] += df['full_text'].str.count(keyword, flags=re.IGNORECASE)
        
        # Repository health indicators
        df['health_score'] = (df['stars'] * 0.4 + df['forks'] * 0.3 + (100 - df['open_issues']) * 0.3) / 100
        df['is_popular'] = (df['stars'] > 100).astype(int)
        df['is_recent'] = (df['days_since_update'] < 30).astype(int)
        
        return df
    
    def get_required_columns(self) -> List[str]:
        """Return required columns for GitHub data"""
        return [
            'id', 'name', 'full_name', 'description', 'url', 
            'created_at', 'updated_at', 'language', 'stars', 'forks'
        ]
    
    def get_data_types(self) -> Dict[str, str]:
        """Return data type mapping"""
        return {
            'id': 'numeric',
            'name': 'string',
            'full_name': 'string',
            'description': 'string',
            'url': 'string',
            'created_at': 'string',
            'updated_at': 'string',
            'language': 'string',
            'stars': 'numeric',
            'forks': 'numeric'
        }
    
    def get_column_mapping(self) -> Dict[str, str]:
        """Return column mapping to standard format"""
        return {
            'created_at': 'date',
            'updated_at': 'last_updated',
            'stars': 'engagement_score',
            'forks': 'fork_count',
            'description': 'text_content',
            'language': 'programming_language'
        }