import sys
import asyncio
import re
import pandas as pd
from bs4 import BeautifulSoup
from pymongo import MongoClient
from tqdm import tqdm
from crawl4ai import (
    AsyncWebCrawler,
    BrowserConfig,
    CrawlerRunConfig,
    CacheMode,
    JsonCssExtractionStrategy,
    RoundRobinProxyStrategy
)
from crawl4ai import ProxyConfig  


# Ensure UTF-8 for Windows
if sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

# Proxies (with server + IP for verification)
raw_proxies = [
    "154.213.165.215:3129",
    "156.242.33.222:3129",
    "154.213.198.236:3129",
    "156.228.179.88:3129",
    "156.228.112.125:3129",
    "156.228.183.167:3129",
    "156.228.184.121:3129",
    "156.253.178.151:3129",
    "156.228.93.218:3129",
    "154.213.166.225:3129",
    "156.228.179.5:3129",
    "156.228.84.31:3129",
    "156.233.90.126:3129",
    "156.253.175.254:3129",
    "156.228.125.40:3129",
    "154.213.164.77:3129",
    "154.213.194.4:3129",
    "156.248.87.138:3129",
    "156.233.86.154:3129",
    "156.253.175.101:3129",
    "156.253.167.241:3129",
    "156.228.85.102:3129",
    "156.228.183.76:3129",
    "156.228.101.153:3129",
    "156.242.44.208:3129",
    "154.213.202.105:3129",
    "156.228.81.252:3129",
    "156.253.173.118:3129",
    "156.233.89.96:3129",
    "156.249.58.177:3129",
    "156.228.180.12:3129",
    "156.228.79.44:3129",
    "154.213.161.131:3129",
    "156.249.60.74:3129",
    "156.228.119.196:3129",
    "156.228.102.150:3129",
    "156.228.99.198:3129",
    "156.233.73.109:3129",
    "45.202.79.147:3129",
    "156.242.35.38:3129",
    "156.233.90.53:3129",
    "156.228.85.1:3129",
    "156.242.46.232:3129",
    "45.202.77.218:3129",
    "156.242.42.109:3129",
    "156.228.119.0:3129",
    "156.233.93.165:3129",
    "156.242.44.111:3129",
    "156.228.103.194:3129",
    "156.248.83.106:3129",
    "156.228.0.68:3129",
    "156.233.74.161:3129",
    "156.253.179.139:3129",
    "156.233.87.41:3129",
    "154.94.13.109:3129",
    "154.94.15.121:3129",
    "156.253.165.104:3129",
    "156.242.39.15:3129",
    "45.201.11.248:3129",
    "156.253.175.195:3129",
    "156.228.84.77:3129",
    "156.228.84.248:3129",
    "156.228.83.244:3129",
    "156.228.77.158:3129",
    "156.242.43.72:3129",
    "154.213.162.223:3129",
    "156.228.76.96:3129",
    "156.249.138.79:3129",
    "156.242.40.64:3129",
    "156.248.83.88:3129",
    "156.228.109.185:3129",
    "156.253.169.66:3129",
    "156.228.93.237:3129",
    "156.242.47.77:3129",
    "156.253.177.14:3129",
    "156.228.0.94:3129",
    "156.228.96.24:3129",
    "156.242.47.202:3129",
    "156.228.103.95:3129",
    "156.253.165.87:3129",
    "156.253.179.169:3129",
    "156.228.95.62:3129",
    "156.233.86.69:3129",
    "156.228.86.53:3129",
    "156.249.138.168:3129",
    "156.228.95.81:3129",
    "156.248.81.242:3129",
    "156.228.182.54:3129",
    "156.228.101.30:3129",
    "154.213.160.11:3129",
    "156.228.92.231:3129",
    "156.240.99.198:3129",
    "156.242.35.33:3129",
    "156.242.43.65:3129",
    "156.228.115.74:3129",
    "156.228.182.59:3129",
    "154.91.171.103:3129",
    "156.228.86.184:3129",
    "156.233.89.84:3129",
    "156.228.101.227:3129"
]

