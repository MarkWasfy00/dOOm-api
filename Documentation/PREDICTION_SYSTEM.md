# Doomsday API - Prediction System Documentation

## Overview

The Doomsday API has been enhanced with a production-grade prediction system that provides:
- **Time-series forecasting** with 1-7 day predictions
- **Confidence meta-scoring** for forecast quality assessment
- **Stock market correlation** as context signals (not validators)
- **Natural language explanations** for transparency
- **Walk-forward validation** for realistic accuracy estimates

## Architecture

The prediction system consists of 5 layers:

### Layer 1: Reality Engine (Truth Source)
- Existing data collection (49 metrics)
- Historical time-series storage in SQLite
- NO external influence on data collection

### Layer 2: Forecast Engine (Science Only)
Predictions based ONLY on the metric's own historical data:
- **Simple Moving Average (SMA)** - 3-day and 7-day windows
- **Exponential Smoothing** - weighted recent values
- **Linear Regression** - trend-based forecasting
- **ARIMA** - for stable series with 100+ data points

**Model Selection Logic:**
- <30 points → SMA
- 30-100 points + trend → Linear Regression
- 30-100 points + stable → Exponential Smoothing
- 100+ points + stable → ARIMA
- 100+ points + unstable → Exponential Smoothing

### Layer 3: Model Confidence Layer ⭐ (Meta-Scoring)
Production-grade quality assessment:

**Confidence Score Formula:**
```
confidence_score = weighted_average([
    data_length_score (30%),
    volatility_score (25%),
    model_fit_score (25%),
    anomaly_frequency_score (20%)
])
```

**Component Details:**

1. **Data Length Score** (30% weight)
   - <30 points: 0.3
   - 30-100 points: 0.6
   - 100-365 points: 0.9
   - >365 points: 1.0

2. **Volatility Score** (25% weight) - **DETRENDED**
   - Removes linear trend first
   - Calculates CV on residuals
   - <0.05: 1.0 (very stable)
   - 0.05-0.15: 0.7 (moderate)
   - 0.15-0.30: 0.4 (volatile)
   - >0.30: 0.1 (chaotic)

3. **Model Fit Score** (25% weight) - **WALK-FORWARD VALIDATED**
   - Linear regression → R² (out-of-sample)
   - Exponential smoothing → MAPE
   - SMA → Normalized MAE
   - Uses rolling validation, not training data

4. **Anomaly Frequency Score** (20% weight) - **IQR-BASED**
   - Uses IQR method (non-parametric)
   - Works for non-normal distributions
   - <5% anomalies: 1.0
   - 5-10% anomalies: 0.7
   - 10-20% anomalies: 0.4
   - >20% anomalies: 0.1

**Confidence Classifications:**
- **HIGH (0.80-1.00)**: Trust this forecast
- **MODERATE (0.60-0.79)**: Use with caution
- **LOW (0.40-0.59)**: Directional guidance only
- **UNRELIABLE (0.00-0.39)**: Do not use for decisions

### Layer 4: Signal Engine (Context Only)
Stock data provides **context signals, NOT validators**:

**Tracked Stocks:**
- Disease: PFE (Pfizer), ABBV (AbbVie)
- Catastrophe: LMT (Lockheed Martin), NOC (Northrop Grumman)
- Climate: TSLA (Tesla), NEE (NextEra Energy)

**Data Collected:**
- Current price
- Log returns (better for analysis than % change)
- 7-day volatility

**Correlation Calculation:**
- Pearson correlation between metric and stock returns
- Reported for context ONLY
- **NEVER modifies forecast values**

**Signal Classification:**
- Bullish: avg return > +2%
- Neutral: -2% to +2%
- Bearish: avg return < -2%

### Layer 5: Explanation Engine (Transparency)
Explains WHY predictions exist:
- Trend analysis (direction, magnitude, strength)
- Volatility assessment (noise level)
- Model selection reasoning
- Uncertainty sources
- Key driving factors

---

## API Endpoints

