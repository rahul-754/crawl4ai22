import pandas as pd
from pymongo import MongoClient
from fuzzywuzzy import fuzz
from concurrent.futures import ThreadPoolExecutor, as_completed
from multiprocessing import Process, Manager, current_process
from tqdm import tqdm

# ========== CONFIG ==========
MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "Data-Project"
SOURCE_COLLECTION = "multiplierData"
TARGET_COLLECTION = "matched_results455"
EXCEL_PATH = "D:/Downloads/main_sheet.xlsx"
CHUNK_SIZE = 3000
THREADS_PER_CHUNK = 10
# ============================

# Global MongoDB target collection handle (per process)
global_target_col = None

# 🔍 Matching function (executed in threads)
def match_entry(entry, all_docs, result_list):
    try:
        excel_city_raw = entry["City_1"]
        excel_specialty_raw = entry["HCP_Speciality_1"]
        excel_name_raw = entry["Full_Name"]
        record_id = entry.get("Record_id")

        city_excel = str(excel_city_raw).strip().upper()
        specialty_excel = str(excel_specialty_raw).strip().upper()
        full_name_excel = str(excel_name_raw).strip().upper()

        best_doc = None
        best_name_score = 0

        for doc in all_docs:
            city_doc = str(doc.get("City", "")).strip().upper()
            specialty_doc = str(doc.get("Specialty", "")).strip().upper()
            name_doc = str(doc.get("Name", "")).strip().upper()

            # Logging why skipping
            if city_excel not in city_doc and city_doc not in city_excel:
                continue  # log skipped below
            if specialty_excel not in specialty_doc and specialty_doc not in specialty_excel:
                continue

            name_score = fuzz.token_sort_ratio(full_name_excel, name_doc)

            if name_score > best_name_score:
                best_name_score = name_score
                best_doc = doc.copy()
                best_doc["match_type"] = "exact" if (
                    city_doc == city_excel and specialty_doc == specialty_excel and name_doc == full_name_excel
                ) else "fuzzy_name"

        if best_doc:
            best_doc["Excel_City"] = excel_city_raw
            best_doc["Excel_Speciality"] = excel_specialty_raw
            best_doc["Excel_Name"] = excel_name_raw
            best_doc["Record_id"] = record_id
            best_doc["match_score_name"] = best_name_score

            global_target_col.insert_one(best_doc)
            result = f"✅ {best_doc['match_type'].capitalize()} match for Record_id {record_id} - Score: {best_name_score}"
        else:
            result = f"❌ No match for Record_id {record_id} | City: {city_excel} | Specialty: {specialty_excel}"

        result_list.append(result)

    except Exception as e:
        result_list.append(f"❌ Error for Record_id {entry.get('Record_id')}: {str(e)}")


# 🧵 Each process will run this
def process_chunk(chunk, chunk_index, all_docs, return_list):
    global global_target_col
    # Setup per-process MongoDB client
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]
    global_target_col = db[TARGET_COLLECTION]

    local_results = []

    tqdm_desc = f"🔍 Chunk {chunk_index} (PID {current_process().pid})"
    with ThreadPoolExecutor(max_workers=THREADS_PER_CHUNK) as executor:
        futures = [executor.submit(match_entry, entry, all_docs, local_results) for entry in chunk]

        for _ in tqdm(as_completed(futures), total=len(futures), desc=tqdm_desc, position=chunk_index):
            pass

    return_list.extend(local_results)

# ✅ Main logic
if __name__ == "__main__":
    print("🚀 Script started")

    # ✅ Load Excel
    df_excel = pd.read_excel(EXCEL_PATH, sheet_name='Main')
    df_excel = df_excel.dropna(subset=["City_1", "HCP_Speciality_1", "Full_Name"])
    df_excel["Record_id"] = df_excel.get("Record_id", pd.Series(range(len(df_excel))))

    # ✅ Connect to MongoDB
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]
    source_col = db[SOURCE_COLLECTION]
    target_col = db[TARGET_COLLECTION]

    # ✅ Skip already matched Record_ids
    already_matched_ids = set(
        doc["Record_id"] for doc in target_col.find({}, {"Record_id": 1}) if "Record_id" in doc
    )

    print(f"✅ Skipping {len(already_matched_ids)} already matched records.")
    df_excel = df_excel[~df_excel["Record_id"].isin(already_matched_ids)]
    print(f"🧾 Total remaining entries to process: {len(df_excel)}")

    # ✅ Prepare entries
    search_entries = df_excel[["City_1", "HCP_Speciality_1", "Full_Name", "Record_id"]].to_dict(orient="records")
    all_docs = list(source_col.find({}))
    print(f"🔎 MongoDB Source Documents Loaded: {len(all_docs)}")

    # ✅ Process in chunks
    manager = Manager()
    return_list = manager.list()
    processes = []

    for i in range(0, len(search_entries), CHUNK_SIZE):
        chunk = search_entries[i:i + CHUNK_SIZE]
        chunk_index = i // CHUNK_SIZE
        p = Process(target=process_chunk, args=(chunk, chunk_index, all_docs, return_list))
        p.start()
        processes.append(p)

    for p in processes:
        p.join()

    print("\n📄 Match Results:")
    print("\n".join(return_list))
    print(f"\n✅ All matches saved to '{TARGET_COLLECTION}'.")
