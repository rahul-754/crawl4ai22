import pandas as pd
import multiprocessing
from scraper_matcher import process_chunk, load_source_data, get_all_matched_ids
from tqdm import tqdm

EXCEL_PATH = "D:/Downloads/main_sheet.xlsx"
CHUNK_SIZE = 500  # Number of Excel rows per thread
NUM_PROCESSES = 8  # Cities processed in parallel

def get_top_cities(df, top_n=10):
    return df['City_1'].value_counts().head(top_n).index.tolist()

def main():
    print("📥 Loading Excel data...")
    df = pd.read_excel(EXCEL_PATH, sheet_name="Main", dtype=str)
    df.fillna("", inplace=True)

    print("📦 Loading source documents from MongoDB...")
    full_source_data = load_source_data()  # Load all source data once

    print("📦 Loaded", len(full_source_data), "source documents from MongoDB.")

    print("📦 Loading already matched Record_ids...")
    matched_ids = get_all_matched_ids()
    print(f"📦 Loaded {len(matched_ids)} already matched Record_ids.")

    df = df[~df["Record_id"].isin(matched_ids)]
    print(f"🧹 Filtered down to {len(df)} unmatched records")

    top_cities = df["City_1"].dropna().unique().tolist()
    print(f"🏙️ Found {len(top_cities)} unique cities. Processing top 10 at a time...")

    for i in range(0, len(top_cities), NUM_PROCESSES):
        current_batch = top_cities[i:i+NUM_PROCESSES]
        print(f"\n🚦 Round {i//NUM_PROCESSES+1}: Processing cities {i+1} to {i+len(current_batch)}")

        processes = []
        for city in current_batch:
            city_df = df[df["City_1"].str.lower().str.strip() == city.lower().strip()]
            if city_df.empty:
                continue

            # Filter only relevant source records for that city
            city_source_data = [
                doc for doc in full_source_data
                if city.lower() in str(doc.get("City", "")).lower()
            ]

            p = multiprocessing.Process(target=process_chunk, args=(city_df.to_dict("records"), city_source_data))
            p.start()
            processes.append(p)

        for p in processes:
            p.join()

if __name__ == "__main__":
    main()
