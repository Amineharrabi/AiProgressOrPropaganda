"""
Main Streamlit Application for AI Hype Detection System
"""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import sys
import os
import pandas as pd
import numpy as np
from dotenv import load_dotenv

# Add the src directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

# Import project modules
from src.database.connection import DatabaseManager
from src.indices.hype_index import HypeIndex
from src.indices.reality_index import RealityIndex
from src.indices.divergence import DivergenceAnalyzer
from src.dashboard.components import DashboardComponents
from src.dashboard.visualizations import ChartBuilder
from src.dashboard.utils import DashboardUtils
from src.dashboard.styles import DashboardStyles

# Page configuration
st.set_page_config(
    page_title="AI Hype Detection System",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

def main():
    """Main application function"""
    
    # Initialize dashboard components
    dashboard_components = DashboardComponents()
    chart_builder = ChartBuilder()
    dashboard_utils = DashboardUtils()
    dashboard_styles = DashboardStyles()
    
    # Apply custom styles
    dashboard_styles.inject_custom_css()
    
    # Header
    st.markdown('<h1 class="main-header">🚀 AI Hype Detection System</h1>', unsafe_allow_html=True)
    st.markdown("Real-time tracking of AI trend cycles and detection of hype vs. reality")
    
    # Initialize database connection
    try:
        load_dotenv()
        db_manager = DatabaseManager()
        st.success("✅ Database connected successfully")
    except Exception as e:
        st.error(f"❌ Database connection failed: {e}")
        st.info("Please run the database initialization: `python src/database/init_db.py`")
        return
    
    # Initialize index calculators
    try:
        hype_index = HypeIndex(db_manager)
        reality_index = RealityIndex(db_manager)
        divergence_analyzer = DivergenceAnalyzer(db_manager)
    except Exception as e:
        st.error(f"❌ Index initialization failed: {e}")
        return
    
    # Sidebar for controls
    st.sidebar.header("📋 Controls")
    
    # Time range selector
    time_ranges = {
        "Last 7 days": 7,
        "Last 30 days": 30,
        "Last 90 days": 90,
        "Last 6 months": 180,
        "Last year": 365
    }
    
    selected_range = st.sidebar.selectbox("Time Range", list(time_ranges.keys()))
    days_back = time_ranges[selected_range]
    
    # Entity selector
    st.sidebar.subheader("🎯 Target Selection")
    entities = ["All AI Companies", "OpenAI", "Google AI", "Microsoft AI", "Meta AI", "Tesla AI"]
    selected_entity = st.sidebar.selectbox("Entity", entities)
    entity_id_param = None if selected_entity == "All AI Companies" else 1
    
    # Alert threshold
    st.sidebar.subheader("⚠️ Alert Settings")
    alert_threshold = st.sidebar.slider("Divergence Alert Threshold", 1.0, 5.0, 2.5, 0.1)
    
    # Auto-refresh
    st.sidebar.subheader("🔄 Auto Refresh")
    auto_refresh = st.sidebar.checkbox("Enable auto-refresh", value=False)
    if auto_refresh:
        refresh_interval = st.sidebar.slider("Refresh interval (seconds)", 30, 300, 60, 30)
    
    # Get current index values
    try:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days_back)
        
        # Calculate current indices
        hype_result = hype_index.calculate_index(entity_id=entity_id_param, start_date=start_date, end_date=end_date)
        reality_result = reality_index.calculate_index(entity_id=entity_id_param, start_date=start_date, end_date=end_date)
        divergence_result = divergence_analyzer.calculate_divergence(entity_id=entity_id_param, start_date=start_date, end_date=end_date)
        
        # Use calculated values; if insufficient data, proceed with warnings so charts can still render
        if (hype_result['status'] == 'success' and reality_result['status'] == 'success' and 
            divergence_result['status'] == 'success'):
            current_hype = hype_result['hype_index'] or 50.0
            current_reality = reality_result['reality_index'] or 50.0
            current_divergence = divergence_result['divergence'] or 0.0
            confidence = min(hype_result['confidence'], reality_result['confidence'])
            hype_confidence = hype_result['confidence']
            reality_confidence = reality_result['confidence']
        else:
            st.warning("⚠️ Insufficient data for current index values. Showing trend charts if available.")
            current_hype = hype_result.get('hype_index') or np.nan
            current_reality = reality_result.get('reality_index') or np.nan
            current_divergence = np.nan
            confidence = float(min(hype_result.get('confidence', 0.0), reality_result.get('confidence', 0.0)))
            hype_confidence = float(hype_result.get('confidence', 0.0))
            reality_confidence = float(reality_result.get('confidence', 0.0))
        
    except Exception as e:
        st.error(f"Error calculating indices from database: {e}")
        # Continue to diagnostics even if indices fail
        current_hype, current_reality, current_divergence = np.nan, np.nan, np.nan
        confidence = 0.0
    
    # Main content area with index display
    st.header("📊 Current Index Values")
    
    # Use dashboard components for index display
    dashboard_components.render_index_display(current_hype, current_reality, current_divergence, confidence)
    
    # Display confidence indicator
    dashboard_components.render_confidence_indicator(confidence)
    
    # Alert system
    if current_divergence > alert_threshold:
        alert_message = dashboard_utils.create_alert_message('major_alert', current_divergence, confidence)
        dashboard_components.render_alert_box(alert_message, "warning")
        
        # Show recommended actions
        st.subheader("📋 Recommended Actions")
        actions = dashboard_utils.get_recommended_actions('major_alert', current_divergence)
        for action in actions:
            st.write(f"• {action}")
    
    # Main charts
    st.header("📊 Trend Analysis")
    
    # Generate time series data
    try:
        hype_trend = hype_index.calculate_trend(entity_id=entity_id_param, days=days_back)
        reality_trend = reality_index.calculate_trend(entity_id=entity_id_param, days=days_back)

        # Extract scores from trend data
        hype_scores = hype_trend.get('scores', [])
        reality_scores = reality_trend.get('scores', [])

        # Create date ranges and map values
        if hype_scores or reality_scores:
            # Get all unique dates from both series
            all_dates = set()
            if hype_scores:
                all_dates.update([s['date'] for s in hype_scores])
            if reality_scores:
                all_dates.update([s['date'] for s in reality_scores])
            
            # Sort dates
            sorted_dates = sorted(list(all_dates))
            
            # Create date objects for plotting
            dates = []
            for d in sorted_dates:
                if isinstance(d, str):
                    dates.append(datetime.strptime(d, '%Y-%m-%d').date())
                else:
                    dates.append(d)
            
            # Map values by date for alignment
            hype_map = {s['date']: s.get('hype_index') for s in hype_scores}
            reality_map = {s['date']: s.get('reality_index') for s in reality_scores}
            
            # Create aligned value arrays
            hype_values = []
            reality_values = []
            for date in sorted_dates:
                hype_val = hype_map.get(date)
                reality_val = reality_map.get(date)
                
                # Handle None values
                if hype_val is not None:
                    hype_values.append(float(hype_val))
                else:
                    hype_values.append(None)
                    
                if reality_val is not None:
                    reality_values.append(float(reality_val))
                else:
                    reality_values.append(None)
        else:
            st.warning("⚠️ No trend data available to plot for the selected range.")
            dates, hype_values, reality_values = [], [], []

        with st.expander("Debug: Trend diagnostics", expanded=False):
            st.write({
                'hype_points': len(hype_scores),
                'reality_points': len(reality_scores),
                'dates_plotted': len(dates),
                'first_date': str(dates[0]) if dates else None,
                'last_date': str(dates[-1]) if dates else None,
                'hype_trend': hype_trend.get('trend'),
                'reality_trend': reality_trend.get('trend'),
            })

    except Exception as e:
        st.error(f"Error loading trend data from database: {e}")
        dates, hype_values, reality_values = [], [], []
    
    st.write("DEBUG: About to create tabs")
    tab1, tab2, tab3, tab4 = st.tabs(["Index Trends", "Divergence Analysis", "Data Sources", "Component Analysis"])
    
    with tab1:
        st.subheader("Hype vs Reality Index Over Time")
        st.write("DEBUG: Inside tab1 block")
        
        # === In-App Diagnostics: Per-Day Signal Counts ===
        with st.expander("🔍 Diagnostics: Per-Day Signal Counts (created_timestamp)", expanded=True):
            st.write("Checking recent 7 days of raw signal counts from warehouse (using created_timestamp). This helps verify if dates resolve and if there’s data to plot, independent of trend calculators.")
            try:
                # Use the shared warehouse connection from dashboard_utils
                warehouse_conn = dashboard_utils.get_warehouse_connection()
                end_date = datetime.now().date()
                start_date = end_date - timedelta(days=6)
                st.write(f"**Date range:** {start_date} to {end_date}")
                # Reality signals per day
                reality_counts_query = """
                    SELECT DATE(created_timestamp) as signal_date, COUNT(*) as reality_signals_count
                    FROM fact_reality_signals
                    WHERE DATE(created_timestamp) BETWEEN %s AND %s
                    GROUP BY DATE(created_timestamp)
                    ORDER BY signal_date;
                """
                reality_counts_df = pd.read_sql(reality_counts_query, warehouse_conn, params=(start_date, end_date))
                # Hype signals per day
                hype_counts_query = """
                    SELECT DATE(created_timestamp) as signal_date, COUNT(*) as hype_signals_count
                    FROM fact_hype_signals
                    WHERE DATE(created_timestamp) BETWEEN %s AND %s
                    GROUP BY DATE(created_timestamp)
                    ORDER BY signal_date;
                """
                hype_counts_df = pd.read_sql(hype_counts_query, warehouse_conn, params=(start_date, end_date))
                # Merge for display
                merged_counts = pd.merge(
                    reality_counts_df,
                    hype_counts_df,
                    on='signal_date',
                    how='outer'
                ).fillna(0).astype({'reality_signals_count': int, 'hype_signals_count': int})
                st.dataframe(merged_counts, use_container_width=True)
                if merged_counts.empty:
                    st.warning("No signal rows found in the last 7 days. Check your warehouse ETL and created_timestamp values.")
                else:
                    st.success(f"Found {int(merged_counts['reality_signals_count'].sum())} reality and {int(merged_counts['hype_signals_count'].sum())} hype signals in the last 7 days.")
                # Don't close the connection as it's managed by the DatabaseManager
            except Exception as e:
                st.error(f"Diagnostics query failed: {e}")
        
        # Use ChartBuilder to create the trend chart
        fig = chart_builder.create_index_trend_chart(dates, hype_values, reality_values)
        st.plotly_chart(fig, width='stretch')
        
        # Add trend information
        hype_trend_info = dashboard_utils.calculate_trend(hype_values)
        reality_trend_info = dashboard_utils.calculate_trend(reality_values)
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Hype Trend", hype_trend_info['direction'].title(), f"R² = {hype_trend_info['r_squared']:.3f}")
        with col2:
            st.metric("Reality Trend", reality_trend_info['direction'].title(), f"R² = {reality_trend_info['r_squared']:.3f}")
    
    with tab2:
        st.subheader("Divergence Analysis")
        
        # Calculate divergence values
        divergence_values = dashboard_utils.calculate_divergence(hype_values, reality_values)
        
        # Use ChartBuilder to create divergence chart
        fig = chart_builder.create_divergence_analysis_chart(dates, divergence_values, alert_threshold)
        st.plotly_chart(fig, width='stretch')
        
        # Volatility analysis
        volatility = dashboard_utils.calculate_volatility(divergence_values)
        fig_vol = chart_builder.create_volatility_chart(dates, volatility)
        st.plotly_chart(fig_vol, width='stretch')
    
    with tab3:
        st.subheader("Data Source Activity")

        # Derive real source stats from fact_hype_signals instead of hard-coded mock values
        try:
            query = """
                SELECT s.source_name,
                       COUNT(f.signal_id) as record_count
                FROM dim_source s
                LEFT JOIN fact_hype_signals f ON f.source_id = s.source_id
                GROUP BY s.source_name
                ORDER BY record_count DESC
            """
            df_sources = db_manager.execute_query(query)
            if not df_sources.empty:
                sources = df_sources["source_name"].tolist()
                activity = df_sources["record_count"].tolist()
                fig = chart_builder.create_source_activity_chart(sources, activity)
                st.plotly_chart(fig, width='stretch')

                # Build a simple status map for the component renderer
                source_status = {
                    row["source_name"]: {
                        "status": "active" if row["record_count"] > 0 else "no_data",
                        "last_update": "N/A",
                        "record_count": int(row["record_count"]),
                    }
                    for _, row in df_sources.iterrows()
                }
                dashboard_components.render_source_status(source_status)
            else:
                st.info("No source activity data available in database.")
        except Exception as e:
            st.error(f"Error loading data source activity from database: {e}")
    
    with tab4:
        st.subheader("Component Analysis")
        
        try:
            # Get component breakdown if available
            if hype_result.get('status') == 'success' and 'component_breakdown' in hype_result:
                component_scores = hype_result['component_breakdown']
            else:
                # Sample component data
                component_scores = {
                    'social_sentiment': 75.2,
                    'news_coverage': 68.4,
                    'research_activity': 45.8,
                    'developer_activity': 82.1,
                    'model_adoption': 39.7
                }
            
            # Use ChartBuilder to create component breakdown chart
            fig = chart_builder.create_component_breakdown_chart(component_scores)
            st.plotly_chart(fig, width='stretch')
            
            # Display detailed breakdown
            dashboard_components.render_component_breakdown(component_scores)
            
        except Exception as e:
            st.error(f"Error loading component analysis: {e}")
    
    # Data quality and system status
    st.header("🔧 System Status")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Data Quality")
        quality_metrics = {
            'completeness': 0.94,
            'freshness': 0.89,
            'consistency': 0.96,
            'validity': 0.92
        }
        
        dashboard_components.render_data_quality_panel(quality_metrics)
    
    with col2:
        st.subheader("System Health")
        health_metrics = {
            'cpu_usage': 45.2,
            'memory_usage': 67.8,
            'disk_usage': 23.1,
            'database_status': 'healthy',
            'api_status': {
                'Reddit API': 'up',
                'News API': 'up',
                'GitHub API': 'degraded',
                'ArXiv API': 'up'
            }
        }
        
        dashboard_components.render_system_health(health_metrics)
    
    # Historical comparison section
    st.header("📈 Historical Comparison")
    
    # Historical comparison from fact_indices if available
    try:
        hist_query = """
            SELECT
                date_trunc('week', calculation_timestamp) AS period_start,
                AVG(hype_index) AS hype_index,
                AVG(reality_index) AS reality_index,
                AVG(divergence) AS divergence,
                AVG(confidence_score) AS confidence
            FROM fact_indices
            GROUP BY period_start
            ORDER BY period_start DESC
            LIMIT 12
        """
        hist_df = db_manager.execute_query(hist_query)
        historical_periods = []
        if not hist_df.empty:
            for _, row in hist_df.iterrows():
                label = row["period_start"].strftime("%Y-%m-%d")
                historical_periods.append({
                    "period": label,
                    "hype_index": float(row["hype_index"]),
                    "reality_index": float(row["reality_index"]),
                    "divergence": float(row["divergence"]),
                    "confidence": float(row["confidence"]),
                })
        dashboard_components.render_historical_comparison({}, historical_periods)
    except Exception as e:
        st.error(f"Error loading historical comparison from database: {e}")
    
    # Footer
    st.markdown("---")
    st.markdown(
        f"**AI Hype Detection System v1.0.0** | "
        f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | "
        f"Data sources: 7 active | "
        f"Entities tracked: 50+ | "
        f"Calculation confidence: {confidence:.1%}"
    )

if __name__ == "__main__":
    main()