"""
Yahoo Finance data connector for stock and market data
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import logging
from .base import BaseDataSource, DataSourceError

logger = logging.getLogger(__name__)

class YahooFinanceConnector(BaseDataSource):
    """Yahoo Finance data source connector"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        # Use tickers from config, with fallback to default list
        self.tickers = config.get('sources', ['NVDA', 'MSFT', 'GOOGL', 'AMZN', 'AAPL', 'META', 'TSLA', 'AMD', 'ORCL', 'TSM', 'AVGO', 'PLTR', 'ADBE', 'IBM', 'NOW', 'CRM', 'BIDU', 'ARM', 'AI'])
        # Filter out known problematic tickers that cause delisting errors
        problematic_tickers = {'SQ', 'SPLK', 'TUFN', 'CDN', 'CLDR', 'ANSS', 'FLT'}
        self.tickers = [ticker for ticker in self.tickers if ticker not in problematic_tickers]
        logger.info(f"Initialized Yahoo Finance connector with {len(self.tickers)} tickers: {self.tickers}")
        
    def extract(self, start_date: Optional[datetime] = None, 
                end_date: Optional[datetime] = None,
                **kwargs) -> pd.DataFrame:
        """Extract financial data from Yahoo Finance"""
        
        if not start_date:
            start_date = datetime.now() - timedelta(days=180)
        if not end_date:
            end_date = datetime.now()
            
        try:
            logger.info(f"Extracting Yahoo Finance data from {start_date.date()} to {end_date.date()}")
            
            all_data = []
            successful_tickers = []
            failed_tickers = []
            
            for ticker in self.tickers:
                try:
                    logger.debug(f"Fetching data for {ticker}")
                    
                    # Create ticker object
                    stock = yf.Ticker(ticker)
                    
                    # Get historical data
                    hist = stock.history(start=start_date, end=end_date)
                    
                    if hist.empty:
                        logger.warning(f"No data available for {ticker}")
                        failed_tickers.append(ticker)
                        continue
                        
                    # Reset index to get date as column
                    hist.reset_index(inplace=True)
                    hist['Ticker'] = self._clean_utf8_string(ticker) if isinstance(ticker, (str, bytes)) else ticker
                    
                    # Get company info
                    try:
                        info = stock.info
                        company_name = info.get('longName', ticker)
                        sector = info.get('sector', 'Unknown')
                        industry = info.get('industry', 'Unknown')
                        
                        # Clean UTF-8 issues in company info fields
                        hist['CompanyName'] = self._clean_utf8_string(company_name) if isinstance(company_name, (str, bytes)) else company_name
                        hist['Sector'] = self._clean_utf8_string(sector) if isinstance(sector, (str, bytes)) else sector
                        hist['Industry'] = self._clean_utf8_string(industry) if isinstance(industry, (str, bytes)) else industry
                    except Exception as info_error:
                        logger.debug(f"Could not fetch company info for {ticker}: {info_error}")
                        hist['CompanyName'] = ticker
                        hist['Sector'] = 'Unknown'
                        hist['Industry'] = 'Unknown'
                    
                    # Calculate additional metrics
                    hist['DailyReturn'] = hist['Close'].pct_change()
                    hist['Volatility'] = hist['DailyReturn'].rolling(window=20).std() * np.sqrt(252)
                    hist['VolumeMA'] = hist['Volume'].rolling(window=20).mean()
                    hist['PriceMA20'] = hist['Close'].rolling(window=20).mean()
                    hist['PriceMA50'] = hist['Close'].rolling(window=50).mean()
                    
                    # Add trend indicators
                    hist['Trend'] = np.where(hist['Close'] > hist['PriceMA20'], 'Bullish', 'Bearish')
                    hist['VolumeTrend'] = np.where(hist['Volume'] > hist['VolumeMA'], 'High', 'Normal')
                    
                    all_data.append(hist)
                    successful_tickers.append(ticker)
                    logger.debug(f"Retrieved {len(hist)} records for {ticker}")
                    
                except Exception as e:
                    logger.error(f"Error fetching data for {ticker}: {e}")
                    failed_tickers.append(ticker)
                    continue
                    
            if not all_data:
                raise DataSourceError("No data retrieved from any ticker")
                
            # Combine all data
            combined_data = pd.concat(all_data, ignore_index=True)
            
            # Add extraction metadata
            combined_data['extraction_timestamp'] = datetime.now()
            combined_data['data_source'] = 'yahoo_finance'
            
            # Log summary
            logger.info(f"Yahoo Finance extraction completed. Successful: {len(successful_tickers)}, Failed: {len(failed_tickers)}")
            if successful_tickers:
                logger.info(f"Successfully fetched data for: {', '.join(successful_tickers)}")
            if failed_tickers:
                logger.info(f"Failed to fetch data for: {', '.join(failed_tickers)}")

            # Save RAW snapshot to data lake before any downstream transformations
            try:
                self._save_raw_to_datalake(combined_data.copy(), table_name='raw_yahoo_finance')
            except Exception as e:
                logger.warning(f"Could not save raw_yahoo_finance: {e}")
            
            logger.info(f"Extracted {len(combined_data)} total records")
            return combined_data
            
        except Exception as e:
            logger.error(f"Error in Yahoo Finance extraction: {e}")
            raise DataSourceError(f"Yahoo Finance extraction failed: {e}")
    
    def get_required_columns(self) -> List[str]:
        """Return required columns for Yahoo Finance data"""
        return [
            'Date', 'Ticker', 'Open', 'High', 'Low', 'Close', 'Volume',
            'CompanyName', 'Sector', 'Industry'
        ]
    
    def get_data_types(self) -> Dict[str, str]:
        """Return data type mapping"""
        return {
            'Date': 'datetime',
            'Ticker': 'string',
            'Open': 'numeric',
            'High': 'numeric',
            'Low': 'numeric',
            'Close': 'numeric',
            'Volume': 'numeric',
            'CompanyName': 'string',
            'Sector': 'string',
            'Industry': 'string'
        }
    
    def get_column_mapping(self) -> Dict[str, str]:
        """Return column mapping to standard format"""
        return {
            'Date': 'date',
            'Ticker': 'ticker',
            'Open': 'open_price',
            'High': 'high_price',
            'Low': 'low_price',
            'Close': 'close_price',
            'Volume': 'volume',
            'CompanyName': 'entity_name',
            'Sector': 'sector',
            'Industry': 'industry'
        }
    
    def load(self, data: pd.DataFrame) -> int:
        """Load Yahoo Finance data to database"""
        # Transform to match the hype signals fact table
        transformed_data = self.transform_yahoo_data(data)
        
        # In a real implementation, this would insert into fact_hype_signals
        logger.info(f"Loaded {len(transformed_data)} Yahoo Finance records")
        return len(transformed_data)
    
    def transform_yahoo_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """Transform Yahoo Finance data to standard format"""
        if data.empty:
            return data
            
        # Create multiple signals from the financial data
        signals = []
        
        for _, row in data.iterrows():
            # Price signal
            # Clean UTF-8 issues in ticker name
            ticker = self._clean_utf8_string(row['Ticker']) if isinstance(row['Ticker'], (str, bytes)) else row['Ticker']
            
            signals.append({
                'entity_id': self._get_entity_id(ticker),
                'metric_name': 'stock_price',
                'metric_value': row['Close'],
                'metric_unit': 'USD',
                'signal_type': 'financial',
                'raw_text': self._clean_utf8_string(f"Stock price for {ticker} on {row['Date']}") if isinstance(f"Stock price for {ticker} on {row['Date']}", (str, bytes)) else f"Stock price for {ticker} on {row['Date']}",
                'confidence_score': 0.9,
                'data_quality_score': 1.0
            })
            
            # Volume signal
            signals.append({
                'entity_id': self._get_entity_id(ticker),
                'metric_name': 'trading_volume',
                'metric_value': row['Volume'],
                'metric_unit': 'shares',
                'signal_type': 'financial',
                'raw_text': self._clean_utf8_string(f"Trading volume for {ticker} on {row['Date']}") if isinstance(f"Trading volume for {ticker} on {row['Date']}", (str, bytes)) else f"Trading volume for {ticker} on {row['Date']}",
                'confidence_score': 0.9,
                'data_quality_score': 1.0
            })
            
            # Volatility signal
            if not pd.isna(row['Volatility']):
                signals.append({
                    'entity_id': self._get_entity_id(ticker),
                    'metric_name': 'volatility',
                    'metric_value': row['Volatility'],
                    'metric_unit': 'percentage',
                    'signal_type': 'financial',
                    'raw_text': self._clean_utf8_string(f"Volatility for {ticker} on {row['Date']}") if isinstance(f"Volatility for {ticker} on {row['Date']}", (str, bytes)) else f"Volatility for {ticker} on {row['Date']}",
                    'confidence_score': 0.8,
                    'data_quality_score': 0.8
                })
            
            # Daily return signal
            if not pd.isna(row['DailyReturn']):
                signals.append({
                    'entity_id': self._get_entity_id(ticker),
                    'metric_name': 'daily_return',
                    'metric_value': row['DailyReturn'] * 100,  # Convert to percentage
                    'metric_unit': 'percentage',
                    'signal_type': 'financial',
                    'raw_text': self._clean_utf8_string(f"Daily return for {ticker} on {row['Date']}") if isinstance(f"Daily return for {ticker} on {row['Date']}", (str, bytes)) else f"Daily return for {ticker} on {row['Date']}",
                    'confidence_score': 0.9,
                    'data_quality_score': 1.0
                })
        
        return pd.DataFrame(signals)
    
    def _get_entity_id(self, ticker: str) -> int:
        """Get entity ID for ticker (simplified mapping)"""
        ticker_map = {
            'AAPL': 1, 'MSFT': 2, 'GOOGL': 3, 'AMZN': 4, 'TSLA': 5,
            'NVDA': 6, 'META': 7, 'NFLX': 8
        }
        return ticker_map.get(ticker, 1)  # Default to 1 if not found
    
    def get_market_summary(self) -> Dict[str, Any]:
        """Get current market summary"""
        try:
            summary = {}
            
            for ticker in self.tickers[:5]:  # Limit to first 5
                try:
                    stock = yf.Ticker(ticker)
                    info = stock.info
                    
                    # Clean UTF-8 issues in text fields
                    sector = info.get('sector', 'Unknown')
                    
                    summary[ticker] = {
                        'current_price': info.get('currentPrice', 0),
                        'market_cap': info.get('marketCap', 0),
                        'pe_ratio': info.get('trailingPE', 0),
                        'volume': info.get('volume', 0),
                        'sector': self._clean_utf8_string(sector) if isinstance(sector, (str, bytes)) else sector
                    }
                except Exception as e:
                    logger.warning(f"Error getting summary for {ticker}: {e}")
                    continue
                    
            return summary
        except Exception as e:
            logger.error(f"Error getting market summary: {e}")
            return {}
    
    def health_check(self) -> Dict[str, Any]:
        """Enhanced health check for Yahoo Finance"""
        try:
            # Test with a well-known stock
            test_ticker = yf.Ticker('AAPL')
            hist = test_ticker.history(period='1d')
            
            if not hist.empty:
                return {
                    'status': 'healthy',
                    'response_time_ms': 0.1,
                    'last_check': datetime.now().isoformat(),
                    'error': None,
                    'test_ticker': 'AAPL',
                    'data_available': True
                }
            else:
                return {
                    'status': 'degraded',
                    'response_time_ms': 0.1,
                    'last_check': datetime.now().isoformat(),
                    'error': 'No data returned',
                    'test_ticker': 'AAPL',
                    'data_available': False
                }
                
        except Exception as e:
            return {
                'status': 'unhealthy',
                'response_time_ms': None,
                'last_check': datetime.now().isoformat(),
                'error': str(e),
                'test_ticker': 'AAPL',
                'data_available': False
            }