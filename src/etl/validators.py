"""
Data validators for ETL pipeline
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import re

from src.database.connection import DatabaseManager

logger = logging.getLogger(__name__)

class DataValidator:
    """Data validation component for ETL pipeline"""
    
    def __init__(self, db_manager: DatabaseManager = None):
        """
        Initialize data validator
        
        Args:
            db_manager: Database manager instance
        """
        self.db_manager = db_manager or DatabaseManager()
        self.validation_rules = self._setup_validation_rules()
        
    def _setup_validation_rules(self) -> Dict[str, Any]:
        """Setup validation rules for different data types"""
        return {
            'hype_signals': {
                'required_columns': ['signal_id', 'time_id', 'entity_id', 'source_id', 'signal_type', 'metric_name', 'metric_value'],
                'data_types': {
                    'signal_id': 'numeric',
                    'time_id': 'numeric',
                    'entity_id': 'numeric',
                    'source_id': 'numeric',
                    'metric_value': 'numeric'
                },
                'value_ranges': {
                    'signal_id': (0, float('inf')),
                    'time_id': (0, float('inf')),
                    'entity_id': (1, 1000),
                    'source_id': (1, 20),
                    'metric_value': (float('-inf'), float('inf'))
                }
            },
            'indices': {
                'required_columns': ['index_id', 'time_id', 'entity_id', 'hype_index', 'reality_index', 'divergence'],
                'data_types': {
                    'index_id': 'numeric',
                    'time_id': 'numeric',
                    'entity_id': 'numeric',
                    'hype_index': 'numeric',
                    'reality_index': 'numeric',
                    'divergence': 'numeric'
                },
                'value_ranges': {
                    'index_id': (0, float('inf')),
                    'time_id': (0, float('inf')),
                    'entity_id': (1, 1000),
                    'hype_index': (0, 100),
                    'reality_index': (0, 100),
                    'divergence': (-100, 100)
                }
            }
        }
    
    def validate_transformation(self, source_type: str, data: pd.DataFrame) -> Dict[str, Any]:
        """Validate transformed data from a specific source"""
        
        try:
            logger.info(f"Validating transformed data from {source_type}")
            
            validation_result = {
                'is_valid': True,
                'errors': [],
                'warnings': [],
                'metrics': {},
                'source_type': source_type,
                'validation_time': datetime.now()
            }
            
            if data.empty:
                validation_result['errors'].append("Transformed data is empty")
                validation_result['is_valid'] = False
                return validation_result
            
            # Basic data quality checks
            basic_checks = self._run_basic_checks(data)
            validation_result['errors'].extend(basic_checks['errors'])
            validation_result['warnings'].extend(basic_checks['warnings'])
            validation_result['metrics'].update(basic_checks['metrics'])
            
            # Source-specific validation
            if not basic_checks['errors']:  # Only run detailed checks if basic checks pass
                source_checks = self._run_source_specific_checks(source_type, data)
                validation_result['errors'].extend(source_checks['errors'])
                validation_result['warnings'].extend(source_checks['warnings'])
                validation_result['metrics'].update(source_checks['metrics'])
            
            # Set final validation status
            validation_result['is_valid'] = len(validation_result['errors']) == 0
            
            logger.info(f"Validation for {source_type}: {'PASSED' if validation_result['is_valid'] else 'FAILED'}")
            return validation_result
            
        except Exception as e:
            logger.error(f"Error validating {source_type} data: {e}")
            return {
                'is_valid': False,
                'errors': [f"Validation error: {str(e)}"],
                'warnings': [],
                'metrics': {},
                'source_type': source_type,
                'validation_time': datetime.now()
            }
    
    def _run_basic_checks(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Run basic data quality checks"""
        
        results = {
            'errors': [],
            'warnings': [],
            'metrics': {}
        }
        
        # Check for completely empty data
        if data.empty:
            results['errors'].append("Data is completely empty")
            return results
        
        # Check row count
        row_count = len(data)
        if row_count < 10:
            results['warnings'].append(f"Very few records: {row_count}")
        
        results['metrics']['row_count'] = row_count
        results['metrics']['column_count'] = len(data.columns)
        
        # Check for duplicate rows
        duplicate_count = data.duplicated().sum()
        if duplicate_count > 0:
            results['warnings'].append(f"Found {duplicate_count} duplicate rows")
        results['metrics']['duplicate_count'] = duplicate_count
        
        # Check for entirely null columns
        null_columns = []
        for col in data.columns:
            null_percentage = data[col].isnull().sum() / len(data)
            if null_percentage == 1.0:
                null_columns.append(col)
                results['errors'].append(f"Column '{col}' is entirely null")
            elif null_percentage > 0.8:
                results['warnings'].append(f"Column '{col}' is {null_percentage:.1%} null")
        
        # Check memory usage
        memory_mb = data.memory_usage(deep=True).sum() / (1024 * 1024)
        results['metrics']['memory_usage_mb'] = memory_mb
        
        if memory_mb > 100:  # More than 100MB
            results['warnings'].append(f"Large memory usage: {memory_mb:.1f} MB")
        
        return results
    
    def _run_source_specific_checks(self, source_type: str, data: pd.DataFrame) -> Dict[str, Any]:
        """Run source-specific validation checks"""
        
        results = {
            'errors': [],
            'warnings': [],
            'metrics': {}
        }
        
        if source_type == 'yahoo_finance':
            return self._validate_financial_data(data)
        elif source_type == 'reddit':
            return self._validate_social_data(data)
        elif source_type == 'hackernews':
            return self._validate_tech_data(data)
        elif source_type == 'gdelt':
            # Treat "no/zero rows" as non-fatal: already covered by basic checks.
            return self._validate_news_data(data)
        elif source_type == 'arxiv':
            return self._validate_research_data(data)
        elif source_type == 'huggingface':
            # No or few models is acceptable; avoid hard errors.
            return self._validate_model_data(data)
        elif source_type == 'github':
            return self._validate_code_data(data)
        elif source_type == 'google_news':
            return self._validate_news_data(data)
        elif source_type == 'semantic_scholar':
            return self._validate_academic_data(data)
        else:
            return results
    
    def _validate_financial_data(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Validate financial data"""
        
        results = {'errors': [], 'warnings': [], 'metrics': {}}
        
        # Check for required financial columns
        required_cols = ['Close', 'Volume', 'Date']
        missing_cols = [col for col in required_cols if col not in data.columns]
        if missing_cols:
            results['errors'].append(f"Missing required columns: {missing_cols}")
        
        # Validate price data
        if 'Close' in data.columns:
            close_data = data['Close'].dropna()
            if len(close_data) > 0:
                if close_data.min() <= 0:
                    results['errors'].append("Found non-positive stock prices")
                if close_data.max() > 10000:  # Suspiciously high
                    results['warnings'].append("Found unusually high stock prices")
        
        # Validate volume data
        if 'Volume' in data.columns:
            volume_data = data['Volume'].dropna()
            if len(volume_data) > 0:
                if volume_data.min() < 0:
                    results['errors'].append("Found negative volume")
                if volume_data.max() > 1000000000:  # 1B shares
                    results['warnings'].append("Found unusually high volume")
        
        return results
    
    def _validate_social_data(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Validate social media data"""
        
        results = {'errors': [], 'warnings': [], 'metrics': {}}
        
        # Check for required social columns
        required_cols = ['score', 'subreddit']
        missing_cols = [col for col in required_cols if col not in data.columns]
        if missing_cols:
            results['errors'].append(f"Missing required columns: {missing_cols}")
        
        # Validate engagement metrics
        if 'score' in data.columns:
            score_data = data['score'].dropna()
            if len(score_data) > 0:
                if score_data.min() < 0:
                    results['warnings'].append("Found negative scores")
                if score_data.max() > 100000:  # Suspiciously high
                    results['warnings'].append("Found unusually high scores")
        
        # Check for text content
        if 'full_text' in data.columns:
            text_data = data['full_text'].dropna()
            avg_length = text_data.str.len().mean() if len(text_data) > 0 else 0
            if avg_length < 10:
                results['warnings'].append("Very short text content on average")
            elif avg_length > 10000:
                results['warnings'].append("Very long text content on average")
        
        return results
    
    def _validate_tech_data(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Validate tech community data"""
        
        results = {'errors': [], 'warnings': [], 'metrics': {}}
        
        # Check for required tech columns
        if 'points' in data.columns:
            points_data = data['points'].dropna()
            if len(points_data) > 0:
                if points_data.min() < 0:
                    results['errors'].append("Found negative points")
                if points_data.max() > 10000:
                    results['warnings'].append("Found unusually high points")
        # Avoid using list-typed columns as keys or in set/dict operations that cause
        # "unhashable type: 'list'" errors. This function only inspects numeric ranges.
        return results
    
    def _validate_news_data(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Validate news data"""
        
        results = {'errors': [], 'warnings': [], 'metrics': {}}
        
        # Check for news-specific content
        if 'title' in data.columns:
            title_data = data['title'].dropna()
            avg_title_length = title_data.str.len().mean() if len(title_data) > 0 else 0
            if avg_title_length < 20:
                results['warnings'].append("Very short news titles on average")
            elif avg_title_length > 200:
                results['warnings'].append("Very long news titles on average")
        
        # Validate sentiment data if present
        if 'tone' in data.columns:
            tone_data = data['tone'].dropna()
            if len(tone_data) > 0:
                if tone_data.min() < -10 or tone_data.max() > 10:
                    results['warnings'].append("Tone scores outside typical range")
        
        return results
    
    def _validate_research_data(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Validate research data"""
        
        results = {'errors': [], 'warnings': [], 'metrics': {}}
        
        # Check for research-specific content
        if 'title' in data.columns and 'abstract' in data.columns:
            title_data = data['title'].dropna()
            abstract_data = data['abstract'].dropna()
            
            if len(title_data) > 0 and len(abstract_data) > 0:
                avg_abstract_length = abstract_data.str.len().mean()
                if avg_abstract_length < 50:
                    results['warnings'].append("Very short abstracts on average")
                elif avg_abstract_length > 2000:
                    results['warnings'].append("Very long abstracts on average")
        
        return results
    
    def _validate_model_data(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Validate model data"""
        
        results = {'errors': [], 'warnings': [], 'metrics': {}}
        
        # Check for model-specific metrics
        if 'downloads' in data.columns:
            downloads_data = data['downloads'].dropna()
            if len(downloads_data) > 0:
                if downloads_data.min() < 0:
                    results['errors'].append("Found negative downloads")
                if downloads_data.max() > 10000000:  # 10M downloads
                    results['warnings'].append("Found unusually high downloads")
        
        return results
    
    def _validate_code_data(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Validate code repository data"""
        
        results = {'errors': [], 'warnings': [], 'metrics': {}}
        
        # Check for repository metrics
        if 'stars' in data.columns and 'forks' in data.columns:
            stars_data = data['stars'].dropna()
            forks_data = data['forks'].dropna()
            
            if len(stars_data) > 0 and len(forks_data) > 0:
                # Check for reasonable star to fork ratios
                if len(stars_data) == len(forks_data):
                    ratios = (forks_data + 1) / (stars_data + 1)  # Add 1 to avoid division by zero
                    if ratios.max() > 10:
                        results['warnings'].append("Found unusually high fork-to-star ratios")
        
        return results
    
    def _validate_academic_data(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Validate academic data"""
        
        results = {'errors': [], 'warnings': [], 'metrics': {}}
        
        # Check for academic-specific content
        if 'citation_count' in data.columns:
            citations_data = data['citation_count'].dropna()
            if len(citations_data) > 0:
                if citations_data.min() < 0:
                    results['errors'].append("Found negative citation counts")
                if citations_data.max() > 10000:
                    results['warnings'].append("Found unusually high citation counts")
        
        return results
    
    def validate_database_state(self) -> Dict[str, Any]:
        """Validate current database state"""
        
        try:
            logger.info("Validating database state")
            
            validation_result = {
                'is_healthy': True,
                'errors': [],
                'warnings': [],
                'metrics': {},
                'validation_time': datetime.now()
            }
            
            # Check if required tables exist
            required_tables = ['dim_time', 'dim_entity', 'dim_source', 'fact_hype_signals', 'fact_indices']
            existing_tables = []
            
            for table in required_tables:
                if self.db_manager.table_exists(table):
                    existing_tables.append(table)
                else:
                    validation_result['errors'].append(f"Required table missing: {table}")
            
            # Check table contents
            for table in existing_tables:
                try:
                    count_query = f"SELECT COUNT(*) as count FROM {table}"
                    result = self.db_manager.execute_query(count_query)
                    record_count = result['count'].iloc[0] if len(result) > 0 else 0
                    validation_result['metrics'][f'{table}_count'] = record_count
                    
                    if record_count == 0:
                        validation_result['warnings'].append(f"Table {table} is empty")
                    elif table == 'dim_time' and record_count < 365:
                        validation_result['warnings'].append(f"Time dimension has insufficient records: {record_count}")
                    elif table == 'dim_entity' and record_count < 10:
                        validation_result['warnings'].append(f"Entity dimension has insufficient records: {record_count}")
                    
                except Exception as e:
                    validation_result['errors'].append(f"Error checking table {table}: {e}")

            # Compute entity_id distributions for facts
            try:
                # fact_hype_signals distribution
                if self.db_manager.table_exists('fact_hype_signals'):
                    dist_query = """
                    SELECT entity_id, COUNT(*) AS cnt
                    FROM fact_hype_signals
                    GROUP BY entity_id
                    ORDER BY cnt DESC
                    """
                    dist_df = self.db_manager.execute_query(dist_query)
                    distribution = {int(row['entity_id']): int(row['cnt']) for _, row in dist_df.iterrows()} if not dist_df.empty else {}
                    validation_result['metrics']['fact_hype_signals_entity_distribution'] = distribution

                # fact_reality_signals distribution
                if self.db_manager.table_exists('fact_reality_signals'):
                    rdist_query = """
                    SELECT entity_id, COUNT(*) AS cnt
                    FROM fact_reality_signals
                    GROUP BY entity_id
                    ORDER BY cnt DESC
                    """
                    rdist_df = self.db_manager.execute_query(rdist_query)
                    rdistribution = {int(row['entity_id']): int(row['cnt']) for _, row in rdist_df.iterrows()} if not rdist_df.empty else {}
                    validation_result['metrics']['fact_reality_signals_entity_distribution'] = rdistribution

                    # Flag empty reality signals explicitly
                    if validation_result['metrics'].get('fact_reality_signals_count', 0) == 0:
                        validation_result['warnings'].append(
                            "fact_reality_signals is empty; verify reality data ingestion and entity/source mappings"
                        )
            except Exception as e:
                validation_result['warnings'].append(f"Could not compute entity distributions: {e}")
            
            # Check data freshness
            try:
                freshness_query = """
                SELECT MAX(created_timestamp) as last_update 
                FROM fact_hype_signals 
                WHERE created_timestamp IS NOT NULL
                """
                result = self.db_manager.execute_query(freshness_query)
                if len(result) > 0 and 'last_update' in result.columns:
                    last_update = result['last_update'].iloc[0]
                    if last_update is not None:
                        hours_old = (datetime.now() - pd.to_datetime(last_update)).total_seconds() / 3600
                        validation_result['metrics']['data_freshness_hours'] = hours_old
                        
                        if hours_old > 24:
                            validation_result['warnings'].append(f"Data is {hours_old:.1f} hours old")
                    else:
                        validation_result['warnings'].append("No recent data updates found")
            except Exception as e:
                validation_result['warnings'].append(f"Could not check data freshness: {e}")
            
            # Set overall health status
            validation_result['is_healthy'] = len(validation_result['errors']) == 0
            
            logger.info(f"Database validation: {'HEALTHY' if validation_result['is_healthy'] else 'UNHEALTHY'}")
            return validation_result
            
        except Exception as e:
            logger.error(f"Error validating database state: {e}")
            return {
                'is_healthy': False,
                'errors': [f"Database validation error: {str(e)}"],
                'warnings': [],
                'metrics': {},
                'validation_time': datetime.now()
            }
    
    def run_quality_checks(self) -> Dict[str, Any]:
        """Run comprehensive data quality checks"""
        
        try:
            logger.info("Running data quality checks")
            
            quality_result = {
                'is_healthy': True,
                'errors': [],
                'warnings': [],
                'metrics': {},
                'checks_performed': [],
                'validation_time': datetime.now()
            }
            
            # Check data completeness
            completeness_result = self._check_data_completeness()
            # Quality warnings from completeness should not fail pipeline if structural
            # constraints (schema, FKs) are met.
            quality_result['metrics']['completeness'] = completeness_result
            quality_result['checks_performed'].append('completeness')
            
            # Check data consistency
            consistency_result = self._check_data_consistency()
            quality_result['metrics']['consistency'] = consistency_result
            quality_result['checks_performed'].append('consistency')
            
            # Check for anomalies
            anomaly_result = self._check_data_anomalies()
            quality_result['metrics']['anomalies'] = anomaly_result
            quality_result['checks_performed'].append('anomalies')
            
            # Set overall health
            all_issues = (completeness_result.get('issues', []) + 
                         consistency_result.get('issues', []) + 
                         anomaly_result.get('issues', []))
            
            quality_result['issues'] = all_issues
            # Only treat hard 'error' issues as failing health; warnings remain non-fatal.
            quality_result['is_healthy'] = len([i for i in all_issues if i.get('severity') == 'error']) == 0
            
            logger.info(f"Quality checks: {'PASSED' if quality_result['is_healthy'] else 'FAILED'}")
            return quality_result
            
        except Exception as e:
            logger.error(f"Error running quality checks: {e}")
            return {
                'is_healthy': False,
                'errors': [f"Quality check error: {str(e)}"],
                'warnings': [],
                'metrics': {},
                'checks_performed': [],
                'validation_time': datetime.now()
            }
    
    def _check_data_completeness(self) -> Dict[str, Any]:
        """Check data completeness"""
        
        issues = []
        metrics = {}
        
        try:
            # Check completeness of key tables
            tables_to_check = ['fact_hype_signals', 'fact_indices']
            
            for table in tables_to_check:
                if self.db_manager.table_exists(table):
                    # Check for null values in key columns
                    if table == 'fact_hype_signals':
                        null_checks = [
                            ('signal_id', 'Signal ID'),
                            ('time_id', 'Time ID'),
                            ('entity_id', 'Entity ID'),
                            ('metric_value', 'Metric Value')
                        ]
                        
                        for col, name in null_checks:
                            try:
                                query = f"SELECT COUNT(*) as total, SUM(CASE WHEN {col} IS NULL THEN 1 ELSE 0 END) as nulls FROM {table}"
                                result = self.db_manager.execute_query(query)
                                if len(result) > 0:
                                    total = result['total'].iloc[0]
                                    nulls = result['nulls'].iloc[0]
                                    null_percentage = (nulls / total) * 100 if total > 0 else 0
                                    
                                    metrics[f'{table}_{col}_null_percentage'] = null_percentage
                                    
                                    if null_percentage > 10:
                                        issues.append({
                                            'severity': 'error',
                                            'type': 'completeness',
                                            'table': table,
                                            'column': col,
                                            'message': f"{name} has {null_percentage:.1f}% null values"
                                        })
                                    elif null_percentage > 5:
                                        issues.append({
                                            'severity': 'warning',
                                            'type': 'completeness',
                                            'table': table,
                                            'column': col,
                                            'message': f"{name} has {null_percentage:.1f}% null values"
                                        })
                            except Exception as e:
                                issues.append({
                                    'severity': 'warning',
                                    'type': 'completeness',
                                    'table': table,
                                    'column': col,
                                    'message': f"Could not check {name} completeness: {e}"
                                })
        except Exception as e:
            issues.append({
                'severity': 'error',
                'type': 'completeness',
                'message': f"Error checking completeness: {e}"
            })
        
        return {
            'issues': issues,
            'metrics': metrics
        }
    
    def _check_data_consistency(self) -> Dict[str, Any]:
        """Check data consistency"""
        
        issues = []
        metrics = {}
        
        try:
            # Check foreign key consistency
            fk_checks = [
                ('fact_hype_signals', 'time_id', 'dim_time', 'time_id'),
                ('fact_hype_signals', 'entity_id', 'dim_entity', 'entity_id'),
                ('fact_hype_signals', 'source_id', 'dim_source', 'source_id')
            ]
            
            for fact_table, fk_col, ref_table, ref_col in fk_checks:
                try:
                    query = f"""
                    SELECT COUNT(*) as invalid_refs
                    FROM {fact_table} f
                    LEFT JOIN {ref_table} r ON f.{fk_col} = r.{ref_col}
                    WHERE r.{ref_col} IS NULL
                    """
                    result = self.db_manager.execute_query(query)
                    if len(result) > 0:
                        invalid_refs = result['invalid_refs'].iloc[0]
                        metrics[f'{fact_table}_{fk_col}_invalid_refs'] = invalid_refs
                        
                        if invalid_refs > 0:
                            issues.append({
                                'severity': 'error',
                                'type': 'consistency',
                                'table': fact_table,
                                'column': fk_col,
                                'message': f"Found {invalid_refs} invalid foreign key references"
                            })
                except Exception as e:
                    issues.append({
                        'severity': 'warning',
                        'type': 'consistency',
                        'table': fact_table,
                        'column': fk_col,
                        'message': f"Could not check foreign key consistency: {e}"
                    })
        except Exception as e:
            issues.append({
                'severity': 'error',
                'type': 'consistency',
                'message': f"Error checking consistency: {e}"
            })
        
        return {
            'issues': issues,
            'metrics': metrics
        }
    
    def _check_data_anomalies(self) -> Dict[str, Any]:
        """Check for data anomalies"""
        
        issues = []
        metrics = {}
        
        try:
            # Check for outlier values
            anomaly_checks = [
                ('fact_hype_signals', 'metric_value', 'Metric Value'),
                ('fact_indices', 'hype_index', 'Hype Index'),
                ('fact_indices', 'reality_index', 'Reality Index')
            ]
            
            for table, col, name in anomaly_checks:
                if self.db_manager.table_exists(table):
                    try:
                        # Use simple statistical checks
                        query = f"""
                        SELECT 
                            COUNT(*) as total,
                            MIN({col}) as min_val,
                            MAX({col}) as max_val,
                            AVG({col}) as avg_val,
                            STDDEV({col}) as std_val
                        FROM {table} 
                        WHERE {col} IS NOT NULL
                        """
                        result = self.db_manager.execute_query(query)
                        if len(result) > 0:
                            row = result.iloc[0]
                            metrics[f'{table}_{col}_min'] = row['min_val']
                            metrics[f'{table}_{col}_max'] = row['max_val']
                            metrics[f'{table}_{col}_avg'] = row['avg_val']
                            metrics[f'{table}_{col}_std'] = row['std_val']
                            
                            # Check for extreme values (more than 3 standard deviations)
                            if row['std_val'] and row['avg_val'] is not None:
                                # Simple outlier detection based on range
                                value_range = row['max_val'] - row['min_val']
                                if value_range > 0:
                                    relative_range = value_range / abs(row['avg_val']) if row['avg_val'] != 0 else float('inf')
                                    if relative_range > 100:  # Very wide range
                                        issues.append({
                                            'severity': 'warning',
                                            'type': 'anomaly',
                                            'table': table,
                                            'column': col,
                                            'message': f"{name} has very wide value range: {value_range:.2f}"
                                        })
                    except Exception as e:
                        issues.append({
                            'severity': 'warning',
                            'type': 'anomaly',
                            'table': table,
                            'column': col,
                            'message': f"Could not check {name} for anomalies: {e}"
                        })
        except Exception as e:
            issues.append({
                'severity': 'error',
                'type': 'anomaly',
                'message': f"Error checking anomalies: {e}"
            })
        
        return {
            'issues': issues,
            'metrics': metrics
        }
    
    def validate_business_logic(self) -> Dict[str, Any]:
        """Validate business logic constraints"""
        
        try:
            logger.info("Validating business logic")
            
            logic_result = {
                'is_healthy': True,
                'errors': [],
                'warnings': [],
                'metrics': {},
                'validation_time': datetime.now()
            }
            
            # Check AI score reasonableness
            if self.db_manager.table_exists('fact_indices'):
                try:
                    score_query = """
                    SELECT 
                        COUNT(*) as total_indices,
                        AVG(hype_index) as avg_hype,
                        AVG(reality_index) as avg_reality,
                        AVG(divergence) as avg_divergence
                    FROM fact_indices
                    WHERE hype_index IS NOT NULL AND reality_index IS NOT NULL
                    """
                    result = self.db_manager.execute_query(score_query)
                    if len(result) > 0:
                        row = result.iloc[0]
                        logic_result['metrics']['total_indices'] = row['total_indices']
                        logic_result['metrics']['avg_hype_index'] = row['avg_hype']
                        logic_result['metrics']['avg_reality_index'] = row['avg_reality']
                        logic_result['metrics']['avg_divergence'] = row['avg_divergence']
                        
                        # Check for reasonable index ranges
                        if row['avg_hype'] and (row['avg_hype'] < 10 or row['avg_hype'] > 90):
                            logic_result['warnings'].append("Average hype index is outside typical range (10-90)")
                        
                        if row['avg_reality'] and (row['avg_reality'] < 10 or row['avg_reality'] > 90):
                            logic_result['warnings'].append("Average reality index is outside typical range (10-90)")
                        
                        if row['avg_divergence'] and abs(row['avg_divergence']) > 50:
                            logic_result['warnings'].append("Average divergence is very high")
                        
                except Exception as e:
                    logic_result['errors'].append(f"Error validating AI scores: {e}")
            
            # Check data recency
            try:
                recency_query = """
                SELECT 
                    COUNT(*) as total_records,
                    MAX(calculation_timestamp) as last_calculation
                FROM fact_indices
                WHERE calculation_timestamp IS NOT NULL
                """
                result = self.db_manager.execute_query(recency_query)
                if len(result) > 0:
                    row = result.iloc[0]
                    if row['last_calculation'] is not None:
                        days_old = (datetime.now() - pd.to_datetime(row['last_calculation'])).days
                        logic_result['metrics']['days_since_last_calculation'] = days_old
                        
                        if days_old > 7:
                            logic_result['warnings'].append(f"Last index calculation was {days_old} days ago")
                else:
                    logic_result['warnings'].append("No index calculations found")
            except Exception as e:
                logic_result['errors'].append(f"Error checking data recency: {e}")
            
            # Set overall health
            logic_result['is_healthy'] = len(logic_result['errors']) == 0
            
            logger.info(f"Business logic validation: {'PASSED' if logic_result['is_healthy'] else 'FAILED'}")
            return logic_result
            
        except Exception as e:
            logger.error(f"Error validating business logic: {e}")
            return {
                'is_healthy': False,
                'errors': [f"Business logic validation error: {str(e)}"],
                'warnings': [],
                'metrics': {},
                'validation_time': datetime.now()
            }