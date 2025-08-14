import asyncio
from urllib.parse import quote
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode, CrawlResult

async def crawl_google(query: str) -> str:
    url = f"https://www.google.com/search?q={quote(query)}&start=0&num=10"
    
    browser_config = BrowserConfig(headless=True, verbose=True)
    crawler = AsyncWebCrawler(config=browser_config)

    await crawler.start()
    try:
        crawl_config = CrawlerRunConfig(
            cache_mode=CacheMode.BYPASS,
            keep_attrs=["id", "class"],
            keep_data_attributes=True,
            delay_before_return_html=2,
        )

        result: CrawlResult = await crawler.arun(url=url, config=crawl_config)

        if result.success:
            return result.html
        else:
            raise Exception("❌ Crawl failed")
    finally:
        await crawler.close()


# Example usage
if __name__ == "__main__":
    query = "dr sarita rao cardiologist"  # 🔁 Change this to any query
    html = asyncio.run(crawl_google(query))
    print(html[:3000])  # ⬅️ Print first 3000 chars of HTML
