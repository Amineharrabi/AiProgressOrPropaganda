"""
Utility functions for the AI Hype Detection Dashboard
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple, Union
from datetime import datetime, timedelta
import json
import logging
from scipy import stats
import hashlib

class DashboardUtils:
    """Utility functions for dashboard operations"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.cache = {}
        self._warehouse_conn = None
    
    def get_warehouse_connection(self):
        """Get a connection to the warehouse database"""
        if self._warehouse_conn is None:
            from src.database.connection import DatabaseManager
            db_manager = DatabaseManager()
            self._warehouse_conn = db_manager.connect()
        return self._warehouse_conn
    
    def format_number(self, value: Union[int, float], 
                     decimals: int = 1, 
                     suffix: str = "") -> str:
        """Format numbers with appropriate units"""
        if pd.isna(value) or value is None:
            return "N/A"
        
        abs_value = abs(value)
        
        if abs_value >= 1e9:
            return f"{value/1e9:.{decimals}f}B{suffix}"
        elif abs_value >= 1e6:
            return f"{value/1e6:.{decimals}f}M{suffix}"
        elif abs_value >= 1e3:
            return f"{value/1e3:.{decimals}f}K{suffix}"
        else:
            return f"{value:.{decimals}f}{suffix}"
    
    def format_percentage(self, value: float, 
                         decimals: int = 1) -> str:
        """Format values as percentages"""
        if pd.isna(value) or value is None:
            return "N/A"
        return f"{value:.{decimals}f}%"
    
    def calculate_moving_average(self, data: List[float], 
                               window: int = 7) -> List[float]:
        """Calculate moving average for time series data"""
        if len(data) < window:
            return data
        
        moving_avg = []
        for i in range(len(data)):
            if i < window - 1:
                moving_avg.append(data[i])
            else:
                avg = np.mean(data[i-window+1:i+1])
                moving_avg.append(avg)
        
        return moving_avg
    
    def detect_anomalies(self, data: List[float], 
                        method: str = "iqr",
                        threshold: float = 1.5) -> List[bool]:
        """Detect anomalies in time series data"""
        if len(data) < 4:
            return [False] * len(data)
        
        anomalies = []
        
        if method == "iqr":
            Q1 = np.percentile(data, 25)
            Q3 = np.percentile(data, 75)
            IQR = Q3 - Q1
            lower_bound = Q1 - threshold * IQR
            upper_bound = Q3 + threshold * IQR
            
            for value in data:
                anomalies.append(value < lower_bound or value > upper_bound)
        
        elif method == "zscore":
            mean = np.mean(data)
            std = np.std(data)
            for value in data:
                z_score = abs((value - mean) / std) if std > 0 else 0
                anomalies.append(z_score > threshold)
        
        return anomalies
    
    def calculate_trend(self, data: List[float], 
                       dates: List[datetime] = None) -> Dict[str, Any]:
        """Calculate trend statistics for time series data"""
        if len(data) < 2:
            return {
                'direction': 'insufficient_data',
                'slope': 0,
                'r_squared': 0,
                'significance': 0
            }
        
        try:
            # Use index as x-axis if no dates provided
            x = np.arange(len(data)) if dates is None else [
                (date - dates[0]).days for date in dates
            ]
            
            # Linear regression
            slope, intercept, r_value, p_value, std_err = stats.linregress(x, data)
            
            # Determine direction
            if slope > 0.1:
                direction = 'increasing'
            elif slope < -0.1:
                direction = 'decreasing'
            else:
                direction = 'stable'
            
            return {
                'direction': direction,
                'slope': slope,
                'r_squared': r_value**2,
                'significance': p_value,
                'intercept': intercept,
                'std_error': std_err
            }
        
        except Exception as e:
            self.logger.warning(f"Error calculating trend: {e}")
            return {
                'direction': 'error',
                'slope': 0,
                'r_squared': 0,
                'significance': 1
            }
    
    def generate_cache_key(self, prefix: str, **kwargs) -> str:
        """Generate cache key from function parameters"""
        # Create a hash of the parameters
        param_str = json.dumps(kwargs, sort_keys=True, default=str)
        param_hash = hashlib.md5(param_str.encode()).hexdigest()[:8]
        return f"{prefix}_{param_hash}"
    
    def get_time_range(self, days_back: int) -> Tuple[datetime, datetime]:
        """Get start and end datetime for given day range"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days_back)
        return start_date, end_date
    
    def calculate_divergence(self, hype_values: List[float], 
                           reality_values: List[float]) -> List[float]:
        """Calculate divergence between hype and reality indices"""
        if len(hype_values) != len(reality_values):
            raise ValueError("Hype and reality values must have same length")
        
        return [h - r for h, r in zip(hype_values, reality_values)]
    
    def calculate_volatility(self, data: List[float], window: int = 7) -> List[float]:
        """Calculate rolling volatility (standard deviation)"""
        if len(data) < window:
            return [0] * len(data)
        
        volatility = []
        for i in range(len(data)):
            if i < window - 1:
                volatility.append(0)
            else:
                window_data = data[i-window+1:i+1]
                volatility.append(np.std(window_data))
        
        return volatility
    
    def normalize_data(self, data: List[float], 
                      method: str = "min_max") -> List[float]:
        """Normalize data using specified method"""
        if not data or len(data) == 0:
            return []
        
        if method == "min_max":
            min_val = min(data)
            max_val = max(data)
            if max_val == min_val:
                return [0.5] * len(data)
            return [(x - min_val) / (max_val - min_val) for x in data]
        
        elif method == "z_score":
            mean = np.mean(data)
            std = np.std(data)
            if std == 0:
                return [0] * len(data)
            return [(x - mean) / std for x in data]
        
        else:
            return data
    
    def filter_data_by_date(self, data: pd.DataFrame, 
                           date_column: str,
                           start_date: datetime,
                           end_date: datetime) -> pd.DataFrame:
        """Filter DataFrame by date range"""
        if date_column not in data.columns:
            return data
        
        try:
            # Convert to datetime if not already
            if not pd.api.types.is_datetime64_any_dtype(data[date_column]):
                data[date_column] = pd.to_datetime(data[date_column])
            
            return data[
                (data[date_column] >= start_date) & 
                (data[date_column] <= end_date)
            ]
        
        except Exception as e:
            self.logger.warning(f"Error filtering by date: {e}")
            return data
    
    def aggregate_by_period(self, data: pd.DataFrame, 
                          date_column: str,
                          value_column: str,
                          period: str = 'D') -> pd.DataFrame:
        """Aggregate data by time period (D=daily, W=weekly, M=monthly)"""
        if date_column not in data.columns or value_column not in data.columns:
            return data
        
        try:
            # Ensure datetime column
            if not pd.api.types.is_datetime64_any_dtype(data[date_column]):
                data[date_column] = pd.to_datetime(data[date_column])
            
            # Set date as index
            data_indexed = data.set_index(date_column)
            
            # Resample by period
            if period == 'D':
                aggregated = data_indexed[value_column].resample('D').mean()
            elif period == 'W':
                aggregated = data_indexed[value_column].resample('W').mean()
            elif period == 'M':
                aggregated = data_indexed[value_column].resample('M').mean()
            else:
                aggregated = data_indexed[value_column]
            
            # Reset index and return
            return aggregated.reset_index()
        
        except Exception as e:
            self.logger.warning(f"Error aggregating by period: {e}")
            return data
    
    def calculate_correlation_matrix(self, data: pd.DataFrame) -> pd.DataFrame:
        """Calculate correlation matrix for numerical columns"""
        numerical_cols = data.select_dtypes(include=[np.number]).columns
        if len(numerical_cols) < 2:
            return pd.DataFrame()
        
        return data[numerical_cols].corr()
    
    def generate_sample_data(self, days: int = 30) -> Dict[str, List[Any]]:
        """Generate sample data for testing and demonstration"""
        dates = [datetime.now() - timedelta(days=x) for x in range(days, 0, -1)]
        
        # Generate realistic-looking sample data
        np.random.seed(42)  # For reproducible results
        
        # Base trends
        base_hype = 60
        base_reality = 50
        
        # Add some noise and trends
        hype_values = []
        reality_values = []
        
        for i in range(days):
            # Add some cyclical patterns
            hype_trend = 10 * np.sin(2 * np.pi * i / 30)
            reality_trend = 5 * np.cos(2 * np.pi * i / 30)
            
            # Add random noise
            hype_noise = np.random.normal(0, 5)
            reality_noise = np.random.normal(0, 3)
            
            hype_val = base_hype + hype_trend + hype_noise
            reality_val = base_reality + reality_trend + reality_noise
            
            # Ensure values stay in reasonable range
            hype_val = max(0, min(100, hype_val))
            reality_val = max(0, min(100, reality_val))
            
            hype_values.append(hype_val)
            reality_values.append(reality_val)
        
        divergence_values = [h - r for h, r in zip(hype_values, reality_values)]
        
        return {
            'dates': dates,
            'hype_values': hype_values,
            'reality_values': reality_values,
            'divergence_values': divergence_values
        }
    
    def validate_data_quality(self, data: pd.DataFrame) -> Dict[str, Any]:
        """Assess data quality metrics"""
        if data.empty:
            return {'status': 'empty', 'completeness': 0, 'freshness': 0}
        
        quality_metrics = {
            'status': 'ok',
            'record_count': len(data),
            'completeness': self._calculate_completeness(data),
            'freshness': self._calculate_freshness(data),
            'consistency': self._calculate_consistency(data),
            'validity': self._calculate_validity(data)
        }
        
        return quality_metrics
    
    def _calculate_completeness(self, data: pd.DataFrame) -> float:
        """Calculate data completeness score"""
        if data.empty:
            return 0.0
        
        total_cells = data.size
        non_null_cells = data.count().sum()
        
        return non_null_cells / total_cells if total_cells > 0 else 0.0
    
    def _calculate_freshness(self, data: pd.DataFrame) -> float:
        """Calculate data freshness score"""
        date_columns = ['created_at', 'updated_at', 'timestamp', 'date']
        
        for col in date_columns:
            if col in data.columns:
                try:
                    dates = pd.to_datetime(data[col], errors='coerce')
                    latest_date = dates.max()
                    
                    if pd.notna(latest_date):
                        days_old = (datetime.now() - latest_date).days
                        # Freshness: 1.0 for same day, 0.0 for >30 days old
                        return max(0, 1 - days_old / 30)
                
                except Exception:
                    continue
        
        return 0.5  # Default if no valid dates found
    
    def _calculate_consistency(self, data: pd.DataFrame) -> float:
        """Calculate data consistency score"""
        # This is a simplified implementation
        # In practice, you'd check for logical inconsistencies
        numerical_cols = data.select_dtypes(include=[np.number]).columns
        
        if len(numerical_cols) == 0:
            return 1.0
        
        # Check for constant columns (might indicate data issues)
        constant_cols = 0
        for col in numerical_cols:
            if data[col].nunique() <= 1:
                constant_cols += 1
        
        consistency = 1 - (constant_cols / len(numerical_cols))
        return max(0, consistency)
    
    def _calculate_validity(self, data: pd.DataFrame) -> float:
        """Calculate data validity score"""
        # Check for obviously invalid values
        total_checks = 0
        passed_checks = 0
        
        # Check for negative values where they shouldn't exist
        for col in data.select_dtypes(include=[np.number]).columns:
            if any(keyword in col.lower() for keyword in ['count', 'amount', 'value', 'score']):
                negative_count = (data[col] < 0).sum()
                total_count = len(data[col].dropna())
                
                if total_count > 0:
                    total_checks += 1
                    if negative_count / total_count < 0.1:  # Less than 10% negative
                        passed_checks += 1
        
        return passed_checks / total_checks if total_checks > 0 else 1.0
    
    def export_data(self, data: pd.DataFrame, format: str = 'csv') -> bytes:
        """Export data in specified format"""
        if format == 'csv':
            return data.to_csv(index=False).encode('utf-8')
        elif format == 'json':
            return data.to_json(orient='records', default_handler=str).encode('utf-8')
        elif format == 'excel':
            import io
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                data.to_excel(writer, index=False)
            return output.getvalue()
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    def create_alert_message(self, alert_type: str, divergence_value: float, 
                           confidence: float) -> str:
        """Create human-readable alert messages"""
        if alert_type == 'extreme_alert':
            return f"🚨 EXTREME: AI hype divergence of {divergence_value:.1f} detected. High bubble risk!"
        elif alert_type == 'major_alert':
            return f"⚠️ MAJOR: Significant AI hype divergence of {divergence_value:.1f}. Monitor closely."
        elif alert_type == 'minor_alert':
            return f"🔔 MINOR: Elevated AI hype signal with divergence of {divergence_value:.1f}."
        else:
            return f"✅ NORMAL: AI hype levels within expected range (divergence: {divergence_value:.1f})."
    
    def get_recommended_actions(self, alert_type: str, divergence_value: float) -> List[str]:
        """Get recommended actions based on alert type"""
        if alert_type == 'extreme_alert':
            return [
                "Consider reducing AI-related investments",
                "Monitor for market correction signals", 
                "Review risk management strategies",
                "Consult financial advisors"
            ]
        elif alert_type == 'major_alert':
            return [
                "Increase monitoring frequency",
                "Prepare contingency plans",
                "Review portfolio allocation",
                "Stay informed on market developments"
            ]
        elif alert_type == 'minor_alert':
            return [
                "Continue regular monitoring",
                "Maintain diversified approach",
                "Review current positions"
            ]
        else:
            return [
                "Continue normal monitoring",
                "Maintain current strategy"
            ]