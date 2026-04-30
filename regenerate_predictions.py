"""Regenerate all predictions with data_points_count"""
import logging
from forecasting.prediction_generator import PredictionGenerator
from database import db

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def regenerate_all_predictions():
    """Delete old predictions and regenerate with data_points_count"""

    # Clear old predictions
    logger.info("Clearing old predictions...")
    with db.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('DELETE FROM predictions')
        conn.commit()
    logger.info("Old predictions cleared")

    # Generate new predictions
    logger.info("Generating new predictions with data_points_count...")
    prediction_generator = PredictionGenerator()
    results = prediction_generator.generate_all_predictions(horizon=7)

    total = sum(len(preds) for preds in results.values())
    logger.info(f"✓ Generated {total} predictions across {len(results)} categories")

    # Show sample to verify
    logger.info("\nSample predictions:")
    for category, predictions in list(results.items())[:2]:
        logger.info(f"\n{category}:")
        for pred in predictions[:2]:
            logger.info(f"  - {pred}")

if __name__ == '__main__':
    logger.info("Starting prediction regeneration...")
    regenerate_all_predictions()
    logger.info("Done! Restart the server to see updated predictions.")
