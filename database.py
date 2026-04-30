"""Database layer for SQLite storage"""
import sqlite3
import json
from datetime import datetime
from contextlib import contextmanager
from typing import Optional, List, Dict, Any
import config


class Database:
    def __init__(self, db_path: str = config.DATABASE_PATH):
        self.db_path = db_path
        self.init_db()

    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_db(self):
        """Initialize database schema"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Core metrics table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    metric_name TEXT NOT NULL,
                    value REAL,
                    value_text TEXT,
                    unit TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    source_url TEXT,
                    source_type TEXT,
                    reliability_score INTEGER,
                    metadata TEXT,
                    UNIQUE(category, metric_name)
                )
            ''')

            # Historical tracking
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS metric_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    metric_name TEXT NOT NULL,
                    value REAL,
                    value_text TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Source health monitoring
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS source_health (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_name TEXT UNIQUE NOT NULL,
                    last_success DATETIME,
                    last_failure DATETIME,
                    failure_count INTEGER DEFAULT 0,
                    error_message TEXT
                )
            ''')

            # Predictions table (forecast storage)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    metric_name TEXT NOT NULL,
                    forecast_date DATE NOT NULL,
                    predicted_value REAL,
                    confidence_low REAL,
                    confidence_high REAL,
                    model_used TEXT,
                    confidence_score REAL,
                    confidence_class TEXT,
                    data_length_score REAL,
                    volatility_score REAL,
                    model_fit_score REAL,
                    anomaly_frequency_score REAL,
                    data_points_count INTEGER,
                    weights_version TEXT DEFAULT 'v1',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(category, metric_name, forecast_date, created_at)
                )
            ''')

            # Add data_points_count column if it doesn't exist (for existing databases)
            try:
                cursor.execute('ALTER TABLE predictions ADD COLUMN data_points_count INTEGER')
            except sqlite3.OperationalError:
                pass  # Column already exists

            # Stock market data table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS stock_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    company TEXT,
                    price REAL,
                    log_return REAL,
                    volatility_7d REAL,
                    currency TEXT DEFAULT 'USD',
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Correlations table (for reporting only)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS correlations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    metric_name TEXT NOT NULL,
                    stock_symbol TEXT NOT NULL,
                    correlation_coef REAL,
                    p_value REAL,
                    strength TEXT,
                    last_calculated DATETIME DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(metric_name, stock_symbol)
                )
            ''')

            # Forecast accuracy tracking
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS forecast_accuracy (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    metric_name TEXT NOT NULL,
                    forecast_date DATE NOT NULL,
                    predicted_value REAL,
                    actual_value REAL,
                    error_pct REAL,
                    confidence_score REAL,
                    model_used TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Create indexes
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_metrics_category
                ON metrics(category)
            ''')
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_history_timestamp
                ON metric_history(timestamp)
            ''')
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_predictions_metric
                ON predictions(category, metric_name)
            ''')
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_predictions_date
                ON predictions(forecast_date)
            ''')
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_stock_data_symbol
                ON stock_data(symbol)
            ''')
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_stock_data_timestamp
                ON stock_data(timestamp)
            ''')
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_correlations_metric
                ON correlations(metric_name)
            ''')
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_forecast_accuracy_metric
                ON forecast_accuracy(category, metric_name)
            ''')

    def save_metric(self, category: str, metric_name: str, value: Optional[float] = None,
                   value_text: Optional[str] = None, unit: str = '', source_url: str = '',
                   source_type: str = 'scraper', reliability_score: int = 3,
                   metadata: Optional[Dict] = None):
        """Save or update a metric"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Save to main metrics table (upsert)
            cursor.execute('''
                INSERT INTO metrics (category, metric_name, value, value_text, unit,
                                   source_url, source_type, reliability_score, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(category, metric_name) DO UPDATE SET
                    value = excluded.value,
                    value_text = excluded.value_text,
                    unit = excluded.unit,
                    timestamp = CURRENT_TIMESTAMP,
                    source_url = excluded.source_url,
                    source_type = excluded.source_type,
                    reliability_score = excluded.reliability_score,
                    metadata = excluded.metadata
            ''', (category, metric_name, value, value_text, unit, source_url,
                 source_type, reliability_score, json.dumps(metadata) if metadata else None))

            # Save to history
            cursor.execute('''
                INSERT INTO metric_history (category, metric_name, value, value_text)
                VALUES (?, ?, ?, ?)
            ''', (category, metric_name, value, value_text))

    def get_metric(self, category: str, metric_name: str) -> Optional[Dict[str, Any]]:
        """Get latest metric by category and name"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM metrics
                WHERE category = ? AND metric_name = ?
            ''', (category, metric_name))

            row = cursor.fetchone()
            if row:
                return dict(row)
            return None

    def get_metrics_by_category(self, category: str) -> List[Dict[str, Any]]:
        """Get all metrics for a category"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM metrics
                WHERE category = ?
                ORDER BY metric_name
            ''', (category,))

            return [dict(row) for row in cursor.fetchall()]

    def get_all_metrics(self) -> List[Dict[str, Any]]:
        """Get all latest metrics"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM metrics ORDER BY category, metric_name')
            return [dict(row) for row in cursor.fetchall()]

    def get_metric_history(self, category: str, metric_name: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Get historical values for a metric"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM metric_history
                WHERE category = ? AND metric_name = ?
                ORDER BY timestamp DESC
                LIMIT ?
            ''', (category, metric_name, limit))

            return [dict(row) for row in cursor.fetchall()]

    def record_source_success(self, source_name: str):
        """Record successful data fetch"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO source_health (source_name, last_success, failure_count)
                VALUES (?, CURRENT_TIMESTAMP, 0)
                ON CONFLICT(source_name) DO UPDATE SET
                    last_success = CURRENT_TIMESTAMP,
                    failure_count = 0,
                    error_message = NULL
            ''', (source_name,))

    def record_source_failure(self, source_name: str, error_message: str):
        """Record failed data fetch"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO source_health (source_name, last_failure, failure_count, error_message)
                VALUES (?, CURRENT_TIMESTAMP, 1, ?)
                ON CONFLICT(source_name) DO UPDATE SET
                    last_failure = CURRENT_TIMESTAMP,
                    failure_count = failure_count + 1,
                    error_message = excluded.error_message
            ''', (source_name, error_message))

    def get_source_health(self) -> List[Dict[str, Any]]:
        """Get health status of all sources"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM source_health ORDER BY source_name')
            return [dict(row) for row in cursor.fetchall()]

    # ===== Prediction Methods =====

    def save_prediction(self, category: str, metric_name: str, forecast_date: str,
                       predicted_value: float, confidence_low: float, confidence_high: float,
                       model_used: str, confidence_score: float, confidence_class: str,
                       data_length_score: float, volatility_score: float,
                       model_fit_score: float, anomaly_frequency_score: float,
                       data_points_count: int = 0,
                       weights_version: str = 'v1'):
        """Save a forecast prediction"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO predictions (
                    category, metric_name, forecast_date, predicted_value,
                    confidence_low, confidence_high, model_used, confidence_score,
                    confidence_class, data_length_score, volatility_score,
                    model_fit_score, anomaly_frequency_score, data_points_count, weights_version
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (category, metric_name, forecast_date, predicted_value,
                 confidence_low, confidence_high, model_used, confidence_score,
                 confidence_class, data_length_score, volatility_score,
                 model_fit_score, anomaly_frequency_score, data_points_count, weights_version))

    def get_predictions(self, category: str, metric_name: str,
                       days: int = 7) -> List[Dict[str, Any]]:
        """Get predictions for a metric"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            # Get latest predictions
            cursor.execute('''
                SELECT * FROM predictions
                WHERE category = ? AND metric_name = ?
                  AND forecast_date >= date('now')
                ORDER BY created_at DESC, forecast_date ASC
                LIMIT ?
            ''', (category, metric_name, days))
            return [dict(row) for row in cursor.fetchall()]

    def get_all_predictions(self, min_confidence: float = 0.0) -> List[Dict[str, Any]]:
        """Get all predictions with optional confidence filter"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM predictions
                WHERE confidence_score >= ?
                  AND forecast_date >= date('now')
                ORDER BY category, metric_name, forecast_date
            ''', (min_confidence,))
            return [dict(row) for row in cursor.fetchall()]

    # ===== Stock Data Methods =====

    def save_stock_data(self, symbol: str, company: str, price: float,
                       log_return: float, volatility_7d: float, currency: str = 'USD'):
        """Save stock market data"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO stock_data (symbol, company, price, log_return,
                                       volatility_7d, currency)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (symbol, company, price, log_return, volatility_7d, currency))

    def get_stock_data(self, symbol: Optional[str] = None,
                      limit: int = 100) -> List[Dict[str, Any]]:
        """Get stock data, optionally filtered by symbol"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if symbol:
                cursor.execute('''
                    SELECT * FROM stock_data
                    WHERE symbol = ?
                    ORDER BY timestamp DESC
                    LIMIT ?
                ''', (symbol, limit))
            else:
                cursor.execute('''
                    SELECT * FROM stock_data
                    ORDER BY timestamp DESC
                    LIMIT ?
                ''', (limit,))
            return [dict(row) for row in cursor.fetchall()]

    def get_latest_stock_prices(self) -> List[Dict[str, Any]]:
        """Get latest price for each stock symbol"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT DISTINCT symbol, company, price, log_return,
                       volatility_7d, currency, MAX(timestamp) as timestamp
                FROM stock_data
                GROUP BY symbol
                ORDER BY symbol
            ''')
            return [dict(row) for row in cursor.fetchall()]

    # ===== Correlation Methods =====

    def save_correlation(self, metric_name: str, stock_symbol: str,
                        correlation_coef: float, p_value: float, strength: str):
        """Save correlation between metric and stock"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO correlations (metric_name, stock_symbol, correlation_coef,
                                         p_value, strength)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(metric_name, stock_symbol) DO UPDATE SET
                    correlation_coef = excluded.correlation_coef,
                    p_value = excluded.p_value,
                    strength = excluded.strength,
                    last_calculated = CURRENT_TIMESTAMP
            ''', (metric_name, stock_symbol, correlation_coef, p_value, strength))

    def get_correlations(self, metric_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get correlations, optionally filtered by metric"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if metric_name:
                cursor.execute('''
                    SELECT * FROM correlations
                    WHERE metric_name = ?
                    ORDER BY ABS(correlation_coef) DESC
                ''', (metric_name,))
            else:
                cursor.execute('''
                    SELECT * FROM correlations
                    ORDER BY metric_name, ABS(correlation_coef) DESC
                ''')
            return [dict(row) for row in cursor.fetchall()]

    # ===== Forecast Accuracy Methods =====

    def save_forecast_accuracy(self, category: str, metric_name: str,
                              forecast_date: str, predicted_value: float,
                              actual_value: float, confidence_score: float,
                              model_used: str):
        """Save forecast accuracy record"""
        error_pct = abs(predicted_value - actual_value) / (abs(actual_value) + 1e-6) * 100

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO forecast_accuracy (
                    category, metric_name, forecast_date, predicted_value,
                    actual_value, error_pct, confidence_score, model_used
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (category, metric_name, forecast_date, predicted_value,
                 actual_value, error_pct, confidence_score, model_used))

    def get_accuracy_stats(self, category: Optional[str] = None,
                          days_back: int = 30) -> Dict[str, Any]:
        """Get forecast accuracy statistics"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            where_clause = "WHERE created_at > date('now', '-{} days')".format(days_back)
            if category:
                where_clause += f" AND category = '{category}'"

            # Average error
            cursor.execute(f'''
                SELECT AVG(error_pct) as mean_error,
                       COUNT(*) as total_forecasts,
                       SUM(CASE WHEN error_pct < 10 THEN 1 ELSE 0 END) as within_10pct
                FROM forecast_accuracy
                {where_clause}
            ''')
            row = cursor.fetchone()

            if row and row[1] > 0:  # total_forecasts > 0
                return {
                    'mean_absolute_error_pct': round(row[0], 2) if row[0] else 0,
                    'total_forecasts': row[1],
                    'within_10pct': round(row[2] / row[1] * 100, 1) if row[2] else 0
                }
            else:
                return {
                    'mean_absolute_error_pct': 0,
                    'total_forecasts': 0,
                    'within_10pct': 0
                }

    # ===== Utility Methods =====

    def execute_query(self, query: str, params: tuple = ()) -> List[tuple]:
        """Execute raw SQL query and return results"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return cursor.fetchall()


# Global database instance
db = Database()
