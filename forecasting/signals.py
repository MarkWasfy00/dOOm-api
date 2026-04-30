"""
Stock Signal Engine - Context Only (NOT Validators)

This module calculates correlations between stock movements and metrics.
Stock signals provide CONTEXT for interpretation but DO NOT modify forecasts.

Key principle: Correlation ≠ Causation
- Stock data is reported alongside forecasts
- Correlation coefficients are for REPORTING only
- Forecasts remain independent of stock signals
"""

import numpy as np
from scipy.stats import pearsonr
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


# Metric to stock mapping (which stocks relate to which metrics)
METRIC_STOCK_MAP = {
    # Disease metrics
    'covid-deaths': ['PFE', 'ABBV'],
    'aids-deaths-total': ['PFE', 'ABBV'],
    'cardiovascular-deaths-ytd': ['ABBV'],
    'communicable-deaths-ytd': ['PFE', 'ABBV'],
    'substance-deaths-ytd': ['ABBV'],

    # Catastrophe metrics
    'cyber-threat-level': ['LMT', 'NOC'],
    'ufo-sightings-current': ['LMT', 'NOC'],
    'solar-flare-forecast': ['LMT'],

    # Climate metrics
    'co2-emissions-ytd': ['TSLA', 'NEE'],
    'ice-melt-ytd': ['TSLA', 'NEE'],
    'global-temp-anomaly': ['TSLA', 'NEE'],
    'sea-surface-temp': ['NEE'],
    'days-to-1-5c': ['TSLA', 'NEE'],

    # Resources metrics
    'days-until-oil-depletion': ['TSLA'],
    'days-until-coal-depletion': ['NEE'],
    'days-until-gas-depletion': ['NEE'],
    'deforestation-hectares': ['TSLA'],
}


