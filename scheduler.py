"""APScheduler configuration for all data collection tasks"""
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from datetime import datetime, timedelta
import logging
import threading

# Import all scrapers and calculators
from calculators.countdowns import run_all_countdowns
from calculators.ytd_counters import run_all_ytd_counters

from scrapers.catastrophe import ALL_CATASTROPHE_SCRAPERS
from scrapers.climate import ALL_CLIMATE_SCRAPERS
from scrapers.consensus import ALL_CONSENSUS_SCRAPERS
from scrapers.disease import ALL_DISEASE_SCRAPERS
from scrapers.natural_disasters import ALL_NATURAL_DISASTER_SCRAPERS
from scrapers.population import ALL_POPULATION_SCRAPERS
from scrapers.resources import ALL_RESOURCE_SCRAPERS, ALL_PLAYWRIGHT_NDS
from scrapers.newsfeeds import ALL_NEWS_SCRAPERS
from scrapers.stocks import get_all_stock_scrapers

# Prediction system
from forecasting.prediction_generator import PredictionGenerator
from forecasting.signals import StockSignalEngine
from database import db

import config

logging.basicConfig(level=config.LOG_LEVEL, format=config.LOG_FORMAT)
logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()


def run_scraper(scraper):
    """Wrapper to run a scraper and log result"""
    try:
        success = scraper.run()
        if success:
            logger.info(f"✓ {scraper.name} completed successfully")
        else:
            logger.warning(f"✗ {scraper.name} failed")
    except Exception as e:
        logger.error(f"✗ {scraper.name} error: {e}")


def run_prediction_generation(prediction_generator):
    """Run prediction generation for all metrics"""
    try:
        logger.info("Starting daily prediction generation...")
        results = prediction_generator.generate_all_predictions(horizon=7)

        total = sum(len(preds) for preds in results.values())
        logger.info(f"✓ Generated {total} predictions across {len(results)} categories")

    except Exception as e:
        logger.error(f"✗ Prediction generation error: {e}")


def run_correlation_update(signal_engine):
    """Update stock-metric correlations"""
    try:
        logger.info("Starting weekly correlation update...")
        correlations = signal_engine.calculate_all_correlations(days_back=90)

        # Save to database
        for corr in correlations:
            db.save_correlation(
                metric_name=corr['metric'],
                stock_symbol=corr['stock'],
                correlation_coef=corr['correlation'],
                p_value=corr['p_value'],
                strength=corr['strength']
            )

        logger.info(f"✓ Updated {len(correlations)} stock-metric correlations")

    except Exception as e:
        logger.error(f"✗ Correlation update error: {e}")


