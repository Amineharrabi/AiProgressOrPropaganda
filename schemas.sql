-- Table: public.fact_hype_signals

-- DROP TABLE IF EXISTS public.fact_hype_signals;

CREATE TABLE IF NOT EXISTS public.fact_hype_signals
(
    signal_id bigint NOT NULL,
    time_id bigint NOT NULL,
    entity_id bigint NOT NULL,
    source_id bigint NOT NULL,
    signal_type character varying(50) COLLATE pg_catalog."default" NOT NULL,
    metric_name character varying(100) COLLATE pg_catalog."default" NOT NULL,
    metric_value numeric(18,6),
    metric_unit character varying(20) COLLATE pg_catalog."default",
    raw_text text COLLATE pg_catalog."default",
    url character varying(1000) COLLATE pg_catalog."default",
    language character varying(5) COLLATE pg_catalog."default" DEFAULT 'en'::character varying,
    confidence_score numeric(3,2) DEFAULT 1.0,
    data_quality_score numeric(3,2) DEFAULT 1.0,
    created_timestamp timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    loading_timestamp timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fact_hype_signals_pkey PRIMARY KEY (signal_id)
)

TABLESPACE pg_default;

ALTER TABLE IF EXISTS public.fact_hype_signals
    OWNER to postgres;
-- Index: idx_fact_hype_signals_created_ts

-- DROP INDEX IF EXISTS public.idx_fact_hype_signals_created_ts;

CREATE INDEX IF NOT EXISTS idx_fact_hype_signals_created_ts
    ON public.fact_hype_signals USING btree
    (created_timestamp ASC NULLS LAST)
    TABLESPACE pg_default;
-- Index: idx_fact_hype_signals_entity_id

-- DROP INDEX IF EXISTS public.idx_fact_hype_signals_entity_id;

CREATE INDEX IF NOT EXISTS idx_fact_hype_signals_entity_id
    ON public.fact_hype_signals USING btree
    (entity_id ASC NULLS LAST)
    TABLESPACE pg_default;
-- Index: idx_fact_hype_signals_source_id

-- DROP INDEX IF EXISTS public.idx_fact_hype_signals_source_id;

CREATE INDEX IF NOT EXISTS idx_fact_hype_signals_source_id
    ON public.fact_hype_signals USING btree
    (source_id ASC NULLS LAST)
    TABLESPACE pg_default;
-- Index: idx_fact_hype_signals_time_id

-- DROP INDEX IF EXISTS public.idx_fact_hype_signals_time_id;

CREATE INDEX IF NOT EXISTS idx_fact_hype_signals_time_id
    ON public.fact_hype_signals USING btree
    (time_id ASC NULLS LAST)
    TABLESPACE pg_default;

    
    -- Table: public.fact_index_components

-- DROP TABLE IF EXISTS public.fact_index_components;

CREATE TABLE IF NOT EXISTS public.fact_index_components
(
    component_id bigint NOT NULL,
    index_id bigint NOT NULL,
    time_id bigint NOT NULL,
    entity_id bigint NOT NULL,
    component_name character varying(100) COLLATE pg_catalog."default" NOT NULL,
    component_value numeric(18,6) NOT NULL,
    weight numeric(5,4) NOT NULL,
    created_timestamp timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fact_index_components_pkey PRIMARY KEY (component_id)
)

TABLESPACE pg_default;

ALTER TABLE IF EXISTS public.fact_index_components
    OWNER to postgres;


-- Table: public.fact_indices

-- DROP TABLE IF EXISTS public.fact_indices;

CREATE TABLE IF NOT EXISTS public.fact_indices
(
    index_id bigint NOT NULL,
    time_id bigint NOT NULL,
    entity_id bigint NOT NULL,
    hype_index numeric(6,2) NOT NULL,
    reality_index numeric(6,2) NOT NULL,
    divergence numeric(6,2) NOT NULL,
    confidence_score numeric(3,2) NOT NULL,
    calculation_method character varying(50) COLLATE pg_catalog."default" NOT NULL,
    data_points_used integer NOT NULL,
    calculation_timestamp timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    alert_level character varying(20) COLLATE pg_catalog."default" NOT NULL DEFAULT 'normal'::character varying,
    CONSTRAINT fact_indices_pkey PRIMARY KEY (index_id)
)

TABLESPACE pg_default;

ALTER TABLE IF EXISTS public.fact_indices
    OWNER to postgres;
-- Index: idx_fact_indices_calc_ts

-- DROP INDEX IF EXISTS public.idx_fact_indices_calc_ts;

CREATE INDEX IF NOT EXISTS idx_fact_indices_calc_ts
    ON public.fact_indices USING btree
    (calculation_timestamp ASC NULLS LAST)
    TABLESPACE pg_default;
