"""
Forecast Explanation Engine

Provides transparency into WHY forecasts exist and what drives them.
Explains predictions using statistical reasoning, NOT stock signals.

Key components:
- Trend analysis (direction and strength)
- Volatility assessment (noise level)
- Model selection reasoning
- Uncertainty sources
"""

import numpy as np
from typing import Dict, Any, List
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class ForecastExplanation:
    """
    Comprehensive explanation of a forecast

    Attributes:
        trend: Trend description (direction, magnitude, strength)
        volatility: Volatility assessment
        model_reasoning: Why this model was chosen
        uncertainty_source: What causes forecast uncertainty
        key_factors: List of important factors
    """
    trend: str
    volatility: str
    model_reasoning: str
    uncertainty_source: str
    key_factors: List[str]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            'trend': self.trend,
            'volatility': self.volatility,
            'model_reasoning': self.model_reasoning,
            'uncertainty_source': self.uncertainty_source,
            'key_factors': self.key_factors
        }


class ForecastExplainer:
    """
    Generates human-readable explanations for forecasts

    Analyzes the historical data and model to explain:
    - What pattern exists in the data
    - Why the model was chosen
    - What makes the forecast uncertain
    - What key factors drive the prediction
    """

    def explain(
        self,
        values: List[float],
        model_type: str,
        model_params: Dict[str, Any],
        confidence_score: float,
        forecast_horizon: int = 7
    ) -> ForecastExplanation:
        """
        Generate comprehensive explanation for a forecast

        Args:
            values: Historical values
            model_type: Type of model used
            model_params: Model parameters
            confidence_score: Confidence score from meta-scoring
            forecast_horizon: Number of days ahead

        Returns:
            ForecastExplanation object
        """
        values_arr = np.array(values)

        # Analyze trend
        trend_desc = self._explain_trend(values_arr, model_params)

        # Analyze volatility
        volatility_desc = self._explain_volatility(values_arr)

        # Explain model selection
        model_reasoning = self._explain_model_choice(
            model_type,
            len(values),
            model_params
        )

        # Explain uncertainty
        uncertainty_desc = self._explain_uncertainty(
            values_arr,
            model_type,
            confidence_score,
            forecast_horizon
        )

        # Identify key factors
        key_factors = self._identify_key_factors(
            values_arr,
            model_type,
            confidence_score
        )

        return ForecastExplanation(
            trend=trend_desc,
            volatility=volatility_desc,
            model_reasoning=model_reasoning,
            uncertainty_source=uncertainty_desc,
            key_factors=key_factors
        )

    def _explain_trend(self, values: np.ndarray, model_params: Dict[str, Any]) -> str:
        """
        Explain the trend in the data

        Returns description like:
        "Strong upward trend (+0.42% daily)"
        "Weak downward trend (-0.15% daily)"
        "No clear trend detected"
        """
        try:
            n = len(values)
            x = np.arange(n)

            # Fit linear trend
            slope, intercept = np.polyfit(x, values, 1)

            # Calculate R² to assess trend strength
            trend_line = slope * x + intercept
            ss_res = np.sum((values - trend_line) ** 2)
            ss_tot = np.sum((values - np.mean(values)) ** 2)
            r2 = 1 - (ss_res / (ss_tot + 1e-6))

            # Calculate daily percentage change
            mean_value = np.mean(values)
            if mean_value != 0:
                daily_pct = (slope / abs(mean_value)) * 100
            else:
                daily_pct = 0.0

            # Classify trend strength
            if r2 > 0.7:
                strength = "Strong"
            elif r2 > 0.4:
                strength = "Moderate"
            elif r2 > 0.2:
                strength = "Weak"
            else:
                return "No clear trend detected. Data appears relatively flat or noisy."

            # Classify trend direction
            if daily_pct > 0.1:
                direction = "upward"
            elif daily_pct < -0.1:
                direction = "downward"
            else:
                return "Minimal trend detected. Values are relatively stable."

            return f"{strength} {direction} trend ({daily_pct:+.2f}% daily average change)"

        except Exception as e:
            logger.error(f"Error explaining trend: {e}")
            return "Unable to determine trend"

    def _explain_volatility(self, values: np.ndarray) -> str:
        """
        Explain the volatility/noise level

        Returns description like:
        "Very low noise around trend (σ=0.03)"
        "High volatility (σ=0.45)"
        """
        try:
            # Detrend data
            x = np.arange(len(values))
            slope, intercept = np.polyfit(x, values, 1)
            trend = slope * x + intercept
            residuals = values - trend

            # Calculate detrended coefficient of variation
            residual_std = np.std(residuals)
            residual_mean = np.mean(np.abs(residuals)) + 1e-6
            cv = residual_std / residual_mean

            # Classify volatility
            if cv < 0.05:
                level = "Very low noise around trend"
            elif cv < 0.15:
                level = "Low to moderate noise"
            elif cv < 0.30:
                level = "Moderate volatility"
            elif cv < 0.50:
                level = "High volatility"
            else:
                level = "Very high volatility (chaotic)"

            return f"{level} (σ_detrended={cv:.2f})"

        except Exception as e:
            logger.error(f"Error explaining volatility: {e}")
            return "Unable to determine volatility"

    def _explain_model_choice(
        self,
        model_type: str,
        data_points: int,
        model_params: Dict[str, Any]
    ) -> str:
        """
        Explain why this particular model was chosen

        Returns description explaining model selection logic
        """
        explanations = {
            'simple_moving_average': (
                f"Simple moving average chosen due to limited data "
                f"({data_points} points). Uses {model_params.get('window_size', 7)}-day "
                f"average for stability."
            ),
            'exponential_smoothing': (
                f"Exponential smoothing chosen for {data_points}-point series. "
                f"Gives more weight to recent values while smoothing noise. "
                f"Trend damping applied for realistic long-term forecasts."
            ),
            'linear_regression': (
                f"Linear regression chosen due to consistent trend over {data_points} days. "
                f"R²={model_params.get('r_squared', 0):.2f} indicates "
                f"{'strong' if model_params.get('r_squared', 0) > 0.7 else 'moderate'} "
                f"linear fit."
            ),
            'arima': (
                f"ARIMA model chosen for {data_points}-point stable series. "
                f"Captures both autoregressive patterns and moving average effects. "
                f"AIC={model_params.get('aic', 0):.1f}."
            )
        }

        return explanations.get(
            model_type,
            f"Using {model_type} model with {data_points} historical data points."
        )

    def _explain_uncertainty(
        self,
        values: np.ndarray,
        model_type: str,
        confidence_score: float,
        horizon: int
    ) -> str:
        """
        Explain the main sources of forecast uncertainty

        Returns description of what causes uncertainty
        """
        # Identify primary uncertainty source based on data characteristics
        n = len(values)

        # Check data length
        if n < 30:
            return f"Limited historical data ({n} points). Confidence decreases rapidly after day 1."

        # Check for anomalies (using IQR method)
        q1 = np.percentile(values, 25)
        q3 = np.percentile(values, 75)
        iqr = q3 - q1
        outliers = np.sum((values < q1 - 1.5*iqr) | (values > q3 + 1.5*iqr))
        outlier_pct = outliers / len(values)

        if outlier_pct > 0.15:
            return f"High anomaly rate ({outlier_pct*100:.1f}%). Unusual values make pattern less predictable."

        # Check volatility
        cv = np.std(values) / (np.mean(np.abs(values)) + 1e-6)
        if cv > 0.3:
            return "High historical volatility. Actual values may vary significantly from predictions."

        # Check confidence score
        if confidence_score < 0.4:
            return "Multiple uncertainty factors: limited data, high noise, and weak pattern."

        # For good forecasts, explain time horizon effect
        if horizon > 3:
            return f"Confidence decreases after day 3 due to accumulating forecast error over {horizon}-day horizon."

        return "Forecast uncertainty primarily from natural data variation."

    def _identify_key_factors(
        self,
        values: np.ndarray,
        model_type: str,
        confidence_score: float
    ) -> List[str]:
        """
        Identify key factors that drive this forecast

        Returns list of factors in order of importance
        """
        factors = []

        # Factor 1: Trend (if significant)
        x = np.arange(len(values))
        slope, _ = np.polyfit(x, values, 1)
        trend_line = slope * x + np.polyfit(x, values, 1)[1]
        r2 = 1 - (np.sum((values - trend_line)**2) / (np.sum((values - np.mean(values))**2) + 1e-6))

        if r2 > 0.5:
            direction = "increasing" if slope > 0 else "decreasing"
            factors.append(f"Strong {direction} trend (R²={r2:.2f})")

        # Factor 2: Recent behavior
        recent_values = values[-7:]
        overall_mean = np.mean(values)
        recent_mean = np.mean(recent_values)

        if abs(recent_mean - overall_mean) / (overall_mean + 1e-6) > 0.1:
            if recent_mean > overall_mean:
                factors.append("Recent values are above historical average")
            else:
                factors.append("Recent values are below historical average")

        # Factor 3: Data stability
        if confidence_score > 0.7:
            factors.append(f"High data quality (confidence: {confidence_score:.2f})")
        elif confidence_score < 0.4:
            factors.append(f"Low data quality limits forecast reliability")

        # Factor 4: Model-specific insights
        if model_type == 'arima':
            factors.append("Autoregressive patterns detected in historical data")
        elif model_type == 'linear_regression':
            factors.append("Linear trend is primary driver")
        elif model_type == 'exponential_smoothing':
            factors.append("Recent values weighted more heavily than distant past")

        # Ensure at least one factor
        if not factors:
            factors.append("Forecast based on historical average behavior")

        return factors[:4]  # Limit to top 4 factors