### Base URL
```
http://localhost:5000/api/v1
```

### 1. Get Prediction for a Metric

**Endpoint:** `GET /predictions/<category>/<metric_name>?days=7`

**Example:**
```bash
curl http://localhost:5000/api/v1/predictions/climate/co2-emissions-ytd?days=7
```

**Response:**
```json
{
  "category": "climate",
  "metric": "co2-emissions-ytd",
  "current": {
    "value": 15234567890,
    "timestamp": "2026-04-27T14:00:00"
  },
  "forecast": {
    "model": "linear_regression",
    "predictions": [
      {
        "date": "2026-04-28",
        "value": 15276543210,
        "range": [14754115895, 15798970525]
      },
      ...
    ],
    "params": {
      "slope": 0.42,
      "intercept": 15000000000,
      "r_squared": 0.84
    }
  },
  "confidence": {
    "score": 0.87,
    "classification": "HIGH",
    "interpretation": "Directional guidance for 1 week. Not precise beyond day 3.",
    "breakdown": {
      "data_length": 0.90,
      "volatility_detrended": 0.95,
      "model_fit_validated": 0.82,
      "anomaly_iqr": 0.80
    },
    "technical": {
      "data_points": 120,
      "cv_detrended": 0.03,
      "out_of_sample_r2": 0.72,
      "anomaly_rate": 0.04
    }
  },
  "explanation": {
    "trend": "Strong upward trend (+0.42% daily)",
    "volatility": "Very low noise around trend (σ_detrended=0.03)",
    "model_reasoning": "Linear regression chosen due to consistent trend over 120 days. R²=0.84 indicates strong linear fit.",
    "uncertainty_source": "Confidence decreases after day 3 due to accumulating forecast error over 7-day horizon.",
    "key_factors": [
      "Strong increasing trend (R²=0.84)",
      "Recent values are above historical average",
      "High data quality (confidence: 0.87)",
      "Linear trend is primary driver"
    ]
  },
  "context_signals": {
    "related_stocks": ["TSLA", "NEE"],
    "correlations": [
      {
        "symbol": "TSLA",
        "coefficient": -0.34,
        "strength": "weak",
        "significant": true
      }
    ],
    "current_signal": {
      "signal": "bearish",
      "return_pct": -2.1
    },
    "note": "Stock signals provide context only and do not influence forecast values"
  }
}
```

**Parameters:**
- `days` (optional): Number of days to forecast (default: 7, max: 30)

---

### 2. Get All Predictions Summary

**Endpoint:** `GET /predictions/summary?min_confidence=0.6`

**Example:**
```bash
curl "http://localhost:5000/api/v1/predictions/summary?min_confidence=0.6"
```

**Response:**
```json
{
  "filter": {
    "min_confidence": 0.6
  },
  "total_predictions": 42,
  "categories": 5,
  "predictions_by_category": {
    "climate": [
      {
        "metric": "co2-emissions-ytd",
        "forecast_date": "2026-04-28",
        "predicted_value": 15276543210,
        "confidence": {
          "score": 0.87,
          "class": "HIGH"
        },
        "model": "linear_regression"
      },
      ...
    ],
    "disease": [...],
    ...
  }
}
```

**Parameters:**
- `min_confidence` (optional): Filter by minimum confidence score (0.0-1.0, default: 0.0)

---

### 3. Get Stock Data

**Endpoint:** `GET /stocks`

**Example:**
```bash
curl http://localhost:5000/api/v1/stocks
```

**Response:**
```json
{
  "stocks": [
    {
      "symbol": "PFE",
      "company": "Pfizer Inc.",
      "price": 28.45,
      "log_return": -0.012,
      "return_pct": -1.2,
      "volatility_7d": 0.025,
      "currency": "USD",
      "timestamp": "2026-04-27T16:00:00"
    },
    ...
  ],
  "count": 6
}
```

---

### 4. Get Stock History

**Endpoint:** `GET /stocks/<symbol>?limit=30`