-- Index: idx_fact_indices_entity_id

-- DROP INDEX IF EXISTS public.idx_fact_indices_entity_id;

CREATE INDEX IF NOT EXISTS idx_fact_indices_entity_id
    ON public.fact_indices USING btree
    (entity_id ASC NULLS LAST)
    TABLESPACE pg_default;
-- Index: idx_fact_indices_time_id

-- DROP INDEX IF EXISTS public.idx_fact_indices_time_id;

CREATE INDEX IF NOT EXISTS idx_fact_indices_time_id
    ON public.fact_indices USING btree
    (time_id ASC NULLS LAST)
    TABLESPACE pg_default;


-- Table: public.fact_reality_signals

-- DROP TABLE IF EXISTS public.fact_reality_signals;

CREATE TABLE IF NOT EXISTS public.fact_reality_signals
(
    reality_signal_id bigint NOT NULL,
    time_id bigint NOT NULL,
    entity_id bigint NOT NULL,
    metric_name character varying(100) COLLATE pg_catalog."default" NOT NULL,
    metric_value numeric(18,6) NOT NULL,
    metric_unit character varying(20) COLLATE pg_catalog."default" NOT NULL,
    provenance character varying(100) COLLATE pg_catalog."default" NOT NULL,
    confidence_score numeric(3,2) DEFAULT 1.0,
    data_quality_score numeric(3,2) DEFAULT 1.0,
    created_timestamp timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fact_reality_signals_pkey PRIMARY KEY (reality_signal_id)
)

TABLESPACE pg_default;

ALTER TABLE IF EXISTS public.fact_reality_signals
    OWNER to postgres;
-- Index: idx_fact_reality_signals_entity_id

-- DROP INDEX IF EXISTS public.idx_fact_reality_signals_entity_id;

CREATE INDEX IF NOT EXISTS idx_fact_reality_signals_entity_id
    ON public.fact_reality_signals USING btree
    (entity_id ASC NULLS LAST)
    TABLESPACE pg_default;
-- Index: idx_fact_reality_signals_time_id

-- DROP INDEX IF EXISTS public.idx_fact_reality_signals_time_id;

CREATE INDEX IF NOT EXISTS idx_fact_reality_signals_time_id
    ON public.fact_reality_signals USING btree
    (time_id ASC NULLS LAST)
    TABLESPACE pg_default;


-- Table: public.dim_time

-- DROP TABLE IF EXISTS public.dim_time;

CREATE TABLE IF NOT EXISTS public.dim_time
(
    time_id bigint,
    date date,
    week bigint,
    month bigint,
    year bigint,
    unix_timestamp bigint,
    is_business_day boolean,
    quarter bigint,
    day_of_week bigint,
    created_timestamp timestamp without time zone
)

TABLESPACE pg_default;

ALTER TABLE IF EXISTS public.dim_time
    OWNER to postgres;
-- Index: idx_dim_time_date

-- DROP INDEX IF EXISTS public.idx_dim_time_date;

CREATE INDEX IF NOT EXISTS idx_dim_time_date
    ON public.dim_time USING btree
    (date ASC NULLS LAST)
    TABLESPACE pg_default;
-- Index: idx_dim_time_unix_ts

-- DROP INDEX IF EXISTS public.idx_dim_time_unix_ts;

CREATE INDEX IF NOT EXISTS idx_dim_time_unix_ts
    ON public.dim_time USING btree
    (unix_timestamp ASC NULLS LAST)
    TABLESPACE pg_default;


-- Table: public.dim_source

-- DROP TABLE IF EXISTS public.dim_source;

CREATE TABLE IF NOT EXISTS public.dim_source
(
    source_id bigint,
    source_name text COLLATE pg_catalog."default",
    source_type text COLLATE pg_catalog."default",
    api_endpoint text COLLATE pg_catalog."default",
    description text COLLATE pg_catalog."default",
    reliability_score double precision,
    is_active boolean,
    created_timestamp timestamp without time zone
)

TABLESPACE pg_default;

ALTER TABLE IF EXISTS public.dim_source
    OWNER to postgres;


-- Table: public.dim_entity

-- DROP TABLE IF EXISTS public.dim_entity;

CREATE TABLE IF NOT EXISTS public.dim_entity
(
    entity_id bigint,
    entity_type text COLLATE pg_catalog."default",
    ticker text COLLATE pg_catalog."default",
    name text COLLATE pg_catalog."default",
    industry text COLLATE pg_catalog."default",
    tags text COLLATE pg_catalog."default",
    description text COLLATE pg_catalog."default",
    founded_year double precision,
    is_active boolean,
    created_timestamp timestamp without time zone
)

TABLESPACE pg_default;

ALTER TABLE IF EXISTS public.dim_entity
    OWNER to postgres;