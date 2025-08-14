from pymongo import MongoClient
from fuzzywuzzy import fuzz
from tqdm import tqdm

# DB config
MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "Data-Project"
SOURCE_COLLECTION = "multiplierData"
TARGET_COLLECTION = "matched_results455"
ALTERNATE_COLLECTION = "matched_results54"

client = MongoClient(MONGO_URI)
db = client[DB_NAME]

def get_all_matched_ids():
    ids = set()
    for coll in [TARGET_COLLECTION, ALTERNATE_COLLECTION]:
        ids.update([
            doc["Record_id"]
            for doc in db[coll].find({}, {"Record_id": 1})
            if "Record_id" in doc
        ])
    return ids

def load_source_data():
    return list(db[SOURCE_COLLECTION].find({}))

def compute_match_score(a, b):
    return fuzz.token_set_ratio(str(a).lower(), str(b).lower()) if a and b else 0

def get_match_type(score):
    return "exact" if score == 100 else ("fuzzy" if score >= 40 else "no_match")

def process_chunk(chunk_records, source_data):
    for excel_entry in tqdm(chunk_records, desc="🔍 Matching"):
        excel_name = excel_entry.get("Full_Name", "")
        excel_city = excel_entry.get("City_1", "")
        excel_specialty = excel_entry.get("HCP_Speciality_1", "")
        record_id = excel_entry.get("Record_id", "")

        best_match = None
        best_score = 0

        for doc in source_data:
            name_score = compute_match_score(excel_name, doc.get("Name", ""))
            city_score = compute_match_score(excel_city, doc.get("City", ""))
            specialty_score = compute_match_score(excel_specialty, doc.get("Specialty", ""))

            total_score = (name_score + city_score + specialty_score) / 3

            if total_score > best_score:
                best_score = total_score
                best_match = {k: v for k, v in doc.items() if k != "_id"}

                best_match.update({
                    "match_score_name": name_score,
                    "match_score_city": city_score,
                    "match_score_specialty": specialty_score,
                    "match_score_total": round(total_score, 2),
                    "match_type_name": get_match_type(name_score),
                    "match_type_city": get_match_type(city_score),
                    "match_type_specialty": get_match_type(specialty_score),
                    "Excel_City": excel_city,
                    "Excel_Speciality": excel_specialty,
                    "Excel_Name": excel_name,
                    "Record_id": record_id
                })

        if best_match:
            try:
                db[TARGET_COLLECTION].insert_one(best_match)
            except Exception as e:
                print(f"❌ Insert failed for Record_id {record_id}: {e}")
