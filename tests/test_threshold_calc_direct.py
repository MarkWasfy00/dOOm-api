"""Direct threshold calculation test"""
from database import db
from forecasting.threshold_calculator import ThresholdCalculator

# Get current metric
current = db.get_metric('disease', 'cancer-deaths-ytd')
print("TESTING CANCER DEATHS THRESHOLD")
print("=" * 60)
print(f"\nCurrent Value: {current.get('value'):,.0f} deaths")

# Get predictions from DB
pred_rows = db.get_predictions('disease', 'cancer-deaths-ytd')
print(f"Prediction rows in DB: {len(pred_rows)}")

# Format predictions for threshold calculator
predictions = []
for row in pred_rows:
    predictions.append({
        'date': row['forecast_date'],
        'value': row['predicted_value']
    })

print(f"\nFormatted predictions: {len(predictions)}")
if predictions:
    print("First 3:")
    for p in predictions[:3]:
        print(f"  {p['date']}: {p['value']:,.0f}")

# Calculate threshold
print("\n" + "=" * 60)
print("THRESHOLD CALCULATION")
print("=" * 60)

calc = ThresholdCalculator(database=db)
threshold_result = calc.calculate_days_to_threshold(
    metric_name='cancer-deaths-ytd',
    current_value=current.get('value'),
    predictions=predictions,
    use_worst_case=True
)

print()
if threshold_result:
    print("[SUCCESS] Threshold calculated!")
    print(f"\n  Threshold Value: {threshold_result.get('threshold'):,.0f} deaths")
    print(f"  Label: {threshold_result.get('label')}")
    print(f"  Current: {current.get('value'):,.0f}")
    print(f"  Gap: {threshold_result.get('threshold') - current.get('value'):,.0f} deaths")
    print()

    if threshold_result.get('already_exceeded'):
        print(f"  Status: THRESHOLD EXCEEDED!")
    elif threshold_result.get('days_left') is not None:
        print(f"  Days to Threshold: {threshold_result.get('days_left'):,}")
        print(f"  Years to Threshold: {threshold_result.get('years_left')}")
        print(f"  Estimated Date: {threshold_result.get('estimated_date')}")
        print(f"  Status: {threshold_result.get('status')}")
        print(f"  Trend Rate: {threshold_result.get('trend_rate'):,.2f} deaths/day")
    elif threshold_result.get('message'):
        print(f"  Message: {threshold_result.get('message')}")
        print(f"  Status: {threshold_result.get('status')}")
else:
    print("[FAILED] Threshold calculation returned None")
    print("\nReasons this might happen:")
    print("  1. No threshold defined for this metric")
    print("  2. Not enough predictions (need 2+)")
    print("  3. Trend moving away from threshold")

print("\n" + "=" * 60)
