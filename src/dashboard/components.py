"""
Dashboard components for AI Hype Detection System
"""

import streamlit as st
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta

class DashboardComponents:
    """Reusable dashboard components"""
    
    def __init__(self):
        self.component_cache = {}
    
    def render_metric_card(self, title: str, value: str, delta: str = None, 
                          delta_color: str = "normal", icon: str = None):
        """Render a metric card component"""
        col1, col2, col3 = st.columns([1, 2, 1])
        
        with col2:
            if icon:
                st.metric(
                    label=f"{icon} {title}",
                    value=value,
                    delta=delta,
                    delta_color=delta_color
                )
            else:
                st.metric(
                    label=title,
                    value=value,
                    delta=delta,
                    delta_color=delta_color
                )
    
    def render_alert_box(self, message: str, alert_type: str = "info"):
        """Render an alert box with different types"""
        if alert_type == "error":
            st.error(message)
        elif alert_type == "warning":
            st.warning(message)
        elif alert_type == "success":
            st.success(message)
        else:
            st.info(message)
    
    def render_index_display(self, hype_index: float, reality_index: float, 
                           divergence: float, confidence: float):
        """Render the main index display with visual indicators"""
        
        col1, col2, col3 = st.columns(3)
        
        # Hype Index
        with col1:
            hype_color = "🔴" if hype_index > 70 else "🟡" if hype_index > 40 else "🟢"
            st.metric(
                label=f"{hype_color} Hype Index",
                value=f"{hype_index:.1f}",
                delta="High" if hype_index > 70 else "Normal"
            )
        
        # Reality Index
        with col2:
            reality_color = "🔵" if reality_index > 60 else "🟡" if reality_index > 30 else "🔴"
            st.metric(
                label=f"{reality_color} Reality Index", 
                value=f"{reality_index:.1f}",
                delta="Strong" if reality_index > 60 else "Weak"
            )
        
        # Divergence
        with col3:
            if abs(divergence) > 20:
                divergence_icon = "🚨"
                divergence_color = "inverse"
            elif abs(divergence) > 10:
                divergence_icon = "⚠️"
                divergence_color = "off"
            else:
                divergence_icon = "✅"
                divergence_color = "normal"
            
            st.metric(
                label=f"{divergence_icon} Divergence",
                value=f"{divergence:.1f}",
                delta="Alert" if abs(divergence) > 15 else "Normal",
                delta_color=divergence_color
            )
    
    def render_confidence_indicator(self, confidence: float):
        """Render confidence indicator"""
        confidence_percent = confidence * 100
        
        if confidence_percent >= 80:
            confidence_color = "🟢"
            confidence_text = "High Confidence"
        elif confidence_percent >= 60:
            confidence_color = "🟡"
            confidence_text = "Medium Confidence"
        else:
            confidence_color = "🔴"
            confidence_text = "Low Confidence"
        
        st.markdown(f"""
        <div style="
            background-color: #f0f2f6; 
            padding: 10px; 
            border-radius: 5px; 
            text-align: center;
            border-left: 4px solid {'green' if confidence_percent >= 80 else 'orange' if confidence_percent >= 60 else 'red'};
        ">
            <strong>{confidence_color} Data Confidence: {confidence_percent:.1f}%</strong><br>
            <small>{confidence_text}</small>
        </div>
        """, unsafe_allow_html=True)
    
    def render_source_status(self, source_data: Dict[str, Dict[str, Any]]):
        """Render data source status indicators"""
        st.subheader("📡 Data Source Status")
        
        status_cols = st.columns(3)
        
        for i, (source, status) in enumerate(source_data.items()):
            with status_cols[i % 3]:
                if status.get('status') == 'active':
                    status_icon = "🟢"
                    status_text = "Active"
                elif status.get('status') == 'warning':
                    status_icon = "🟡"
                    status_text = "Warning"
                else:
                    status_icon = "🔴"
                    status_text = "Error"
                
                last_update = status.get('last_update', 'Unknown')
                record_count = status.get('record_count', 0)
                
                st.markdown(f"""
                **{source}** {status_icon}<br>
                Status: {status_text}<br>
                Records: {record_count}<br>
                Last Update: {last_update}
                """)
    
    def render_timeline_selector(self) -> tuple:
        """Render timeline selector and return selected range"""
        st.sidebar.subheader("📅 Time Range")
        
        time_options = {
            "Last 7 days": 7,
            "Last 30 days": 30,
            "Last 90 days": 90,
            "Last 6 months": 180,
            "Last year": 365
        }
        
        selected_range = st.sidebar.selectbox("Select Time Range", list(time_options.keys()))
        days_back = time_options[selected_range]
        
        return days_back, selected_range
    
    def render_entity_selector(self, entities: List[str] = None) -> str:
        """Render entity selector"""
        if entities is None:
            entities = [
                "All AI Companies",
                "OpenAI", 
                "Google AI",
                "Microsoft AI", 
                "Meta AI",
                "Tesla AI",
                "Anthropic",
                "Stability AI"
            ]
        
        st.sidebar.subheader("🎯 Target Selection")
        selected_entity = st.sidebar.selectbox("Entity", entities)
        return selected_entity
    
    def render_alert_settings(self) -> Dict[str, Any]:
        """Render alert settings panel"""
        st.sidebar.subheader("⚠️ Alert Settings")
        
        alert_threshold = st.sidebar.slider(
            "Divergence Alert Threshold", 
            min_value=1.0, 
            max_value=5.0, 
            value=2.5, 
            step=0.1
        )
        
        alert_enabled = st.sidebar.checkbox("Enable Alerts", value=True)
        
        return {
            'threshold': alert_threshold,
            'enabled': alert_enabled
        }
    
    def render_refresh_settings(self) -> Dict[str, Any]:
        """Render auto-refresh settings"""
        st.sidebar.subheader("🔄 Auto Refresh")
        
        auto_refresh = st.sidebar.checkbox("Enable auto-refresh", value=False)
        refresh_interval = 60
        
        if auto_refresh:
            refresh_interval = st.sidebar.slider(
                "Refresh interval (seconds)", 
                min_value=30, 
                max_value=300, 
                value=60, 
                step=30
            )
        
        return {
            'enabled': auto_refresh,
            'interval': refresh_interval
        }
    
    def render_data_quality_panel(self, quality_metrics: Dict[str, Any]):
        """Render data quality assessment panel"""
        with st.expander("📊 Data Quality Assessment", expanded=False):
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Completeness")
                completeness = quality_metrics.get('completeness', 0) * 100
                st.progress(completeness / 100)
                st.write(f"{completeness:.1f}% Complete")
            
            with col2:
                st.subheader("Freshness")
                freshness = quality_metrics.get('freshness', 0) * 100
                st.progress(freshness / 100)
                st.write(f"{freshness:.1f}% Fresh")
            
            # Source coverage
            st.subheader("Source Coverage")
            sources = quality_metrics.get('sources', {})
            for source, coverage in sources.items():
                coverage_percent = coverage * 100
                st.write(f"{source}: {coverage_percent:.1f}%")
                st.progress(coverage)
    
    def render_component_breakdown(self, breakdown: Dict[str, float]):
        """Render component score breakdown"""
        st.subheader("🔍 Component Breakdown")
        
        # Create DataFrame for better visualization
        component_df = pd.DataFrame([
            {"Component": k.replace('_', ' ').title(), "Score": v}
            for k, v in breakdown.items()
        ])
        
        # Sort by score
        component_df = component_df.sort_values('Score', ascending=False)
        
        # Create bar chart
        st.bar_chart(component_df.set_index('Component'))
        
        # Display scores in a table
        st.dataframe(
            component_df,
            use_container_width=True,
            hide_index=True
        )
    
    def render_historical_comparison(self, current_data: Dict, historical_data: List[Dict]):
        """Render historical comparison view"""
        st.subheader("📈 Historical Comparison")
        
        if not historical_data:
            st.info("No historical data available for comparison")
            return
        
        # Create comparison table
        comparison_data = []
        
        for period in historical_data:
            comparison_data.append({
                'Period': period.get('period', 'Unknown'),
                'Hype Index': f"{period.get('hype_index', 0):.1f}",
                'Reality Index': f"{period.get('reality_index', 0):.1f}",
                'Divergence': f"{period.get('divergence', 0):.1f}",
                'Confidence': f"{period.get('confidence', 0):.1%}"
            })
        
        comparison_df = pd.DataFrame(comparison_data)
        st.dataframe(comparison_df, use_container_width=True, hide_index=True)
    
    def render_system_health(self, health_metrics: Dict[str, Any]):
        """Render system health indicators"""
        st.subheader("🩺 System Health")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            cpu_usage = health_metrics.get('cpu_usage', 0)
            st.metric("CPU Usage", f"{cpu_usage:.1f}%")
        
        with col2:
            memory_usage = health_metrics.get('memory_usage', 0)
            st.metric("Memory Usage", f"{memory_usage:.1f}%")
        
        with col3:
            disk_usage = health_metrics.get('disk_usage', 0)
            st.metric("Disk Usage", f"{disk_usage:.1f}%")
        
        # Database status
        db_status = health_metrics.get('database_status', 'unknown')
        if db_status == 'healthy':
            st.success("🟢 Database: Healthy")
        elif db_status == 'warning':
            st.warning("🟡 Database: Warning")
        else:
            st.error("🔴 Database: Error")
        
        # API status
        api_status = health_metrics.get('api_status', {})
        st.subheader("🔌 API Status")
        for api, status in api_status.items():
            if status == 'up':
                st.success(f"✅ {api}: Online")
            elif status == 'degraded':
                st.warning(f"⚠️ {api}: Degraded")
            else:
                st.error(f"❌ {api}: Down")