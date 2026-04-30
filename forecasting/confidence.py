"""
Production-Grade Confidence Scoring for Time-Series Forecasts

This module implements a meta-scoring system that evaluates forecast quality
based on four key factors:
1. Data length (more data = higher confidence)
2. Volatility (detrended for fair comparison across trending metrics)
3. Model fit (walk-forward validated for realistic estimates)
4. Anomaly frequency (IQR-based, non-parametric)

The confidence score prevents false precision and provides natural language
interpretation to communicate uncertainty appropriately.
"""

import numpy as np
from dataclasses import dataclass, asdict
from typing import List, Callable, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


@dataclass
class ConfidenceScores:
    """
    Confidence assessment for a forecast

    Attributes:
        score: Overall confidence (0.0-1.0)
        classification: HIGH/MODERATE/LOW/UNRELIABLE
        interpretation: Natural language uncertainty description
        data_length: Score based on data points available
        volatility_detrended: Score based on noise around trend
        model_fit_validated: Score from out-of-sample validation
        anomaly_iqr: Score based on IQR anomaly detection
        technical: Technical details for transparency
        metric_name: Name of the metric
        model_type: Model used for forecast
        weights_version: Version of scoring weights (v1 or v2_calibrated)
    """
    score: float
    classification: str
    interpretation: str

    # Component scores
    data_length: float
    volatility_detrended: float
    model_fit_validated: float
    anomaly_iqr: float

    # Technical details
    technical: Dict[str, Any]

    # Metadata
    metric_name: str
    model_type: str
    weights_version: str = "v1"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return asdict(self)


