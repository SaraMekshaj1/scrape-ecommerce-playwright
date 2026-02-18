import config
import pandas as pd
from core.browser import BrowserManager
from utils.logger import setup_logger
from utils.file_handler import save_to_csv
from scraper.ecommerce_scraper import EcommerceScraper

def main():
    logger = setup_logger()
    logger.info("Scraping started")

    browser_manager = BrowserManager(
        headless=config.HEADLESS,
        logger=logger
    )

    try:
        browser, page = browser_manager.start()

        scraper = EcommerceScraper(
            browser,
            page,
            config.WAIT_TIME_MS,
            logger
        )

        data = scraper.scrape_eproducts(config.BASE_URL)
        df = pd.DataFrame(data)
        print(df)
        save_to_csv(data, config.OUTPUT_FILE, logger)

        logger.info(f"Finished scraping {len(data)} products.")

    finally:
        browser_manager.close()

if __name__ == "__main__":
    main()








