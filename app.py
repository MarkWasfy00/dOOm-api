"""Flask API for Doomsday Tracker"""
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import json
from datetime import datetime
import config
from database import db
from forecasting.prediction_generator import PredictionGenerator
from forecasting.signals import StockSignalEngine
from forecasting.threshold_calculator import ThresholdCalculator

app = Flask(__name__)
CORS(app)

# Simple in-memory cache
cache = {}
CACHE_TTL = config.CACHE_TTL

# Initialize prediction components
prediction_generator = PredictionGenerator()
signal_engine = StockSignalEngine(database=db)
threshold_calculator = ThresholdCalculator(database=db)


def get_from_cache(key):
    """Get value from cache if not expired"""
    if key in cache:
        value, timestamp = cache[key]
        if (datetime.now().timestamp() - timestamp) < CACHE_TTL:
            return value
    return None


def set_cache(key, value):
    """Set value in cache with timestamp"""
    cache[key] = (value, datetime.now().timestamp())


def format_metric_response(metric):
    """Format a metric for API response"""
    if not metric:
        return None

    # Parse metadata if it's a JSON string
    metadata = metric.get('metadata')
    if metadata and isinstance(metadata, str):
        try:
            metadata = json.loads(metadata)
        except json.JSONDecodeError:
            metadata = {}

    return {
        'category': metric['category'],
        'metric': metric['metric_name'],
        'value': metric.get('value'),
        'value_text': metric.get('value_text'),
        'unit': metric.get('unit'),
        'timestamp': metric.get('timestamp'),
        'source': {
            'url': metric.get('source_url'),
            'type': metric.get('source_type'),
            'reliability': metric.get('reliability_score')
        },
        'metadata': metadata
    }


@app.route(f'{config.API_PREFIX}/health', methods=['GET'])
def health_check():
    """API health check and source monitoring"""
    cache_key = 'health'
    cached = get_from_cache(cache_key)
    if cached:
        return jsonify(cached)

    sources = db.get_source_health()

    health_data = {
        'api_status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'sources': []
    }

    for source in sources:
        status = 'healthy' if source.get('failure_count', 0) < 3 else 'degraded'
        health_data['sources'].append({
            'name': source.get('source_name'),
            'status': status,
            'last_success': source.get('last_success'),
            'last_failure': source.get('last_failure'),
            'failure_count': source.get('failure_count', 0),
            'error': source.get('error_message')
        })

    set_cache(cache_key, health_data)
    return jsonify(health_data)


@app.route(f'{config.API_PREFIX}/summary', methods=['GET'])
def get_summary():
    """Get all current metrics grouped by category"""
    cache_key = 'summary'
    cached = get_from_cache(cache_key)
    if cached:
        return jsonify(cached)

    all_metrics = db.get_all_metrics()
    summary = {}

    for metric in all_metrics:
        category = metric['category']
        if category not in summary:
            summary[category] = []

        summary[category].append({
            'metric': metric['metric_name'],
            'value': metric.get('value'),
            'value_text': metric.get('value_text'),
            'unit': metric.get('unit'),
            'timestamp': metric.get('timestamp')
        })

    # Calculate total metrics
    total_metrics = sum(len(metrics) for metrics in summary.values())

    response = {
        'timestamp': datetime.now().isoformat(),
        'total_metrics': total_metrics,
        'categories': summary
    }

    set_cache(cache_key, response)
    return jsonify(response)


@app.route(f'{config.API_PREFIX}/<category>/<metric_name>', methods=['GET'])
def get_metric(category, metric_name):
    """Get a specific metric"""
    cache_key = f"{category}:{metric_name}"
    cached = get_from_cache(cache_key)
    if cached:
        return jsonify(cached)

    metric = db.get_metric(category, metric_name)

    if not metric:
        return jsonify({'error': 'Metric not found'}), 404

    response = format_metric_response(metric)
    set_cache(cache_key, response)
    return jsonify(response)


@app.route(f'{config.API_PREFIX}/<category>', methods=['GET'])
def get_category(category):
    """Get all metrics for a category"""
    cache_key = f"category:{category}"
    cached = get_from_cache(cache_key)
    if cached:
        return jsonify(cached)

    metrics = db.get_metrics_by_category(category)

    if not metrics:
        return jsonify({'error': 'Category not found'}), 404

    response = {
        'category': category,
        'timestamp': datetime.now().isoformat(),
        'metrics': [format_metric_response(m) for m in metrics]
    }

    set_cache(cache_key, response)
    return jsonify(response)


@app.route(f'{config.API_PREFIX}/<category>/<metric_name>/history', methods=['GET'])
def get_metric_history(category, metric_name):
    """Get historical values for a metric"""
    limit = request.args.get('limit', 100, type=int)
    limit = min(limit, 1000)  # Cap at 1000

    history = db.get_metric_history(category, metric_name, limit)

    if not history:
        return jsonify({'error': 'No history found'}), 404

    response = {
        'category': category,
        'metric': metric_name,
        'count': len(history),
        'history': [
            {
                'value': h.get('value'),
                'value_text': h.get('value_text'),
                'timestamp': h.get('timestamp')
            }
            for h in history
        ]
    }

    return jsonify(response)