class ConfidenceScorer:
    """
    Meta-scoring system for forecast quality assessment

    This class implements production-grade confidence scoring with:
    - Detrended volatility (fair for trending metrics like CO2, population)
    - Walk-forward validation (realistic out-of-sample accuracy)
    - Natural language interpretation (prevents false precision)
    - IQR-based anomaly detection (works for non-normal distributions)

    Weights are initially set based on domain expertise (v1) and can be
    calibrated using backtesting data after 30 days (v2).
    """

    def __init__(self, weights_version: str = "v1"):
        """
        Initialize confidence scorer

        Args:
            weights_version: 'v1' for expert-designed weights,
                           'v2_calibrated' for backtesting-optimized weights
        """
        if weights_version == "v1":
            self.weights = {
                'data_length': 0.30,      # 30% - more data improves confidence
                'volatility': 0.25,        # 25% - lower noise improves confidence
                'model_fit': 0.25,         # 25% - better fit improves confidence
                'anomaly_frequency': 0.20  # 20% - fewer anomalies improves confidence
            }
        else:
            # TODO: Load calibrated weights from database after 30 days
            logger.warning(f"Weights version {weights_version} not yet calibrated, using v1")
            self.weights = self._load_calibrated_weights(weights_version)

        self.weights_version = weights_version

    def _load_calibrated_weights(self, version: str) -> Dict[str, float]:
        """
        Load calibrated weights from backtesting

        This will be implemented after collecting 30 days of forecast accuracy data.
        The calibration process will optimize weights to maximize prediction accuracy.
        """
        # Placeholder - will load from database in production
        return {
            'data_length': 0.30,
            'volatility': 0.25,
            'model_fit': 0.25,
            'anomaly_frequency': 0.20
        }

    def calculate(
        self,
        metric_name: str,
        model_type: str,
        history: List[float],
        model_func: Optional[Callable] = None,
        predictions: Optional[List[float]] = None,
        forecast_horizon: int = 7
    ) -> ConfidenceScores:
        """
        Calculate comprehensive confidence score for a forecast

        Args:
            metric_name: Name of the metric being forecasted
            model_type: Type of model ('linear_regression', 'exponential_smoothing', etc.)
            history: Historical values of the metric
            model_func: Function that takes training data and returns prediction
                       (required for walk-forward validation)
            predictions: Pre-computed predictions (optional, for backward compatibility)
            forecast_horizon: Number of days ahead being forecasted

        Returns:
            ConfidenceScores object with overall score, classification, and breakdown
        """
        if len(history) < 10:
            logger.warning(f"{metric_name}: Insufficient data for confidence scoring (<10 points)")
            return self._insufficient_data_score(metric_name, model_type, len(history))

        # 1. Data length score (30% weight)
        data_score = self._data_length_score(len(history))

        # 2. Detrended volatility score (25% weight) - CORRECTED
        vol_score, cv_detrended = self._volatility_score_detrended(history)

        # 3. Walk-forward validated model fit (25% weight) - CORRECTED
        if model_func is not None:
            fit_score, oos_metric = self._model_fit_validated(model_type, history, model_func)
        else:
            # Fallback for backward compatibility
            fit_score, oos_metric = 0.5, 0.0
            logger.warning(f"{metric_name}: No model_func provided, using default fit score")

        # 4. IQR-based anomaly detection (20% weight) - CORRECTED
        anomaly_score, anomaly_rate = self._anomaly_score_iqr(history)

        # Calculate weighted average
        overall = (
            data_score * self.weights['data_length'] +
            vol_score * self.weights['volatility'] +
            fit_score * self.weights['model_fit'] +
            anomaly_score * self.weights['anomaly_frequency']
        )

        # Classify confidence level
        classification = self._classify(overall)

        # Generate natural language interpretation - CORRECTED
        interpretation = self._interpret(overall, classification, forecast_horizon)

        # Compile technical details
        technical = {
            'data_points': len(history),
            'cv_detrended': round(cv_detrended, 3),
            'out_of_sample_metric': round(oos_metric, 3),
            'anomaly_rate': round(anomaly_rate, 3),
            'weights': self.weights
        }

        return ConfidenceScores(
            score=round(overall, 2),
            classification=classification,
            interpretation=interpretation,
            data_length=round(data_score, 2),
            volatility_detrended=round(vol_score, 2),
            model_fit_validated=round(fit_score, 2),
            anomaly_iqr=round(anomaly_score, 2),
            technical=technical,
            metric_name=metric_name,
            model_type=model_type,
            weights_version=self.weights_version
        )

    def _data_length_score(self, n: int) -> float:
        """
        Score based on number of data points

        More historical data improves forecast reliability.
        Thresholds based on statistical rules of thumb.
        """
        if n < 30:
            return 0.3  # Minimal data
        elif n < 100:
            return 0.6  # Moderate data
        elif n < 365:
            return 0.9  # Good data
        else:
            return 1.0  # Excellent data (1+ year)

    def _volatility_score_detrended(self, values: List[float]) -> tuple[float, float]:
        """
        Calculate volatility score using detrended coefficient of variation

        CORRECTED: Detrends data first to avoid penalizing trending metrics
        (e.g., CO2 emissions, population growth) for their natural trend.

        Returns:
            tuple: (score, cv_detrended)
        """
        values = np.array(values, dtype=float)
        n = len(values)

        try:
            # Step 1: Remove linear trend
            x = np.arange(n)
            slope, intercept = np.polyfit(x, values, 1)
            trend = slope * x + intercept
            residuals = values - trend

            # Step 2: Calculate coefficient of variation on residuals
            residual_std = np.std(residuals)
            residual_mean = np.mean(np.abs(residuals)) + 1e-6  # Avoid division by zero

            cv_detrended = residual_std / residual_mean

            # Clamp extreme values
            cv_detrended = min(cv_detrended, 2.0)

            # Score thresholds
            if cv_detrended < 0.05:
                score = 1.0  # Very stable around trend
            elif cv_detrended < 0.15:
                score = 0.7  # Moderate noise
            elif cv_detrended < 0.30:
                score = 0.4  # Volatile
            else:
                score = 0.1  # Chaotic

            return score, cv_detrended

        except Exception as e:
            logger.error(f"Error calculating detrended volatility: {e}")
            return 0.5, 0.0  # Neutral score on error

    def _model_fit_validated(
        self,
        model_type: str,
        values: List[float],
        model_func: Callable
    ) -> tuple[float, float]:
        """
        Calculate model fit score using walk-forward validation

        CORRECTED: Uses out-of-sample testing to avoid overly optimistic
        confidence scores from in-sample fitting.

        Process:
        1. Split history into rolling windows
        2. Train on window[:-1], predict window[-1]
        3. Repeat for all windows
        4. Calculate error on out-of-sample predictions

        Returns:
            tuple: (score, metric_value)
        """
        values = np.array(values, dtype=float)

        # Use simpler validation for short series
        if len(values) < 60:
            return self._simple_holdout_score(model_type, values, model_func)

        # Walk-forward validation
        window_size = 30
        predictions = []
        actuals = []

        try:
            for i in range(window_size, len(values)):
                # Train on past window
                train_data = values[i-window_size:i].tolist()

                # Predict next value
                pred = model_func(train_data)
                predictions.append(pred)

                # Actual value
                actuals.append(values[i])

            predictions = np.array(predictions)
            actuals = np.array(actuals)

            # Model-specific error metric
            if model_type == 'linear_regression':
                # Out-of-sample R²
                ss_res = np.sum((actuals - predictions) ** 2)
                ss_tot = np.sum((actuals - np.mean(actuals)) ** 2)
                r2 = 1 - (ss_res / (ss_tot + 1e-6))
                metric = r2

                # Thresholds adjusted for out-of-sample (more lenient than in-sample)
                if r2 > 0.7:
                    score = 1.0  # Excellent
                elif r2 > 0.5:
                    score = 0.7  # Good
                elif r2 > 0.3:
                    score = 0.4  # Weak
                else:
                    score = 0.1  # Poor

            elif model_type in ['exponential_smoothing', 'arima']:
                # Mean Absolute Percentage Error
                mape = np.mean(np.abs((actuals - predictions) / (actuals + 1e-6))) * 100
                metric = mape

                if mape < 10:
                    score = 1.0  # <10% error
                elif mape < 20:
                    score = 0.7  # 10-20% error
                elif mape < 30:
                    score = 0.4  # 20-30% error
                else:
                    score = 0.1  # >30% error

            elif model_type == 'simple_moving_average':
                # Normalized Mean Absolute Error
                mae = np.mean(np.abs(actuals - predictions))
                scale = np.std(actuals)
                norm_mae = mae / (scale + 1e-6)
                metric = norm_mae

                if norm_mae < 0.5:
                    score = 1.0
                elif norm_mae < 0.8:
                    score = 0.7
                elif norm_mae < 1.2:
                    score = 0.4
                else:
                    score = 0.1

            else:
                # Unknown model - use MAE as fallback
                mae = np.mean(np.abs(actuals - predictions))
                metric = mae
                score = 0.5

            return score, metric

        except Exception as e:
            logger.error(f"Error in walk-forward validation: {e}")
            return 0.5, 0.0  # Neutral score on error

    def _simple_holdout_score(
        self,
        model_type: str,
        values: np.ndarray,
        model_func: Callable
    ) -> tuple[float, float]:
        """
        Simple 70/30 train/test split for short time series

        Used when insufficient data for walk-forward validation.
        """
        try:
            split_idx = int(len(values) * 0.7)
            train = values[:split_idx]
            test = values[split_idx:]

            # Generate predictions for test set
            predictions = []
            for i in range(len(train), len(values)):
                pred = model_func(values[:i].tolist())
                predictions.append(pred)

            predictions = np.array(predictions)
            actuals = test

            # Calculate error (same logic as walk-forward)
            if model_type == 'linear_regression':
                r2 = 1 - (np.sum((actuals - predictions) ** 2) /
                         (np.sum((actuals - np.mean(actuals)) ** 2) + 1e-6))
                metric = r2
                score = 1.0 if r2 > 0.7 else 0.7 if r2 > 0.5 else 0.4 if r2 > 0.3 else 0.1
            elif model_type in ['exponential_smoothing', 'arima']:
                mape = np.mean(np.abs((actuals - predictions) / (actuals + 1e-6))) * 100
                metric = mape
                score = 1.0 if mape < 10 else 0.7 if mape < 20 else 0.4 if mape < 30 else 0.1
            else:
                mae = np.mean(np.abs(actuals - predictions))
                metric = mae
                score = 0.5

            return score, metric

        except Exception as e:
            logger.error(f"Error in holdout validation: {e}")
            return 0.5, 0.0

    def _anomaly_score_iqr(self, values: List[float]) -> tuple[float, float]:
        """
        Calculate anomaly score using IQR-based detection

        CORRECTED: Uses IQR instead of z-scores to work with non-normal
        distributions (many real-world metrics are NOT normally distributed).

        Returns:
            tuple: (score, anomaly_rate)
        """
        values = np.array(values, dtype=float)
        window_size = min(30, len(values) // 3)

        if len(values) < window_size:
            return 0.5, 0.0  # Insufficient data

        try:
            anomalies = []

            for i in range(window_size, len(values)):
                # Rolling window
                window = values[i-window_size:i]

                # IQR method
                q1 = np.percentile(window, 25)
                q3 = np.percentile(window, 75)
                iqr = q3 - q1

                # Bounds (1.5 * IQR is standard for outliers)
                lower_bound = q1 - 1.5 * iqr
                upper_bound = q3 + 1.5 * iqr

                # Check if current value is anomaly
                current = values[i]
                is_anomaly = current < lower_bound or current > upper_bound
                anomalies.append(is_anomaly)

            # Calculate anomaly percentage
            anomaly_rate = sum(anomalies) / len(anomalies) if anomalies else 0.0

            # Score based on anomaly frequency
            if anomaly_rate < 0.05:
                score = 1.0  # Very stable (<5% anomalies)
            elif anomaly_rate < 0.10:
                score = 0.7  # Acceptable (5-10% anomalies)
            elif anomaly_rate < 0.20:
                score = 0.4  # Noisy (10-20% anomalies)
            else:
                score = 0.1  # Chaotic (>20% anomalies)

            return score, anomaly_rate

        except Exception as e:
            logger.error(f"Error calculating IQR anomalies: {e}")
            return 0.5, 0.0

    def _classify(self, score: float) -> str:
        """
        Classify confidence score into discrete categories

        Categories:
            HIGH (0.80-1.00): Trust this forecast
            MODERATE (0.60-0.79): Use with caution
            LOW (0.40-0.59): Directional guidance only
            UNRELIABLE (0.00-0.39): Do not use for decisions
        """
        if score >= 0.80:
            return "HIGH"
        elif score >= 0.60:
            return "MODERATE"
        elif score >= 0.40:
            return "LOW"
        else:
            return "UNRELIABLE"

    def _interpret(self, score: float, classification: str, horizon: int) -> str:
        """
        Generate natural language interpretation with uncertainty scaling

        CORRECTED: Prevents false precision by communicating uncertainty
        appropriately based on both confidence level and forecast horizon.

        Args:
            score: Confidence score (0.0-1.0)
            classification: Confidence classification
            horizon: Forecast horizon in days

        Returns:
            Natural language interpretation string
        """
        interpretations = {
            'HIGH': {
                1: "Reliable for tomorrow. Stable pattern with low noise.",
                3: "Useful for 3-day planning. Trend is clear but variance increases.",
                7: "Directional guidance for 1 week. Not precise beyond day 3."
            },
            'MODERATE': {
                1: "Reasonable for next-day estimate. Moderate uncertainty.",
                3: "Use with caution beyond 2 days. Pattern is noisy.",
                7: "Trend direction only. High uncertainty in exact values."
            },
            'LOW': {
                1: "Trend-based estimate. Significant noise in data.",
                3: "Directional signal only. Not reliable for precise planning.",
                7: "Highly uncertain. Use for broad trend awareness only."
            },
            'UNRELIABLE': {
                1: "Not recommended for decision-making. Data is chaotic.",
                3: "Trend signal is too weak. Avoid using for planning.",
                7: "Forecasts are speculative. Pattern is unstable."
            }
        }

        # Find closest horizon key (1, 3, or 7 days)
        horizon_key = min([1, 3, 7], key=lambda x: abs(x - horizon))

        # Get base interpretation
        base = interpretations[classification][horizon_key]

        # Add nuance based on score boundaries
        if classification == 'HIGH' and score < 0.85:
            nuance = " Note: Upper end of MODERATE range - monitor for changes."
        elif classification == 'MODERATE' and score > 0.75:
            nuance = " Close to HIGH confidence but with some instability."
        elif classification == 'LOW' and score < 0.45:
            nuance = " Approaching UNRELIABLE territory."
        else:
            nuance = ""

        return base + nuance

    def _insufficient_data_score(
        self,
        metric_name: str,
        model_type: str,
        data_points: int
    ) -> ConfidenceScores:
        """
        Return low confidence score when insufficient data
        """
        return ConfidenceScores(
            score=0.2,
            classification="UNRELIABLE",
            interpretation=f"Insufficient historical data ({data_points} points). Requires at least 10 data points for forecasting.",
            data_length=0.1,
            volatility_detrended=0.5,
            model_fit_validated=0.0,
            anomaly_iqr=0.5,
            technical={
                'data_points': data_points,
                'cv_detrended': 0.0,
                'out_of_sample_metric': 0.0,
                'anomaly_rate': 0.0,
                'weights': self.weights
            },
            metric_name=metric_name,
            model_type=model_type,
            weights_version=self.weights_version
        )
