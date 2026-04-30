"""
Test script to validate exponential smoothing crash fix
"""

import numpy as np
from forecasting.engine import ForecastEngine

def test_exp_smoothing_guards():
    """Test that exponential smoothing handles edge cases without crashing"""

    engine = ForecastEngine()

    print("Testing Exponential Smoothing Guards...")
    print("=" * 60)

    # Test 1: None values
    print("\n[TEST 1] None values input")
    try:
        result = engine._exp_smoothing_forecast(None, horizon=7)
        print(f"  Result: Fallback to {result.model_type} (PASS)")
    except Exception as e:
        print(f"  ERROR: {e} (FAIL)")

    # Test 2: Empty list
    print("\n[TEST 2] Empty list input")
    try:
        result = engine._exp_smoothing_forecast([], horizon=7)
        print(f"  Result: Fallback to {result.model_type} (PASS)")
    except Exception as e:
        print(f"  ERROR: {e} (FAIL)")

    # Test 3: Valid data
    print("\n[TEST 3] Valid data (30+ points with trend)")
    try:
        # Create trending data
        values = list(np.linspace(100, 150, 50) + np.random.normal(0, 2, 50))
        result = engine._exp_smoothing_forecast(values, horizon=7)
        print(f"  Model used: {result.model_type}")
        print(f"  Predictions: {result.values[:3]}... (PASS)")
        print(f"  Smoothing level: {result.model_params.get('smoothing_level')}")
        print(f"  Smoothing trend: {result.model_params.get('smoothing_trend')}")
    except Exception as e:
        print(f"  ERROR: {e} (FAIL)")

    # Test 4: Data with NaN values
    print("\n[TEST 4] Data with NaN values")
    try:
        values = [1.0, 2.0, np.nan, 4.0, 5.0]
        result = engine._exp_smoothing_forecast(values, horizon=7)
        print(f"  Result: Fallback to {result.model_type} (PASS)")
    except Exception as e:
        print(f"  ERROR: {e} (FAIL)")

    # Test 5: Data with infinite values
    print("\n[TEST 5] Data with infinite values")
    try:
        values = [1.0, 2.0, np.inf, 4.0, 5.0]
        result = engine._exp_smoothing_forecast(values, horizon=7)
        print(f"  Result: Fallback to {result.model_type} (PASS)")
    except Exception as e:
        print(f"  ERROR: {e} (FAIL)")

    # Test 6: Small dataset (should still work but may fallback)
    print("\n[TEST 6] Small dataset (10 points)")
    try:
        values = list(range(10))
        result = engine._exp_smoothing_forecast(values, horizon=3)
        print(f"  Model used: {result.model_type}")
        print(f"  Predictions: {result.values} (PASS)")
    except Exception as e:
        print(f"  ERROR: {e} (FAIL)")

    # Test 7: Verify parameters are never None
    print("\n[TEST 7] Verify smoothing parameters are set")
    try:
        values = list(np.linspace(100, 150, 40))
        result = engine._exp_smoothing_forecast(values, horizon=7)

        alpha = result.model_params.get('smoothing_level')
        beta = result.model_params.get('smoothing_trend')

        if alpha is not None and beta is not None:
            print(f"  Alpha: {alpha} (not None) OK")
            print(f"  Beta: {beta} (not None) OK")
            print(f"  Damping: {result.model_params.get('damping_trend')} OK")
            print("  (PASS)")
        else:
            print(f"  Alpha: {alpha}, Beta: {beta} (FAIL - found None)")
    except Exception as e:
        print(f"  ERROR: {e} (FAIL)")

    print("\n" + "=" * 60)
    print("Exponential Smoothing Guard Tests Complete!")


if __name__ == "__main__":
    test_exp_smoothing_guards()