@app.route('/', methods=['GET'])
def index():
    """Serve the dashboard UI"""
    return send_from_directory('static', 'index.html')


@app.route('/api-docs', methods=['GET'])
def api_docs():
    """API documentation"""
    return jsonify({
        'name': 'Doomsday Tracker API',
        'version': config.API_VERSION,
        'endpoints': {
            'health': f'{config.API_PREFIX}/health',
            'summary': f'{config.API_PREFIX}/summary',
            'category': f'{config.API_PREFIX}/<category>',
            'metric': f'{config.API_PREFIX}/<category>/<metric_name>',
            'history': f'{config.API_PREFIX}/<category>/<metric_name>/history?limit=100',
            'predictions': f'{config.API_PREFIX}/predictions/<category>/<metric_name>?days=7',
            'predictions_summary': f'{config.API_PREFIX}/predictions/summary?min_confidence=0.6',
            'stocks': f'{config.API_PREFIX}/stocks',
            'correlations': f'{config.API_PREFIX}/correlations/<metric_name>',
            'accuracy': f'{config.API_PREFIX}/accuracy'
        },
        'categories': [
            'catastrophe',
            'climate',
            'consensus',
            'disease',
            'natural_disasters',
            'population',
            'resources',
            'waste',
            'news'
        ],
        'prediction_features': {
            'forecasting': 'Time-series forecasting with confidence scoring',
            'stock_signals': 'Stock market correlation analysis',
            'models': ['SMA', 'Exponential Smoothing', 'Linear Regression', 'ARIMA']
        }
    })


# ===== PREDICTION ENDPOINTS =====

@app.route(f'{config.API_PREFIX}/predictions/<category>/<metric_name>', methods=['GET'])
def get_prediction(category, metric_name):
    """Get prediction for a specific metric"""
    cache_key = f'prediction:{category}:{metric_name}'
    cached = get_from_cache(cache_key)
    if cached:
        return jsonify(cached)

    try:
        days = request.args.get('days', 7, type=int)
        days = min(days, 30)  # Cap at 30 days

        # Try to get from database first
        predictions = db.get_predictions(category, metric_name, days=days)

        if predictions:
            # Format stored predictions
            current_metric = db.get_metric(category, metric_name)

            response = {
                'category': category,
                'metric': metric_name,
                'current': {
                    'value': current_metric.get('value') if current_metric else None,
                    'timestamp': current_metric.get('timestamp') if current_metric else None
                },
                'forecast': {
                    'model': predictions[0]['model_used'] if predictions else None,
                    'predictions': [
                        {
                            'date': pred['forecast_date'],
                            'value': pred['predicted_value'],
                            'range': [pred['confidence_low'], pred['confidence_high']]
                        }
                        for pred in predictions[:days]
                    ]
                },
                'confidence': {
                    'score': predictions[0]['confidence_score'] if predictions else 0,
                    'classification': predictions[0]['confidence_class'] if predictions else 'UNKNOWN',
                    'breakdown': {
                        'data_length': predictions[0]['data_length_score'] if predictions else 0,
                        'volatility_detrended': predictions[0]['volatility_score'] if predictions else 0,
                        'model_fit_validated': predictions[0]['model_fit_score'] if predictions else 0,
                        'anomaly_iqr': predictions[0]['anomaly_frequency_score'] if predictions else 0
                    }
                }
            }

            # Add stock context
            stock_context = signal_engine.get_metric_correlation(metric_name, category)
            response['context_signals'] = stock_context

            set_cache(cache_key, response)
            return jsonify(response)

        else:
            # Generate on-demand if not in database
            prediction = prediction_generator.generate_prediction(
                category=category,
                metric_name=metric_name,
                horizon=days
            )

            if prediction:
                set_cache(cache_key, prediction)
                return jsonify(prediction)
            else:
                return jsonify({
                    'error': 'Insufficient data for prediction',
                    'metric': metric_name
                }), 400

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route(f'{config.API_PREFIX}/predictions/summary', methods=['GET'])
def get_predictions_summary():
    """Get summary of all predictions"""
    cache_key = 'predictions:summary'
    cached = get_from_cache(cache_key)
    if cached:
        return jsonify(cached)

    try:
        min_confidence = request.args.get('min_confidence', 0.0, type=float)
        min_confidence = max(0.0, min(1.0, min_confidence))  # Clamp to [0, 1]

        predictions = db.get_all_predictions(min_confidence=min_confidence)

        # First pass: Group all predictions by category and metric
        predictions_grouped = {}
        for pred in predictions:
            cat = pred['category']
            metric_name = pred['metric_name']
            metric_key = f"{cat}:{metric_name}"

            if metric_key not in predictions_grouped:
                predictions_grouped[metric_key] = {
                    'category': cat,
                    'metric_name': metric_name,
                    'model': pred['model_used'],
                    'confidence_score': pred['confidence_score'],
                    'confidence_class': pred['confidence_class'],
                    'data_points_count': pred.get('data_points_count', 0),
                    'predictions': []
                }

            predictions_grouped[metric_key]['predictions'].append({
                'date': pred['forecast_date'],
                'value': pred['predicted_value'],
                'range': [pred.get('confidence_low'), pred.get('confidence_high')]
            })

        # Second pass: Build response with current values and thresholds
        by_category = {}
        for metric_key, pred_data in predictions_grouped.items():
            cat = pred_data['category']
            metric_name = pred_data['metric_name']

            # Get current value for this metric
            current_metric = db.get_metric(cat, metric_name)

            # Initialize category if needed
            if cat not in by_category:
                by_category[cat] = []

            # Create the metric object with the structure the frontend expects
            metric_obj = {
                'metric': metric_name,
                'current': {
                    'value': current_metric.get('value') if current_metric else None,
                    'timestamp': current_metric.get('timestamp') if current_metric else None
                },
                'forecast': {
                    'model': pred_data['model'],
                    'predictions': pred_data['predictions'],
                    'based_on_points': pred_data['data_points_count']
                },
                'confidence': {
                    'score': pred_data['confidence_score'],
                    'classification': pred_data['confidence_class']
                }
            }

            # Calculate time-to-threshold (worst case) - now with all predictions
            if current_metric and current_metric.get('value') is not None:
                threshold_result = threshold_calculator.calculate_days_to_threshold(
                    metric_name=metric_name,
                    current_value=current_metric.get('value'),
                    predictions=pred_data['predictions'],
                    use_worst_case=True
                )
                if threshold_result:
                    metric_obj['threshold'] = threshold_result

            by_category[cat].append(metric_obj)

        response = {
            'filter': {
                'min_confidence': min_confidence
            },
            'total_predictions': len(predictions_grouped),
            'categories': len(by_category),
            'predictions_by_category': by_category
        }

        set_cache(cache_key, response)
        return jsonify(response)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ===== STOCK ENDPOINTS =====