**Example:**
```bash
curl "http://localhost:5000/api/v1/stocks/TSLA?limit=30"
```

**Response:**
```json
{
  "symbol": "TSLA",
  "history": [
    {
      "price": 175.50,
      "log_return": -0.021,
      "volatility_7d": 0.042,
      "timestamp": "2026-04-27T16:00:00"
    },
    ...
  ],
  "count": 30
}
```

**Parameters:**
- `limit` (optional): Number of historical records (default: 30, max: 365)

---

### 5. Get Correlations by Category

**Endpoint:** `GET /correlations/<category>`

**Example:**
```bash
curl http://localhost:5000/api/v1/correlations/climate
```

**Response:**
```json
{
  "category": "climate",
  "correlations": [
    {
      "metric": "co2-emissions-ytd",
      "stock": "TSLA",
      "coefficient": -0.34,
      "p_value": 0.0156,
      "strength": "weak"
    },
    ...
  ],
  "count": 8,
  "note": "Correlations are observational only and do not imply causation"
}
```

---

### 6. Get Forecast Accuracy

**Endpoint:** `GET /accuracy?days=30&category=climate`

**Example:**
```bash
curl "http://localhost:5000/api/v1/accuracy?days=30&category=climate"
```

**Response:**
```json
{
  "period": "Last 30 days",
  "category": "climate",
  "statistics": {
    "mean_absolute_error_pct": 8.5,
    "total_forecasts": 210,
    "within_10pct": 73.4
  }
}
```

**Parameters:**
- `days` (optional): Days of history to analyze (default: 30)
- `category` (optional): Filter by category (default: all)

---

## Scheduler Configuration

### Stock Data Collection
- **Frequency**: Every 6 hours
- **Stocks**: 6 symbols (PFE, ABBV, LMT, NOC, TSLA, NEE)
- **Data**: Price, log returns, 7-day volatility

### Forecast Generation
- **Frequency**: Daily at 8:00 AM UTC
- **Horizon**: 7 days
- **Models**: Auto-selected based on data characteristics
- **Output**: Predictions with confidence scores saved to database

### Forecast Accuracy Update
- **Frequency**: Daily at 9:00 AM UTC
- **Process**: Compares past predictions with actual values
- **Purpose**: Track model performance over time

### Correlation Recalculation
- **Frequency**: Weekly on Sundays at 10:00 AM UTC
- **Window**: 90 days of historical data
- **Purpose**: Update stock-metric correlation coefficients

---

## Database Schema

### predictions
```sql
CREATE TABLE predictions (
    id INTEGER PRIMARY KEY,
    category TEXT,
    metric_name TEXT,
    forecast_date DATE,
    predicted_value REAL,
    confidence_low REAL,
    confidence_high REAL,
    model_used TEXT,
    confidence_score REAL,
    confidence_class TEXT,
    data_length_score REAL,
    volatility_score REAL,
    model_fit_score REAL,
    anomaly_frequency_score REAL,
    weights_version TEXT,
    created_at DATETIME
);
```

### stock_data
```sql
CREATE TABLE stock_data (
    id INTEGER PRIMARY KEY,
    symbol TEXT,
    company TEXT,
    price REAL,
    log_return REAL,
    volatility_7d REAL,
    currency TEXT,
    timestamp DATETIME
);
```

### correlations
```sql
CREATE TABLE correlations (
    id INTEGER PRIMARY KEY,
    metric_name TEXT,
    stock_symbol TEXT,
    correlation_coef REAL,
    p_value REAL,
    strength TEXT,
    last_calculated DATETIME
);
```

### forecast_accuracy
```sql
CREATE TABLE forecast_accuracy (
    id INTEGER PRIMARY KEY,
    category TEXT,
    metric_name TEXT,
    forecast_date DATE,
    predicted_value REAL,
    actual_value REAL,
    error_pct REAL,
    confidence_score REAL,
    model_used TEXT,
    created_at DATETIME
);
```

---

## Key Design Principles

