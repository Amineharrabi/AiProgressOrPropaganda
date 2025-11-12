"""
Model evaluation module for AI Hype Detection
"""

import logging
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score

logger = logging.getLogger(__name__)

class ModelEvaluator:
    """
    Model evaluation utilities for assessing index calculation performance
    """
    
    def __init__(self):
        """Initialize model evaluator"""
        logger.info("Model evaluator initialized")
    
    def evaluate_index_calculation(self, predicted_values: List[float], 
                                 actual_values: List[float]) -> Dict[str, float]:
        """
        Evaluate the quality of index calculations
        
        Args:
            predicted_values: Predicted index values
            actual_values: Actual index values
            
        Returns:
            Dictionary with evaluation metrics
        """
        if len(predicted_values) == 0 or len(actual_values) == 0:
            return {'error': 'insufficient_data'}
        
        if len(predicted_values) != len(actual_values):
            min_len = min(len(predicted_values), len(actual_values))
            predicted_values = predicted_values[:min_len]
            actual_values = actual_values[:min_len]
        
        try:
            # Calculate regression metrics
            mse = mean_squared_error(actual_values, predicted_values)
            rmse = np.sqrt(mse)
            mae = mean_absolute_error(actual_values, predicted_values)
            r2 = r2_score(actual_values, predicted_values)
            
            # Calculate additional metrics
            mape = self._calculate_mape(actual_values, predicted_values)
            directional_accuracy = self._calculate_directional_accuracy(actual_values, predicted_values)
            
            return {
                'mse': float(mse),
                'rmse': float(rmse),
                'mae': float(mae),
                'r2': float(r2),
                'mape': float(mape),
                'directional_accuracy': float(directional_accuracy),
                'n_evaluations': len(actual_values)
            }
        except Exception as e:
            logger.error(f"Error in evaluation: {e}")
            return {'error': str(e)}
    
    def _calculate_mape(self, actual: List[float], predicted: List[float]) -> float:
        """Calculate Mean Absolute Percentage Error"""
        if len(actual) == 0:
            return 0.0
        
        actual = np.array(actual)
        predicted = np.array(predicted)
        
        # Avoid division by zero
        mask = actual != 0
        if not np.any(mask):
            return 0.0
        
        mape = np.mean(np.abs((actual[mask] - predicted[mask]) / actual[mask])) * 100
        return mape
    
    def _calculate_directional_accuracy(self, actual: List[float], predicted: List[float]) -> float:
        """Calculate directional accuracy (how often the direction of change is correct)"""
        if len(actual) < 2 or len(predicted) < 2:
            return 0.0
        
        # Calculate direction of change
        actual_direction = np.diff(actual)
        predicted_direction = np.diff(predicted)
        
        # Count correct directions
        correct_directions = np.sum((actual_direction > 0) == (predicted_direction > 0))
        total_directions = len(actual_direction)
        
        return correct_directions / total_directions if total_directions > 0 else 0.0
    
    def evaluate_prediction_quality(self, predictions: List[float], 
                                  targets: List[float]) -> Dict[str, Any]:
        """
        Evaluate prediction quality with detailed analysis
        
        Args:
            predictions: Model predictions
            targets: True values
            
        Returns:
            Dictionary with detailed quality metrics
        """
        if len(predictions) == 0 or len(targets) == 0:
            return {'status': 'insufficient_data'}
        
        # Basic metrics
        metrics = self.evaluate_index_calculation(predictions, targets)
        
        # Additional quality indicators
        if 'error' not in metrics:
            residuals = np.array(targets) - np.array(predictions)
            
            quality_analysis = {
                'mean_residual': float(np.mean(residuals)),
                'residual_std': float(np.std(residuals)),
                'max_absolute_error': float(np.max(np.abs(residuals))),
                'prediction_bias': 'low' if metrics['mean_residual'] < 0.1 else 'high' if metrics['mean_residual'] > 0.1 else 'balanced'
            }
            
            # Overall quality score (0-1, higher is better)
            quality_score = self._calculate_quality_score(metrics, quality_analysis)
            
            metrics.update(quality_analysis)
            metrics['overall_quality_score'] = quality_score
            metrics['quality_grade'] = self._get_quality_grade(quality_score)
            metrics['status'] = 'success'
        
        return metrics
    
    def _calculate_quality_score(self, metrics: Dict[str, float], 
                                quality_analysis: Dict[str, float]) -> float:
        """Calculate overall quality score"""
        if 'error' in metrics:
            return 0.0
        
        # Weighted combination of metrics
        r2_weight = 0.3
        mae_weight = 0.25
        directional_weight = 0.25
        bias_weight = 0.2
        
        # Normalize R² (already 0-1)
        r2_score = max(0, min(1, metrics['r2']))
        
        # Normalize MAE (invert and scale)
        # Assume reasonable MAE range of 0-20 for index values
        mae_score = max(0, min(1, 1 - metrics['mae'] / 20))
        
        # Use directional accuracy as-is (0-1)
        directional_score = metrics['directional_accuracy']
        
        # Bias score (closer to 0 bias is better)
        bias_score = max(0, min(1, 1 - abs(quality_analysis['mean_residual']) / 10))
        
        overall_score = (r2_weight * r2_score + 
                        mae_weight * mae_score + 
                        directional_weight * directional_score + 
                        bias_weight * bias_score)
        
        return overall_score
    
    def _get_quality_grade(self, quality_score: float) -> str:
        """Get quality grade based on score"""
        if quality_score >= 0.8:
            return 'A'
        elif quality_score >= 0.7:
            return 'B'
        elif quality_score >= 0.6:
            return 'C'
        elif quality_score >= 0.5:
            return 'D'
        else:
            return 'F'
    
    def benchmark_calculation_methods(self, test_data: Dict[str, List[float]]) -> Dict[str, Any]:
        """
        Benchmark different calculation methods
        
        Args:
            test_data: Dictionary with method_name -> list of calculations
            
        Returns:
            Dictionary with benchmark results
        """
        if not test_data:
            return {'status': 'no_test_data'}
        
        results = {}
        
        for method_name, calculations in test_data.items():
            if len(calculations) > 0:
                # Basic statistics for the method
                method_stats = {
                    'mean_calculation': float(np.mean(calculations)),
                    'std_calculation': float(np.std(calculations)),
                    'min_calculation': float(np.min(calculations)),
                    'max_calculation': float(np.max(calculations)),
                    'n_calculations': len(calculations)
                }
                
                # Check for reasonable value ranges (indices should typically be 0-100)
                valid_range_ratio = sum(1 for x in calculations if 0 <= x <= 100) / len(calculations)
                method_stats['valid_range_ratio'] = valid_range_ratio
                
                # Check for stability (low coefficient of variation)
                if method_stats['mean_calculation'] != 0:
                    coefficient_of_variation = method_stats['std_calculation'] / method_stats['mean_calculation']
                    method_stats['coefficient_of_variation'] = coefficient_of_variation
                else:
                    method_stats['coefficient_of_variation'] = float('inf')
                
                results[method_name] = method_stats
        
        # Rank methods by stability and validity
        ranked_methods = []
        for method, stats in results.items():
            # Combined score: higher valid_range_ratio and lower coefficient_of_variation is better
            stability_score = stats['valid_range_ratio'] * (1 / (1 + stats['coefficient_of_variation']))
            ranked_methods.append((method, stability_score, stats))
        
        # Sort by stability score
        ranked_methods.sort(key=lambda x: x[1], reverse=True)
        
        return {
            'status': 'success',
            'results': results,
            'ranked_methods': [(method, score) for method, score, _ in ranked_methods],
            'best_method': ranked_methods[0][0] if ranked_methods else None,
            'total_methods': len(results)
        }