# Convert to ProxyConfig list
proxies = [
    ProxyConfig(
        server=f"http://{proxy}",
        ip=proxy.split(":")[0]
    )
    for proxy in raw_proxies
]

# Create rotation strategy
proxy_strategy = RoundRobinProxyStrategy(proxies)

# MongoDB setup
client = MongoClient("mongodb://localhost:27017/")
db = client["justdial"]
collection = db["Doctors3"]

# Read URLs
def read_urls(file_path):
    df = pd.read_excel(file_path) if file_path.endswith(".xlsx") else pd.read_csv(file_path)
    return df["url"].dropna().tolist()

# Keywords for specialty mapping
specialties_keywords = {
    "Pediatrics": ["paediatrics", "pediatrics", "pedia"],
    "General Surgery": ["general surg", "surg"],
    "Cardiology": ["cardiology", "cardio"],
    "Neurology": ["neurology", "neuro"],
    "Orthopedics": ["orthopedic", "ortho"],
    "Gastroenterology": ["gastro", "gastroent"],
    "Dermatology": ["dermatology", "derma"],
    "Gynecology": ["gynecology", "gynae", "obgyn"],
    "Oncology": ["oncology", "onco"],
    "ENT": ["ent"],
    "Urology": ["urology", "uro"],
    "Psychiatry": ["psychiatry", "psych"],
    "Pulmonology": ["pulmonology", "pulmo"],
    "Nephrology": ["nephrology", "nephro"],
    "Radiology": ["radiology", "radio"],
    "Dentistry": ["dentist", "dental", "dent"],
    "General Physician": ["physician", "general phy", "consult phy", "general prac"],
    "Diabetology": ["diabetology", "diab"],
    "Endocrinology": ["endocrinology", "endo"],
    "Ophthalmology": ["ophthalmology", "optha", "eye"],
    "Plastic Surgery": ["plastic surg", "cosmetic surg"],
    "Rheumatology": ["rheumatology", "rheuma"],
    "Hematology": ["hematology", "hemato"],
    "Geriatrics": ["geriatric", "geri"],
    "Critical Care": ["intensivist", "icu", "critical care"],
    "Homeopathy": ["homeopathy", "homeo"],
    "Anesthesiology": ["anesthesiology", "anesth", "anesthesia", "pain"],
    "Allergy & Immunology": ["allergy", "immuno"],
    "Spinal Surgery": ["spinal surg"],
    "Colorectal Surgery": ["colorectal surg"],
    "Vascular Surgery": ["vascular surg"],
    "Transplant Surgery": ["transplant surg"],
    "Thoracic Surgery": ["thoracic surg"],
    "Bariatric Surgery": ["bariatric surg"],
    "Maxillofacial Surgery": ["maxillofacial surg"],
    "Reconstructive Surgery": ["reconstructive surg"]
}