@app.route(f'{config.API_PREFIX}/stocks', methods=['GET'])
def get_stocks():
    """Get latest stock data"""
    cache_key = 'stocks:latest'
    cached = get_from_cache(cache_key)
    if cached:
        return jsonify(cached)

    try:
        stocks = db.get_latest_stock_prices()

        response = {
            'stocks': [
                {
                    'symbol': stock['symbol'],
                    'company': stock['company'],
                    'price': stock['price'],
                    'log_return': stock['log_return'],
                    'return_pct': round(stock['log_return'] * 100, 2),
                    'volatility_7d': stock['volatility_7d'],
                    'currency': stock['currency'],
                    'timestamp': stock['timestamp']
                }
                for stock in stocks
            ],
            'count': len(stocks)
        }

        set_cache(cache_key, response)
        return jsonify(response)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route(f'{config.API_PREFIX}/stocks/<symbol>', methods=['GET'])
def get_stock_history(symbol):
    """Get stock history for a symbol"""
    try:
        limit = request.args.get('limit', 30, type=int)
        limit = min(limit, 365)

        history = db.get_stock_data(symbol=symbol.upper(), limit=limit)

        if not history:
            return jsonify({'error': f'No data for symbol {symbol}'}), 404

        response = {
            'symbol': symbol.upper(),
            'history': [
                {
                    'price': h['price'],
                    'log_return': h['log_return'],
                    'volatility_7d': h['volatility_7d'],
                    'timestamp': h['timestamp']
                }
                for h in history
            ],
            'count': len(history)
        }

        return jsonify(response)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ===== CORRELATION ENDPOINTS =====

@app.route(f'{config.API_PREFIX}/correlations/<category>', methods=['GET'])
def get_category_correlations(category):
    """Get all correlations for a category"""
    try:
        # Get all metrics in this category
        metrics = db.get_metrics_by_category(category)
        metric_names = [m['metric_name'] for m in metrics]

        # Get correlations
        all_correlations = db.get_correlations()

        # Filter to this category's metrics
        category_corr = [
            {
                'metric': c['metric_name'],
                'stock': c['stock_symbol'],
                'coefficient': c['correlation_coef'],
                'p_value': c['p_value'],
                'strength': c['strength']
            }
            for c in all_correlations
            if c['metric_name'] in metric_names
        ]

        response = {
            'category': category,
            'correlations': category_corr,
            'count': len(category_corr),
            'note': 'Correlations are observational only and do not imply causation'
        }

        return jsonify(response)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ===== ACCURACY ENDPOINTS =====

@app.route(f'{config.API_PREFIX}/accuracy', methods=['GET'])
def get_accuracy():
    """Get forecast accuracy statistics"""
    cache_key = 'accuracy:stats'
    cached = get_from_cache(cache_key)
    if cached:
        return jsonify(cached)

    try:
        days_back = request.args.get('days', 30, type=int)
        category = request.args.get('category', None, type=str)

        stats = db.get_accuracy_stats(category=category, days_back=days_back)

        response = {
            'period': f'Last {days_back} days',
            'category': category if category else 'all',
            'statistics': stats
        }

        set_cache(cache_key, response)
        return jsonify(response)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
