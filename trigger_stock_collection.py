"""
Manual trigger for stock data collection (for testing)
"""

from scrapers.stocks import get_all_stock_scrapers

def trigger_stock_collection():
    """Manually trigger stock data collection"""

    print("Triggering Stock Data Collection...")
    print("=" * 60)

    stock_scrapers = get_all_stock_scrapers()

    for scraper in stock_scrapers:
        print(f"\nFetching {scraper.symbol}...")
        try:
            success = scraper.run()
            if success:
                print(f"  [SUCCESS] {scraper.symbol} data collected")
            else:
                print(f"  [FAILED] {scraper.symbol} collection failed")
        except Exception as e:
            print(f"  [ERROR] {scraper.symbol}: {e}")

    print("\n" + "=" * 60)
    print("Stock Data Collection Complete!")
    print("\nVerifying database entries...")

    from database import db
    stocks = db.get_latest_stock_prices()

    if stocks:
        print(f"\nFound {len(stocks)} stock entries in database:")
        for stock in stocks:
            print(f"  - {stock['symbol']}: ${stock['price']:.2f} (return: {stock['log_return']:.4f})")
    else:
        print("\nNo stock data found in database")


if __name__ == "__main__":
    trigger_stock_collection()
