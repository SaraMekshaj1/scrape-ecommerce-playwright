from typing import List, Dict
from playwright.sync_api import Page
from utils.retry import retry

class EcommerceScraper:
    def __init__(self, browser, page: Page, wait_time: int, logger):
        self.browser = browser
        self.page = page
        self.wait_time = wait_time
        self.logger = logger

    def scrape_eproducts(self, url: str) -> List[Dict]:
        data = []

        self.logger.info(f"Opening URL: {url}")
        retry(lambda: self.page.goto(url), logger=self.logger)

        # ONE context + ONE product page (reused)
        product_context = self.browser.new_context()
        product_page = product_context.new_page()

        try:
            while True:
                self.page.wait_for_selector("li[data-products='item']", timeout=5000)
                products = self.page.query_selector_all("li[data-products='item']")

                self.logger.info(f"Found {len(products)} products")

                for product in products:
                    try:
                        name = product.query_selector("h2.product-name")
                        product_name = name.text_content().strip() if name else None

                        pid = product.query_selector("a[data-product_id]")
                        product_id = pid.get_attribute("data-product_id") if pid else None

                        price_tag = product.query_selector(".woocommerce-Price-amount bdi")
                        price = price_tag.text_content().replace("$", "").strip() if price_tag else None

                        currency_tag = product.query_selector(".woocommerce-Price-currencySymbol")
                        currency_symbol = currency_tag.text_content().strip() if currency_tag else None

                        currency_map = {"$": "USD", "€": "EUR", "£": "GBP"}
                        currency_code = currency_map.get(currency_symbol)

                        img = product.query_selector("img")
                        img_url = img.get_attribute("src") if img else None

                        link = product.query_selector("a.woocommerce-loop-product__link")
                        product_url = link.get_attribute("href") if link else None

                        if not product_url:
                            continue

                        # FAST navigation
                        product_page.goto(product_url, wait_until="domcontentloaded")
                        product_page.wait_for_selector("span.sku", timeout=3000)

                        category = product_page.text_content(".posted_in a")
                        short_desc = product_page.text_content(
                            "div.woocommerce-product-details__short-description"
                        )
                        sku = product_page.text_content("span.sku")

                        description = None
                        features = []
                
                        paragraphs = []
                        desc_container = product_page.query_selector("#tab-description")
                        if desc_container:
                             paragraphs = desc_container.query_selector_all("p")

                        if paragraphs:
                             description = paragraphs[0].text_content().strip()
                        if len(paragraphs) > 1:
                             raw = paragraphs[1].inner_text()
                             features = [
                                  x.strip("• ").strip()
                                  for x in raw.split("\n")
                                  if x.strip()
                                ]
                             # If product uses <ul><li>
                        lis = desc_container.query_selector_all("ul li")
                        if lis:
                            features = [li.text_content().strip() for li in lis]

                        size = None
                        color = None

                        rows = product_page.query_selector_all(
                            "#tab-additional_information tr"
                        )

                        for row in rows:
                             th = row.query_selector("th")
                             td = row.query_selector("td")

                             if th and td:
                                  key = th.text_content().strip().lower()
                                  value = td.text_content().strip()

                                  if "size" in key:
                                       size = value
                                  if "color" in key:
                                      color = value

                       
                        data.append({
                            "product_name": product_name,
                            "product_id": product_id,
                            "price": price,
                            "category": category.strip() if category else None,
                            "currency_symbol": currency_symbol,
                            "currency_code": currency_code,
                            "product_url": product_url,
                            "image_url": img_url,
                            "short_description": short_desc.strip() if short_desc else None,
                            "SKU": sku.strip() if sku else None,
                            "description": description,
                            "features": features,
                            "size": size, 
                            "color": color
                        })

                    except Exception as e:
                        self.logger.warning(f"Skipping product: {e}")

                next_btn = self.page.query_selector("a.next")
                if not next_btn:
                    break

                with self.page.expect_navigation():
                    next_btn.click()

        finally:
            product_page.close()
            product_context.close()

        return data
