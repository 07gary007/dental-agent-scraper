import logging
from utils.scraper import scraper

logger = logging.getLogger('dental_scraper')

class NavigatorAgent:
    """
    Navigator Agent: Responsible for navigating to the target page and extracting the original DOM elements and plain text
    """
    def __init__(self):
        self.scraper = scraper

    async def navigate_and_fetch(self, url: str) -> dict:
        
        logger.info(f"[Navigator Agent] Executing navigation to: {url}")
        
        # Call the underlying web crawler to obtain content
        page_data = await self.scraper.fetch_page(url)
        
        return {
            "markdown_content": page_data["markdown"],
            "raw_links": page_data["raw_links"],
            "error": None if page_data["markdown"] else "Failed to fetch content or timed out"
        }

# Instantiate a singleton for workflow calls
navigator_agent = NavigatorAgent()