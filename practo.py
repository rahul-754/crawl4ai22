import sys
import asyncio
import re
from bs4 import BeautifulSoup
from pymongo import MongoClient
import pandas as pd
from tqdm import tqdm
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode
from crawl4ai.extraction_strategy import JsonCssExtractionStrategy

# --------------------------------------------------
# UTF-8 Console Setup (for special characters)
# --------------------------------------------------
if sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

# --------------------------------------------------
# MongoDB Setup
# --------------------------------------------------
client = MongoClient("mongodb://localhost:27017/")
db = client["practo"]
collection = db["Doctors"]

# --------------------------------------------------
# Read Input URLs
# --------------------------------------------------
def read_urls(file_path):
    df = pd.read_excel(file_path) if file_path.endswith(".xlsx") else pd.read_csv(file_path)
    return df["url"].dropna().tolist()

# --------------------------------------------------
# ✳️ PRACTO Extraction Function
# --------------------------------------------------
def extract_structured_data_from_practo(html, url):
    soup = BeautifulSoup(html, "html.parser")
    data = {"source_url": url}

    def safe_select(selector):
        el = soup.select_one(selector)
        return el.get_text(strip=True) if el else "NA"

    def safe_select_all(selector):
        return ", ".join(el.get_text(strip=True) for el in soup.select(selector)) or "NA"

    data["name"] = safe_select("h1")
    data["clinic_name"] = safe_select("div.c-profile__clinic__name h2 a")
    data["education"] = safe_select("div.info-section p")
    data["experience"] = safe_select("div.info-section h2")
    data["speciality"] = safe_select(".u-d-inline-flex, div span > h2, div span")
    data["address"] = safe_select("div.c-profile--clinic__address, div p.address")
    data["mci"] = safe_select("#registrations div.pure-u-1")
    data["passing_year"] = safe_select("#education span span")
    data["memberships"] = safe_select_all("#memberships .p-entity--list")
    data["fees"] = safe_select("[data-qa-id='consultation_fee'], div div:nth-of-type(3) > div")
    data["timing"] = safe_select("[data-qa-id='timings_list'], div.u-cushion--left")
    data["awards"] = safe_select_all("#awards\\ and\\ recognitions .pure-u-1")
    data["specializations"] = safe_select_all("#specializations .pure-u-1")
    data["full_education"] = safe_select_all("#education .pure-u-1")
    data["full_experience"] = safe_select_all("#experience .pure-u-1")
    data["registrations"] = safe_select_all("#registrations .pure-u-1")
    data["services"] = safe_select_all("#services .pure-u-1-3")

    # Multiple clinic support
    clinics = soup.select(".c-profile--clinic--item")
    seen_clinics = set()
    index = 1
    for clinic in clinics:
        try:
            cname = clinic.select_one(".c-profile--clinic__name")
            cname_text = cname.get_text(strip=True) if cname else "NA"
            if cname_text in seen_clinics:
                continue
            seen_clinics.add(cname_text)

            data[f"clinic__name{index}"] = cname_text
            data[f"address{index}"] = clinic.select_one(".c-profile--clinic__address").get_text(strip=True) if clinic.select_one(".c-profile--clinic__address") else "NA"
            data[f"timing{index}"] = clinic.select_one(".u-cushion--left").get_text(strip=True) if clinic.select_one(".u-cushion--left") else "NA"
            data[f"fee{index}"] = clinic.select_one("[data-qa-id='consultation_fee']").get_text(strip=True) if clinic.select_one("[data-qa-id='consultation_fee']") else "NA"
            index += 1
        except:
            continue

    return data

# --------------------------------------------------
# 🟩 ADD MORE FUNCTIONS BELOW LIKE THIS
# def extract_structured_data_from_quickerala(html, url):
#     # Your logic...
#     return {"source_url": url, "name": "Sample"}  # etc.
# --------------------------------------------------


# --------------------------------------------------
# 🔁 Map domain keywords to the right functions
# --------------------------------------------------
DOMAIN_EXTRACTORS = {
    "practo.com": extract_structured_data_from_practo,
    # Add more mappings here:
    # "quickerala.com": extract_structured_data_from_quickerala,
    # "patakare.com": extract_structured_data_from_patakare,
    # "drlogy.com": extract_structured_data_from_drlogy,
    # "drdata": extract_structured_data_from_drdata,
}


# --------------------------------------------------
# Handle one URL using appropriate function
# --------------------------------------------------
async def process_url(url, crawler, extractor_func):
    config = CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS,
        extraction_strategy=JsonCssExtractionStrategy({"name": "skip", "baseSelector": "body", "fields": []})
    )
    result = await crawler.arun(url=url, config=config)
    if result.success and result.html:
        return extractor_func(result.html, url)
    return None

# --------------------------------------------------
# 🧠 Main Logic
# --------------------------------------------------
async def main():
    input_file = r"C:\Users\Desk0012\Downloads\practo_urls.csv"
    urls = read_urls(input_file)
    browser_config = BrowserConfig(headless=True)
    batch, BATCH_SIZE = [], 5

    async with AsyncWebCrawler(config=browser_config) as crawler:
        for url in tqdm(urls, desc="Scraping", ncols=5):
            extractor_func = None

            # 🔍 Check which extractor to use for the URL
            for domain, func in DOMAIN_EXTRACTORS.items():
                if domain in url:
                    extractor_func = func
                    break

            if not extractor_func:
                print(f"❌ No extractor found for: {url}")
                continue

            result = await process_url(url, crawler, extractor_func)
            if result:
                batch.append(result)
                if len(batch) == BATCH_SIZE:
                    collection.insert_many(batch)
                    print(f"✅ Inserted {len(batch)} records.")
                    batch.clear()

        # Insert any remaining records
        if batch:
            collection.insert_many(batch)
            print(f"✅ Inserted remaining {len(batch)} records.")

# --------------------------------------------------
# 🔃 Run the async main function
# --------------------------------------------------
if __name__ == "__main__":
    asyncio.run(main())
