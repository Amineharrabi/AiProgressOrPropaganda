"""
Data loaders for ETL pipeline
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime
import json

from src.database.connection import DatabaseManager

logger = logging.getLogger(__name__)

class DataLoader:
    """Data loading component for ETL pipeline"""
    
    def __init__(self, db_manager: DatabaseManager):
        """
        Initialize data loader
        
        Args:
            db_manager: Database manager instance
        """
        self.db_manager = db_manager
        self.load_stats = {}
        
    def load_source_data(self, source_type: str, data: pd.DataFrame) -> int:
        """
        Load data from a source into the database (both hype and reality signals)
        
        Args:
            source_type: Type of data source
            data: DataFrame to load
            
        Returns:
            Number of records loaded (hype signals)
        """
        try:
            if data.empty:
                logger.warning(f"No data to load for {source_type}")
                return 0
            
            logger.info(f"Loading {len(data)} records from {source_type}")
            
            # Map source to appropriate database table
            table_name = self._get_table_name(source_type)
            
            # Transform data to match database schema
            db_data = self._transform_for_database(source_type, data)
            
            # Load hype signals
            hype_records_loaded = 0
            if self.db_manager.table_exists(table_name):
                # Append to existing table
                hype_records_loaded = self.db_manager.insert_dataframe(db_data, table_name, mode='append')
            else:
                # Create new table
                hype_records_loaded = self.db_manager.insert_dataframe(db_data, table_name, mode='replace')
            
            # Also load reality signals if this source provides them
            reality_records_loaded = self._load_reality_signals(source_type, data)
            
            # Update statistics
            self.load_stats[source_type] = {
                'records_loaded': hype_records_loaded,
                'reality_records_loaded': reality_records_loaded,
                'load_time': datetime.now(),
                'table_name': table_name,
                'data_quality': self._assess_load_quality(db_data)
            }
            
            logger.info(f"Successfully loaded {hype_records_loaded} hype records and {reality_records_loaded} reality records from {source_type}")
            return hype_records_loaded
            
        except Exception as e:
            logger.error(f"Error loading {source_type} data: {e}")
            raise
    
    def _get_table_name(self, source_type: str) -> str:
        """Get database table name for source type"""
        
        table_mapping = {
            'yahoo_finance': 'fact_hype_signals',
            'reddit': 'fact_hype_signals',
            'hackernews': 'fact_hype_signals',
            'gdelt': 'fact_hype_signals',
            'arxiv': 'fact_hype_signals',
            'huggingface': 'fact_hype_signals',
            'github': 'fact_hype_signals',
            'google_news': 'fact_hype_signals',
            'semantic_scholar': 'fact_hype_signals'
        }
        
        return table_mapping.get(source_type, 'fact_hype_signals')
    
    def _transform_for_database(self, source_type: str, data: pd.DataFrame) -> pd.DataFrame:
        """Transform data to match database schema"""
        
        try:
            # Create a copy to avoid modifying original
            db_data = data.copy()
            
            # Add database-specific columns
            db_data['loading_timestamp'] = datetime.now()
            db_data['source_system'] = source_type
            
            # Map to fact table columns if needed
            if source_type in ['yahoo_finance', 'reddit', 'hackernews', 'gdelt', 'arxiv', 'huggingface', 'github', 'google_news', 'semantic_scholar']:
                return self._map_to_fact_hype_signals(source_type, db_data)
            
            return db_data
            
        except Exception as e:
            logger.error(f"Error transforming {source_type} data for database: {e}")
            raise
    
    def _map_to_fact_hype_signals(self, source_type: str, data: pd.DataFrame) -> pd.DataFrame:
        """Map source data to fact_hype_signals schema.
        Ensures all 16 columns required by schema are present:
        signal_id, time_id, entity_id, source_id, signal_type, metric_name, metric_value,
        metric_unit, raw_text, url, language, confidence_score, data_quality_score,
        created_timestamp, loading_timestamp.
        """

        # Ensure loading_timestamp exists
        if 'loading_timestamp' not in data.columns:
            data = data.copy()
            data['loading_timestamp'] = datetime.now()

        # Yahoo Finance: price signals
        if source_type == 'yahoo_finance' and 'Close' in data.columns:
            start_id = self._get_next_signal_id()
            fact_data = pd.DataFrame({
                'signal_id': range(start_id, start_id + len(data)),
                'time_id': self._map_dates_to_time_id(data.get('Date')),
                'entity_id': data.apply(lambda r: self._resolve_entity_id_from_row(source_type, r), axis=1),
                'source_id': self._get_source_id(source_type),
                'signal_type': 'financial',
                'metric_name': 'stock_price_close',
                'metric_value': data['Close'],
                'metric_unit': 'USD',
                'raw_text': ("Stock price close: " + data['Close'].astype(str)).astype(str),
                'url': None,
                'language': 'en',
                'confidence_score': 0.9,
                'data_quality_score': data.get('data_quality_score', 1.0),
                'created_timestamp': data['loading_timestamp'],
                'loading_timestamp': data['loading_timestamp'],
            })
            return fact_data

        # Reddit: engagement signals
        if source_type == 'reddit' and 'score' in data.columns:
            full_text = (data.get('full_text')
                         if 'full_text' in data.columns
                         else (data.get('title', '') + ' ' + data.get('selftext', '')))
            start_id = self._get_next_signal_id()
            fact_data = pd.DataFrame({
                'signal_id': range(start_id, start_id + len(data)),
                'time_id': self._map_dates_to_time_id(data.get('created_utc')),
                'entity_id': data.apply(lambda r: self._resolve_entity_id_from_row(source_type, r), axis=1),
                'source_id': self._get_source_id(source_type),
                'signal_type': 'social_sentiment',
                'metric_name': 'reddit_score',
                'metric_value': data['score'],
                'metric_unit': 'score',
                'raw_text': full_text.astype(str),
                'url': data.get('url'),
                'language': 'en',
                'confidence_score': 0.8,
                'data_quality_score': data.get('data_quality_score', 1.0),
                'created_timestamp': data['loading_timestamp'],
                'loading_timestamp': data['loading_timestamp'],
            })
            return fact_data

        # Hacker News: points as engagement
        if source_type == 'hackernews' and 'points' in data.columns:
            full_text = data.get('full_text', data.get('title', ''))
            start_id = self._get_next_signal_id()
            fact_data = pd.DataFrame({
                'signal_id': range(start_id, start_id + len(data)),
                'time_id': self._map_dates_to_time_id(data.get('created_at')),
                'entity_id': data.apply(lambda r: self._resolve_entity_id_from_row(source_type, r), axis=1),
                'source_id': self._get_source_id(source_type),
                'signal_type': 'community_engagement',
                'metric_name': 'hn_points',
                'metric_value': data['points'],
                'metric_unit': 'points',
                'raw_text': full_text.astype(str),
                'url': data.get('url'),
                'language': 'en',
                'confidence_score': 0.85,
                'data_quality_score': data.get('data_quality_score', 1.0),
                'created_timestamp': data['loading_timestamp'],
                'loading_timestamp': data['loading_timestamp'],
            })
            return fact_data

        # Fallback/default: pick first numeric metric to fit schema, avoid column mismatch
        return self._create_default_fact_mapping(source_type, data)
    

    def _get_next_index_id(self) -> int:
        """
        Get the next index_id for fact_indices to avoid PK collisions.
        Uses MAX(index_id)+1 when table exists, otherwise starts at 1.
        """
        try:
            if not self.db_manager.table_exists('fact_indices'):
                return 1
            query = "SELECT COALESCE(MAX(index_id), 0) + 1 AS next_id FROM fact_indices"
            result = self.db_manager.execute_query(query)
            if not result.empty:
                return int(result['next_id'].iloc[0])
            return 1
        except Exception as e:
            logger.warning(f"Could not determine next index_id, defaulting to 1: {e}")
            return 1

    def _create_default_fact_mapping(self, source_type: str, data: pd.DataFrame) -> pd.DataFrame:
        """Create default fact table mapping that strictly matches fact_hype_signals schema."""

        if data is None or data.empty:
            return pd.DataFrame(columns=[
                'signal_id', 'time_id', 'entity_id', 'source_id', 'signal_type',
                'metric_name', 'metric_value', 'metric_unit', 'raw_text', 'url',
                'language', 'confidence_score', 'data_quality_score',
                'created_timestamp', 'loading_timestamp'
            ])

        data = data.copy()
        if 'loading_timestamp' not in data.columns:
            data['loading_timestamp'] = datetime.now()

        # Use first numeric column as metric if available
        numeric_columns = data.select_dtypes(include=[np.number]).columns.tolist()
        metric_column = numeric_columns[0] if numeric_columns else None

        if metric_column:
            metric_name = f"{source_type}_{metric_column}"
            metric_values = data[metric_column]
            raw_text_series = data.apply(lambda r: str(r.to_dict()), axis=1)

            start_id = self._get_next_signal_id()
            fact_data = pd.DataFrame({
                'signal_id': range(start_id, start_id + len(data)),
                'time_id': 1,
                'entity_id': data.apply(lambda r: self._resolve_entity_id_from_row(source_type, r), axis=1),
                'source_id': self._get_source_id(source_type),
                'signal_type': source_type,
                'metric_name': metric_name,
                'metric_value': metric_values,
                'metric_unit': 'unit',
                'raw_text': raw_text_series,
                'url': None,
                'language': 'en',
                'confidence_score': 0.7,
                'data_quality_score': data.get('data_quality_score', 1.0),
                'created_timestamp': data['loading_timestamp'],
                'loading_timestamp': data['loading_timestamp'],
            })
        else:
            # No numeric metric: just record presence of data
            start_id = self._get_next_signal_id()
            fact_data = pd.DataFrame({
                'signal_id': [start_id],
                'time_id': [1],
                'entity_id': [self._resolve_entity_id_from_row(source_type, data.iloc[0]) if len(data) > 0 else 1],
                'source_id': [self._get_source_id(source_type)],
                'signal_type': [source_type],
                'metric_name': ['data_presence'],
                'metric_value': [1.0],
                'metric_unit': ['count'],
                'raw_text': ['Data loaded from ' + source_type],
                'url': [None],
                'language': ['en'],
                'confidence_score': [0.5],
                'data_quality_score': [1.0],
                'created_timestamp': [data['loading_timestamp'].iloc[0]],
                'loading_timestamp': [data['loading_timestamp'].iloc[0]],
            })

        # Ensure column order and completeness to avoid BinderError
        expected_cols = [
            'signal_id', 'time_id', 'entity_id', 'source_id', 'signal_type',
            'metric_name', 'metric_value', 'metric_unit', 'raw_text', 'url',
            'language', 'confidence_score', 'data_quality_score',
            'created_timestamp', 'loading_timestamp'
        ]
        fact_data = fact_data[expected_cols]

        return fact_data

    def _resolve_entity_id_from_row(self, source_type: str, row: pd.Series) -> int:
        """
        Resolve entity_id based on row content and source type, consistent with dim_entity in init_db:
        1=Artificial Intelligence (general), 2=NVDA, 3=GOOGL, 4=MSFT, 5=ChatGPT/OpenAI.
        """
        try:
            if source_type == 'yahoo_finance':
                ticker = str(row.get('Ticker') or row.get('ticker') or '').upper()
                return self._map_ticker_to_entity_id(ticker) or 1

            # Text-based sources: look for explicit mentions
            text_fields = [
                str(row.get('full_text', '')),
                str(row.get('title', '')),
                str(row.get('summary', '')),
                str(row.get('description', '')),
                str(row.get('name', '')),
            ]
            blob = ' '.join([t for t in text_fields if t])
            entity_id = self._resolve_entity_id_for_text(blob)
            return entity_id
        except Exception as e:
            logger.debug(f"Entity resolution fallback to 1 due to error: {e}")
            return 1

    def _map_ticker_to_entity_id(self, ticker: str) -> Optional[int]:
        mapping = {
            'NVDA': 2,
            'GOOGL': 3,
            'MSFT': 4,
            'META': 6,
            'FB': 6,
            'AAPL': 7,
            'AMZN': 8,
            'TSLA': 9,
            'IBM': 13,
            'ORCL': 14,
            'SNOW': 15,
            'AMD': 16,
            'INTC': 17,
            'AVGO': 18,
            'TSM': 19,
            'ASML': 20,
            'QCOM': 21,
            'ARM': 22,
            'MU': 23,
            'SMCI': 24,
            'SAP': 25,
            'NOW': 26,
            'CRM': 27,
            'ADBE': 28,
            'PLTR': 36,
            'BIDU': 37,
            'AI': 38,
        }
        return mapping.get(ticker)

    def _resolve_entity_id_for_text(self, text: str) -> int:
        """
        Very light heuristic mapping; extend as needed.
        """
        t = text.lower()
        if any(k in t for k in ['chatgpt', 'openai', 'gpt-4', 'gpt4']):
            return 5
        if any(k in t for k in ['nvidia', 'cuda', 'h100', 'a100']):
            return 2
        if any(k in t for k in ['google', 'deepmind', 'alphabet']):
            return 3
        if any(k in t for k in ['microsoft', 'azure']):
            return 4
        if any(k in t for k in ['meta', 'facebook', 'llama']):
            return 6
        if 'apple' in t:
            return 7
        if 'amazon' in t or 'aws' in t:
            return 8
        if 'tesla' in t or 'autopilot' in t or 'full self driving' in t:
            return 9
        if 'anthropic' in t or 'claude' in t:
            return 10
        if 'stability ai' in t or 'stable diffusion' in t:
            return 11
        if 'hugging face' in t:
            return 12
        if 'ibm' in t or 'watson' in t or 'watsonx' in t:
            return 13
        if 'oracle' in t:
            return 14
        if 'snowflake' in t or 'snowflake inc' in t:
            return 15
        if 'amd' in t or 'ryzen' in t or 'instinct' in t:
            return 16
        if 'intel' in t or 'gaudi' in t:
            return 17
        if 'broadcom' in t or 'avgo' in t:
            return 18
        if 'tsmc' in t or 'tsm' in t or 'foundry' in t:
            return 19
        if 'asml' in t or 'euv' in t:
            return 20
        if 'qualcomm' in t or 'snapdragon' in t or 'qcom' in t:
            return 21
        if 'arm' in t and 'arm ' in f' {t} ':
            return 22
        if 'micron' in t or 'hbm' in t:
            return 23
        if 'super micro' in t or 'smci' in t:
            return 24
        if 'sap' in t:
            return 25
        if 'servicenow' in t or 'now platform' in t:
            return 26
        if 'salesforce' in t or 'einstein' in t or 'crm' in t:
            return 27
        if 'adobe' in t or 'firefly' in t:
            return 28
        if 'databricks' in t or 'lakehouse' in t:
            return 29
        if 'pytorch' in t:
            return 30
        if 'tensorflow' in t or 'tf ' in f' {t} ':
            return 31
        if any(k in t for k in ['llm', 'large language model', 'transformer model']):
            return 32
        if any(k in t for k in ['genai', 'generative ai', 'diffusion']):
            return 33
        if any(k in t for k in ['computer vision', 'image classification', 'object detection']):
            return 34
        if any(k in t for k in ['reinforcement learning', 'rl agent', 'policy gradient']):
            return 35
        if 'palantir' in t:
            return 36
        if 'baidu' in t or 'ernie' in t:
            return 37
        if 'c3.ai' in t or 'c3ai' in t:
            return 38
        # Default to general AI entity
        return 1
    
    def _get_source_id(self, source_type: str) -> int:
        """Get source ID for database mapping.

        NOTE: Must stay consistent with dim_source contents in init_db.
        """
        source_mapping = {
            'yahoo_finance': 1,
            'reddit': 2,
            'hackernews': 3,
            'gdelt': 4,
            'arxiv': 5,
            'huggingface': 6,
            'github': 7,
            'google_news': 8,
            'semantic_scholar': 9,
        }
        return source_mapping.get(source_type, 1)
    
    def _map_dates_to_time_id(self, dates: pd.Series) -> pd.Series:
        """Map dates to time_id (simplified mapping)"""
        
        if dates is None or (hasattr(dates, 'empty') and dates.empty):
            return pd.Series([1])
        
        try:
            # Convert to datetime if not already, handling timezone issues
            dates = pd.to_datetime(dates, errors='coerce', utc=False)
            
            # Remove timezone if present to avoid tz-naive/tz-aware issues
            if dates.dt.tz is not None:
                dates = dates.dt.tz_localize(None)
            
            # Create time_id based on days since epoch (simplified)
            epoch = pd.Timestamp('2020-01-01', tz=None)
            time_ids = ((dates - epoch).dt.days + 1).fillna(1).astype(int)
            return time_ids
            
        except Exception as e:
            logger.warning(f"Error mapping dates to time_id: {e}")
            if hasattr(dates, '__len__'):
                return pd.Series([1] * len(dates))
            return pd.Series([1])
    
    def _get_next_signal_id(self) -> int:
        """
        Get the next starting signal_id for fact_hype_signals to avoid PK collisions.
        Uses MAX(signal_id)+1 when table exists, otherwise starts at 1.
        """
        try:
            if not self.db_manager.table_exists('fact_hype_signals'):
                return 1
            query = "SELECT COALESCE(MAX(signal_id), 0) + 1 AS next_id FROM fact_hype_signals"
            result = self.db_manager.execute_query(query)
            if not result.empty:
                return int(result['next_id'].iloc[0])
            return 1
        except Exception as e:
            logger.warning(f"Could not determine next signal_id, defaulting to 1: {e}")
            return 1

    def _assess_load_quality(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Assess data quality for loaded data"""
        
        return {
            'record_count': len(data),
            'null_percentage': (data.isnull().sum().sum() / (len(data) * len(data.columns))) * 100,
            'memory_usage_mb': data.memory_usage(deep=True).sum() / (1024 * 1024),
            'columns': list(data.columns),
            'data_types': data.dtypes.to_dict()
        }
    
    def _load_reality_signals(self, source_type: str, data: pd.DataFrame) -> int:
        """
        Load reality signals from appropriate sources
        
        Args:
            source_type: Type of data source
            data: Original source data
            
        Returns:
            Number of reality signals loaded
        """
        try:
            # Check if this source provides reality signals
            reality_data = self._map_to_fact_reality_signals(source_type, data)
            
            if reality_data.empty:
                return 0
            
            # Load to fact_reality_signals
            table_name = 'fact_reality_signals'
            if self.db_manager.table_exists(table_name):
                records_loaded = self.db_manager.insert_dataframe(reality_data, table_name, mode='append')
            else:
                records_loaded = self.db_manager.insert_dataframe(reality_data, table_name, mode='replace')
            
            logger.info(f"Loaded {records_loaded} reality signals from {source_type}")
            return records_loaded
            
        except Exception as e:
            logger.warning(f"Error loading reality signals from {source_type}: {e}")
            return 0
    
    def _map_to_fact_reality_signals(self, source_type: str, data: pd.DataFrame) -> pd.DataFrame:
        """
        Map source data to fact_reality_signals schema.
        Reality signals are actual performance metrics, not hype/sentiment.
        
        Required columns: reality_signal_id, time_id, entity_id, metric_name, 
        metric_value, metric_unit, provenance, confidence_score, data_quality_score, created_timestamp
        """
        try:
            reality_signals = []
            
            # Yahoo Finance: Financial performance metrics (reality)
            if source_type == 'yahoo_finance':
                if 'Close' in data.columns and 'Date' in data.columns and not data['Close'].empty and not data['Date'].empty:
                    start_id = self._get_next_reality_signal_id()
                    dates = data.get('Date')
                    time_ids = self._map_dates_to_time_id(dates)
                    
                    # Ensure time_ids is a Series with proper indexing
                    if not isinstance(time_ids, pd.Series):
                        time_ids = pd.Series(time_ids)
                    if len(time_ids) != len(data):
                        time_ids = pd.Series([1] * len(data))
                    
                    # Reset index to ensure alignment
                    time_ids = time_ids.reset_index(drop=True)
                    data_reset = data.reset_index(drop=True)
                    
                    for idx, row in data_reset.iterrows():
                        # Safe time_id access using positional index
                        try:
                            if idx < len(time_ids):
                                time_id_val = int(time_ids.iloc[idx])
                            else:
                                time_id_val = 1
                        except (IndexError, KeyError, TypeError):
                            time_id_val = 1
                        
                        # Stock price as financial performance metric
                        if pd.notna(row.get('Close')):
                            reality_signals.append({
                                'reality_signal_id': start_id + len(reality_signals),
                                'time_id': time_id_val,
                                'entity_id': self._resolve_entity_id_from_row(source_type, row),
                                'metric_name': 'stock_price_close',
                                'metric_value': float(row['Close']),
                                'metric_unit': 'USD',
                                'provenance': 'yahoo_finance',
                                'confidence_score': 0.95,
                                'data_quality_score': 1.0,
                                'created_timestamp': datetime.now()
                            })
                        
                        # Volume as market activity metric
                        if pd.notna(row.get('Volume')):
                            reality_signals.append({
                                'reality_signal_id': start_id + len(reality_signals),
                                'time_id': time_id_val,
                                'entity_id': self._resolve_entity_id_from_row(source_type, row),
                                'metric_name': 'trading_volume',
                                'metric_value': float(row['Volume']),
                                'metric_unit': 'shares',
                                'provenance': 'yahoo_finance',
                                'confidence_score': 0.95,
                                'data_quality_score': 1.0,
                                'created_timestamp': datetime.now()
                            })
            
            # HuggingFace: Model downloads and adoption (reality)
            elif source_type == 'huggingface':
                has_downloads = 'downloads' in data.columns
                has_likes = 'likes' in data.columns
                if (has_downloads and not data['downloads'].empty) or (has_likes and not data['likes'].empty):
                    start_id = self._get_next_reality_signal_id()
                    dates = data.get('created_at') or data.get('date') or pd.Series([datetime.now()] * len(data))
                    time_ids = self._map_dates_to_time_id(dates)
                    
                    # Ensure time_ids is a Series with proper indexing
                    if not isinstance(time_ids, pd.Series):
                        time_ids = pd.Series(time_ids)
                    if len(time_ids) != len(data):
                        time_ids = pd.Series([1] * len(data))
                    
                    # Reset index to ensure alignment
                    time_ids = time_ids.reset_index(drop=True)
                    data_reset = data.reset_index(drop=True)
                    
                    for idx, row in data_reset.iterrows():
                        # Safe time_id access using positional index
                        try:
                            if idx < len(time_ids):
                                time_id_val = int(time_ids.iloc[idx])
                            else:
                                time_id_val = 1
                        except (IndexError, KeyError, TypeError):
                            time_id_val = 1
                        
                        if has_downloads and pd.notna(row.get('downloads')):
                            reality_signals.append({
                                'reality_signal_id': start_id + len(reality_signals),
                                'time_id': time_id_val,
                                'entity_id': self._resolve_entity_id_from_row(source_type, row),
                                'metric_name': 'model_downloads',
                                'metric_value': float(row['downloads']),
                                'metric_unit': 'count',
                                'provenance': 'huggingface',
                                'confidence_score': 0.85,
                                'data_quality_score': 0.9,
                                'created_timestamp': datetime.now()
                            })
                        
                        if has_likes and pd.notna(row.get('likes')):
                            reality_signals.append({
                                'reality_signal_id': start_id + len(reality_signals),
                                'time_id': time_id_val,
                                'entity_id': self._resolve_entity_id_from_row(source_type, row),
                                'metric_name': 'model_likes',
                                'metric_value': float(row['likes']),
                                'metric_unit': 'count',
                                'provenance': 'huggingface',
                                'confidence_score': 0.80,
                                'data_quality_score': 0.85,
                                'created_timestamp': datetime.now()
                            })
            
            # GitHub: Repository activity (reality - actual adoption)
            elif source_type == 'github':
                has_stars = 'stars' in data.columns
                has_forks = 'forks' in data.columns
                if has_stars or has_forks:
                    start_id = self._get_next_reality_signal_id()
                    # Try multiple date column names
                    dates = (data.get('pushed_date') or data.get('updated_date') or 
                            data.get('created_at') or data.get('updated_at') or 
                            pd.Series([datetime.now()] * len(data)))
                    time_ids = self._map_dates_to_time_id(dates)
                    
                    # Ensure time_ids is a Series with proper indexing
                    if not isinstance(time_ids, pd.Series):
                        time_ids = pd.Series(time_ids)
                    if len(time_ids) != len(data):
                        time_ids = pd.Series([1] * len(data))
                    
                    # Reset index to ensure alignment
                    time_ids = time_ids.reset_index(drop=True)
                    data_reset = data.reset_index(drop=True)
                    
                    for idx, row in data_reset.iterrows():
                        # Safe time_id access using positional index
                        try:
                            if idx < len(time_ids):
                                time_id_val = int(time_ids.iloc[idx])
                            else:
                                time_id_val = 1
                        except (IndexError, KeyError, TypeError):
                            time_id_val = 1
                        
                        # Stars as adoption metric
                        if has_stars and pd.notna(row.get('stars')):
                            try:
                                reality_signals.append({
                                    'reality_signal_id': start_id + len(reality_signals),
                                    'time_id': time_id_val,
                                    'entity_id': self._resolve_entity_id_from_row(source_type, row),
                                    'metric_name': 'github_stars',
                                    'metric_value': float(row['stars']),
                                    'metric_unit': 'count',
                                    'provenance': 'github',
                                    'confidence_score': 0.90,
                                    'data_quality_score': 0.95,
                                    'created_timestamp': datetime.now()
                                })
                            except (ValueError, TypeError) as e:
                                logger.debug(f"Skipping invalid stars value: {e}")
                        
                        # Forks as adoption metric
                        if has_forks and pd.notna(row.get('forks')):
                            try:
                                reality_signals.append({
                                    'reality_signal_id': start_id + len(reality_signals),
                                    'time_id': time_id_val,
                                    'entity_id': self._resolve_entity_id_from_row(source_type, row),
                                    'metric_name': 'github_forks',
                                    'metric_value': float(row['forks']),
                                    'metric_unit': 'count',
                                    'provenance': 'github',
                                    'confidence_score': 0.90,
                                    'data_quality_score': 0.95,
                                    'created_timestamp': datetime.now()
                                })
                            except (ValueError, TypeError) as e:
                                logger.debug(f"Skipping invalid forks value: {e}")
            
            # Semantic Scholar: Citations as technical validation (reality)
            elif source_type == 'semantic_scholar':
                if 'citation_count' in data.columns and not data['citation_count'].empty:
                    start_id = self._get_next_reality_signal_id()
                    # Try multiple date column names for Semantic Scholar
                    dates = (data.get('publication_date_parsed') or data.get('publication_date') or 
                            data.get('published_date') or data.get('date') or 
                            pd.Series([datetime.now()] * len(data)))
                    time_ids = self._map_dates_to_time_id(dates)
                    
                    # Ensure time_ids is a Series with proper indexing
                    if not isinstance(time_ids, pd.Series):
                        time_ids = pd.Series(time_ids)
                    if len(time_ids) != len(data):
                        time_ids = pd.Series([1] * len(data))
                    
                    # Reset index to ensure alignment
                    time_ids = time_ids.reset_index(drop=True)
                    data_reset = data.reset_index(drop=True)
                    
                    for idx, row in data_reset.iterrows():
                        # Safe time_id access using positional index
                        try:
                            if idx < len(time_ids):
                                time_id_val = int(time_ids.iloc[idx])
                            else:
                                time_id_val = 1
                        except (IndexError, KeyError, TypeError):
                            time_id_val = 1
                        
                        # Citations as validation metric
                        citation_val = row.get('citation_count')
                        if pd.notna(citation_val):
                            try:
                                reality_signals.append({
                                    'reality_signal_id': start_id + len(reality_signals),
                                    'time_id': time_id_val,
                                    'entity_id': self._resolve_entity_id_from_row(source_type, row),
                                    'metric_name': 'citation_count',
                                    'metric_value': float(citation_val),
                                    'metric_unit': 'count',
                                    'provenance': 'semantic_scholar',
                                    'confidence_score': 0.85,
                                    'data_quality_score': 0.9,
                                    'created_timestamp': datetime.now()
                                })
                            except (ValueError, TypeError) as e:
                                logger.debug(f"Skipping invalid citation_count value: {e}")
            
            # arXiv: Note - arXiv doesn't have citation_count, so we skip it for reality signals
            # arXiv papers are primarily used for hype signals (research activity)
            elif source_type == 'arxiv':
                # arXiv doesn't provide citation data, so we don't extract reality signals from it
                # Research papers from arXiv are better suited for hype signals (research activity)
                pass
            
            if reality_signals:
                return pd.DataFrame(reality_signals)
            else:
                return pd.DataFrame()
                
        except Exception as e:
            logger.error(f"Error mapping {source_type} to reality signals: {e}")
            return pd.DataFrame()
    
    def _get_next_reality_signal_id(self) -> int:
        """
        Get the next starting reality_signal_id for fact_reality_signals to avoid PK collisions.
        """
        try:
            if not self.db_manager.table_exists('fact_reality_signals'):
                return 1
            query = "SELECT COALESCE(MAX(reality_signal_id), 0) + 1 AS next_id FROM fact_reality_signals"
            result = self.db_manager.execute_query(query)
            if not result.empty:
                return int(result['next_id'].iloc[0])
            return 1
        except Exception as e:
            logger.warning(f"Error getting next reality_signal_id: {e}")
            return 1
    
    def load_ai_score_results(self, score_results: Dict[str, Any]) -> int:
        """
        Load AI score results to database
        
        Args:
            score_results: AI scoring results
            
        Returns:
            1 if successful, 0 otherwise
        """
        try:
            logger.info("Loading AI score results")
            
            # Get next available index_id
            next_index_id = self._get_next_index_id()
            
            # Create fact_indices record
            index_data = {
                'index_id': next_index_id,  # Use generated ID instead of hardcoded 1
                'time_id': 1,
                'entity_id': 1,  # AI entity
                'hype_index': score_results.get('overall_ai_score', 0.0),
                'reality_index': 50.0,  # Default - would be calculated
                'divergence': score_results.get('overall_ai_score', 0.0) - 50.0,
                'confidence_score': score_results.get('confidence_level', 0.0),
                'calculation_method': 'weighted_average',
                'data_points_used': score_results.get('source_data_count', 0),
                'calculation_timestamp': datetime.now(),
                'alert_level': score_results.get('hype_classification', 'normal')
            }
            
            # Create DataFrame
            index_df = pd.DataFrame([index_data])
            
            # Load to fact_indices table
            if self.db_manager.table_exists('fact_indices'):
                records_loaded = self.db_manager.insert_dataframe(index_df, 'fact_indices', mode='append')
            else:
                records_loaded = self.db_manager.insert_dataframe(index_df, 'fact_indices', mode='replace')
            
            logger.info(f"AI score results loaded successfully with index_id={next_index_id}")
            return records_loaded
            
        except Exception as e:
            logger.error(f"Error loading AI score results: {e}")
            return 0
    def get_load_statistics(self) -> Dict[str, Any]:
        """Get loading statistics"""
        
        return {
            'total_sources_loaded': len(self.load_stats),
            'total_records_loaded': sum(stats.get('records_loaded', 0) for stats in self.load_stats.values()),
            'total_reality_records_loaded': sum(stats.get('reality_records_loaded', 0) for stats in self.load_stats.values()),
            'load_details': self.load_stats,
            'last_load_time': max([stats.get('load_time', datetime.min) for stats in self.load_stats.values()], default=datetime.min)
        }
    
    def cleanup(self):
        """Cleanup data loader resources"""
        self.load_stats.clear()
        logger.info("Data loader cleaned up")