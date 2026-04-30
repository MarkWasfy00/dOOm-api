"""Time-to-Threshold Calculator - Predicts when metrics will reach critical values"""
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List


# Critical thresholds for different metrics (worst-case scenarios)
METRIC_THRESHOLDS = {
    # Climate thresholds
    'co2-emissions-ytd': {'value': 16_000_000_000, 'unit': 'tonnes', 'direction': 'above', 'label': 'Critical CO₂ Level'},
    'countdown-1.5c': {'value': 0, 'unit': 'days', 'direction': 'below', 'label': '1.5°C Deadline'},
    'ice-melt-ytd': {'value': 200_000_000_000, 'unit': 'tonnes', 'direction': 'above', 'label': 'Critical Ice Loss'},
    'nasa-global-temp': {'value': 1.5, 'unit': '°C', 'direction': 'above', 'label': '1.5°C Warming Threshold'},

    # Population thresholds
    'world-population': {'value': 10_000_000_000, 'unit': 'people', 'direction': 'above', 'label': '10 Billion Population'},
    'landmass-per-person': {'value': 10_000, 'unit': 'm²', 'direction': 'below', 'label': 'Critical Land Scarcity'},

    # Resources thresholds
    'oil-days-remaining': {'value': 3650, 'unit': 'days', 'direction': 'below', 'label': '10 Years Oil Left'},
    'natural-gas-days-remaining': {'value': 3650, 'unit': 'days', 'direction': 'below', 'label': '10 Years Gas Left'},
    'water-days-remaining': {'value': 365, 'unit': 'days', 'direction': 'below', 'label': '1 Year Water Left'},
    'fish-days-remaining': {'value': 1825, 'unit': 'days', 'direction': 'below', 'label': '5 Years Fish Left'},
    'coal-days-remaining': {'value': 7300, 'unit': 'days', 'direction': 'below', 'label': '20 Years Coal Left'},

    # Disease thresholds
    'aids-deaths-total': {'value': 50_000_000, 'unit': 'deaths', 'direction': 'above', 'label': '50M AIDS Deaths'},
    'communicable-deaths-ytd': {'value': 5_000_000, 'unit': 'deaths', 'direction': 'above', 'label': 'Critical Disease Deaths'},

    # Waste thresholds
    'plastic-produced-ytd': {'value': 200_000_000, 'unit': 'tonnes', 'direction': 'above', 'label': 'Critical Plastic Production'},
    'municipal-waste-ytd': {'value': 1_000_000_000, 'unit': 'tonnes', 'direction': 'above', 'label': 'Critical Waste Level'},

    # Natural disasters
    'earthquakes-24h': {'value': 200, 'unit': 'earthquakes', 'direction': 'above', 'label': 'Extreme Seismic Activity'},

    # Catastrophe
    'apophis-countdown': {'value': 0, 'unit': 'days', 'direction': 'below', 'label': 'Apophis Impact Date'},

    # New disease thresholds (added 2026-04-28)
    'cancer-deaths-ytd': {'value': 12_000_000, 'unit': 'deaths', 'direction': 'above', 'label': 'Critical Cancer Death Rate'},
    'suicide-deaths-ytd': {'value': 1_000_000, 'unit': 'deaths', 'direction': 'above', 'label': 'Mental Health Crisis'},
    'flu-deaths-ytd': {'value': 1_000_000, 'unit': 'deaths', 'direction': 'above', 'label': 'Influenza Pandemic'},
    'amr-deaths-ytd': {'value': 2_000_000, 'unit': 'deaths', 'direction': 'above', 'label': 'AMR Death Crisis'},
    'malaria-deaths-ytd': {'value': 1_000_000, 'unit': 'deaths', 'direction': 'above', 'label': 'Malaria Resurgence'},

    # New catastrophe thresholds (added 2026-04-28)
    'conflict-deaths-annual': {'value': 500_000, 'unit': 'deaths', 'direction': 'above', 'label': 'Major Global Conflict'},
    'countries-in-conflict': {'value': 100, 'unit': 'countries', 'direction': 'above', 'label': 'Worldwide Conflict Escalation'},
}


