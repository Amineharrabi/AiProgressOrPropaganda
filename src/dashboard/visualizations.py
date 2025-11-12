"""
Chart building and visualization utilities for AI Hype Detection System
"""

import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import streamlit as st

class ChartBuilder:
    """Build interactive charts and visualizations"""
    
    def __init__(self):
        self.color_palette = {
            'hype': '#FF6B6B',        # Red for hype
            'reality': '#4ECDC4',     # Teal for reality
            'divergence': '#45B7D1',  # Blue for divergence
            'positive': '#96CEB4',    # Green for positive
            'negative': '#FFEAA7',    # Yellow for negative
            'neutral': '#DDA0DD'      # Purple for neutral
        }
    
    def create_index_trend_chart(self, dates: List[datetime], 
                               hype_values: List[float], 
                               reality_values: List[float],
                               height: int = 400) -> go.Figure:
        """Create Hype vs Reality Index trend chart"""
        
        fig = go.Figure()
        
        # Add Hype Index line
        fig.add_trace(go.Scatter(
            x=dates,
            y=hype_values,
            mode='lines+markers',
            name='Hype Index',
            line=dict(color=self.color_palette['hype'], width=3),
            marker=dict(size=6),
            hovertemplate='<b>Hype Index</b><br>Date: %{x}<br>Value: %{y:.1f}<extra></extra>'
        ))
        
        # Add Reality Index line
        fig.add_trace(go.Scatter(
            x=dates,
            y=reality_values,
            mode='lines+markers',
            name='Reality Index',
            line=dict(color=self.color_palette['reality'], width=3),
            marker=dict(size=6),
            hovertemplate='<b>Reality Index</b><br>Date: %{x}<br>Value: %{y:.1f}<extra></extra>'
        ))
        
        # Add divergence area
        divergence_values = [h - r for h, r in zip(hype_values, reality_values)]
        fig.add_trace(go.Scatter(
            x=dates,
            y=divergence_values,
            mode='lines',
            name='Divergence (Hype - Reality)',
            line=dict(color=self.color_palette['divergence'], width=2, dash='dash'),
            hovertemplate='<b>Divergence</b><br>Date: %{x}<br>Value: %{y:.1f}<extra></extra>',
            yaxis='y2'
        ))
        
        # Update layout
        fig.update_layout(
            title={
                'text': "AI Hype vs Reality Index Trends",
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 18}
            },
            xaxis_title="Date",
            yaxis_title="Index Value",
            height=height,
            hovermode='x unified',
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            ),
            template="plotly_white",
            margin=dict(l=40, r=40, t=80, b=40)
        )
        
        # Add secondary y-axis for divergence
        fig.update_layout(
            yaxis2=dict(
                title="Divergence",
                overlaying="y",
                side="right",
                showgrid=False
            )
        )
        
        return fig
    
    def create_divergence_analysis_chart(self, dates: List[datetime],
                                      divergence_values: List[float],
                                      alert_threshold: float = 2.5,
                                      height: int = 400) -> go.Figure:
        """Create divergence analysis chart with alert zones"""
        
        fig = go.Figure()
        
        # Add divergence line
        fig.add_trace(go.Scatter(
            x=dates,
            y=divergence_values,
            mode='lines+markers',
            name='Divergence',
            line=dict(color=self.color_palette['divergence'], width=3),
            marker=dict(size=6),
            hovertemplate='<b>Divergence</b><br>Date: %{x}<br>Value: %{y:.1f}<extra></extra>'
        ))
        
        # Add alert threshold lines
        fig.add_hline(
            y=alert_threshold, 
            line_dash="dash", 
            line_color="red", 
            annotation_text=f"Alert Threshold (+{alert_threshold})",
            annotation_position="top right"
        )
        
        fig.add_hline(
            y=-alert_threshold, 
            line_dash="dash", 
            line_color="red", 
            annotation_text=f"Alert Threshold (-{alert_threshold})",
            annotation_position="bottom right"
        )
        
        # Add zero line
        fig.add_hline(
            y=0, 
            line_dash="dot", 
            line_color="gray",
            opacity=0.5
        )
        
        # Color code the background based on alert levels
        fig.add_hrect(
            y0=alert_threshold, y1=max(divergence_values) + 5,
            fillcolor="rgba(255, 0, 0, 0.1)",
            layer="below",
            line_width=0,
            annotation_text="High Alert Zone",
            annotation_position="top left"
        )
        
        fig.add_hrect(
            y0=-alert_threshold, y1=alert_threshold,
            fillcolor="rgba(255, 255, 0, 0.1)",
            layer="below",
            line_width=0,
            annotation_text="Normal Zone",
            annotation_position="top right"
        )
        
        fig.add_hrect(
            y0=min(divergence_values) - 5, y1=-alert_threshold,
            fillcolor="rgba(255, 0, 0, 0.1)",
            layer="below",
            line_width=0,
            annotation_text="High Alert Zone",
            annotation_position="bottom left"
        )
        
        # Update layout
        fig.update_layout(
            title={
                'text': "Hype-Reality Divergence Analysis",
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 18}
            },
            xaxis_title="Date",
            yaxis_title="Divergence Value",
            height=height,
            template="plotly_white",
            margin=dict(l=40, r=40, t=80, b=40)
        )
        
        return fig
    
    def create_source_activity_chart(self, sources: List[str], 
                                   activity_scores: List[float],
                                   height: int = 400) -> go.Figure:
        """Create data source activity chart"""
        
        # Create DataFrame for plotting
        df = pd.DataFrame({
            'Source': sources,
            'Activity Score': activity_scores
        }).sort_values('Activity Score', ascending=True)
        
        # Create bar chart
        fig = px.bar(
            df,
            x='Activity Score',
            y='Source',
            orientation='h',
            title="Data Source Activity Levels",
            color='Activity Score',
            color_continuous_scale='viridis',
            height=height
        )
        
        # Update layout
        fig.update_layout(
            title={
                'text': "Data Source Activity Levels",
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 18}
            },
            xaxis_title="Activity Score",
            yaxis_title="Data Source",
            template="plotly_white",
            margin=dict(l=120, r=40, t=80, b=40),
            showlegend=False
        )
        
        # Add value labels on bars
        fig.update_traces(
            texttemplate='%{x:.1f}',
            textposition='outside'
        )
        
        return fig
    
    def create_component_breakdown_chart(self, component_scores: Dict[str, float],
                                       height: int = 400) -> go.Figure:
        """Create component score breakdown chart"""
        
        # Prepare data
        components = list(component_scores.keys())
        scores = list(component_scores.values())
        
        # Format component names
        formatted_components = [comp.replace('_', ' ').title() for comp in components]
        
        # Create DataFrame
        df = pd.DataFrame({
            'Component': formatted_components,
            'Score': scores
        }).sort_values('Score', ascending=False)
        
        # Create horizontal bar chart
        fig = px.bar(
            df,
            x='Score',
            y='Component',
            orientation='h',
            title="Component Score Breakdown",
            color='Score',
            color_continuous_scale='plasma',
            height=height
        )
        
        # Update layout
        fig.update_layout(
            title={
                'text': "Hype Index Component Breakdown",
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 18}
            },
            xaxis_title="Score",
            yaxis_title="Component",
            template="plotly_white",
            margin=dict(l=180, r=40, t=80, b=40),
            showlegend=False
        )
        
        # Add value labels
        fig.update_traces(
            texttemplate='%{x:.1f}',
            textposition='outside'
        )
        
        return fig
    
    def create_confidence_heatmap(self, data: pd.DataFrame,
                                x_col: str, y_col: str, value_col: str,
                                title: str = "Confidence Heatmap",
                                height: int = 400) -> go.Figure:
        """Create confidence heatmap"""
        
        # Create pivot table
        pivot_data = data.pivot_table(
            values=value_col,
            index=y_col,
            columns=x_col,
            aggfunc='mean'
        )
        
        # Create heatmap
        fig = px.imshow(
            pivot_data,
            title=title,
            color_continuous_scale='RdYlBu_r',
            aspect="auto",
            height=height
        )
        
        # Update layout
        fig.update_layout(
            title={
                'text': title,
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 18}
            },
            template="plotly_white",
            margin=dict(l=80, r=40, t=80, b=80)
        )
        
        return fig
    
    def create_sentiment_distribution_chart(self, sentiment_data: Dict[str, float],
                                          height: int = 400) -> go.Figure:
        """Create sentiment distribution pie chart"""
        
        labels = list(sentiment_data.keys())
        values = list(sentiment_data.values())
        
        # Define colors
        colors = [self.color_palette['positive'], 
                 self.color_palette['neutral'], 
                 self.color_palette['negative']]
        
        # Create pie chart
        fig = go.Figure(data=[go.Pie(
            labels=labels,
            values=values,
            marker_colors=colors,
            textinfo='label+percent',
            textfont_size=12,
            hole=0.3
        )])
        
        fig.update_layout(
            title={
                'text': "Sentiment Distribution",
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 18}
            },
            height=height,
            template="plotly_white",
            showlegend=True,
            margin=dict(l=40, r=40, t=80, b=40)
        )
        
        return fig
    
    def create_correlation_matrix(self, data: pd.DataFrame,
                                height: int = 500) -> go.Figure:
        """Create correlation matrix heatmap"""
        
        # Calculate correlation matrix
        corr_matrix = data.corr()
        
        # Create heatmap
        fig = px.imshow(
            corr_matrix,
            title="Feature Correlation Matrix",
            color_continuous_scale='RdBu_r',
            aspect="auto",
            height=height
        )
        
        # Add correlation values as text
        fig.update_traces(
            text=corr_matrix.round(2),
            texttemplate="%{text}",
            textfont={"size": 10},
            hovertemplate='%{x} vs %{y}<br>Correlation: %{z:.2f}<extra></extra>'
        )
        
        # Update layout
        fig.update_layout(
            title={
                'text': "Feature Correlation Matrix",
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 18}
            },
            template="plotly_white",
            margin=dict(l=80, r=80, t=80, b=80),
            showlegend=False
        )
        
        return fig
    
    def create_volatility_chart(self, dates: List[datetime],
                              volatility_data: List[float],
                              height: int = 400) -> go.Figure:
        """Create volatility analysis chart"""
        
        fig = go.Figure()
        
        # Add volatility line
        fig.add_trace(go.Scatter(
            x=dates,
            y=volatility_data,
            mode='lines+markers',
            name='Volatility',
            line=dict(color=self.color_palette['divergence'], width=2),
            marker=dict(size=4),
            fill='tonexty',
            hovertemplate='<b>Volatility</b><br>Date: %{x}<br>Value: %{y:.2f}<extra></extra>'
        ))
        
        # Add trend line
        if len(volatility_data) > 1:
            z = np.polyfit(range(len(volatility_data)), volatility_data, 1)
            p = np.poly1d(z)
            trend_line = p(range(len(volatility_data)))
            
            fig.add_trace(go.Scatter(
                x=dates,
                y=trend_line,
                mode='lines',
                name='Trend',
                line=dict(color='red', width=2, dash='dash'),
                hovertemplate='<b>Trend</b><br>Date: %{x}<br>Value: %{y:.2f}<extra></extra>'
            ))
        
        # Update layout
        fig.update_layout(
            title={
                'text': "Index Volatility Analysis",
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 18}
            },
            xaxis_title="Date",
            yaxis_title="Volatility",
            height=height,
            template="plotly_white",
            margin=dict(l=40, r=40, t=80, b=40)
        )
        
        return fig
    
    def create_alert_timeline(self, alerts: List[Dict[str, Any]],
                            height: int = 300) -> go.Figure:
        """Create alert timeline chart"""
        
        if not alerts:
            # Create empty chart with message
            fig = go.Figure()
            fig.add_annotation(
                text="No alerts to display",
                xref="paper", yref="paper",
                x=0.5, y=0.5,
                showarrow=False,
                font=dict(size=16)
            )
            fig.update_layout(
                title="Alert Timeline",
                height=height,
                template="plotly_white"
            )
            return fig
        
        # Extract data
        alert_dates = [datetime.fromisoformat(alert['timestamp']) for alert in alerts]
        alert_levels = [alert['alert_level'] for alert in alerts]
        divergence_values = [alert['divergence_value'] for alert in alerts]
        
        # Color mapping for alert levels
        color_map = {
            'extreme_alert': 'red',
            'major_alert': 'orange',
            'minor_alert': 'yellow',
            'normal': 'green'
        }
        
        colors = [color_map.get(level, 'gray') for level in alert_levels]
        
        # Create scatter plot
        fig = go.Figure()
        
        for i, (date, level, div_value) in enumerate(zip(alert_dates, alert_levels, divergence_values)):
            fig.add_trace(go.Scatter(
                x=[date],
                y=[div_value],
                mode='markers',
                name=level.replace('_', ' ').title(),
                marker=dict(
                    color=color_map.get(level, 'gray'),
                    size=12,
                    symbol='circle' if level != 'extreme_alert' else 'diamond'
                ),
                hovertemplate=f'<b>{level.replace("_", " ").title()}</b><br>Date: {date}<br>Divergence: {div_value:.1f}<extra></extra>',
                showlegend=(i == 0 or level != alert_levels[i-1])  # Only show legend for first occurrence
            ))
        
        # Update layout
        fig.update_layout(
            title={
                'text': "Alert Timeline",
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 18}
            },
            xaxis_title="Date",
            yaxis_title="Divergence Value",
            height=height,
            template="plotly_white",
            margin=dict(l=40, r=40, t=80, b=40)
        )
        
        return fig
    
    def create_gauge_chart(self, value: float, title: str, 
                          min_val: float = 0, max_val: float = 100,
                          height: int = 300) -> go.Figure:
        """Create gauge chart for single metrics"""
        
        # Determine color based on value
        if value >= 80:
            color = "green"
        elif value >= 60:
            color = "yellow"
        elif value >= 40:
            color = "orange"
        else:
            color = "red"
        
        fig = go.Figure(go.Indicator(
            mode = "gauge+number+delta",
            value = value,
            domain = {'x': [0, 1], 'y': [0, 1]},
            title = {'text': title},
            delta = {'reference': (min_val + max_val) / 2},
            gauge = {
                'axis': {'range': [min_val, max_val]},
                'bar': {'color': color},
                'steps': [
                    {'range': [min_val, min_val + (max_val - min_val) * 0.25], 'color': "lightgray"},
                    {'range': [min_val + (max_val - min_val) * 0.25, min_val + (max_val - min_val) * 0.5], 'color': "gray"},
                    {'range': [min_val + (max_val - min_val) * 0.5, min_val + (max_val - min_val) * 0.75], 'color': "darkgray"}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': max_val * 0.9
                }
            }
        ))
        
        fig.update_layout(
            height=height,
            template="plotly_white",
            margin=dict(l=20, r=20, t=50, b=20)
        )
        
        return fig