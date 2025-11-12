"""
Pipeline scheduler for automated ETL execution
"""

import logging
import threading
import time
import schedule
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime, timedelta
import json
import os
from pathlib import Path

from .pipeline import ETLPipeline

logger = logging.getLogger(__name__)

class PipelineScheduler:
    """Pipeline scheduling component for automated execution"""
    
    def __init__(self, config_path: str = "config/scheduler.json"):
        """
        Initialize pipeline scheduler
        
        Args:
            config_path: Path to scheduler configuration file
        """
        self.config_path = config_path
        self.running = False
        self.scheduler_thread = None
        self.scheduled_jobs = {}
        self.pipeline_instance = None
        self.job_history = []
        self.config = self._load_config()
        
    def _load_config(self) -> Dict[str, Any]:
        """Load scheduler configuration"""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as f:
                    return json.load(f)
            else:
                # Create default config
                default_config = {
                    "schedules": [
                        {
                            "name": "hourly_data_collection",
                            "description": "Collect data from all sources every hour",
                            "schedule": "0 * * * *",  # Every hour
                            "pipeline_type": "incremental",
                            "hours_back": 2,
                            "enabled": True
                        },
                        {
                            "name": "daily_full_pipeline",
                            "description": "Run full pipeline daily at 2 AM",
                            "schedule": "0 2 * * *",  # Daily at 2 AM
                            "pipeline_type": "full",
                            "enabled": True
                        }
                    ],
                    "settings": {
                        "max_concurrent_jobs": 3,
                        "job_timeout_hours": 2,
                        "retry_attempts": 3,
                        "retry_delay_minutes": 30,
                        "health_check_interval_minutes": 60,
                        "cleanup_old_logs_days": 30
                    },
                    "alerts": {
                        "enabled": True,
                        "email_recipients": [],
                        "slack_webhook": None,
                        "failure_threshold": 3
                    }
                }
                
                # Create config directory if it doesn't exist
                os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
                
                # Save default config
                with open(self.config_path, 'w') as f:
                    json.dump(default_config, f, indent=2)
                
                logger.info(f"Created default scheduler config at {self.config_path}")
                return default_config
                
        except Exception as e:
            logger.error(f"Error loading scheduler config: {e}")
            return {"schedules": [], "settings": {}}
    
    def _save_config(self):
        """Save current configuration"""
        try:
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving scheduler config: {e}")
    
    def schedule_pipeline(self, pipeline: ETLPipeline, schedule_config: Dict[str, Any]):
        """
        Schedule a pipeline to run automatically
        
        Args:
            pipeline: ETL pipeline instance
            schedule_config: Schedule configuration
        """
        try:
            job_name = schedule_config.get('name', f'pipeline_{len(self.scheduled_jobs) + 1}')
            cron_expression = schedule_config.get('schedule', '0 2 * * *')  # Default: daily at 2 AM
            
            logger.info(f"Scheduling pipeline job: {job_name}")
            
            # Create job function
            def job_wrapper():
                self._execute_scheduled_job(job_name, pipeline, schedule_config)
            
            # Parse cron expression and create schedule
            try:
                # For simplicity, we'll use a basic schedule parsing
                # In a production environment, you might want to use a more robust cron parser
                schedule.every().day.at(self._parse_cron_to_time(cron_expression)).do(job_wrapper)
                # Add other schedule types as needed
                
                self.scheduled_jobs[job_name] = {
                    'name': job_name,
                    'config': schedule_config,
                    'function': job_wrapper,
                    'created_at': datetime.now(),
                    'last_run': None,
                    'next_run': None,
                    'status': 'scheduled'
                }
                
                logger.info(f"Successfully scheduled job: {job_name}")
                
            except Exception as e:
                logger.error(f"Error parsing schedule for {job_name}: {e}")
                
        except Exception as e:
            logger.error(f"Error scheduling pipeline: {e}")
    
    def _parse_cron_to_time(self, cron_expression: str) -> str:
        """Parse cron expression to time string (simplified)"""
        try:
            # This is a simplified parser for basic cases
            # In production, use a proper cron parser library
            
            if cron_expression == "0 * * * *":  # Every hour
                return "00:00"
            elif cron_expression == "0 2 * * *":  # Daily at 2 AM
                return "02:00"
            elif cron_expression == "0 6 * * *":  # Daily at 6 AM
                return "06:00"
            elif cron_expression == "0 12 * * *":  # Daily at 12 PM
                return "12:00"
            elif cron_expression == "0 18 * * *":  # Daily at 6 PM
                return "18:00"
            elif cron_expression == "0 2 * * 0":  # Weekly on Sunday at 2 AM
                return "02:00"
            else:
                # Default to 2 AM
                logger.warning(f"Unknown cron expression: {cron_expression}, defaulting to 02:00")
                return "02:00"
                
        except Exception as e:
            logger.error(f"Error parsing cron expression {cron_expression}: {e}")
            return "02:00"
    
    def _execute_scheduled_job(self, job_name: str, pipeline: ETLPipeline, config: Dict[str, Any]):
        """Execute a scheduled job"""
        try:
            logger.info(f"Starting scheduled job: {job_name}")
            
            job_info = self.scheduled_jobs[job_name]
            job_info['status'] = 'running'
            job_info['current_run_start'] = datetime.now()
            
            # Execute pipeline based on type
            if config.get('pipeline_type') == 'incremental':
                hours_back = config.get('hours_back', 2)
                results = pipeline.run_incremental_pipeline(hours_back=hours_back)
            else:  # full pipeline
                results = pipeline.run_full_pipeline()
            
            # Record job completion
            job_info['status'] = 'completed'
            job_info['last_run'] = datetime.now()
            job_info['last_results'] = results
            job_info['current_run_start'] = None
            
            # Add to history
            self._add_to_history(job_name, config, results)
            
            # Check for failures and handle retries
            if results.get('status') == 'failed':
                self._handle_job_failure(job_name, results)
            
            logger.info(f"Completed scheduled job: {job_name}")
            
        except Exception as e:
            logger.error(f"Error executing scheduled job {job_name}: {e}")
            job_info = self.scheduled_jobs.get(job_name)
            if job_info:
                job_info['status'] = 'failed'
                job_info['current_run_start'] = None
                job_info['last_error'] = str(e)
    
    def _handle_job_failure(self, job_name: str, results: Dict[str, Any]):
        """Handle job failure with retry logic"""
        job_info = self.scheduled_jobs[job_name]
        config = job_info['config']
        
        retry_attempts = config.get('retry_attempts', self.config['settings'].get('retry_attempts', 3))
        
        # Initialize retry count if not exists
        if 'retry_count' not in job_info:
            job_info['retry_count'] = 0
        
        if job_info['retry_count'] < retry_attempts:
            job_info['retry_count'] += 1
            retry_delay = config.get('retry_delay_minutes', 30)
            
            logger.info(f"Scheduling retry {job_info['retry_count']}/{retry_attempts} for {job_name} in {retry_delay} minutes")
            
            # Schedule retry with threading
            def retry_job():
                time.sleep(retry_delay * 60)  # Convert minutes to seconds
                self._execute_scheduled_job(job_name, self.pipeline_instance, config)
            
            retry_thread = threading.Thread(target=retry_job, daemon=True)
            retry_thread.start()
        else:
            logger.error(f"Job {job_name} failed after {retry_attempts} attempts")
            # Could trigger alerts here
    
    def _add_to_history(self, job_name: str, config: Dict[str, Any], results: Dict[str, Any]):
        """Add job execution to history"""
        history_entry = {
            'job_name': job_name,
            'job_config': config,
            'start_time': job_info.get('current_run_start', datetime.now()),
            'end_time': datetime.now(),
            'status': results.get('status', 'unknown'),
            'results_summary': {
                'total_records': results.get('summary', {}).get('total_records_processed', 0),
                'sources_processed': results.get('summary', {}).get('total_sources_processed', 0),
                'duration_seconds': results.get('duration_seconds', 0),
                'errors': results.get('errors', [])
            }
        }
        
        self.job_history.append(history_entry)
        
        # Keep only last 1000 entries
        if len(self.job_history) > 1000:
            self.job_history = self.job_history[-1000:]
    
    def start_scheduler(self, pipeline_instance: ETLPipeline):
        """
        Start the scheduler
        
        Args:
            pipeline_instance: Pipeline instance to use for scheduled jobs
        """
        if self.running:
            logger.warning("Scheduler is already running")
            return
        
        try:
            self.pipeline_instance = pipeline_instance
            self.running = True
            
            # Load and schedule jobs from config
            for schedule_config in self.config.get('schedules', []):
                if schedule_config.get('enabled', True):
                    self.schedule_pipeline(pipeline_instance, schedule_config)
            
            # Start scheduler thread
            self.scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
            self.scheduler_thread.start()
            
            logger.info("Pipeline scheduler started")
            
        except Exception as e:
            logger.error(f"Error starting scheduler: {e}")
            self.running = False
    
    def stop_scheduler(self):
        """Stop the scheduler"""
        if not self.running:
            logger.warning("Scheduler is not running")
            return
        
        try:
            self.running = False
            
            if self.scheduler_thread and self.scheduler_thread.is_alive():
                self.scheduler_thread.join(timeout=30)
            
            # Cancel all scheduled jobs
            schedule.clear()
            
            logger.info("Pipeline scheduler stopped")
            
        except Exception as e:
            logger.error(f"Error stopping scheduler: {e}")
    
    def _scheduler_loop(self):
        """Main scheduler loop"""
        logger.info("Scheduler loop started")
        
        while self.running:
            try:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error(f"Error in scheduler loop: {e}")
                time.sleep(60)  # Wait before retrying
        
        logger.info("Scheduler loop stopped")
    
    def run_job_now(self, job_name: str, pipeline_type: str = 'full') -> Dict[str, Any]:
        """
        Run a specific job immediately
        
        Args:
            job_name: Name of the job to run
            pipeline_type: Type of pipeline to run ('full' or 'incremental')
            
        Returns:
            Job execution results
        """
        if not self.pipeline_instance:
            raise ValueError("No pipeline instance available. Start scheduler first.")
        
        if job_name not in self.scheduled_jobs:
            raise ValueError(f"Job '{job_name}' not found")
        
        job_config = self.scheduled_jobs[job_name]['config']
        
        if pipeline_type == 'incremental':
            hours_back = job_config.get('hours_back', 2)
            results = self.pipeline_instance.run_incremental_pipeline(hours_back=hours_back)
        else:
            results = self.pipeline_instance.run_full_pipeline()
        
        return results
    
    def get_scheduler_status(self) -> Dict[str, Any]:
        """Get current scheduler status"""
        
        # Get next run times for scheduled jobs
        for job_name, job_info in self.scheduled_jobs.items():
            try:
                # Get next run time from schedule
                next_runs = schedule.get_next_run()
                if next_runs:
                    job_info['next_run'] = next_runs
            except Exception as e:
                logger.warning(f"Could not get next run time for {job_name}: {e}")
        
        # Get recent history (last 10 jobs)
        recent_history = self.job_history[-10:] if self.job_history else []
        
        return {
            'is_running': self.running,
            'scheduled_jobs': len(self.scheduled_jobs),
            'jobs': self.scheduled_jobs,
            'recent_history': recent_history,
            'config': self.config,
            'scheduler_uptime': self._get_scheduler_uptime()
        }
    
    def _get_scheduler_uptime(self) -> Optional[str]:
        """Get scheduler uptime"""
        # This would need to track when the scheduler was started
        return None  # Placeholder
    
    def add_schedule(self, schedule_config: Dict[str, Any]) -> bool:
        """
        Add a new schedule
        
        Args:
            schedule_config: Schedule configuration
            
        Returns:
            True if successful, False otherwise
        """
        try:
            schedule_name = schedule_config.get('name')
            if not schedule_name:
                schedule_name = f'schedule_{len(self.config["schedules"]) + 1}'
                schedule_config['name'] = schedule_name
            
            self.config['schedules'].append(schedule_config)
            self._save_config()
            
            # If scheduler is running, add the new job
            if self.running and self.pipeline_instance:
                self.schedule_pipeline(self.pipeline_instance, schedule_config)
            
            logger.info(f"Added new schedule: {schedule_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error adding schedule: {e}")
            return False
    
    def remove_schedule(self, schedule_name: str) -> bool:
        """
        Remove a schedule
        
        Args:
            schedule_name: Name of the schedule to remove
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Remove from config
            self.config['schedules'] = [
                s for s in self.config['schedules'] 
                if s.get('name') != schedule_name
            ]
            self._save_config()
            
            # Remove from active scheduler if running
            if schedule_name in self.scheduled_jobs:
                del self.scheduled_jobs[schedule_name]
                schedule.clear()  # Clear all jobs and reschedule remaining ones
                
                # Reschedule remaining jobs
                if self.running and self.pipeline_instance:
                    for job_name, job_info in self.scheduled_jobs.items():
                        schedule.every().day.at("02:00").do(job_info['function'])
            
            logger.info(f"Removed schedule: {schedule_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error removing schedule: {e}")
            return False
    
    def get_job_history(self, job_name: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get job execution history
        
        Args:
            job_name: Filter by job name (None for all jobs)
            limit: Maximum number of history entries to return
            
        Returns:
            List of job history entries
        """
        filtered_history = self.job_history
        
        if job_name:
            filtered_history = [
                entry for entry in self.job_history 
                if entry['job_name'] == job_name
            ]
        
        return filtered_history[-limit:] if limit else filtered_history
    
    def cleanup_old_jobs(self, days_to_keep: int = 30):
        """
        Clean up old job history entries
        
        Args:
            days_to_keep: Number of days of history to keep
        """
        try:
            cutoff_date = datetime.now() - timedelta(days=days_to_keep)
            
            original_count = len(self.job_history)
            self.job_history = [
                entry for entry in self.job_history 
                if entry['end_time'] >= cutoff_date
            ]
            
            removed_count = original_count - len(self.job_history)
            logger.info(f"Cleaned up {removed_count} old job history entries")
            
        except Exception as e:
            logger.error(f"Error cleaning up old jobs: {e}")
    
    def health_check(self) -> Dict[str, Any]:
        """Perform scheduler health check"""
        
        health_status = {
            'is_healthy': True,
            'errors': [],
            'warnings': [],
            'metrics': {},
            'check_time': datetime.now()
        }
        
        try:
            # Check if scheduler thread is alive
            if self.running and self.scheduler_thread:
                if not self.scheduler_thread.is_alive():
                    health_status['errors'].append("Scheduler thread is not alive")
                    health_status['is_healthy'] = False
            
            # Check for failed jobs in recent history
            recent_failures = [
                entry for entry in self.job_history[-20:]  # Last 20 jobs
                if entry['status'] == 'failed'
            ]
            
            if len(recent_failures) > 5:
                health_status['warnings'].append(f"High number of recent failures: {len(recent_failures)}")
            
            # Check for jobs that haven't run recently
            for job_name, job_info in self.scheduled_jobs.items():
                if job_info.get('last_run'):
                    last_run = job_info['last_run']
                    days_since_run = (datetime.now() - last_run).days
                    
                    if days_since_run > 7:
                        health_status['warnings'].append(f"Job {job_name} hasn't run in {days_since_run} days")
            
            # Update metrics
            health_status['metrics'] = {
                'total_scheduled_jobs': len(self.scheduled_jobs),
                'active_jobs': len([j for j in self.scheduled_jobs.values() if j.get('status') == 'scheduled']),
                'failed_jobs_recent': len(recent_failures),
                'total_history_entries': len(self.job_history)
            }
            
        except Exception as e:
            health_status['errors'].append(f"Health check error: {e}")
            health_status['is_healthy'] = False
        
        return health_status