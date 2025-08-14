import os
import subprocess
from multiprocessing import Process
from pymongo import MongoClient

# CONFIG
NUM_BATCHES = 3  # 🔹 Number of parallel processes/batches to run
BATCH_SIZE = 10000  # 🔹 Number of records per batch
SCRAPER_SCRIPT = r"C:\Users\Desk0012\Downloads\crawlers\temp.py"

# MongoDB setup
client = MongoClient("mongodb://localhost:27017/")
db = client["Himalaya_Scraping"]
collection = db["allowed_domain_links"]

def run_scraper(batch_index):
    env = os.environ.copy()
    env["BATCH_INDEX"] = str(batch_index)
    env["BATCH_SIZE"] = str(BATCH_SIZE)

    subprocess.run(["python", SCRAPER_SCRIPT], env=env)

if __name__ == "__main__":
    total_docs = collection.count_documents({})
    total_batches = (total_docs + BATCH_SIZE - 1) // BATCH_SIZE

    # Restrict to NUM_BATCHES or total available
    batches_to_run = min(NUM_BATCHES, total_batches)
    print(f"Launching {batches_to_run} parallel processes...")

    processes = []
    for batch_index in range(batches_to_run):
        p = Process(target=run_scraper, args=(batch_index,))
        p.start()
        processes.append(p)

    for p in processes:
        p.join()
