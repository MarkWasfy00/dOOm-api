"""NewsFeeds category scrapers (JSON-based)"""
from scrapers.base import JSONScraper


class NewsFeedScraper(JSONScraper):
    """Base class for Inoreader news feeds"""

    def __init__(self, name: str, tag: str, metric_name: str, num_titles: int = 10):
        url = f"https://www.inoreader.com/stream/user/1005075558/tag/{tag}/view/json"
        super().__init__(
            name=name,
            url=url,
            category='news',
            metric_name=metric_name,
            reliability_score=3
        )
        self.num_titles = num_titles

    def parse(self, json_data):
        try:
            if 'items' in json_data:
                titles = []
                for i in range(min(self.num_titles, len(json_data['items']))):
                    title = json_data['items'][i].get('title', '')
                    titles.append(title)

                titles_text = '\n\n'.join(titles)
                return {
                    'value': len(titles),
                    'value_text': titles_text,
                    'unit': 'articles',
                    'metadata': {'count': len(titles)}
                }
        except Exception as e:
            self.logger.error(f"Parse error: {e}")
        return None


# Create news feed scrapers for each category
nds_feed = NewsFeedScraper(
    name='news_natural_disasters',
    tag="ND's",
    metric_name='news-natural-disasters'
)

climate_feed = NewsFeedScraper(
    name='news_climate',
    tag='Climate',
    metric_name='news-climate'
)

disease_feed = NewsFeedScraper(
    name='news_infectious_disease',
    tag='Infectios%20Disease%20Feed',
    metric_name='news-infectious-disease'
)

catastrophe_feed = NewsFeedScraper(
    name='news_catastrophe',
    tag='Catastrophe',
    metric_name='news-catastrophe'
)

population_feed = NewsFeedScraper(
    name='news_population',
    tag='Population',
    metric_name='news-population'
)

resources_feed = NewsFeedScraper(
    name='news_resources',
    tag='Resourcs',
    metric_name='news-resources'
)

ALL_NEWS_SCRAPERS = [
    nds_feed,
    climate_feed,
    disease_feed,
    catastrophe_feed,
    population_feed,
    resources_feed
]