class ThresholdCalculator:
    """Calculates time until metrics reach critical thresholds"""

    def __init__(self, database=None):
        self.db = database

    def calculate_days_to_threshold(
        self,
        metric_name: str,
        current_value: float,
        predictions: List[Dict[str, Any]],
        use_worst_case: bool = True
    ) -> Optional[Dict[str, Any]]:
        """
        Calculate days until a metric reaches its threshold.

        Args:
            metric_name: Name of the metric
            current_value: Current value of the metric
            predictions: List of predictions with 'date' and 'value'
            use_worst_case: Use worst-case trend (default True)

        Returns:
            Dict with threshold info and estimated days, or None if no threshold defined
        """
        # Check if metric has a defined threshold
        if metric_name not in METRIC_THRESHOLDS:
            return None

        threshold_info = METRIC_THRESHOLDS[metric_name]
        target_value = threshold_info['value']
        direction = threshold_info['direction']

        # Check if already at or past threshold
        if direction == 'above' and current_value >= target_value:
            return {
                'threshold': target_value,
                'label': threshold_info['label'],
                'unit': threshold_info['unit'],
                'days_left': 0,
                'status': 'CRITICAL',
                'already_exceeded': True
            }
        elif direction == 'below' and current_value <= target_value:
            return {
                'threshold': target_value,
                'label': threshold_info['label'],
                'unit': threshold_info['unit'],
                'days_left': 0,
                'status': 'CRITICAL',
                'already_exceeded': True
            }

        # Calculate trend from predictions
        if not predictions or len(predictions) < 2:
            return None

        try:
            # Extract values and calculate trend
            days = []
            values = []

            for i, pred in enumerate(predictions):
                days.append(i)
                values.append(pred.get('value', 0))

            # Linear regression to find worst-case trend
            coeffs = np.polyfit(days, values, 1)
            slope = coeffs[0]  # m in y = mx + b
            intercept = coeffs[1]  # b in y = mx + b

            # If using worst-case, take the steeper trend
            if use_worst_case:
                # Calculate trend from last few predictions (more recent = more concerning)
                if len(predictions) >= 3:
                    recent_days = days[-3:]
                    recent_values = values[-3:]
                    recent_coeffs = np.polyfit(recent_days, recent_values, 1)
                    recent_slope = recent_coeffs[0]

                    # Use steeper slope (worse case)
                    if direction == 'above':
                        slope = max(slope, recent_slope)
                    else:
                        slope = min(slope, recent_slope)

            # Check if trend is going in the right direction to reach threshold
            if direction == 'above' and slope <= 0:
                return {
                    'threshold': target_value,
                    'label': threshold_info['label'],
                    'unit': threshold_info['unit'],
                    'days_left': None,
                    'status': 'SAFE',
                    'message': 'Trend is decreasing'
                }
            elif direction == 'below' and slope >= 0:
                return {
                    'threshold': target_value,
                    'label': threshold_info['label'],
                    'unit': threshold_info['unit'],
                    'days_left': None,
                    'status': 'SAFE',
                    'message': 'Trend is increasing'
                }

            # Solve for x: target = slope * x + intercept
            # x = (target - intercept) / slope
            days_to_threshold = (target_value - current_value) / slope

            # Ensure non-negative
            days_to_threshold = max(0, int(days_to_threshold))

            # Determine status based on urgency
            if days_to_threshold <= 365:
                status = 'CRITICAL'
            elif days_to_threshold <= 730:
                status = 'WARNING'
            elif days_to_threshold <= 1825:
                status = 'CONCERN'
            else:
                status = 'MONITOR'

            # Calculate estimated date
            estimated_date = (datetime.now() + timedelta(days=days_to_threshold)).strftime('%Y-%m-%d')

            return {
                'threshold': float(target_value),
                'label': threshold_info['label'],
                'unit': threshold_info['unit'],
                'days_left': int(days_to_threshold),
                'years_left': round(days_to_threshold / 365.25, 1),
                'estimated_date': estimated_date,
                'status': status,
                'trend_rate': float(slope),
                'already_exceeded': False
            }

        except Exception as e:
            return None

    def get_all_thresholds(self) -> Dict[str, Dict]:
        """Get all defined thresholds"""
        return METRIC_THRESHOLDS.copy()

    def format_threshold_display(self, threshold_result: Dict[str, Any]) -> str:
        """Format threshold result for display"""
        if not threshold_result:
            return "No threshold defined"

        if threshold_result.get('already_exceeded'):
            return f"⚠️ THRESHOLD EXCEEDED"

        days = threshold_result.get('days_left')
        if days is None:
            return threshold_result.get('message', 'Unknown')

        years = threshold_result.get('years_left', 0)

        if days == 0:
            return "⚠️ AT THRESHOLD NOW"
        elif days < 30:
            return f"⚠️ {days} days left"
        elif days < 365:
            return f"⚠️ {days} days ({round(days/30)} months) left"
        elif years < 5:
            return f"⚠️ {years} years left"
        else:
            return f"{years} years left"
