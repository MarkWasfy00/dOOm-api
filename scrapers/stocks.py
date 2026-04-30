"""
Stock Market Data Scraper

Collects stock data as CONTEXT SIGNALS ONLY (not validators).
Stock data provides external market sentiment but does NOT influence
the actual forecast values.

Tracked stocks:
- Disease category: PFE (Pfizer), ABBV (AbbVie)
- Catastrophe category: LMT (Lockheed Martin), NOC (Northrop Grumman)
- Climate category: TSLA (Tesla), NEE (NextEra Energy)
"""

import yfinance as yf
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import logging

from .base import BaseScraper

logger = logging.getLogger(__name__)


# Stock symbol mapping to categories
# NOTE: Currently keeping only PFE (Pfizer) as an example
# To add more stocks, add symbols to the appropriate category arrays
STOCK_CATEGORIES = {
    'disease': ['PFE'],  # Example: Pfizer
    # 'catastrophe': [],  # Add defense stocks here (e.g., 'LMT', 'NOC')
    # 'climate': []  # Add climate stocks here (e.g., 'TSLA', 'NEE')
}

# All tracked symbols
ALL_SYMBOLS = [symbol for symbols in STOCK_CATEGORIES.values() for symbol in symbols]


class StockDataScraper(BaseScraper):
    """
    Scraper for stock market data using Yahoo Finance

    Collects:
    - Current price
    - Log returns (better for statistical analysis than % change)
    - 7-day volatility
    """

    def __init__(self, symbol: str):
        """
        Initialize stock scraper

        Args:
            symbol: Stock ticker symbol (e.g., 'TSLA', 'PFE')
        """
        self.symbol = symbol.upper()
        super().__init__(
            name=f"stock_{self.symbol}",
            url=f"https://finance.yahoo.com/quote/{self.symbol}",
            category='stocks',
            metric_name=f'stock_{self.symbol.lower()}',
            source_type='json_api',
            reliability_score=4
        )

    def parse(self, content: Any) -> Dict[str, Any]:
        """Required by base class but not used for yfinance"""
        return {}

    def run(self) -> bool:
        """
        Fetch stock data from Yahoo Finance and save to database

        Returns:
            True if successful, False otherwise
        """
        try:
            # Download stock data (last 30 days for volatility calculation)
            ticker = yf.Ticker(self.symbol)
            hist = ticker.history(period="30d")

            if hist.empty:
                self.logger.error(f"No data returned for {self.symbol}")
                from database import db
                db.record_source_failure(self.name, "No data returned from yfinance")
                return False

            # Current price
            current_price = float(hist['Close'].iloc[-1])

            # Calculate log returns
            prices = hist['Close'].values
            if len(prices) < 2:
                log_return = 0.0
                volatility_7d = 0.0
            else:
                # Log return = ln(P_t / P_t-1)
                log_returns = np.log(prices[1:] / prices[:-1])

                # Today's log return
                log_return = float(log_returns[-1])

                # 7-day rolling volatility (standard deviation of log returns)
                if len(log_returns) >= 7:
                    volatility_7d = float(np.std(log_returns[-7:]))
                else:
                    volatility_7d = float(np.std(log_returns))

            # Get additional info
            info = ticker.info
            company_name = info.get('longName', self.symbol)
            currency = info.get('currency', 'USD')

            # Save to database (using stock-specific method)
            from database import db
            db.save_stock_data(
                symbol=self.symbol,
                company=company_name,
                price=current_price,
                log_return=log_return,
                volatility_7d=volatility_7d,
                currency=currency
            )

            db.record_source_success(self.name)
            self.logger.info(f"Successfully updated stock data for {self.symbol}")
            return True

        except Exception as e:
            self.logger.error(f"Error fetching {self.symbol}: {e}")
            from database import db
            db.record_source_failure(self.name, str(e))
            return False


class StockSignalAggregator:
    """
    Aggregates stock signals by category

    Provides category-level sentiment signals (bullish/neutral/bearish)
    based on average log returns of stocks in that category.
    """

    @staticmethod
    def get_category_signal(category: str, stock_data: List[Dict[str, Any]]) -> str:
        """
        Calculate aggregate signal for a category

        Args:
            category: Category name ('disease', 'catastrophe', 'climate')
            stock_data: List of stock data dicts

        Returns:
            'bullish', 'neutral', or 'bearish'
        """
        if category not in STOCK_CATEGORIES:
            logger.warning(f"Unknown category: {category}")
            return 'neutral'

        # Get symbols for this category
        category_symbols = STOCK_CATEGORIES[category]

        # Filter stock data for this category
        relevant_stocks = [
            stock for stock in stock_data
            if stock.get('symbol') in category_symbols
        ]

        if not relevant_stocks:
            logger.warning(f"No stock data available for {category}")
            return 'neutral'

        # Calculate average log return
        log_returns = [stock['log_return'] for stock in relevant_stocks]
        avg_return = np.mean(log_returns)

        # Classify signal (thresholds: ±2%)
        if avg_return > 0.02:
            return 'bullish'
        elif avg_return < -0.02:
            return 'bearish'
        else:
            return 'neutral'

    @staticmethod
    def get_all_signals(stock_data: List[Dict[str, Any]]) -> Dict[str, str]:
        """
        Get signals for all categories

        Returns:
            Dict mapping category to signal
        """
        return {
            category: StockSignalAggregator.get_category_signal(category, stock_data)
            for category in STOCK_CATEGORIES.keys()
        }


# Individual scrapers for each stock
class PfizerScraper(StockDataScraper):
    """Pfizer (PFE) - Disease category"""
    def __init__(self):
        super().__init__('PFE')


class AbbVieScraper(StockDataScraper):
    """AbbVie (ABBV) - Disease category"""
    def __init__(self):
        super().__init__('ABBV')


class LockheedMartinScraper(StockDataScraper):
    """Lockheed Martin (LMT) - Catastrophe category"""
    def __init__(self):
        super().__init__('LMT')


class NorthropGrummanScraper(StockDataScraper):
    """Northrop Grumman (NOC) - Catastrophe category"""
    def __init__(self):
        super().__init__('NOC')


class TeslaScraper(StockDataScraper):
    """Tesla (TSLA) - Climate category"""
    def __init__(self):
        super().__init__('TSLA')


class NextEraEnergyScraper(StockDataScraper):
    """NextEra Energy (NEE) - Climate category"""
    def __init__(self):
        super().__init__('NEE')


def get_all_stock_scrapers() -> List[StockDataScraper]:
    """
    Get instances of all stock scrapers

    Currently returns only Pfizer as an example.
    To add more stocks, uncomment or add new scraper instances below.

    Returns:
        List of stock scraper instances
    """
    return [
        PfizerScraper(),  # Example stock scraper - Disease category
        # AbbVieScraper(),  # Uncomment to track AbbVie
        # LockheedMartinScraper(),  # Uncomment to track Lockheed Martin
        # NorthropGrummanScraper(),  # Uncomment to track Northrop Grumman
        # TeslaScraper(),  # Uncomment to track Tesla
        # NextEraEnergyScraper()  # Uncomment to track NextEra Energy
    ]