def setup_scheduler():
    """Configure all scheduled tasks"""

    # Calculators - run every minute (very fast, high reliability)
    scheduler.add_job(
        run_all_countdowns,
        trigger=IntervalTrigger(minutes=1),
        id='countdowns',
        name='Countdown Calculators',
        replace_existing=True
    )

    scheduler.add_job(
        run_all_ytd_counters,
        trigger=IntervalTrigger(minutes=1),
        id='ytd_counters',
        name='YTD Counters',
        replace_existing=True
    )

    # Catastrophe scrapers
    # Cyber threat - every 6 minutes
    scheduler.add_job(
        lambda: run_scraper(ALL_CATASTROPHE_SCRAPERS[0]),
        trigger=IntervalTrigger(minutes=6),
        id='cyber_threat',
        name='Cyber Threat Level'
    )

    # UFO sightings - every 24 hours
    scheduler.add_job(
        lambda: run_scraper(ALL_CATASTROPHE_SCRAPERS[1]),
        trigger=IntervalTrigger(hours=24),
        id='ufo_current',
        name='UFO Sightings Current'
    )

    scheduler.add_job(
        lambda: run_scraper(ALL_CATASTROPHE_SCRAPERS[2]),
        trigger=IntervalTrigger(hours=24),
        id='ufo_last',
        name='UFO Sightings Last Month'
    )

    # Solar flares - every hour
    scheduler.add_job(
        lambda: run_scraper(ALL_CATASTROPHE_SCRAPERS[3]),
        trigger=IntervalTrigger(hours=1),
        id='solar_flares',
        name='Solar Flares'
    )

    # Conflict deaths - weekly (Mondays at 8 AM UTC, updated from GPI reports)
    scheduler.add_job(
        lambda: run_scraper(ALL_CATASTROPHE_SCRAPERS[4]),
        trigger='cron',
        day_of_week='mon',
        hour=8,
        minute=0,
        id='conflict_deaths',
        name='Conflict Deaths'
    )

    # Countries in conflict - weekly (Mondays at 8 AM UTC)
    scheduler.add_job(
        lambda: run_scraper(ALL_CATASTROPHE_SCRAPERS[5]),
        trigger='cron',
        day_of_week='mon',
        hour=8,
        minute=0,
        id='countries_conflict',
        name='Countries in Conflict'
    )

    # Climate scrapers
    # NASA temperature - every 30 minutes
    scheduler.add_job(
        lambda: run_scraper(ALL_CLIMATE_SCRAPERS[0]),
        trigger=IntervalTrigger(minutes=30),
        id='nasa_temp',
        name='NASA Temperature'
    )

    # Sea surface temperature - every 24 hours
    scheduler.add_job(
        lambda: run_scraper(ALL_CLIMATE_SCRAPERS[1]),
        trigger=IntervalTrigger(hours=24),
        id='sea_temp',
        name='Sea Surface Temperature'
    )

    # Wildfire data - weekly (Mondays at 6 AM UTC, annual data updates slowly)
    scheduler.add_job(
        lambda: run_scraper(ALL_CLIMATE_SCRAPERS[2]),
        trigger='cron',
        day_of_week='mon',
        hour=6,
        minute=0,
        id='wildfire_data',
        name='Wildfire Data'
    )

    # Hottest temperature record - monthly (first of month, static data)
    scheduler.add_job(
        lambda: run_scraper(ALL_CLIMATE_SCRAPERS[3]),
        trigger='cron',
        day=1,
        hour=0,
        minute=0,
        id='hottest_temp',
        name='Hottest Temperature Record'
    )

    # Consensus
    # Doomsday clock - every 6 minutes
    scheduler.add_job(
        lambda: run_scraper(ALL_CONSENSUS_SCRAPERS[0]),
        trigger=IntervalTrigger(minutes=6),
        id='doomsday_clock',
        name='Doomsday Clock'
    )

    # Disease
    # COVID deaths - every hour
    scheduler.add_job(
        lambda: run_scraper(ALL_DISEASE_SCRAPERS[0]),
        trigger=IntervalTrigger(hours=1),
        id='covid_deaths',
        name='COVID Deaths'
    )

    # Pesticides usage - every 24 hours
    scheduler.add_job(
        lambda: run_scraper(ALL_DISEASE_SCRAPERS[1]),
        trigger=IntervalTrigger(hours=24),
        id='pesticides',
        name='Pesticides Usage'
    )

    # General deaths - every 6 hours
    scheduler.add_job(
        lambda: run_scraper(ALL_DISEASE_SCRAPERS[2]),
        trigger=IntervalTrigger(hours=6),
        id='general_deaths',
        name='General Deaths'
    )

    # Natural Disasters - all every 6 minutes
    nds_names = ['earthquakes', 'tsunami', 'cyclone_north', 'cyclone_south', 'taupo', 'campi_flegrei']
    for i, scraper in enumerate(ALL_NATURAL_DISASTER_SCRAPERS):
        scheduler.add_job(
            lambda s=scraper: run_scraper(s),
            trigger=IntervalTrigger(minutes=6),
            id=nds_names[i],
            name=f'NDS: {nds_names[i]}'
        )

    # Population (Playwright) - every 2 hours (slower due to browser)
    pop_names = ['urbanized_pop', 'infertile_men']
    for i, scraper in enumerate(ALL_POPULATION_SCRAPERS):
        scheduler.add_job(
            lambda s=scraper: run_scraper(s),
            trigger=IntervalTrigger(hours=2),
            id=pop_names[i],
            name=f'Population: {pop_names[i]}'
        )

    # Resources (Playwright) - every 2 hours
    scheduler.add_job(
        lambda: run_scraper(ALL_RESOURCE_SCRAPERS[0]),
        trigger=IntervalTrigger(hours=2),
        id='deforestation',
        name='Deforestation'
    )

    # Yellowstone volcano - every 6 minutes
    scheduler.add_job(
        lambda: run_scraper(ALL_PLAYWRIGHT_NDS[0]),
        trigger=IntervalTrigger(minutes=6),
        id='yellowstone',
        name='Yellowstone Alert'
    )

    # News feeds - every 6 minutes
    news_names = ['news_nds', 'news_climate', 'news_disease', 'news_catastrophe', 'news_pop', 'news_resources']
    for i, scraper in enumerate(ALL_NEWS_SCRAPERS):
        scheduler.add_job(
            lambda s=scraper: run_scraper(s),
            trigger=IntervalTrigger(minutes=6),
            id=news_names[i],
            name=f'News: {news_names[i]}'
        )

    # ===== PREDICTION SYSTEM =====

    # Stock data collection - every 6 hours
    stock_scrapers = get_all_stock_scrapers()
    for scraper in stock_scrapers:
        scheduler.add_job(
            lambda s=scraper: run_scraper(s),
            trigger=IntervalTrigger(hours=6),
            id=f'stock_{scraper.symbol}',
            name=f'Stock: {scraper.symbol}'
        )

    # Forecast generation - daily at 8 AM UTC
    prediction_generator = PredictionGenerator()

    scheduler.add_job(
        lambda: run_prediction_generation(prediction_generator),
        trigger='cron',
        hour=8,
        minute=0,
        id='generate_predictions',
        name='Generate All Predictions',
        replace_existing=True
    )

    # Forecast accuracy update - daily at 9 AM UTC (after predictions)
    scheduler.add_job(
        lambda: prediction_generator.update_forecast_accuracy(),
        trigger='cron',
        hour=9,
        minute=0,
        id='update_accuracy',
        name='Update Forecast Accuracy',
        replace_existing=True
    )

    # Correlation recalculation - weekly on Sundays at 10 AM UTC
    signal_engine = StockSignalEngine(database=db)

    scheduler.add_job(
        lambda: run_correlation_update(signal_engine),
        trigger='cron',
        day_of_week='sun',
        hour=10,
        minute=0,
        id='update_correlations',
        name='Update Stock Correlations',
        replace_existing=True
    )

    logger.info("Scheduler configured with all tasks (including prediction system)")


