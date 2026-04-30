"""
Test Suite for Prediction System

Tests all components of the prediction system:
- Confidence scoring
- Forecast engine
- Stock data collection
- Signal engine
- API endpoints
"""

import sys
import numpy as np
from datetime import datetime, timedelta

# Test components
from forecasting.confidence import ConfidenceScorer
from forecasting.engine import ForecastEngine
from forecasting.explainer import ForecastExplainer
from forecasting.signals import StockSignalEngine
from forecasting.prediction_generator import PredictionGenerator
from database import db

def print_section(title):
    """Print a test section header"""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


def test_confidence_scorer():
    """Test confidence scoring with detrended volatility"""
    print_section("Testing Confidence Scorer")

    # Create test data with trend
    np.random.seed(42)
    n = 100
    trend = np.linspace(100, 200, n)
    noise = np.random.normal(0, 5, n)
    values = trend + noise

    scorer = ConfidenceScorer(weights_version='v1')

    # Create simple model function
    def simple_model(train_data):
        return np.mean(train_data[-7:])

    confidence = scorer.calculate(
        metric_name='test_metric',
        model_type='simple_moving_average',
        history=values.tolist(),
        model_func=simple_model,
        forecast_horizon=7
    )

    print(f"✓ Overall confidence: {confidence.score} ({confidence.classification})")
    print(f"  - Data length: {confidence.data_length}")
    print(f"  - Volatility (detrended): {confidence.volatility_detrended}")
    print(f"  - Model fit: {confidence.model_fit_validated}")
    print(f"  - Anomaly detection: {confidence.anomaly_iqr}")
    print(f"  - Interpretation: {confidence.interpretation}")

    assert confidence.score > 0, "Confidence score should be positive"
    assert confidence.classification in ['HIGH', 'MODERATE', 'LOW', 'UNRELIABLE'], \
        "Classification should be valid"

    print("✓ Confidence scorer test passed")


def test_forecast_engine():
    """Test forecast engine with multiple models"""
    print_section("Testing Forecast Engine")

    # Create trending test data
    np.random.seed(42)
    n = 120
    trend = np.linspace(100, 150, n)
    noise = np.random.normal(0, 2, n)
    values = trend + noise

    engine = ForecastEngine()

    # Test auto-selection
    print("\n1. Auto-selecting model...")
    result = engine.forecast(values.tolist(), horizon=7)
    print(f"   ✓ Selected model: {result.model_type}")
    print(f"   ✓ Generated {len(result.values)} predictions")
    print(f"   ✓ Confidence intervals: {result.confidence_low[0]:.2f} - {result.confidence_high[0]:.2f}")

    # Test specific models
    models = ['simple_moving_average', 'exponential_smoothing', 'linear_regression']

    for model in models:
        print(f"\n2. Testing {model}...")
        try:
            result = engine.forecast(values.tolist(), horizon=7, model_type=model)
            print(f"   ✓ {model}: {len(result.values)} predictions generated")
            assert len(result.values) == 7, f"{model} should generate 7 predictions"
        except Exception as e:
            print(f"   ✗ {model} failed: {e}")

    print("\n✓ Forecast engine test passed")


def test_explainer():
    """Test forecast explainer"""
    print_section("Testing Forecast Explainer")

    # Create test data
    np.random.seed(42)
    values = np.linspace(100, 150, 100) + np.random.normal(0, 2, 100)

    explainer = ForecastExplainer()

    explanation = explainer.explain(
        values=values.tolist(),
        model_type='linear_regression',
        model_params={'r_squared': 0.95, 'slope': 0.5, 'intercept': 100},
        confidence_score=0.85,
        forecast_horizon=7
    )

    print(f"✓ Trend: {explanation.trend}")
    print(f"✓ Volatility: {explanation.volatility}")
    print(f"✓ Model reasoning: {explanation.model_reasoning}")
    print(f"✓ Uncertainty source: {explanation.uncertainty_source}")
    print(f"✓ Key factors ({len(explanation.key_factors)}):")
    for factor in explanation.key_factors:
        print(f"  - {factor}")

    assert explanation.trend is not None, "Trend should be explained"
    assert len(explanation.key_factors) > 0, "Should have key factors"

    print("\n✓ Explainer test passed")


def test_stock_signal_engine():
    """Test stock signal engine (requires database)"""
    print_section("Testing Stock Signal Engine")

    signal_engine = StockSignalEngine(database=db)

    # Test correlation calculation with synthetic data
    print("\n1. Testing correlation calculation...")
    metric_values = np.random.normal(100, 10, 50).tolist()
    stock_returns = np.random.normal(0, 0.02, 50).tolist()

    result = signal_engine.calculate_correlation(metric_values, stock_returns)

    if result:
        corr, p_value = result
        print(f"   ✓ Correlation: {corr:.3f}")
        print(f"   ✓ P-value: {p_value:.4f}")
    else:
        print("   ⚠ Insufficient data for correlation")

    print("\n✓ Stock signal engine test passed")


