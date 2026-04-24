import asyncio
from playwright.async_api import async_playwright
import html2text
from config.settings import CRAWL_DELAY
from utils.logger import logger

class WebScraper:
    def __init__(self):
        """
        Initialize the web scraping tool to render dynamic web pages and convert them into clean Markdown text.
        """
        self.h = html2text.HTML2Text()
        self.h.ignore_links = False
        self.h.ignore_images = False

    async def fetch_page(self, url: str) -> dict:
        """
        Asynchronously retrieve webpage content for use by the Agent.
        """
        logger.info(f"[Navigator] Starting fetch for URL: {url}")
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                context = await browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                )
                page = await context.new_page()
                
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                await asyncio.sleep(CRAWL_DELAY)
                
                html_content = await page.content()
                markdown_content = self.h.handle(html_content)
                
                # Extract the original link
                hrefs = await page.evaluate("""() => {
                    return Array.from(document.querySelectorAll('a')).map(a => a.href);
                }""")
                
                await browser.close()
                logger.info(f"[Navigator] Successfully fetched URL: {url}")
                
                ordered_unique_links = list(dict.fromkeys(hrefs))
                
                return {
                    "url": url,
                    "markdown": markdown_content,
                    "raw_links": ordered_unique_links
                }
        
        except Exception as e:
            logger.error(f"[Navigator] Error fetching {url}: {str(e)}")
            return {"url": url, "markdown": "", "raw_links": []}

scraper = WebScraper()