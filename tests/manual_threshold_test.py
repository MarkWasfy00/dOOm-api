"""Manually test threshold calculation for cancer deaths"""
from database import db
from forecasting.threshold_calculator import ThresholdCalculator

# Get current metric
current = db.get_metric('disease', 'cancer-deaths-ytd')
print("Current cancer deaths:")
print(f"  Value: {current.get('value'):,.0f}")
print()

# Get predictions
predictions = db.get_predictions('disease', 'cancer-deaths-ytd')
print(f"Predictions found: {len(predictions) if predictions else 0}")

if predictions and len(predictions) > 0:
    # Get the latest prediction
    latest_pred = predictions[0]
    import json
    pred_data = json.loads(latest_pred['prediction_data'])

    print(f"\nPrediction data:")
    print(f"  Model: {pred_data.get('model')}")
    print(f"  Forecast points: {len(pred_data.get('predictions', []))}")

    # Show first few predictions
    if pred_data.get('predictions'):
        print(f"\n  First 3 forecasts:")
        for pred in pred_data['predictions'][:3]:
            print(f"    {pred.get('date')}: {pred.get('value'):,.0f}")

    # Now try to calculate threshold
    print("\n" + "=" * 60)
    print("THRESHOLD CALCULATION:")
    print("=" * 60)

    calc = ThresholdCalculator(database=db)
    threshold_result = calc.calculate_days_to_threshold(
        metric_name='cancer-deaths-ytd',
        current_value=current.get('value'),
        predictions=pred_data.get('predictions', []),
        use_worst_case=True
    )

    if threshold_result:
        print("\nThreshold calculation SUCCESS!")
        print(f"  Threshold: {threshold_result.get('threshold'):,.0f} deaths")
        print(f"  Label: {threshold_result.get('label')}")
        print(f"  Days to threshold: {threshold_result.get('days_left')}")
        print(f"  Years to threshold: {threshold_result.get('years_left')}")
        print(f"  Status: {threshold_result.get('status')}")
        print(f"  Already exceeded: {threshold_result.get('already_exceeded', False)}")
        if threshold_result.get('message'):
            print(f"  Message: {threshold_result.get('message')}")
    else:
        print("\nThreshold calculation returned None")
        print("Possible reasons:")
        print("  - Not enough prediction points (need 2+)")
        print("  - Trend going wrong direction")
        print("  - Calculation error")
else:
    print("\nNo predictions found in database!")
    print("Run: python -c \"from forecasting.prediction_generator import PredictionGenerator; PredictionGenerator().generate_all_predictions()\"")