def start_scheduler():
    """Start the background scheduler (jobs already configured at import time)"""
    scheduler.start()
    logger.info("Scheduler started")

    # Schedule one-time startup jobs using threading timers (avoids timezone issues)
    def run_startup_jobs():
        """Run all startup jobs in sequence"""
        import time

        # Stock collection (immediate)
        logger.info("Running startup stock collection...")
        stock_scrapers = get_all_stock_scrapers()
        for scraper in stock_scrapers:
            run_scraper(scraper)

        # Wait before predictions
        time.sleep(5)

        # Prediction generation
        logger.info("Running startup prediction generation...")
        from forecasting.prediction_generator import PredictionGenerator
        prediction_generator = PredictionGenerator()
        run_prediction_generation(prediction_generator)

        # Wait before correlations
        time.sleep(5)

        # Correlation updates
        logger.info("Running startup correlation updates...")
        from forecasting.signals import StockSignalEngine
        signal_engine = StockSignalEngine(database=db)
        run_correlation_update(signal_engine)

        logger.info("All startup jobs completed!")

    # Start startup jobs in background thread after 5 seconds
    threading.Timer(5.0, run_startup_jobs).start()
    logger.info("Startup jobs will begin in 5 seconds")

    # Run all tasks once immediately on startup
    logger.info("Running initial data collection...")
    run_all_countdowns()
    run_all_ytd_counters()

    # Run a few key scrapers on startup
    for scraper in ALL_CATASTROPHE_SCRAPERS[:1]:  # Just cyber threat
        run_scraper(scraper)

    logger.info("Initial data collection complete")


def stop_scheduler():
    """Stop the scheduler"""
    scheduler.shutdown()
    logger.info("Scheduler stopped")


# Configure scheduler jobs at module import time
# This ensures jobs are visible even when scheduler is not started (for testing)
setup_scheduler()


if __name__ == '__main__':
    # Test scheduler
    scheduler.start()
    logger.info("Scheduler started")

    # Run initial data collection
    logger.info("Running initial data collection...")
    run_all_countdowns()
    run_all_ytd_counters()
    for scraper in ALL_CATASTROPHE_SCRAPERS[:1]:
        run_scraper(scraper)
    logger.info("Initial data collection complete")

    try:
        import time
        while True:
            time.sleep(1)
    except (KeyboardInterrupt, SystemExit):
        stop_scheduler()
