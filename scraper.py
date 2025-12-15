import re
import asyncio
import time
from playwright.async_api import async_playwright
from urllib.parse import urlparse

class ContactExtractor:
    def __init__(self):
        self.email_regex = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
        # Basic phone regex (US/International format-ish)
        # Matches: (123) 456-7890, 123-456-7890, +1 123 456 7890
        self.phone_regex = r"(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}" 
        self.ignore_ext = ['.png', '.jpg', '.jpeg', '.gif', '.svg', '.css', '.js', '.woff', '.woff2', '.mp4', '.mp3', '.pdf']
        self.social_domains = [
            "facebook.com", "instagram.com", "linkedin.com", "twitter.com", 
            "x.com", "youtube.com", "tiktok.com", "pinterest.com"
        ]

    async def extract_from_page(self, page, url):
        data = {
            "emails": set(),
            "phones": set(),
            "socials": set()
        }
        
        try:
            print(f"Deep scraping {url}...")
            try:
                await page.goto(url, timeout=15000, wait_until="domcontentloaded")
            except Exception as e:
                print(f"Failed to load {url}: {e}")
                return data

            try:
                content = await page.content()
            except Exception:
                return data

            # Extract Emails
            found_emails = set(re.findall(self.email_regex, content))
            for email in found_emails:
                if not any(email.lower().endswith(ext) for ext in self.ignore_ext):
                    data["emails"].add(email)
            
            # Extract Phones (Basic Text Scan)
            found_phones = set(re.findall(self.phone_regex, content))
            for phone in found_phones:
                # Basic cleanup
                if len(phone.strip()) > 7:
                    data["phones"].add(phone.strip())

            # Extract Socials (Link Scan)
            try:
                links = await page.query_selector_all("a")
                contact_href = None
                
                for link in links:
                    try:
                        href = await link.get_attribute("href")
                        if not href:
                            continue
                        
                        # Social Check
                        lower_href = href.lower()
                        for domain in self.social_domains:
                            if domain in lower_href and "share" not in lower_href: # Avoid share buttons
                                data["socials"].add(href)

                        # Contact Page Check
                        text_val = await link.inner_text()
                        text = text_val.lower() if text_val else ""
                        
                        if not contact_href and ("contact" in lower_href or "contact" in text):
                            if href.startswith("/"):
                                parsed = urlparse(url)
                                href = f"{parsed.scheme}://{parsed.netloc}{href}"
                            elif not href.startswith("http"):
                                continue
                            contact_href = href
                    except:
                        continue

                # Process Contact Page if no emails found
                if not data["emails"] and contact_href:
                    # print(f"  Checking contact page: {contact_href}")
                    try:
                        await page.goto(contact_href, timeout=10000, wait_until="domcontentloaded")
                        content = await page.content()
                        
                        new_emails = set(re.findall(self.email_regex, content))
                        for e in new_emails:
                            if not any(e.lower().endswith(ext) for ext in self.ignore_ext):
                                data["emails"].add(e)
                                
                        new_phones = set(re.findall(self.phone_regex, content))
                        for p in new_phones:
                             if len(p.strip()) > 7:
                                data["phones"].add(p.strip())

                    except:
                        pass
            except:
                pass

        except Exception as e:
            print(f"Error deep scraping {url}: {e}")
        
        return data

class GoogleMapsScraper:
    def __init__(self, headless=True):
        self.headless = headless
        self.contact_extractor = ContactExtractor()

    async def _scrape_single_business(self, context, url, location):
        """Scrapes a single business URL in a new page."""
        page = await context.new_page()
        # Initial Data
        data = {
            "Business Name": "N/A",
            "Phone": "N/A",
            "Website": "N/A",
            "Emails": "N/A",
            "Social Media": "N/A",
            "Address": location
        }
        
        try:
            await page.goto(url, timeout=30000, wait_until="domcontentloaded")
            
            # Name
            try:
                name_el = page.locator("h1").first
                data["Business Name"] = await name_el.inner_text(timeout=2000)
            except:
                pass
            
            if data["Business Name"] == "N/A":
                 await page.close()
                 return None

            # Maps Phone
            try:
                phone_btn = page.locator('button[data-tooltip="Copy phone number"]')
                if await phone_btn.count() > 0:
                    aria = await phone_btn.get_attribute("aria-label")
                    data["Phone"] = aria.replace("Copy phone number", "").strip().replace("Phone: ", "")
            except:
                pass
            
            # Website
            website_url = "N/A"
            try:
                 website_btn = page.locator('a[data-item-id="authority"]')
                 if await website_btn.count() > 0:
                     website_url = await website_btn.get_attribute("href")
                     data["Website"] = website_url
            except:
                pass

            # Deep Extraction (Emails, Socials, Site Phone)
            if website_url != "N/A":
                # Reuse page
                contact_data = await self.contact_extractor.extract_from_page(page, website_url)
                
                # Merge Emails
                if contact_data["emails"]:
                    data["Emails"] = ", ".join(list(contact_data["emails"]))
                
                # Merge Socials
                if contact_data["socials"]:
                    data["Social Media"] = ", ".join(list(contact_data["socials"]))
                
                # Merge Phone if Maps missing
                if data["Phone"] == "N/A" and contact_data["phones"]:
                    # Take first valid looking phone
                    data["Phone"] = list(contact_data["phones"])[0] 
            
            # print(f"Finished: {data['Business Name']}")
            
        except Exception as e:
            print(f"Error scraping {url}: {e}")
        finally:
            await page.close()
            
        return data

    async def scrape_async(self, keyword, location, max_results=5):
        results = []
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self.headless)
            context = await browser.new_context(
                 user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            
            # 1. Search & Collect Links
            page = await context.new_page()
            search_query = f"{keyword} in {location}"
            print(f"Searching for: {search_query}")
            
            try:
                await page.goto(f"https://www.google.com/maps/search/{search_query}", timeout=60000)
                await page.wait_for_selector('div[role="feed"]', timeout=20000)
                
                # Scroll
                feed_selector = 'div[role="feed"]'
                await page.hover(feed_selector)
                
                items_found = 0
                retries = 0
                while items_found < max_results and retries < 10:
                    await page.mouse.wheel(0, 5000)
                    await asyncio.sleep(1)
                    
                    count = await page.locator("a[href^='https://www.google.com/maps/place/']").count()
                    if count >= max_results:
                        break
                    
                    if await page.locator("text=You've reached the end of the list").count() > 0:
                        break
                    retries += 1
                
                # Get Hrefs
                links = await page.locator("a[href^='https://www.google.com/maps/place/']").all()
                urls = []
                seen = set()
                for link in links:
                    if len(urls) >= max_results:
                        break
                    href = await link.get_attribute("href")
                    if href and href not in seen:
                        seen.add(href)
                        urls.append(href)
                
                print(f"Collected {len(urls)} URLs. Starting processing...")
                await page.close()
                
                # 2. Process in Parallel
                semaphore = asyncio.Semaphore(5)
                
                async def sem_scrape(u):
                    async with semaphore:
                        return await self._scrape_single_business(context, u, location)

                tasks = [sem_scrape(u) for u in urls]
                scraped_data = await asyncio.gather(*tasks)
                
                results = [d for d in scraped_data if d]
                
            except Exception as e:
                print(f"Main loop error: {e}")
            finally:
                await browser.close()
                
        return results

    # Wrapper
    def scrape(self, keyword, location, max_results=5):
        return asyncio.run(self.scrape_async(keyword, location, max_results))

if __name__ == "__main__":
    pass
