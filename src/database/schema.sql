-- AI Hype Detection System Database Schema
-- Star Schema for Hype and Reality Index Analysis

-- Dimension Tables (No foreign key constraints for easier initialization)

-- Time dimension for temporal analysis
CREATE TABLE IF NOT EXISTS dim_time (
    time_id BIGINT PRIMARY KEY,
    date DATE NOT NULL,
    week INTEGER NOT NULL,
    month INTEGER NOT NULL,
    year INTEGER NOT NULL,
    unix_timestamp BIGINT NOT NULL,
    is_business_day BOOLEAN NOT NULL DEFAULT TRUE,
    quarter INTEGER NOT NULL,
    day_of_week INTEGER NOT NULL,
    created_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Entity dimension for AI companies, technologies, etc.
CREATE TABLE IF NOT EXISTS dim_entity (
    entity_id BIGINT PRIMARY KEY,
    entity_type VARCHAR(50) NOT NULL, -- 'company', 'technology', 'platform'
    ticker VARCHAR(10), -- Stock ticker if applicable
    name VARCHAR(255) NOT NULL,
    industry VARCHAR(100),
    tags VARCHAR(500), -- JSON array of tags
    description TEXT,
    founded_year INTEGER,
    is_active BOOLEAN DEFAULT TRUE,
    created_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Data source dimension
CREATE TABLE IF NOT EXISTS dim_source (
    source_id BIGINT PRIMARY KEY,
    source_name VARCHAR(100) NOT NULL,
    source_type VARCHAR(50) NOT NULL, -- 'financial', 'social', 'academic', 'news'
    api_endpoint VARCHAR(500),
    description TEXT,
    reliability_score DECIMAL(3,2) DEFAULT 1.0,
    is_active BOOLEAN DEFAULT TRUE,
    created_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Fact Tables (No foreign key constraints for easier initialization)

-- Hype signals fact table - all external signals about AI hype
CREATE TABLE IF NOT EXISTS fact_hype_signals (
    signal_id BIGINT PRIMARY KEY,
    time_id BIGINT NOT NULL,
    entity_id BIGINT NOT NULL,
    source_id BIGINT NOT NULL,
    signal_type VARCHAR(50) NOT NULL, -- 'financial', 'social_sentiment', 'news', etc.
    metric_name VARCHAR(100) NOT NULL,
    metric_value DECIMAL(18,6), -- Flexible numeric value
    metric_unit VARCHAR(20), -- 'USD', 'score', 'count', etc.
    raw_text TEXT, -- Original content
    url VARCHAR(1000), -- Source URL
    language VARCHAR(5) DEFAULT 'en',
    confidence_score DECIMAL(3,2) DEFAULT 1.0, -- 0.0 to 1.0
    data_quality_score DECIMAL(3,2) DEFAULT 1.0,
    created_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    loading_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Reality signals fact table - actual performance/usage metrics
CREATE TABLE IF NOT EXISTS fact_reality_signals (
    reality_signal_id BIGINT PRIMARY KEY,
    time_id BIGINT NOT NULL,
    entity_id BIGINT NOT NULL,
    metric_name VARCHAR(100) NOT NULL,
    metric_value DECIMAL(18,6) NOT NULL,
    metric_unit VARCHAR(20) NOT NULL,
    provenance VARCHAR(100) NOT NULL, -- Where the data came from
    confidence_score DECIMAL(3,2) DEFAULT 1.0,
    data_quality_score DECIMAL(3,2) DEFAULT 1.0,
    created_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Calculated indices fact table
CREATE TABLE IF NOT EXISTS fact_indices (
    index_id BIGINT PRIMARY KEY,
    time_id BIGINT NOT NULL,
    entity_id BIGINT NOT NULL,
    hype_index DECIMAL(6,2) NOT NULL, -- Calculated hype score
    reality_index DECIMAL(6,2) NOT NULL, -- Calculated reality score
    divergence DECIMAL(6,2) NOT NULL, -- hype_index - reality_index
    confidence_score DECIMAL(3,2) NOT NULL, -- Confidence in calculation
    calculation_method VARCHAR(50) NOT NULL, -- 'weighted_average', 'ml_model', etc.
    data_points_used INTEGER NOT NULL,
    calculation_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    alert_level VARCHAR(20) NOT NULL DEFAULT 'normal' -- 'normal', 'warning', 'critical'
);

-- Additional supporting tables

-- Index components table for detailed breakdown
CREATE TABLE IF NOT EXISTS fact_index_components (
    component_id BIGINT PRIMARY KEY,
    index_id BIGINT NOT NULL,
    time_id BIGINT NOT NULL,
    entity_id BIGINT NOT NULL,
    component_name VARCHAR(100) NOT NULL,
    component_value DECIMAL(18,6) NOT NULL,
    weight DECIMAL(5,4) NOT NULL, -- Weight in overall calculation
    created_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Data quality metrics table
CREATE TABLE IF NOT EXISTS dim_data_quality (
    quality_check_id BIGINT PRIMARY KEY,
    table_name VARCHAR(100) NOT NULL,
    record_count INTEGER NOT NULL,
    null_percentage DECIMAL(5,2),
    duplicate_percentage DECIMAL(5,2),
    validation_errors INTEGER DEFAULT 0,
    check_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    overall_quality_score DECIMAL(3,2)
);

-- ETL audit table
CREATE TABLE IF NOT EXISTS etl_audit (
    audit_id BIGINT PRIMARY KEY,
    pipeline_name VARCHAR(100) NOT NULL,
    step_name VARCHAR(100) NOT NULL,
    source_system VARCHAR(100) NOT NULL,
    records_processed INTEGER NOT NULL,
    records_loaded INTEGER NOT NULL,
    records_failed INTEGER DEFAULT 0,
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP NOT NULL,
    status VARCHAR(20) NOT NULL, -- 'success', 'failed', 'partial'
    error_message TEXT,
    execution_time_seconds DECIMAL(10,2)
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_fact_hype_signals_time_id ON fact_hype_signals(time_id);
CREATE INDEX IF NOT EXISTS idx_fact_hype_signals_entity_id ON fact_hype_signals(entity_id);
CREATE INDEX IF NOT EXISTS idx_fact_hype_signals_source_id ON fact_hype_signals(source_id);
CREATE INDEX IF NOT EXISTS idx_fact_hype_signals_created_ts ON fact_hype_signals(created_timestamp);

CREATE INDEX IF NOT EXISTS idx_fact_reality_signals_time_id ON fact_reality_signals(time_id);
CREATE INDEX IF NOT EXISTS idx_fact_reality_signals_entity_id ON fact_reality_signals(entity_id);

CREATE INDEX IF NOT EXISTS idx_fact_indices_time_id ON fact_indices(time_id);
CREATE INDEX IF NOT EXISTS idx_fact_indices_entity_id ON fact_indices(entity_id);
CREATE INDEX IF NOT EXISTS idx_fact_indices_calc_ts ON fact_indices(calculation_timestamp);

CREATE INDEX IF NOT EXISTS idx_dim_time_date ON dim_time(date);
CREATE INDEX IF NOT EXISTS idx_dim_time_unix_ts ON dim_time(unix_timestamp);