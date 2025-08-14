from playwright.sync_api import sync_playwright
import json

CHROMIUM_PATH = r"C:\Users\Desk0012\AppData\Local\ms-playwright\chromium-1179\chrome-win\chrome.exe"

def scrape_kivihealth_profile(url: str):
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            executable_path=CHROMIUM_PATH
        )
        context = browser.new_context()
        page = context.new_page()
        page.goto(url, wait_until="domcontentloaded")

        data = {
            "name": page.locator("h1.doctor-name").inner_text().strip(),
            "speciality_experience": page.locator("p.text-muted.mb-2").inner_text().strip(),
            "clinic": page.locator("p.clinics-title").inner_text().strip(),
            # Address: first <p.m-0.text-sm> that comes right after clinics-title
            "address": page.locator("p.clinics-title + p.m-0.text-sm").first.inner_text().strip(),
            "timings": [t.inner_text().strip() for t in page.locator("div.flex-start.mt-2.text-sm div p.m-0").all()],
            "phone": page.locator("a[href^='tel:']").inner_text().strip()
        }

        browser.close()
        return data

if __name__ == "__main__":
    url = "https://kivihealth.com/iam/umesh.thakkar.1810"
    profile_data = scrape_kivihealth_profile(url)
    print(json.dumps(profile_data, indent=2, ensure_ascii=False))