### 1. Separation of Concerns
- **Forecasts** are based ONLY on metric history
- **Stock signals** provide context, NOT validation
- **Confidence scores** assess forecast quality independently

### 2. Scientific Rigor
- **Detrended volatility** for fair comparison across metrics
- **Walk-forward validation** for realistic accuracy estimates
- **IQR anomaly detection** for non-normal distributions
- **Model-specific fit metrics** (R², MAPE, MAE)

### 3. Transparency
- **Natural language interpretations** prevent false precision
- **Detailed explanations** of trend, volatility, model reasoning
- **Explicit disclaimers** about correlation vs causation

### 4. Truth-Quality Filtering
- **Confidence scoring** identifies unreliable forecasts
- **API filtering** allows querying only high-confidence predictions
- **Accuracy tracking** enables continuous improvement

---

## Limitations

### What This System DOES
✓ Forecast metric values 1-7 days ahead
✓ Assess forecast quality with confidence scoring
✓ Provide stock market context signals
✓ Explain predictions with transparency
✓ Track accuracy over time

### What This System DOES NOT
✗ Predict black swan events (pandemics, wars, earthquakes)
✗ Forecast chaotic metrics reliably (UFO sightings, cyber threats)
✗ Outperform domain-specific expert models (NASA, WHO)
✗ Provide financial advice
✗ Guarantee accuracy for any specific forecast

### Honest Accuracy Expectations
- **HIGH confidence forecasts**: 70-85% within confidence interval
- **MODERATE confidence forecasts**: 50-70% within confidence interval
- **LOW confidence forecasts**: 30-50% within confidence interval
- **UNRELIABLE forecasts**: <30% within confidence interval

---

## Future Enhancements

### v2 Calibration (After 30 Days)
1. Collect forecast accuracy data
2. Run weight optimization using backtesting
3. Derive calibrated weights from actual performance
4. A/B test v1 vs v2 configurations
5. Deploy winning configuration

### Potential Additions
- Anomaly alerting system
- Multi-horizon forecasts (1-day, 3-day, 7-day, 30-day)
- Ensemble models combining multiple approaches
- Seasonal decomposition for cyclical metrics
- Bayesian credible intervals

---

## Testing

Run the comprehensive test suite:

```bash
python test_predictions.py
```

Tests include:
- Database schema validation
- Confidence scorer with detrended volatility
- Forecast engine with all models
- Explainer natural language generation
- Stock signal engine correlation calculation
- Full prediction generation workflow
- API endpoint availability

---

## Examples

### Generate Prediction Programmatically

```python
from forecasting.prediction_generator import PredictionGenerator

generator = PredictionGenerator()

prediction = generator.generate_prediction(
    category='climate',
    metric_name='co2-emissions-ytd',
    horizon=7
)

print(f"Confidence: {prediction['confidence']['score']}")
print(f"Model: {prediction['forecast']['model']}")
```

### Calculate Custom Forecast

```python
from forecasting.engine import ForecastEngine

engine = ForecastEngine()

# Your historical data
values = [100, 102, 105, 108, 110, 115, 120]

# Generate 7-day forecast
result = engine.forecast(values, horizon=7)

for date, value in zip(result.dates, result.values):
    print(f"{date}: {value:.2f}")
```

### Check Forecast Quality

```python
from forecasting.confidence import ConfidenceScorer

scorer = ConfidenceScorer()

def my_model(data):
    return sum(data[-7:]) / 7

confidence = scorer.calculate(
    metric_name='my_metric',
    model_type='simple_moving_average',
    history=values,
    model_func=my_model,
    forecast_horizon=7
)

print(f"Quality: {confidence.classification}")
print(f"Interpretation: {confidence.interpretation}")
```

---

## Support

For issues or questions:
- GitHub: https://github.com/anthropics/doomsday_api/issues
- Documentation: /Documentation folder
- Test suite: `python test_predictions.py`

---

**Last Updated:** 2026-04-27
**Version:** 1.0.0 (Prediction System)