class StockSignalEngine:
    """
    Calculates and manages stock-metric correlations

    IMPORTANT: All correlations are for CONTEXT ONLY.
    They do NOT influence forecast values.
    """

    def __init__(self, database=None):
        """
        Initialize signal engine

        Args:
            database: Database instance for fetching historical data
        """
        self.database = database

    def calculate_correlation(
        self,
        metric_values: List[float],
        stock_returns: List[float],
        min_points: int = 30
    ) -> Optional[Tuple[float, float]]:
        """
        Calculate Pearson correlation between metric and stock returns

        Args:
            metric_values: Historical metric values
            stock_returns: Historical stock log returns
            min_points: Minimum data points required

        Returns:
            Tuple of (correlation_coefficient, p_value) or None if insufficient data
        """
        if len(metric_values) < min_points or len(stock_returns) < min_points:
            logger.warning(f"Insufficient data for correlation (need {min_points}+)")
            return None

        # Ensure same length (align to shortest)
        min_len = min(len(metric_values), len(stock_returns))
        metric_values = metric_values[-min_len:]
        stock_returns = stock_returns[-min_len:]

        try:
            # Calculate Pearson correlation
            corr, p_value = pearsonr(metric_values, stock_returns)
            return (float(corr), float(p_value))

        except Exception as e:
            logger.error(f"Error calculating correlation: {e}")
            return None

    def get_metric_correlation(
        self,
        metric_name: str,
        category: str,
        days_back: int = 90
    ) -> Dict[str, Any]:
        """
        Get correlation data for a specific metric

        Args:
            metric_name: Name of the metric
            category: Category of the metric
            days_back: How many days of history to use

        Returns:
            Dict with correlation info and context signal
        """
        if self.database is None:
            logger.warning("No database available for correlation calculation")
            return self._no_data_response(metric_name)

        # Get related stocks
        related_stocks = METRIC_STOCK_MAP.get(metric_name, [])
        if not related_stocks:
            # Try to infer from category
            related_stocks = self._get_stocks_for_category(category)

        if not related_stocks:
            return self._no_data_response(metric_name)

        # Fetch metric history
        metric_history = self._fetch_metric_history(metric_name, days_back)
        if not metric_history:
            return self._no_data_response(metric_name)

        # Calculate correlations for each related stock
        correlations = []
        for symbol in related_stocks:
            stock_history = self._fetch_stock_history(symbol, days_back)
            if not stock_history:
                continue

            corr_result = self.calculate_correlation(
                metric_history,
                stock_history
            )

            if corr_result is not None:
                corr, p_value = corr_result
                correlations.append({
                    'symbol': symbol,
                    'coefficient': round(corr, 2),
                    'p_value': round(p_value, 4),
                    'strength': self._classify_correlation(corr),
                    'significant': p_value < 0.05
                })

        # Get current stock signal
        stock_signal = self._get_current_stock_signal(related_stocks)

        return {
            'metric': metric_name,
            'related_stocks': related_stocks,
            'correlations': correlations,
            'current_signal': stock_signal,
            'note': 'Stock signals provide context only and do not influence forecast values'
        }

    def _fetch_metric_history(self, metric_name: str, days_back: int) -> Optional[List[float]]:
        """Fetch metric history from database"""
        if self.database is None:
            return None

        try:
            cutoff_date = datetime.now() - timedelta(days=days_back)
            rows = self.database.execute_query(
                """
                SELECT value FROM metric_history
                WHERE metric_name = ? AND timestamp > ?
                ORDER BY timestamp ASC
                """,
                (metric_name, cutoff_date.isoformat())
            )

            values = [row[0] for row in rows if row[0] is not None]
            return values if values else None

        except Exception as e:
            logger.error(f"Error fetching metric history: {e}")
            return None

    def _fetch_stock_history(self, symbol: str, days_back: int) -> Optional[List[float]]:
        """Fetch stock return history from database"""
        if self.database is None:
            return None

        try:
            cutoff_date = datetime.now() - timedelta(days=days_back)
            rows = self.database.execute_query(
                """
                SELECT log_return FROM stock_data
                WHERE symbol = ? AND timestamp > ?
                ORDER BY timestamp ASC
                """,
                (symbol, cutoff_date.isoformat())
            )

            returns = [row[0] for row in rows if row[0] is not None]
            return returns if returns else None

        except Exception as e:
            logger.error(f"Error fetching stock history: {e}")
            return None

    def _get_current_stock_signal(self, symbols: List[str]) -> Dict[str, Any]:
        """Get current aggregate signal from stocks"""
        if self.database is None or not symbols:
            return {'signal': 'neutral', 'return_pct': 0.0}

        try:
            # Get latest returns for each symbol
            recent_returns = []
            for symbol in symbols:
                rows = self.database.execute_query(
                    """
                    SELECT log_return, timestamp FROM stock_data
                    WHERE symbol = ?
                    ORDER BY timestamp DESC
                    LIMIT 1
                    """,
                    (symbol,)
                )
                if rows:
                    recent_returns.append(rows[0][0])

            if not recent_returns:
                return {'signal': 'neutral', 'return_pct': 0.0}

            # Calculate average return
            avg_return = np.mean(recent_returns)
            return_pct = avg_return * 100  # Convert to percentage

            # Classify signal
            if avg_return > 0.02:
                signal = 'bullish'
            elif avg_return < -0.02:
                signal = 'bearish'
            else:
                signal = 'neutral'

            return {
                'signal': signal,
                'return_pct': round(return_pct, 2)
            }

        except Exception as e:
            logger.error(f"Error getting stock signal: {e}")
            return {'signal': 'neutral', 'return_pct': 0.0}

    def _classify_correlation(self, corr: float) -> str:
        """Classify correlation strength"""
        abs_corr = abs(corr)
        if abs_corr < 0.2:
            return 'very_weak'
        elif abs_corr < 0.4:
            return 'weak'
        elif abs_corr < 0.6:
            return 'moderate'
        elif abs_corr < 0.8:
            return 'strong'
        else:
            return 'very_strong'

    def _get_stocks_for_category(self, category: str) -> List[str]:
        """Get stocks associated with a category"""
        stock_map = {
            'disease': ['PFE', 'ABBV'],
            'catastrophe': ['LMT', 'NOC'],
            'climate': ['TSLA', 'NEE'],
            'resources': ['TSLA', 'NEE'],
            'population': [],
            'waste': [],
            'natural_disasters': [],
            'consensus': []
        }
        return stock_map.get(category, [])

    def _no_data_response(self, metric_name: str) -> Dict[str, Any]:
        """Response when no correlation data available"""
        return {
            'metric': metric_name,
            'related_stocks': [],
            'correlations': [],
            'current_signal': {'signal': 'neutral', 'return_pct': 0.0},
            'note': 'No stock correlation data available for this metric'
        }

    def calculate_all_correlations(self, days_back: int = 90) -> List[Dict[str, Any]]:
        """
        Calculate correlations for all tracked metric-stock pairs

        This should be run periodically (e.g., weekly) to update correlation database.

        Args:
            days_back: How many days of history to use

        Returns:
            List of correlation results
        """
        results = []

        for metric_name, stock_symbols in METRIC_STOCK_MAP.items():
            # Fetch metric history
            metric_history = self._fetch_metric_history(metric_name, days_back)
            if not metric_history:
                continue

            for symbol in stock_symbols:
                # Fetch stock history
                stock_history = self._fetch_stock_history(symbol, days_back)
                if not stock_history:
                    continue

                # Calculate correlation
                corr_result = self.calculate_correlation(metric_history, stock_history)
                if corr_result is not None:
                    corr, p_value = corr_result
                    results.append({
                        'metric': metric_name,
                        'stock': symbol,
                        'correlation': round(corr, 3),
                        'p_value': round(p_value, 4),
                        'strength': self._classify_correlation(corr),
                        'significant': p_value < 0.05,
                        'calculated_at': datetime.now().isoformat()
                    })

        logger.info(f"Calculated {len(results)} correlations")
        return results
