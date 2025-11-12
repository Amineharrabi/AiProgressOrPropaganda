"""
ETL Pipeline for AI Hype Detection System
This module can be executed as a script to run the full ETL pipeline.
"""

import logging
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import time
import json

from .extractors import DataExtractor
from .transformers import DataTransformer
from .loaders import DataLoader
from .validators import DataValidator

from ..data_sources.registry import get_registry
from ..ml.sentiment import VADERSentimentAnalyzer
from ..indices.ai_scoring import AIScoringSystem
from ..database.connection import DatabaseManager

logger = logging.getLogger(__name__)

class ETLPipeline:
    """Main ETL pipeline for AI Hype Detection"""
    
    def __init__(self, config_path: str = "config/config.yaml", db_manager: Optional[DatabaseManager] = None):
        """
        Initialize the ETL pipeline
        
        Args:
            config_path: Path to configuration file
            db_manager: Database manager instance
        """
        self.config_path = config_path
        self.db_manager = db_manager or DatabaseManager()
        self.registry = get_registry()
        
        # Initialize pipeline components
        self.extractor = DataExtractor(self.registry)
        self.transformer = DataTransformer()
        self.loader = DataLoader(self.db_manager)
        self.validator = DataValidator()
        # Scheduler is imported lazily in schedule_pipeline to avoid circular imports
        self.scheduler = None
        
        # Initialize ML components
        self.sentiment_analyzer = VADERSentimentAnalyzer()
        # SentimentAggregator is not defined in sentiment module; aggregation is handled within the pipeline.
        self.ai_scorer = AIScoringSystem()
        
        # Pipeline state
        self.last_run = None
        self.run_history = []
        self.current_status = 'idle'
        
        logger.info("ETL Pipeline initialized")
    
    def run_full_pipeline(self, start_date: Optional[datetime] = None, 
                         end_date: Optional[datetime] = None,
                         sources: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Run the complete ETL pipeline
        
        Args:
            start_date: Start date for data extraction
            end_date: End date for data extraction
            sources: List of sources to process (None for all)
            
        Returns:
            Dictionary with pipeline results
        """
        try:
            self.current_status = 'running'
            pipeline_start = datetime.now()
            logger.info(f"Starting full ETL pipeline at {pipeline_start}")
            
            # Phase 0: Ensure schema and dimensions are initialized
            try:
                logger.info("Phase 0: Ensuring schema and dimensions")
                _ = self.db_manager.initialize_schema()
            except Exception as e:
                logger.warning(f"Could not (re)initialize schema/dimensions: {e}")

            # Set default dates if not provided
            if not start_date:
                start_date = datetime.now() - timedelta(days=180)
            if not end_date:
                end_date = datetime.now()
            
            # Initialize results
            results = {
                'pipeline_id': f"etl_{pipeline_start.strftime('%Y%m%d_%H%M%S')}",
                'start_time': pipeline_start.isoformat(),
                'status': 'running',
                'phases': {},
                'errors': [],
                'summary': {}
            }
            
            # Phase 1: Data Extraction
            logger.info("Phase 1: Data Extraction")
            extraction_results = self._run_extraction_phase(start_date, end_date, sources)
            results['phases']['extraction'] = extraction_results
            
            if extraction_results['status'] == 'failed':
                results['status'] = 'failed'
                results['errors'].extend(extraction_results.get('errors', []))
                return results
            
            # Phase 2: Data Transformation
            logger.info("Phase 2: Data Transformation")
            transformation_results = self._run_transformation_phase(extraction_results['data'])
            results['phases']['transformation'] = transformation_results
            
            if transformation_results['status'] == 'failed':
                results['status'] = 'failed'
                results['errors'].extend(transformation_results.get('errors', []))
                return results
            
            # Phase 3: Sentiment Analysis
            logger.info("Phase 3: Sentiment Analysis")
            sentiment_results = self._run_sentiment_phase(transformation_results['data'])
            results['phases']['sentiment'] = sentiment_results
            
            if sentiment_results['status'] == 'failed':
                results['status'] = 'failed'
                results['errors'].extend(sentiment_results.get('errors', []))
                return results
            
            # Phase 4: AI Scoring
            logger.info("Phase 4: AI Scoring")
            scoring_results = self._run_scoring_phase(transformation_results['data'], sentiment_results['data'])
            results['phases']['scoring'] = scoring_results
            
            if scoring_results['status'] == 'failed':
                results['status'] = 'failed'
                results['errors'].extend(scoring_results.get('errors', []))
                return results
            
            # Phase 5: Data Loading
            logger.info("Phase 5: Data Loading")
            loading_results = self._run_loading_phase(scoring_results)
            results['phases']['loading'] = loading_results
            
            if loading_results['status'] == 'failed':
                results['status'] = 'failed'
                results['errors'].extend(loading_results.get('errors', []))
                return results
            
            # Phase 6: Validation
            logger.info("Phase 6: Data Validation")
            validation_results = self._run_validation_phase()
            results['phases']['validation'] = validation_results
            
            # Calculate summary statistics
            results['summary'] = self._calculate_pipeline_summary(results['phases'])
            results['end_time'] = datetime.now().isoformat()
            results['duration_seconds'] = (datetime.now() - pipeline_start).total_seconds()
            results['status'] = 'completed'
            
            # Update pipeline state
            self.last_run = pipeline_start
            self.run_history.append(results)
            self.current_status = 'completed'
            
            logger.info(f"ETL pipeline completed successfully in {results['duration_seconds']:.2f} seconds")
            return results
            
        except Exception as e:
            logger.error(f"ETL pipeline failed: {e}")
            results = {
                'pipeline_id': f"etl_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                'status': 'failed',
                'error': str(e),
                'end_time': datetime.now().isoformat()
            }
            self.current_status = 'failed'
            return results
    
    def _run_extraction_phase(self, start_date: datetime, end_date: datetime, 
                             sources: Optional[List[str]]) -> Dict[str, Any]:
        """Run data extraction phase"""
        try:
            # Initialize data sources
            initialized_sources = self.extractor.initialize_sources()
            
            if not initialized_sources:
                return {
                    'status': 'failed',
                    'error': 'No data sources could be initialized',
                    'data': {}
                }
            
            # Extract data from each source
            extracted_data = {}
            total_records = 0
            
            for source in initialized_sources:
                try:
                    logger.info(f"Extracting data from {source}")
                    data = self.extractor.extract_from_source(source, start_date, end_date)
                    
                    if not data.empty:
                        extracted_data[source] = data
                        total_records += len(data)
                        logger.info(f"Extracted {len(data)} records from {source}")
                    else:
                        logger.warning(f"No data extracted from {source}")
                        
                except Exception as e:
                    logger.error(f"Error extracting from {source}: {e}")
                    continue
            
            return {
                'status': 'completed',
                'sources_processed': len(extracted_data),
                'total_records': total_records,
                'data': extracted_data
            }
            
        except Exception as e:
            return {
                'status': 'failed',
                'error': str(e),
                'data': {}
            }
    
    def _run_transformation_phase(self, data: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        """Run data transformation phase"""
        try:
            transformed_data = {}
            total_transformed = 0
            
            for source, df in data.items():
                try:
                    logger.info(f"Transforming data from {source}")
                    transformed_df = self.transformer.transform_source_data(source, df)
                    
                    if not transformed_df.empty:
                        # Validate transformed data
                        validation_result = self.validator.validate_transformation(source, transformed_df)
                        
                        if validation_result['is_valid']:
                            transformed_data[source] = transformed_df
                            total_transformed += len(transformed_df)
                            logger.info(f"Transformed {len(transformed_df)} records from {source}")
                        else:
                            logger.warning(f"Validation failed for {source}: {validation_result['errors']}")
                            
                except Exception as e:
                    logger.error(f"Error transforming {source}: {e}")
                    continue
            
            return {
                'status': 'completed',
                'sources_processed': len(transformed_data),
                'total_records': total_transformed,
                'data': transformed_data
            }
            
        except Exception as e:
            return {
                'status': 'failed',
                'error': str(e),
                'data': {}
            }
    
    def _run_sentiment_phase(self, data: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        """Run sentiment analysis phase"""
        try:
            sentiment_data = {}
            total_analyzed = 0

            # Use generic SentimentAnalyzer wrapper so we can call add_sentiment_to_dataframe
            from ..ml.sentiment import SentimentAnalyzer as _GenericSentimentAnalyzer
            generic_analyzer = _GenericSentimentAnalyzer(analyzer_type="vader")

            # Sources for which we attempt VADER-based sentiment
            vader_sources = getattr(self.ai_scorer, "vader_sources", ["reddit", "hackernews", "google_news"])

            for source, df in data.items():
                if source not in vader_sources:
                    continue

                # Choose an appropriate text column for each source
                if source in ("reddit", "hackernews"):
                    text_col_candidates = ["full_text", "title", "selftext"]
                elif source in ("google_news", "gdelt"):
                    text_col_candidates = ["full_text", "title", "summary", "description"]
                else:
                    text_col_candidates = ["full_text", "text_content", "title"]

                text_column = next((c for c in text_col_candidates if c in df.columns), None)
                if not text_column:
                    logger.warning(f"No suitable text column found for sentiment analysis for {source}")
                    continue

                try:
                    logger.info(f"Running sentiment analysis for {source} using column '{text_column}'")
                    analyzed_df = generic_analyzer.add_sentiment_to_dataframe(df.copy(), text_column=text_column)

                    if not analyzed_df.empty:
                        sentiment_data[source] = analyzed_df
                        total_analyzed += len(analyzed_df)
                        logger.info(f"Sentiment analyzed {len(analyzed_df)} records from {source}")
                except Exception as e:
                    logger.error(f"Error in sentiment analysis for {source}: {e}")
                    continue

            return {
                'status': 'completed',
                'sources_analyzed': len(sentiment_data),
                'total_records': total_analyzed,
                'data': sentiment_data
            }

        except Exception as e:
            logger.error(f"Sentiment phase failed: {e}")
            return {
                'status': 'failed',
                'error': str(e),
                'data': {}
            }
    
    def _run_scoring_phase(self, transformed_data: Dict[str, pd.DataFrame], 
                          sentiment_data: Optional[Dict[str, pd.DataFrame]]) -> Dict[str, Any]:
        """Run AI scoring phase"""
        try:
            logger.info("Calculating overall AI score")
            
            # Calculate AI score using the scoring system
            ai_score_results = self.ai_scorer.calculate_ai_score(
                transformed_data, 
                sentiment_data
            )
            
            # Add timestamp and pipeline ID
            ai_score_results['calculated_at'] = datetime.now().isoformat()
            ai_score_results['source_data_count'] = sum(len(df) for df in transformed_data.values())
            
            return {
                'status': 'completed',
                'ai_score': ai_score_results,
                'data': transformed_data
            }
            
        except Exception as e:
            return {
                'status': 'failed',
                'error': str(e),
                'data': {}
            }
    
    def _run_loading_phase(self, scoring_results: Dict[str, Any]) -> Dict[str, Any]:
        """Run data loading phase"""
        try:
            loaded_records = {}
            total_loaded = 0
            
            # Load data to database
            for source, df in scoring_results['data'].items():
                try:
                    logger.info(f"Loading data from {source} to database")
                    records_loaded = self.loader.load_source_data(source, df)
                    loaded_records[source] = records_loaded
                    total_loaded += records_loaded
                    
                except Exception as e:
                    logger.error(f"Error loading {source} data: {e}")
                    continue
            
            # Load AI score results
            try:
                self.loader.load_ai_score_results(scoring_results['ai_score'])
                loaded_records['ai_scores'] = 1
                total_loaded += 1
            except Exception as e:
                logger.error(f"Error loading AI score results: {e}")
            
            return {
                'status': 'completed',
                'sources_loaded': len(loaded_records),
                'total_records': total_loaded,
                'breakdown': loaded_records
            }
            
        except Exception as e:
            return {
                'status': 'failed',
                'error': str(e)
            }
    
    def _run_validation_phase(self) -> Dict[str, Any]:
        """Run data validation phase"""
        try:
            # Run database validation
            db_validation = self.validator.validate_database_state()
            
            # Run data quality checks
            quality_checks = self.validator.run_quality_checks()
            
            # Run business logic validation
            business_validation = self.validator.validate_business_logic()
            
            return {
                'status': 'completed',
                'database_validation': db_validation,
                'quality_checks': quality_checks,
                'business_validation': business_validation,
                'overall_health': all([
                    db_validation['is_healthy'],
                    quality_checks['is_healthy'],
                    business_validation['is_healthy']
                ])
            }
            
        except Exception as e:
            return {
                'status': 'failed',
                'error': str(e)
            }
    
    def _calculate_pipeline_summary(self, phases: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate pipeline summary statistics"""
        summary = {
            'total_sources_processed': 0,
            'total_records_processed': 0,
            'success_rate': 0.0,
            'phases_completed': 0,
            'phases_failed': 0
        }
        
        for phase_name, phase_result in phases.items():
            if phase_result.get('status') == 'completed':
                summary['phases_completed'] += 1
                summary['total_sources_processed'] += phase_result.get('sources_processed', 0)
                summary['total_records_processed'] += phase_result.get('total_records', 0)
            else:
                summary['phases_failed'] += 1
        
        # Calculate success rate
        total_phases = summary['phases_completed'] + summary['phases_failed']
        if total_phases > 0:
            summary['success_rate'] = summary['phases_completed'] / total_phases
        
        return summary
    
    def run_incremental_pipeline(self, hours_back: int = 24) -> Dict[str, Any]:
        """
        Run incremental pipeline for recent data only
        
        Args:
            hours_back: Hours back to extract data for
            
        Returns:
            Pipeline results
        """
        end_date = datetime.now()
        start_date = end_date - timedelta(hours=hours_back)
        
        logger.info(f"Running incremental pipeline for last {hours_back} hours")
        return self.run_full_pipeline(start_date, end_date)
    
    def schedule_pipeline(self, schedule_config: Dict[str, Any]):
        """
        Schedule pipeline to run automatically

        Args:
            schedule_config: Schedule configuration
        """
        # Import here to avoid circular import at module load time
        from .scheduler import PipelineScheduler

        if self.scheduler is None:
            self.scheduler = PipelineScheduler()

        self.scheduler.schedule_pipeline(self, schedule_config)
        logger.info(f"Pipeline scheduled: {schedule_config}")
    
    def get_pipeline_status(self) -> Dict[str, Any]:
        """Get current pipeline status"""
        return {
            'current_status': self.current_status,
            'last_run': self.last_run.isoformat() if self.last_run else None,
            'run_count': len(self.run_history),
            'recent_runs': self.run_history[-5:] if self.run_history else []
        }
    
    def cleanup(self):
        """Cleanup pipeline resources"""
        try:
            self.extractor.cleanup()
            self.db_manager.disconnect()
            logger.info("ETL pipeline cleaned up")
        except Exception as e:
            logger.warning(f"Error during cleanup: {e}")
        
    def __enter__(self):
        """Context manager entry"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.cleanup()


if __name__ == "__main__":
    """
    Allow running the ETL pipeline directly with:
        python -m src.etl.pipeline
    or (when PYTHONPATH is set appropriately):
        python src/etl/pipeline.py
    """
    logging.basicConfig(level=logging.INFO)
    logger.info("Starting ETL pipeline as __main__ entrypoint")
    from src.database.connection import DatabaseManager as _DBManager  # explicit absolute import for clarity

    with ETLPipeline(db_manager=_DBManager()) as _pipeline:
        results = _pipeline.run_full_pipeline()
        logger.info(f"ETL pipeline finished with status={results.get('status')}, summary={results.get('summary')}")