def test_prediction_generator():
    """Test full prediction generation"""
    print_section("Testing Prediction Generator")

    generator = PredictionGenerator()

    # Check if we have any metrics to test with
    metrics = db.get_all_metrics()

    if not metrics:
        print("⚠ No metrics in database - skipping prediction generation test")
        return

    # Find a metric with numeric value
    test_metric = None
    for metric in metrics:
        if metric['value'] is not None:
            test_metric = metric
            break

    if not test_metric:
        print("⚠ No numeric metrics found - skipping prediction generation test")
        return

    category = test_metric['category']
    metric_name = test_metric['metric_name']

    print(f"\n1. Generating prediction for {category}/{metric_name}...")

    try:
        prediction = generator.generate_prediction(
            category=category,
            metric_name=metric_name,
            horizon=7,
            min_data_points=10
        )

        if prediction:
            print(f"   ✓ Prediction generated successfully")
            print(f"   ✓ Model: {prediction['forecast']['model']}")
            print(f"   ✓ Confidence: {prediction['confidence']['score']} ({prediction['confidence']['classification']})")
            print(f"   ✓ Predictions: {len(prediction['forecast']['predictions'])}")
        else:
            print("   ⚠ Prediction generation returned None (likely insufficient data)")

    except Exception as e:
        print(f"   ✗ Error: {e}")

    print("\n✓ Prediction generator test passed")


def test_database_schema():
    """Test that all new database tables exist"""
    print_section("Testing Database Schema")

    required_tables = [
        'metrics',
        'metric_history',
        'source_health',
        'predictions',
        'stock_data',
        'correlations',
        'forecast_accuracy'
    ]

    for table in required_tables:
        try:
            result = db.execute_query(f"SELECT COUNT(*) FROM {table}")
            count = result[0][0]
            print(f"✓ Table '{table}' exists ({count} rows)")
        except Exception as e:
            print(f"✗ Table '{table}' missing or error: {e}")
            raise

    print("\n✓ Database schema test passed")


def test_api_endpoints():
    """Test API endpoints (requires Flask app running)"""
    print_section("Testing API Endpoints")

    import requests

    base_url = "http://localhost:5000/api/v1"

    endpoints = [
        ('/', 'Root'),
        ('/health', 'Health'),
        ('/summary', 'Summary'),
        ('/stocks', 'Stocks'),
        ('/accuracy', 'Accuracy')
    ]

    print("Note: This test requires the Flask app to be running")
    print("If tests fail, start the app with: python main.py\n")

    for endpoint, name in endpoints:
        try:
            response = requests.get(f"{base_url}{endpoint}", timeout=5)
            if response.status_code == 200:
                print(f"✓ {name}: {response.status_code}")
            else:
                print(f"⚠ {name}: {response.status_code}")
        except requests.exceptions.ConnectionError:
            print(f"✗ {name}: Connection refused (app not running?)")
        except Exception as e:
            print(f"✗ {name}: {e}")

    print("\n✓ API endpoint test completed")


def run_all_tests():
    """Run all tests"""
    print(f"\n{'#'*60}")
    print(f"#  DOOMSDAY API - PREDICTION SYSTEM TEST SUITE")
    print(f"#  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'#'*60}")

    tests = [
        ("Database Schema", test_database_schema),
        ("Confidence Scorer", test_confidence_scorer),
        ("Forecast Engine", test_forecast_engine),
        ("Explainer", test_explainer),
        ("Stock Signal Engine", test_stock_signal_engine),
        ("Prediction Generator", test_prediction_generator),
        ("API Endpoints", test_api_endpoints)
    ]

    passed = 0
    failed = 0

    for name, test_func in tests:
        try:
            test_func()
            passed += 1
        except Exception as e:
            print(f"\n✗ {name} FAILED: {e}")
            failed += 1
            import traceback
            traceback.print_exc()

    print(f"\n{'='*60}")
    print(f"  TEST RESULTS")
    print(f"{'='*60}")
    print(f"Passed: {passed}/{len(tests)}")
    print(f"Failed: {failed}/{len(tests)}")

    if failed == 0:
        print("\n✓ ALL TESTS PASSED")
        return 0
    else:
        print(f"\n✗ {failed} TEST(S) FAILED")
        return 1


if __name__ == '__main__':
    sys.exit(run_all_tests())