# Extract structured data
def extract_structured_data_from_raw_text(raw_text):
    data = {}
    text = raw_text.lower()
    try: data["doctor_name"] = re.search(r"(Dr\. [A-Z][a-zA-Z\s\.]+)", raw_text).group(1)
    except: data["doctor_name"] = ""
    try:
        match = re.search(r"(?:C/O\s*)?([A-Z][A-Za-z0-9 &,'\.\-]{2,80}?\s(?:Hospital|Clinic|Centre|Diagnostics?|Medical College|Polyclinic|Nursing Home|Pvt Ltd|LLP))", raw_text, re.IGNORECASE)
        data["clinic_name"] = match.group(1).strip()
    except:
        try: data["clinic_name"] = re.search(r"(Dr\. .*?'s Clinic)", raw_text).group(1)
        except: data["clinic_name"] = ""
    data["specialty"] = next((spec for spec, keys in specialties_keywords.items() if any(k in text for k in keys)), "")
    try: data["rating"] = float(re.search(r"(\d\.\d+)\s?Ratings", raw_text).group(1))
    except: data["rating"] = None
    try: data["number_of_ratings"] = int(re.search(r"Ratings(\d+)", raw_text).group(1))
    except: data["number_of_ratings"] = None
    try:
        addr_match = re.search(r"Address\s+(.*?)(Get Directions|Call|Business Hours|Also listed in)", raw_text)
        if not addr_match: addr_match = re.search(r"(C/O .*? - \d{6})", raw_text)
        data["address"] = addr_match.group(1).strip()
    except: data["address"] = ""
    try:
        loc = re.search(r"([A-Za-z ]+)-\d{6}", data["address"])
        data["location"] = loc.group(1).strip() if loc else ""
    except: data["location"] = ""
    try:
        fee = re.search(r"Consultation Fee[:₹ ]*(\d+)", raw_text)
        data["consultation_fee"] = f"₹{fee.group(1)}" if fee else ""
    except: data["consultation_fee"] = ""
    try:
        reg = re.search(r"Registration\s*(\d+)-([A-Za-z ]+)-(\d{4})", raw_text)
        data["registration_number"] = reg.group(1)
        data["registration_council"] = reg.group(2)
        data["registration_year"] = int(reg.group(3))
    except:
        data["registration_number"] = ""
        data["registration_council"] = ""
        data["registration_year"] = ""
    try:
        data["qualification"] = re.search(r"Qualification\s*([A-Za-z0-9,.\-&() ]+)", raw_text).group(1).strip()
    except: data["qualification"] = ""
    try: data["years_of_experience"] = re.search(r"(\d+\s+Years in Healthcare)", raw_text).group(1)
    except: data["years_of_experience"] = ""
    try: data["mode_of_payment"] = re.search(r"Mode of Payment\s*([A-Za-z]+)", raw_text).group(1)
    except: data["mode_of_payment"] = ""
    data["phone_number"] = "Show Number"
    return data

# Process all URLs with proxy rotation
async def process_all_urls(urls, concurrency=5, batch_size=5):
    browser_config = BrowserConfig(headless=True)
    run_config = CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS,
        extraction_strategy=JsonCssExtractionStrategy({"name": "skip", "baseSelector": "body", "fields": []}),
        proxy_rotation_strategy=proxy_strategy
    )
    sem = asyncio.Semaphore(concurrency)
    batch = []

    async with AsyncWebCrawler(config=browser_config) as crawler:
        async def scrape_and_store(url):
            max_retries = 3
            attempt = 0

            while attempt < max_retries:
                async with sem:
                    try:
                        result = await crawler.arun(url=url, config=run_config)
                        if result.success and result.html:
                            if "Access Denied" in result.html or "access denied" in result.html:
                                print(f"⚠️ Access Denied for URL: {url} [Attempt {attempt + 1}] — Retrying...")
                                attempt += 1
                                continue  # try with next proxy
                            soup = BeautifulSoup(result.html, "html.parser")
                            parts = []
                            for sel in [".jddetails_top_inner", ".detailsbox_right", ".jddtl_quickinform_box"]:
                                el = soup.select_one(sel)
                                if el:
                                    parts.append(el.get_text(separator=" ", strip=True))
                            raw_text = "\n".join(parts).strip()
                            if raw_text:
                                structured = extract_structured_data_from_raw_text(raw_text)
                                batch.append({
                                    "source_url": url,
                                    "raw_text": raw_text,
                                    "structured_data": structured
                                })
                                if len(batch) >= batch_size:
                                    collection.insert_many(batch.copy())
                                    batch.clear()
                            return  # success, no need to retry
                    except Exception as e:
                        print(f"Error processing {url} [Attempt {attempt + 1}]: {e}")
                    attempt += 1

            print(f"❌ Failed after {max_retries} attempts: {url}")


        tasks = [scrape_and_store(url) for url in urls]
        for f in tqdm(asyncio.as_completed(tasks), total=len(tasks), desc="Scraping", ncols=100):
            await f

        if batch:
            collection.insert_many(batch)

# Main entry
async def main():
    input_file = r"C:\Users\Desk0012\Downloads\justdial.data.csv"
    urls = read_urls(input_file)
    await process_all_urls(urls, concurrency=5, batch_size=5)

if __name__ == "__main__":
    asyncio.run(main())
