"""
Prediction Generator

Orchestrates the entire prediction process:
1. Fetch historical data
2. Generate forecasts using appropriate model
3. Calculate confidence scores
4. Generate explanations
5. Fetch stock context signals
6. Save to database

This module integrates all forecasting components into a unified workflow.
"""

import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

from database import db
from .engine import ForecastEngine
from .confidence import ConfidenceScorer
from .explainer import ForecastExplainer
from .signals import StockSignalEngine

logger = logging.getLogger(__name__)


class PredictionGenerator:
    """
    Generates predictions for all metrics

    Integrates forecast engine, confidence scoring, explanations,
    and stock signals into a complete prediction system.
    """

    def __init__(self):
        """Initialize prediction generator with all required components"""
        self.forecast_engine = ForecastEngine()
        self.confidence_scorer = ConfidenceScorer(weights_version='v1')
        self.explainer = ForecastExplainer()
        self.signal_engine = StockSignalEngine(database=db)

    def generate_prediction(
        self,
        category: str,
        metric_name: str,
        horizon: int = 7,
        min_data_points: int = 10
    ) -> Optional[Dict[str, Any]]:
        """
        Generate complete prediction for a single metric

        Args:
            category: Metric category
            metric_name: Metric name
            horizon: Number of days to forecast
            min_data_points: Minimum historical data required

        Returns:
            Dict with forecast, confidence, explanation, and stock signals
        """
        logger.info(f"Generating prediction for {category}/{metric_name}")

        try:
            # 1. Fetch historical data
            history = self._fetch_history(category, metric_name)

            if not history or len(history) < min_data_points:
                logger.warning(
                    f"Insufficient data for {metric_name}: "
                    f"{len(history) if history else 0} points (need {min_data_points}+)"
                )
                return None

            # 2. Generate forecast
            forecast_result = self.forecast_engine.forecast(
                values=history,
                horizon=horizon
            )

            # 3. Create model function for confidence scoring
            model_func = self.forecast_engine.create_model_function(
                forecast_result.model_type
            )

            # 4. Calculate confidence
            confidence = self.confidence_scorer.calculate(
                metric_name=metric_name,
                model_type=forecast_result.model_type,
                history=history,
                model_func=model_func,
                forecast_horizon=horizon
            )

            # 5. Generate explanation
            explanation = self.explainer.explain(
                values=history,
                model_type=forecast_result.model_type,
                model_params=forecast_result.model_params,
                confidence_score=confidence.score,
                forecast_horizon=horizon
            )

            # 6. Get stock context signals
            stock_context = self.signal_engine.get_metric_correlation(
                metric_name=metric_name,
                category=category
            )

            # 7. Save predictions to database
            self._save_predictions(
                category=category,
                metric_name=metric_name,
                forecast_result=forecast_result,
                confidence=confidence
            )

            # 8. Return complete prediction
            return {
                'metric': metric_name,
                'category': category,
                'current_value': history[-1] if history else None,
                'forecast': {
                    'model': forecast_result.model_type,
                    'predictions': [
                        {
                            'date': date,
                            'value': value,
                            'range': [low, high]
                        }
                        for date, value, low, high in zip(
                            forecast_result.dates,
                            forecast_result.values,
                            forecast_result.confidence_low,
                            forecast_result.confidence_high
                        )
                    ],
                    'params': forecast_result.model_params
                },
                'confidence': {
                    'score': confidence.score,
                    'classification': confidence.classification,
                    'interpretation': confidence.interpretation,
                    'breakdown': {
                        'data_length': confidence.data_length,
                        'volatility_detrended': confidence.volatility_detrended,
                        'model_fit_validated': confidence.model_fit_validated,
                        'anomaly_iqr': confidence.anomaly_iqr
                    },
                    'technical': confidence.technical
                },
                'explanation': explanation.to_dict(),
                'context_signals': stock_context
            }

        except Exception as e:
            logger.error(f"Error generating prediction for {metric_name}: {e}")
            return None

    def generate_all_predictions(
        self,
        categories: Optional[List[str]] = None,
        horizon: int = 7
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Generate predictions for all metrics

        Args:
            categories: List of categories to process (None = all)
            horizon: Number of days to forecast

        Returns:
            Dict mapping category to list of predictions
        """
        logger.info(f"Generating predictions for all metrics (horizon={horizon} days)")

        # Get all metrics from database
        all_metrics = db.get_all_metrics()

        # Filter by categories if specified
        if categories:
            all_metrics = [
                m for m in all_metrics
                if m['category'] in categories
            ]

        # Group by category
        predictions_by_category = {}
        successful = 0
        failed = 0

        for metric in all_metrics:
            category = metric['category']
            metric_name = metric['metric_name']

            # Skip if no numeric value (can't forecast text-only metrics)
            if metric['value'] is None:
                continue

            prediction = self.generate_prediction(
                category=category,
                metric_name=metric_name,
                horizon=horizon
            )

            if prediction:
                if category not in predictions_by_category:
                    predictions_by_category[category] = []
                predictions_by_category[category].append(prediction)
                successful += 1
            else:
                failed += 1

        logger.info(
            f"Prediction generation complete: "
            f"{successful} successful, {failed} failed"
        )

        return predictions_by_category

    def _fetch_history(self, category: str, metric_name: str) -> List[float]:
        """
        Fetch historical values for a metric

        Returns list of numeric values ordered from oldest to newest
        """
        try:
            history_records = db.get_metric_history(
                category=category,
                metric_name=metric_name,
                limit=365  # Up to 1 year of history
            )

            # Extract numeric values, filter out None
            # Reverse to get oldest→newest order
            values = [
                record['value']
                for record in reversed(history_records)
                if record['value'] is not None
            ]

            return values

        except Exception as e:
            logger.error(f"Error fetching history for {metric_name}: {e}")
            return []

    def _save_predictions(
        self,
        category: str,
        metric_name: str,
        forecast_result,
        confidence
    ):
        """
        Save predictions to database

        Saves each forecast day as a separate record
        """
        try:
            today = datetime.now().date()

            for i, (date_label, value, low, high) in enumerate(zip(
                forecast_result.dates,
                forecast_result.values,
                forecast_result.confidence_low,
                forecast_result.confidence_high
            )):
                # Calculate actual date
                forecast_date = today + timedelta(days=i+1)

                # Save to database
                db.save_prediction(
                    category=category,
                    metric_name=metric_name,
                    forecast_date=forecast_date.isoformat(),
                    predicted_value=value,
                    confidence_low=low,
                    confidence_high=high,
                    model_used=forecast_result.model_type,
                    confidence_score=confidence.score,
                    confidence_class=confidence.classification,
                    data_length_score=confidence.data_length,
                    volatility_score=confidence.volatility_detrended,
                    model_fit_score=confidence.model_fit_validated,
                    anomaly_frequency_score=confidence.anomaly_iqr,
                    data_points_count=confidence.technical.get('data_points', 0),
                    weights_version=confidence.weights_version
                )

            logger.debug(f"Saved {len(forecast_result.values)} predictions for {metric_name}")

        except Exception as e:
            logger.error(f"Error saving predictions for {metric_name}: {e}")

    def update_forecast_accuracy(self):
        """
        Update forecast accuracy by comparing past predictions with actual values

        This should be run daily to track how well predictions performed.
        """
        logger.info("Updating forecast accuracy records")

        try:
            today = datetime.now().date()

            # Get predictions from past 7 days
            past_predictions = db.execute_query('''
                SELECT category, metric_name, forecast_date, predicted_value,
                       confidence_score, model_used
                FROM predictions
                WHERE forecast_date BETWEEN date('now', '-7 days') AND date('now', '-1 day')
                  AND created_at < date('now', '-1 day')
                ORDER BY forecast_date
            ''')

            updated = 0
            for pred in past_predictions:
                category, metric_name, forecast_date, predicted_value, \
                    confidence_score, model_used = pred

                # Get actual value for that date
                actual_value = self._get_actual_value(
                    category, metric_name, forecast_date
                )

                if actual_value is not None:
                    # Save accuracy record
                    db.save_forecast_accuracy(
                        category=category,
                        metric_name=metric_name,
                        forecast_date=forecast_date,
                        predicted_value=predicted_value,
                        actual_value=actual_value,
                        confidence_score=confidence_score,
                        model_used=model_used
                    )
                    updated += 1

            logger.info(f"Updated {updated} forecast accuracy records")

        except Exception as e:
            logger.error(f"Error updating forecast accuracy: {e}")

    def _get_actual_value(
        self,
        category: str,
        metric_name: str,
        target_date: str
    ) -> Optional[float]:
        """Get actual metric value for a specific date from history"""
        try:
            # Query history for value on target date
            results = db.execute_query('''
                SELECT value FROM metric_history
                WHERE category = ? AND metric_name = ?
                  AND DATE(timestamp) = DATE(?)
                LIMIT 1
            ''', (category, metric_name, target_date))

            if results and results[0][0] is not None:
                return float(results[0][0])

            return None

        except Exception as e:
            logger.error(f"Error getting actual value: {e}")
            return None
