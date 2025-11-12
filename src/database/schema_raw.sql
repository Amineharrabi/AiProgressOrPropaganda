-- Raw data lake schema for db_raw
-- CREATE TABLE statements are appended automatically by DatabaseLoader
-- based on the first observed raw DataFrame for each data source.


CREATE TABLE IF NOT EXISTS public.raw_semantic_scholar (
    id TEXT,
    title TEXT,
    abstract TEXT,
    year BIGINT,
    publication_date TIMESTAMP,
    venue TEXT,
    citation_count BIGINT,
    reference_count BIGINT,
    influential_citation_count BIGINT,
    authors TEXT,
    author_count BIGINT,
    publication_types TEXT,
    fields_of_study TEXT,
    is_open_access BOOLEAN,
    has_pdf BOOLEAN,
    search_query TEXT,
    external_ids TEXT,
    primary_location TEXT
);

CREATE TABLE IF NOT EXISTS public.raw_yahoo_finance (
    "Date" TIMESTAMP,
    "Open" DOUBLE PRECISION,
    "High" DOUBLE PRECISION,
    "Low" DOUBLE PRECISION,
    "Close" DOUBLE PRECISION,
    "Volume" BIGINT,
    "Dividends" DOUBLE PRECISION,
    "Stock Splits" DOUBLE PRECISION,
    "Ticker" TEXT,
    "CompanyName" TEXT,
    "Sector" TEXT,
    "Industry" TEXT,
    "DailyReturn" DOUBLE PRECISION,
    "Volatility" DOUBLE PRECISION,
    "VolumeMA" DOUBLE PRECISION,
    "PriceMA20" DOUBLE PRECISION,
    "PriceMA50" DOUBLE PRECISION,
    "Trend" TEXT,
    "VolumeTrend" TEXT,
    extraction_timestamp TIMESTAMP,
    data_source TEXT
);

CREATE TABLE IF NOT EXISTS public.raw_reddit (
    id TEXT,
    title TEXT,
    selftext TEXT,
    author TEXT,
    created_utc DOUBLE PRECISION,
    score BIGINT,
    num_comments BIGINT,
    upvote_ratio DOUBLE PRECISION,
    subreddit TEXT,
    url TEXT,
    permalink TEXT,
    is_self BOOLEAN,
    over_18 BOOLEAN
);

CREATE TABLE IF NOT EXISTS public.raw_hackernews (
    id TEXT,
    title TEXT,
    url TEXT,
    points DOUBLE PRECISION,
    num_comments DOUBLE PRECISION,
    author TEXT,
    created_at TEXT,
    created_at_i DOUBLE PRECISION,
    story_text TEXT,
    _tags TEXT,
    search_keyword TEXT,
    summary TEXT,
    published TEXT,
    published_parsed TEXT,
    tags TEXT
);

CREATE TABLE IF NOT EXISTS public.raw_arxiv (
    id TEXT,
    title TEXT,
    summary TEXT,
    published TEXT,
    author TEXT,
    category TEXT,
    arxiv_id TEXT
);

CREATE TABLE IF NOT EXISTS public.raw_huggingface (
    id TEXT,
    name TEXT,
    gated BOOLEAN,
    inference TEXT,
    last_modified TEXT,
    likes BIGINT,
    private BOOLEAN,
    downloads BIGINT,
    tags TEXT,
    pipeline_tag TEXT,
    library_name TEXT,
    model_type TEXT,
    author TEXT,
    created_at TEXT,
    description TEXT,
    mask_token TEXT,
    sha TEXT
);

CREATE TABLE IF NOT EXISTS public.raw_github (
    id BIGINT,
    name TEXT,
    full_name TEXT,
    description TEXT,
    url TEXT,
    created_at TEXT,
    updated_at TEXT,
    pushed_at TEXT,
    language TEXT,
    stars BIGINT,
    forks BIGINT,
    open_issues BIGINT,
    size BIGINT,
    license TEXT,
    default_branch TEXT,
    search_query TEXT
);

CREATE TABLE IF NOT EXISTS public.raw_google_news (
    id TEXT,
    title TEXT,
    link TEXT,
    summary TEXT,
    published TEXT,
    author TEXT,
    source TEXT,
    search_term TEXT
);

CREATE TABLE IF NOT EXISTS public.raw_gdelt (
    url TEXT,
    url_mobile TEXT,
    title TEXT,
    published_date TEXT,
    image_url TEXT,
    domain TEXT,
    language TEXT,
    source_country TEXT,
    id TEXT,
    tone DOUBLE PRECISION,
    tone_classification TEXT,
    event_base_url TEXT
);

CREATE TABLE IF NOT EXISTS public.raw_gdelt_test (
    id TEXT,
    title TEXT,
    content TEXT,
    source TEXT,
    published_date TEXT,
    url TEXT
);

