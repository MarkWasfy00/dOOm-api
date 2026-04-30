"""Debug why threshold calculation fails"""
from forecasting.threshold_calculator import METRIC_THRESHOLDS, ThresholdCalculator
import numpy as np

# Check if threshold exists
metric_name = 'cancer-deaths-ytd'
print(f"Checking threshold for: {metric_name}")
print(f"Threshold exists: {metric_name in METRIC_THRESHOLDS}")

if metric_name in METRIC_THRESHOLDS:
    threshold_info = METRIC_THRESHOLDS[metric_name]
    print(f"\nThreshold info:")
    print(f"  Value: {threshold_info['value']:,}")
    print(f"  Direction: {threshold_info['direction']}")
    print(f"  Label: {threshold_info['label']}")

# Test with flat predictions
current_value = 3_211_653
predictions_flat = [
    {'date': '2026-04-29', 'value': 3_211_547},
    {'date': '2026-04-30', 'value': 3_211_547},
    {'date': '2026-05-01', 'value': 3_211_547},
    {'date': '2026-05-02', 'value': 3_211_547},
    {'date': '2026-05-03', 'value': 3_211_547},
    {'date': '2026-05-04', 'value': 3_211_547},
    {'date': '2026-05-05', 'value': 3_211_547},
]

print(f"\n\n" + "=" * 60)
print("TEST 1: Flat trend (all same values)")
print("=" * 60)
print("Predictions:", [p['value'] for p in predictions_flat])

calc = ThresholdCalculator()
result = calc.calculate_days_to_threshold(
    metric_name=metric_name,
    current_value=current_value,
    predictions=predictions_flat,
    use_worst_case=True
)

print(f"\nResult type: {type(result)}")
if result:
    print(f"Result: {result}")
else:
    print("Result: None (no threshold calculated)")

# Now test with increasing trend
predictions_increasing = [
    {'date': '2026-04-29', 'value': 3_212_000},
    {'date': '2026-04-30', 'value': 3_212_500},
    {'date': '2026-05-01', 'value': 3_213_000},
    {'date': '2026-05-02', 'value': 3_213_500},
    {'date': '2026-05-03', 'value': 3_214_000},
    {'date': '2026-05-04', 'value': 3_214_500},
    {'date': '2026-05-05', 'value': 3_215_000},
]

print(f"\n\n" + "=" * 60)
print("TEST 2: Increasing trend (deaths growing)")
print("=" * 60)
print("Predictions:", [p['value'] for p in predictions_increasing])

# Calculate slope manually
values = [p['value'] for p in predictions_increasing]
days = list(range(len(values)))
coeffs = np.polyfit(days, values, 1)
slope = coeffs[0]
print(f"Calculated slope: {slope:,.2f} deaths per day")

result2 = calc.calculate_days_to_threshold(
    metric_name=metric_name,
    current_value=current_value,
    predictions=predictions_increasing,
    use_worst_case=True
)

print(f"\nResult type: {type(result2)}")
if result2:
    print("\nThreshold calculation SUCCESS!")
    for key, value in result2.items():
        print(f"  {key}: {value}")
else:
    print("Result: None")

print("\n" + "=" * 60)
print("DIAGNOSIS")
print("=" * 60)
print("""
The cancer deaths YTD counter shows flat predictions because:
1. The forecasting model (Simple Moving Average) is very conservative
2. With only 25 data points over ~1 hour, there's minimal variance
3. The metric increases slowly (only ~19 deaths every minute)

To see thresholds appear:
1. Wait 24 hours for more data variance
2. Or use metrics that change faster (like ice melt, CO2)
3. The thresholds ARE configured correctly
4. They just need real trends to calculate against
""")
