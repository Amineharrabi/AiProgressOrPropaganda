"""
Custom styles and CSS for AI Hype Detection Dashboard
"""

class DashboardStyles:
    """Custom styling for dashboard components"""
    
    def __init__(self):
        self.color_palette = {
            'primary': '#1f77b4',      # Blue
            'secondary': '#ff7f0e',    # Orange
            'success': '#2ca02c',      # Green
            'warning': '#d62728',      # Red
            'info': '#9467bd',         # Purple
            'light': '#f7f7f7',        # Light gray
            'dark': '#2f2f2f',         # Dark gray
            'hype': '#ff4757',         # Hype red
            'reality': '#3742fa',      # Reality blue
            'divergence': '#ffa502'    # Divergence orange
        }
    
    def get_main_header_style(self) -> str:
        """CSS for main header"""
        return f"""
        <style>
        .main-header {{
            font-size: 2.5rem;
            color: {self.color_palette['primary']};
            text-align: center;
            margin-bottom: 2rem;
            font-weight: bold;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
        }}
        </style>
        """
    
    def get_metric_container_style(self) -> str:
        """CSS for metric containers"""
        return f"""
        <style>
        .metric-container {{
            background-color: {self.color_palette['light']};
            padding: 1rem;
            border-radius: 0.5rem;
            margin: 0.5rem 0;
            border-left: 4px solid {self.color_palette['primary']};
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        </style>
        """
    
    def get_alert_box_style(self) -> str:
        """CSS for alert boxes"""
        return f"""
        <style>
        .alert-box {{
            background-color: #fff3cd;
            border: 1px solid #ffeaa7;
            padding: 1rem;
            border-radius: 0.5rem;
            margin: 1rem 0;
            border-left: 4px solid {self.color_palette['warning']};
        }}
        .alert-box h4 {{
            margin: 0 0 0.5rem 0;
            color: {self.color_palette['warning']};
        }}
        </style>
        """
    
    def get_success_box_style(self) -> str:
        """CSS for success boxes"""
        return f"""
        <style>
        .success-box {{
            background-color: #d4edda;
            border: 1px solid #c3e6cb;
            padding: 1rem;
            border-radius: 0.5rem;
            margin: 1rem 0;
            border-left: 4px solid {self.color_palette['success']};
        }}
        .success-box h4 {{
            margin: 0 0 0.5rem 0;
            color: {self.color_palette['success']};
        }}
        </style>
        """
    
    def get_index_card_style(self) -> str:
        """CSS for index display cards"""
        return f"""
        <style>
        .index-card {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border-radius: 10px;
            padding: 1.5rem;
            margin: 0.5rem 0;
            color: white;
            text-align: center;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }}
        .hype-card {{
            background: linear-gradient(135deg, {self.color_palette['hype']} 0%, #ff3838 100%);
        }}
        .reality-card {{
            background: linear-gradient(135deg, {self.color_palette['reality']} 0%, #5f27cd 100%);
        }}
        .divergence-card {{
            background: linear-gradient(135deg, {self.color_palette['divergence']} 0%, #ff6348 100%);
        }}
        </style>
        """
    
    def get_sidebar_style(self) -> str:
        """CSS for sidebar styling"""
        return f"""
        <style>
        .css-1d391kg {{
            background-color: {self.color_palette['light']};
        }}
        .css-1v3fvcr {{
            background-color: {self.color_palette['primary']};
            color: white;
        }}
        .stSelectbox > div > div > select {{
            background-color: {self.color_palette['light']};
        }}
        .stSlider > div > div > div {{
            background-color: {self.color_palette['primary']};
        }}
        </style>
        """
    
    def get_chart_style(self) -> str:
        """CSS for chart containers"""
        return f"""
        <style>
        .chart-container {{
            background-color: white;
            border-radius: 8px;
            padding: 1rem;
            margin: 1rem 0;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .plotly-graph-div {{
            border-radius: 8px;
        }}
        </style>
        """
    
    def get_data_source_status_style(self) -> str:
        """CSS for data source status indicators"""
        return f"""
        <style>
        .source-status {{
            padding: 0.75rem;
            border-radius: 6px;
            margin: 0.5rem 0;
            border: 1px solid #ddd;
        }}
        .source-active {{
            background-color: #d4edda;
            border-color: {self.color_palette['success']};
        }}
        .source-warning {{
            background-color: #fff3cd;
            border-color: {self.color_palette['warning']};
        }}
        .source-error {{
            background-color: #f8d7da;
            border-color: #dc3545;
        }}
        </style>
        """
    
    def get_progress_bar_style(self) -> str:
        """CSS for custom progress bars"""
        return f"""
        <style>
        .custom-progress {{
            background-color: #e9ecef;
            border-radius: 10px;
            overflow: hidden;
            margin: 0.5rem 0;
        }}
        .custom-progress-bar {{
            height: 20px;
            border-radius: 10px;
            transition: width 0.3s ease;
        }}
        .progress-high {{
            background: linear-gradient(90deg, {self.color_palette['success']}, #20c997);
        }}
        .progress-medium {{
            background: linear-gradient(90deg, {self.color_palette['warning']}, #ffc107);
        }}
        .progress-low {{
            background: linear-gradient(90deg, {self.color_palette['warning']}, #dc3545);
        }}
        </style>
        """
    
    def get_tooltip_style(self) -> str:
        """CSS for custom tooltips"""
        return f"""
        <style>
        .custom-tooltip {{
            position: relative;
            display: inline-block;
        }}
        .custom-tooltip .tooltiptext {{
            visibility: hidden;
            width: 200px;
            background-color: {self.color_palette['dark']};
            color: white;
            text-align: center;
            border-radius: 6px;
            padding: 8px;
            position: absolute;
            z-index: 1;
            bottom: 125%;
            left: 50%;
            margin-left: -100px;
            opacity: 0;
            transition: opacity 0.3s;
            font-size: 0.875rem;
        }}
        .custom-tooltip:hover .tooltiptext {{
            visibility: visible;
            opacity: 1;
        }}
        </style>
        """
    
    def get_mobile_responsive_style(self) -> str:
        """CSS for mobile responsiveness"""
        return f"""
        <style>
        @media (max-width: 768px) {{
            .main-header {{
                font-size: 1.8rem;
            }}
            .metric-container {{
                padding: 0.75rem;
            }}
            .css-1v3fvcr {{
                padding: 1rem 0.5rem;
            }}
        }}
        @media (max-width: 480px) {{
            .main-header {{
                font-size: 1.5rem;
            }}
            .index-card {{
                padding: 1rem;
            }}
        }}
        </style>
        """
    
    def get_dark_mode_style(self) -> str:
        """CSS for dark mode theme"""
        return f"""
        <style>
        @media (prefers-color-scheme: dark) {{
            .main {{
                background-color: {self.color_palette['dark']};
                color: white;
            }}
            .metric-container {{
                background-color: #404040;
                color: white;
            }}
            .chart-container {{
                background-color: #404040;
            }}
            .stTextInput > div > div > input {{
                background-color: #404040;
                color: white;
            }}
        }}
        </style>
        """
    
    def get_animation_style(self) -> str:
        """CSS for smooth animations"""
        return f"""
        <style>
        .fade-in {{
            animation: fadeIn 0.5s ease-in;
        }}
        @keyframes fadeIn {{
            from {{ opacity: 0; transform: translateY(20px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}
        .slide-in {{
            animation: slideIn 0.3s ease-out;
        }}
        @keyframes slideIn {{
            from {{ transform: translateX(-100%); }}
            to {{ transform: translateX(0); }}
        }}
        .pulse {{
            animation: pulse 2s infinite;
        }}
        @keyframes pulse {{
            0% {{ transform: scale(1); }}
            50% {{ transform: scale(1.05); }}
            100% {{ transform: scale(1); }}
        }}
        </style>
        """
    
    def get_confidence_indicator_style(self) -> str:
        """CSS for confidence indicators"""
        return f"""
        <style>
        .confidence-indicator {{
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 1rem;
            border-radius: 8px;
            margin: 0.5rem 0;
            font-weight: bold;
        }}
        .confidence-high {{
            background-color: rgba({self.color_palette['success']}, 0.1);
            border: 2px solid {self.color_palette['success']};
            color: {self.color_palette['success']};
        }}
        .confidence-medium {{
            background-color: rgba({self.color_palette['warning']}, 0.1);
            border: 2px solid {self.color_palette['warning']};
            color: {self.color_palette['warning']};
        }}
        .confidence-low {{
            background-color: rgba({self.color_palette['warning']}, 0.1);
            border: 2px solid {self.color_palette['warning']};
            color: {self.color_palette['warning']};
        }}
        </style>
        """
    
    def get_system_health_style(self) -> str:
        """CSS for system health indicators"""
        return f"""
        <style>
        .health-indicator {{
            display: inline-flex;
            align-items: center;
            padding: 0.5rem 1rem;
            border-radius: 20px;
            font-size: 0.875rem;
            font-weight: 500;
        }}
        .health-healthy {{
            background-color: rgba({self.color_palette['success']}, 0.1);
            color: {self.color_palette['success']};
        }}
        .health-warning {{
            background-color: rgba({self.color_palette['warning']}, 0.1);
            color: {self.color_palette['warning']};
        }}
        .health-error {{
            background-color: rgba(220, 53, 69, 0.1);
            color: #dc3545;
        }}
        .health-dot {{
            width: 8px;
            height: 8px;
            border-radius: 50%;
            margin-right: 0.5rem;
        }}
        .dot-healthy {{
            background-color: {self.color_palette['success']};
        }}
        .dot-warning {{
            background-color: {self.color_palette['warning']};
        }}
        .dot-error {{
            background-color: #dc3545;
        }}
        </style>
        """
    
    def get_all_styles(self) -> str:
        """Get all custom styles combined"""
        return (
            self.get_main_header_style() +
            self.get_metric_container_style() +
            self.get_alert_box_style() +
            self.get_success_box_style() +
            self.get_index_card_style() +
            self.get_sidebar_style() +
            self.get_chart_style() +
            self.get_data_source_status_style() +
            self.get_progress_bar_style() +
            self.get_tooltip_style() +
            self.get_confidence_indicator_style() +
            self.get_system_health_style() +
            self.get_mobile_responsive_style() +
            self.get_dark_mode_style() +
            self.get_animation_style()
        )
    
    def inject_custom_css(self):
        """Inject custom CSS into Streamlit page"""
        import streamlit as st
        
        st.markdown(self.get_all_styles(), unsafe_allow_html=True)
    
    def get_chart_colors(self) -> dict:
        """Get color scheme for charts"""
        return {
            'hype': self.color_palette['hype'],
            'reality': self.color_palette['reality'],
            'divergence': self.color_palette['divergence'],
            'primary': self.color_palette['primary'],
            'secondary': self.color_palette['secondary'],
            'success': self.color_palette['success'],
            'warning': self.color_palette['warning'],
            'info': self.color_palette['info']
        }
    
    def get_status_colors(self) -> dict:
        """Get colors for different status levels"""
        return {
            'active': self.color_palette['success'],
            'warning': self.color_palette['warning'],
            'error': '#dc3545',
            'inactive': '#6c757d'
        }