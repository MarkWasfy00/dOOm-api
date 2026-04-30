"""
Forecasting Engine with Lightweight Statistical Models

This module implements time-series forecasting using:
- Simple Moving Average (SMA)
- Exponential Smoothing
- Linear Regression
- ARIMA (only for stable series with 100+ points)

All forecasts are based ONLY on the metric's own historical data.
Stock signals and external factors do NOT influence predictions.
"""

import numpy as np
from typing import List, Tuple, Dict, Any, Optional
import logging
from dataclasses import dataclass

# Statistical libraries
from scipy import stats
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.arima.model import ARIMA
from sklearn.linear_model import LinearRegression

logger = logging.getLogger(__name__)


@dataclass
class ForecastResult:
    """
    Result of a forecast operation

    Attributes:
        dates: List of forecast dates
        values: Predicted values
        confidence_low: Lower confidence bound
        confidence_high: Upper confidence bound
        model_type: Model used for prediction
        model_params: Parameters used by the model
    """
    dates: List[str]
    values: List[float]
    confidence_low: List[float]
    confidence_high: List[float]
    model_type: str
    model_params: Dict[str, Any]


class ForecastEngine:
    """
    Lightweight statistical forecasting engine

    Automatically selects the best model based on data characteristics:
    - Data length
    - Trend presence
    - Variance stability
    - Seasonal patterns
    """

    def __init__(self):
        """Initialize forecast engine"""
        self.models = {
            'simple_moving_average': self._sma_forecast,
            'exponential_smoothing': self._exp_smoothing_forecast,
            'linear_regression': self._linear_regression_forecast,
            'arima': self._arima_forecast
        }

    def forecast(
        self,
        values: List[float],
        horizon: int = 7,
        model_type: Optional[str] = None
    ) -> ForecastResult:
        """
        Generate forecast for given time series

        Args:
            values: Historical values
            horizon: Number of periods ahead to forecast
            model_type: Specific model to use (None for auto-selection)

        Returns:
            ForecastResult with predictions and confidence intervals
        """
        if len(values) < 10:
            raise ValueError(f"Insufficient data for forecasting (need 10+, got {len(values)})")

        # Auto-select model if not specified
        if model_type is None:
            model_type = self._select_model(values)

        logger.info(f"Using {model_type} for forecast (n={len(values)}, horizon={horizon})")

        # Generate forecast
        forecast_func = self.models.get(model_type, self._sma_forecast)
        result = forecast_func(values, horizon)

        return result

    def _select_model(self, values: List[float]) -> str:
        """
        Automatically select best model based on data characteristics

        Decision tree:
        1. <30 points → Simple Moving Average
        2. <100 points & trending → Linear Regression
        3. <100 points & stable → Exponential Smoothing
        4. ≥100 points & stable → ARIMA (if variance is consistent)
        5. ≥100 points & unstable → Exponential Smoothing
        """
        n = len(values)
        values_arr = np.array(values)

        # Short series: use SMA
        if n < 30:
            return 'simple_moving_average'

        # Check for trend
        has_trend = self._check_trend(values_arr)

        # Check for stability (low variance)
        is_stable = self._check_stability(values_arr)

        # Medium series (30-100 points)
        if n < 100:
            if has_trend:
                return 'linear_regression'
            else:
                return 'exponential_smoothing'

        # Long series (100+ points)
        if is_stable:
            return 'arima'  # ARIMA works well with stable series
        else:
            return 'exponential_smoothing'  # More robust to instability

    def _check_trend(self, values: np.ndarray) -> bool:
        """
        Check if series has significant linear trend

        Uses linear regression R² > 0.5 as threshold
        """
        try:
            x = np.arange(len(values)).reshape(-1, 1)
            y = values.reshape(-1, 1)

            model = LinearRegression()
            model.fit(x, y)

            # Calculate R²
            y_pred = model.predict(x)
            ss_res = np.sum((y - y_pred) ** 2)
            ss_tot = np.sum((y - np.mean(y)) ** 2)
            r2 = 1 - (ss_res / (ss_tot + 1e-6))

            return r2 > 0.5

        except Exception as e:
            logger.warning(f"Error checking trend: {e}")
            return False

    def _check_stability(self, values: np.ndarray) -> bool:
        """
        Check if series has stable variance

        Uses coefficient of variation < 0.3 as threshold
        """
        try:
            # Detrend first
            x = np.arange(len(values))
            slope, intercept = np.polyfit(x, values, 1)
            trend = slope * x + intercept
            residuals = values - trend

            # Calculate CV on residuals
            cv = np.std(residuals) / (np.mean(np.abs(residuals)) + 1e-6)

            return cv < 0.3

        except Exception as e:
            logger.warning(f"Error checking stability: {e}")
            return False

    def _sma_forecast(self, values: List[float], horizon: int) -> ForecastResult:
        """
        Simple Moving Average forecast

        Uses last N values to predict next period (N = min(7, len(values)/3))
        """
        # Input validation
        if values is None or len(values) == 0:
            # Return a default fallback result
            return ForecastResult(
                dates=[f"Day +{i+1}" for i in range(horizon)],
                values=[0.0] * horizon,
                confidence_low=[0.0] * horizon,
                confidence_high=[0.0] * horizon,
                model_type='simple_moving_average',
                model_params={'window_size': 0, 'note': 'No data available'}
            )

        values_arr = np.array(values)
        window = min(7, len(values) // 3)

        try:
            # Calculate SMA
            last_window = values_arr[-window:]
            forecast_value = np.mean(last_window)

            # Estimate confidence interval using standard deviation
            std_dev = np.std(last_window)
            confidence_margin = 1.96 * std_dev  # 95% confidence

            # Generate forecast (constant for SMA)
            predictions = [forecast_value] * horizon
            lower = [forecast_value - confidence_margin] * horizon
            upper = [forecast_value + confidence_margin] * horizon

            return ForecastResult(
                dates=[f"Day +{i+1}" for i in range(horizon)],
                values=predictions,
                confidence_low=lower,
                confidence_high=upper,
                model_type='simple_moving_average',
                model_params={'window_size': window}
            )

        except Exception as e:
            logger.error(f"SMA forecast error: {e}")
            raise

    def _exp_smoothing_forecast(self, values: List[float], horizon: int) -> ForecastResult:
        """
        Exponential Smoothing forecast

        Uses weighted average with more weight on recent values
        """
        # Input validation guards
        if values is None or len(values) == 0:
            logger.warning("Empty values for exponential smoothing, falling back to SMA")
            return self._sma_forecast(values, horizon)

        values_arr = np.array(values)

        # Check for NaN or invalid values
        if np.any(np.isnan(values_arr)) or np.any(np.isinf(values_arr)):
            logger.warning("Invalid values detected in exponential smoothing, falling back to SMA")
            return self._sma_forecast(values, horizon)

        try:
            # Ensure parameters are never None
            smoothing_level = 0.3
            smoothing_trend = 0.1
            damping_trend = 0.98  # Damping coefficient (close to 1 = less damping)

            # Fit exponential smoothing model
            # Using Holt's linear trend method (double exponential smoothing)
            model = ExponentialSmoothing(
                values_arr,
                trend='add',  # Additive trend
                seasonal=None,  # No seasonality for daily data
                damped_trend=True  # Dampen trend for long-term forecasts
            )

            fitted = model.fit(
                smoothing_level=smoothing_level,
                smoothing_trend=smoothing_trend,
                damping_trend=damping_trend,  # Must provide damping when damped_trend=True
                optimized=False
            )

            # Validate fitted result before using
            if fitted is None or not hasattr(fitted, 'params') or fitted.params is None:
                logger.warning("Exponential smoothing fit returned None or invalid params, falling back to SMA")
                return self._sma_forecast(values, horizon)

            # Generate forecast
            forecast = fitted.forecast(steps=horizon)

            # Validate forecast result
            if forecast is None or np.any(np.isnan(forecast)) or np.any(np.isinf(forecast)):
                logger.warning("Exponential smoothing forecast contains invalid values, falling back to SMA")
                return self._sma_forecast(values, horizon)

            predictions = forecast.tolist()

            # Estimate confidence intervals using residuals
            # Validate fittedvalues exists
            if not hasattr(fitted, 'fittedvalues') or fitted.fittedvalues is None:
                logger.warning("Exponential smoothing fittedvalues missing, falling back to SMA")
                return self._sma_forecast(values, horizon)

            residuals = fitted.fittedvalues - values_arr
            std_error = np.std(residuals)

            # Ensure std_error is valid
            if std_error is None or np.isnan(std_error) or np.isinf(std_error):
                std_error = np.std(values_arr) * 0.1  # Fallback: 10% of data std

            # Expanding confidence interval for longer horizons
            lower = []
            upper = []
            for i in range(horizon):
                # Uncertainty grows with forecast horizon
                margin = 1.96 * std_error * np.sqrt(i + 1)
                lower.append(predictions[i] - margin)
                upper.append(predictions[i] + margin)

            return ForecastResult(
                dates=[f"Day +{i+1}" for i in range(horizon)],
                values=predictions,
                confidence_low=lower,
                confidence_high=upper,
                model_type='exponential_smoothing',
                model_params={
                    'smoothing_level': smoothing_level,
                    'smoothing_trend': smoothing_trend,
                    'damping_trend': damping_trend,
                    'damped': True
                }
            )

        except Exception as e:
            logger.error(f"Exponential smoothing error: {e}")
            # Fallback to SMA
            logger.warning("Falling back to SMA")
            return self._sma_forecast(values, horizon)

    def _linear_regression_forecast(self, values: List[float], horizon: int) -> ForecastResult:
        """
        Linear Regression forecast

        Fits linear trend and projects forward
        """
        values_arr = np.array(values)
        n = len(values)

        try:
            # Prepare data
            X = np.arange(n).reshape(-1, 1)
            y = values_arr.reshape(-1, 1)

            # Fit model
            model = LinearRegression()
            model.fit(X, y)

            # Calculate R² for model quality
            y_pred = model.predict(X)
            ss_res = np.sum((y - y_pred) ** 2)
            ss_tot = np.sum((y - np.mean(y)) ** 2)
            r2 = 1 - (ss_res / (ss_tot + 1e-6))

            # Generate forecast
            future_X = np.arange(n, n + horizon).reshape(-1, 1)
            predictions = model.predict(future_X).flatten().tolist()

            # Estimate confidence intervals using residuals
            residuals = y - y_pred
            std_error = np.std(residuals)

            # Expanding confidence interval
            lower = []
            upper = []
            for i in range(horizon):
                # Uncertainty grows with distance from training data
                margin = 1.96 * std_error * np.sqrt(1 + (i + 1) / n)
                lower.append(predictions[i] - margin)
                upper.append(predictions[i] + margin)

            return ForecastResult(
                dates=[f"Day +{i+1}" for i in range(horizon)],
                values=predictions,
                confidence_low=lower,
                confidence_high=upper,
                model_type='linear_regression',
                model_params={
                    'slope': float(model.coef_[0][0]),
                    'intercept': float(model.intercept_[0]),
                    'r_squared': float(r2)
                }
            )

        except Exception as e:
            logger.error(f"Linear regression error: {e}")
            # Fallback to exponential smoothing
            logger.warning("Falling back to exponential smoothing")
            return self._exp_smoothing_forecast(values, horizon)

    def _arima_forecast(self, values: List[float], horizon: int) -> ForecastResult:
        """
        ARIMA forecast

        Only used for stable series with 100+ data points
        """
        values_arr = np.array(values)

        try:
            # Use ARIMA(1,1,1) as default - good balance
            # p=1 (AR term), d=1 (differencing), q=1 (MA term)
            model = ARIMA(values_arr, order=(1, 1, 1))
            fitted = model.fit()

            # Generate forecast
            forecast_result = fitted.forecast(steps=horizon)
            predictions = forecast_result.tolist()

            # Get confidence intervals from model
            forecast_obj = fitted.get_forecast(steps=horizon)
            conf_int = forecast_obj.conf_int(alpha=0.05)  # 95% confidence

            lower = conf_int.iloc[:, 0].tolist()
            upper = conf_int.iloc[:, 1].tolist()

            return ForecastResult(
                dates=[f"Day +{i+1}" for i in range(horizon)],
                values=predictions,
                confidence_low=lower,
                confidence_high=upper,
                model_type='arima',
                model_params={
                    'order': (1, 1, 1),
                    'aic': float(fitted.aic),
                    'bic': float(fitted.bic)
                }
            )

        except Exception as e:
            logger.error(f"ARIMA forecast error: {e}")
            # Fallback to exponential smoothing
            logger.warning("Falling back to exponential smoothing")
            return self._exp_smoothing_forecast(values, horizon)

    def create_model_function(self, model_type: str):
        """
        Create a callable function for a specific model

        This is used by the confidence scorer for walk-forward validation.

        Returns:
            Function that takes training data and returns single-step prediction
        """
        def model_func(train_values: List[float]) -> float:
            """Single-step prediction for validation"""
            try:
                result = self.forecast(train_values, horizon=1, model_type=model_type)
                return result.values[0]
            except Exception as e:
                logger.error(f"Model function error: {e}")
                # Fallback to simple mean
                return np.mean(train_values)

        return model_func


# Convenience functions for direct use
def simple_forecast(values: List[float], days: int = 7) -> Dict[str, Any]:
    """
    Simple interface for forecasting

    Args:
        values: Historical values
        days: Number of days to forecast

    Returns:
        Dictionary with forecast results
    """
    engine = ForecastEngine()
    result = engine.forecast(values, horizon=days)

    return {
        'predictions': [
            {'date': date, 'value': value, 'range': [low, high]}
            for date, value, low, high in zip(
                result.dates,
                result.values,
                result.confidence_low,
                result.confidence_high
            )
        ],
        'model': result.model_type,
        'params': result.model_params
    }
