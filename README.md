# AI Hype Detection System

Zero-cost AI Hype Detection System that tracks multiple sources to compute Hype and Reality indices and shows divergence in a real-time Streamlit dashboard.

## Overview

The system monitors multiple sources to detect AI hype cycles by calculating:
- **Hype Index**: social sentiment, news coverage, research and developer activity
- **Reality Index**: financial performance, adoption/usage, technical validation
- **Divergence**: gap between hype and reality with alerting

## Architecture

```
┌─────────────────┐     ┌────────────────────────────┐     ┌──────────────────────┐
│   Data Sources  │ ───▶│   Raw Data Lake (Postgres) │ ───▶│ Warehouse (Postgres) │
└─────────────────┘     └────────────────────────────┘     └──────────────────────┘
                                      │                                   │
                                      ▼                                   ▼
                            ┌─────────────────┐                 ┌─────────────────┐
                            │ Index Engine    │                 │ Dashboard       │
                            │ (Hype/Reality)  │                 │ (Streamlit)     │
                            └─────────────────┘                 └─────────────────┘
```

## Data Sources

- **Financial**: Yahoo Finance (yfinance)
- **Social/Community**: Reddit (PRAW), Hacker News RSS
- **News/Media**: Google News RSS, GDELT (via gdeltdoc)
- **Research/Models**: arXiv API, Hugging Face hub
- **Development**: GitHub repositories

## Tech Stack

- **Databases**: Postgres (raw lake and warehouse)
- **Data/Analytics**: pandas, NumPy, scikit-learn, statsmodels, ruptures, tsfresh
- **Orchestration**: lightweight Python jobs (no Prefect dependency)
- **Dashboard**: Streamlit with Plotly
- **Access**: SQLAlchemy + psycopg2-binary
- **Testing**: pytest (+ coverage)

## Quick Start

### Prerequisites

- Python 3.10+
- Postgres running locally or accessible over network
- pip (or conda)

### Installation

1. Clone and create a virtual environment
```bash
git clone <repository-url>
cd ai-hype-detector
python -m venv venv
# Windows PowerShell
venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Configure Postgres environment variables (PowerShell examples)
```powershell
$env:PG_HOST="localhost"
$env:PG_PORT="5432"
$env:PG_USER="postgres"
$env:PG_PASSWORD="your_password"
$env:PG_DB_RAW="db_raw"
$env:PG_DB_WAREHOUSE="db_warehouse"
$env:PG_SCHEMA="public"
```
Alternatively run:
```bash
python setup_postgres_env.py
```

3. Create databases and initialize warehouse schema
- Create the two databases (names must match env): `db_raw` and `db_warehouse`.
- Initialize the warehouse schema:
```bash
# psql example
psql -h %PG_HOST% -U %PG_USER% -d %PG_DB_WAREHOUSE% -f schemas.sql
```

4. (Optional) API keys via `.env`
Create `.env` and add any keys you need (see API Keys section). The app loads `.env` automatically.

5. Run the dashboard
```bash
streamlit run app.py
```
<img width="450" height="200" alt="image" src="https://github.com/user-attachments/assets/58a562aa-bfd0-46eb-b7f1-ab44ca945aea" />
<img width="450" height="200" alt="image" src="https://github.com/user-attachments/assets/96dff2bb-b307-452f-b862-82807874e1c6" />


## Project Structure

```
ai-hype-detector/
├── app.py                     # Streamlit dashboard

├── requirements.txt           # Python dependencies
├── .gitignore                # Git ignore rules
├── README.md                 # This file
├── setup.py                  # Package setup
├── src/                      # Source code
│   ├── __init__.py
│   ├── data_sources/         # Data source connectors
│   ├── indices/              # Index calculation engine
│   ├── database/             # Postgres access (SQLAlchemy), loaders and DDL

│   └── dashboard/            # Dashboard components
├── data/                     # Local artifacts (Postgres is the primary store)

├── notebooks/                # Analysis notebooks
├── tests/                    # Test suite
├── config/                   # Configuration files
└── docs/                     # Documentation
```

## Usage

### Running the Dashboard

1. Start Streamlit
```bash
streamlit run app.py
```
2. Open `http://localhost:8501`
3. Tabs include:
   - Index trends and confidence
   - Divergence and volatility
   - Data source activity (from warehouse)
   - Component breakdown

### Data Pipeline

Lightweight Python jobs (per source) extract and normalize data, writing raw snapshots to `db_raw` and curated facts/dims to `db_warehouse`. Index calculators read from the warehouse.

### Custom Analysis

Use the notebooks directory for custom analysis:
```bash
jupyter notebook notebooks/
```

## Configuration

- `config/config.yaml`: data source toggles, index weights, dashboard settings
- Database connection is controlled via environment variables (PG_*) rather than YAML

## API Keys (Optional)

Some sources can use API keys for higher limits/access. Add to `.env`:
```bash
REDDIT_CLIENT_ID=...
REDDIT_CLIENT_SECRET=...
GOOGLE_NEWS_API_KEY=...
SEMANTIC_SCHOLAR_API_KEY=...
```

## Testing

```bash
pytest -q
```
Notes:
- Tests marked `database` require a reachable Postgres with correct env (see pytest.ini markers).
- Ensure schemas are applied to the warehouse before running integration tests.

## Development

### Code Style

Tools:
- black
- flake8
- mypy

Run:
```bash
black src/ tests/
flake8 src/ tests/
mypy src/
```

### Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Run the test suite
6. Submit a pull request

## Performance

- Ingestion throughput depends on source limits
- Index refresh is on-demand in the app and via scheduled jobs (external)
- Dashboard loads quickly with Plotly-based charts

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For issues or questions:
- Open a GitHub issue
- Check logs in `logs/`
- See Troubleshooting below

## Roadmap

- [ ] Automated alerting from divergence thresholds
- [ ] Additional sources (LinkedIn, YouTube)
- [ ] Expanded entity coverage and mapping
- [ ] Packaging and Docker setup

## Troubleshooting

- **Cannot connect to database**: verify `PG_*` env vars and that Postgres is running. Test with `python setup_postgres_env.py`.
- **No data in charts**: check warehouse tables exist and contain data (`schemas.sql` applied; ingestion jobs ran).
- **Encoding errors on load**: raw loaders coerce text to UTF-8; ensure your Postgres `client_encoding` is UTF8.
- **Windows PowerShell**: prefer `venv\Scripts\Activate.ps1`. If execution policy blocks, run PowerShell as Admin and `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
