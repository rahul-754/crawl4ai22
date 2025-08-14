import requests
import json
from pymongo import MongoClient
import pandas as pd
from tqdm import tqdm

# MongoDB setup
client = MongoClient("mongodb://localhost:27017/")
db = client["Testing"]
url_collection = pd.read_excel(r"C:\Users\Desk0012\Downloads\output_unique_rows_last22k_split.xlsx",sheet_name='Sheet6')  # input collection
output_collection = db["output_last22k"]  # output collection

# Function to hit Blackbox API and store result
def fetch_doctor_details_from_url(url, Record_id):
    #print(f"🔍 Processing: {url}")

    # Check if already processed
    if output_collection.find_one({"source_url": url}):
        print("⚠️ Already exists. Skipping.")
        return

    # Prompt with fields required
    prompt = f"""
From the following URL, extract **hospital or clinic (HCO)** related information **only if explicitly present** on the page. Do not assume, guess, infer, or fabricate any data.

URL: {url}

Instructions:
- Extract and return data **only if it is directly visible or mentioned** on the page.
- If a field is **missing, incomplete, or unclear**, return "NA" for that field.
- Do **not** generate or include any sample, placeholder, or inferred data.
- For list-type fields (like specialities), return **a maximum of 5 items** only.
- For numeric values (e.g., number of beds), return integer values only.

Return the result as a clean JSON object with the **exactly following fields**:

url  
HCO_Name  
HCO_Speciality  
HCO_Type  
HCO_Business_Type  
HCO_Beds  
HCO_Status  
Hospital Images URL  
Primary email  
Primary phone  
Secondary email  
Secondary phone  
Web Site  
Twitter  
Youtube  
Instagram  
LinkedIn  
HCO_Phone  
HCO Website  

# Address & Location
Street  
City/Village  
Post Code  
Locality Region  
City  
State  
Country  
County  
Pincode  
Plus Code  
Latitude  
Longitude  

# Meta & CRM Fields (NR = Not Required for Public UI)
Updated (NR)  
Assigned To (NR)  
Last modified by (NR)  
Permission to send emails (NR)  
Permission to call (NR)  
Additional information (NR)  
Additional information (NR)  
Additional information (NR)  
Created by (NR)  
Created time (NR)  
Modified time (NR)  
Event (NR)  
Account number (NR)  
HCPs Associated (NR)  
Description (NR)  
Comments (NR)  

**Strict Rule:** If any field is not explicitly present on the page, set its value to "NA". Do not fabricate, assume, or guess any information.
"""


    url = "https://www.blackbox.ai/api/chat"
    headers = {
    "Content-Type": "application/json",
    "Referer": "https://www.blackbox.ai/",
    "Origin": "https://www.blackbox.ai",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
    "Accept": "/",
    "Accept-Encoding": "gzip, deflate, br, zstd",
    "Accept-Language": "en-US,en;q=0.9",
    "Cookie": "sessionId=ef681400-17b5-4624-8460-e4b65eab907a; __Secure-authjs.session-token=eyJhbGciOiJkaXIiLCJlbmMiOiJBMjU2R0NNIn0... (truncated)"
}
    payload = {
    "messages": [
        {
            "id": "wTqhedD",
            "content": prompt.strip(),
            "role": "user"
        }
    ],
    "id": "wTqhedD",
    "previewToken": None,
    "userId": None,
    "codeModelMode": True,
    "trendingAgentMode": {},
    "isMicMode": False,
    "userSystemPrompt": None,
    "maxTokens": 1024,
    "playgroundTopP": None,
    "playgroundTemperature": None,
    "isChromeExt": False,
    "githubToken": "",
    "clickedAnswer2": False,
    "clickedAnswer3": False,
    "clickedForceWebSearch": False,
    "visitFromDelta": False,
    "isMemoryEnabled": False,
    "mobileClient": False,
    "userSelectedModel": None,
    "userSelectedAgent": "VscodeAgent",
    "validated": "a38f5889-8fef-46d4-8ede-bf4668b6a9bb",
    "imageGenerationMode": False,
    "imageGenMode": "autoMode",
    "webSearchModePrompt": False,
    "deepSearchMode": False,
    "domains": None,
    "vscodeClient": False,
    "codeInterpreterMode": False,
    "customProfile": {
        "name": "",
        "occupation": "",
        "traits": [],
        "additionalInfo": "",
        "enableNewChats": False
    },
    "webSearchModeOption": {
        "autoMode": True,
        "webMode": False,
        "offlineMode": False
    },
    "session": {
        "user": {
            "name": "Rahul (Multiplier AI)",
            "email": "rahul@multipliersolutions.com",
            "image": "https://lh3.googleusercontent.com/a/ACg8ocL8JJtN92--vLFhgl_ZkOrydvR6h__EX_qb3S-CCKZ0zB8D5PRPiA=s96-c",
            "id": "110078738118411680521"
        },
        "expires": "2025-08-01T06:04:31.278Z",
        "isNewUser": False
    },
    "isPremium": False,
    "subscriptionCache": {
        "status": "FREE",
        "expiryTimestamp": None,
        "lastChecked": 1751354208301,
        "isTrialSubscription": False
    },
    "beastMode": False,
    "reasoningMode": False,
    "designerMode": False,
    "workspaceId": "",
    "asyncMode": False,
    "integrations": {},
    "isTaskPersistent": False,
    "selectedElement": None
}


    try:
        response = requests.post("https://www.blackbox.ai/api/chat", headers=headers, json=payload)
        #print(response)

        if response.status_code == 200:
            raw_text = response.text.strip()
            parsed_json = None

            # Try to extract JSON from response
            try:
                parsed_json = json.loads(raw_text)
            except json.JSONDecodeError:
                try:
                    start = raw_text.find("{")
                    end = raw_text.rfind("}") + 1
                    if start != -1 and end != -1:
                        parsed_json = json.loads(raw_text[start:end])
                except:
                    parsed_json = None

            # Insert into MongoDB
            output_collection.insert_one({
                "source_url": url,
                "raw_response": raw_text,
                "structured_data": parsed_json,
                "Record_id": Record_id
            })
           # print("✅ Response saved.")
        else:
            print(f"❌ Request failed with status {response.status_code}")

    except Exception as e:
        print(f"❌ Exception occurred: {e}")

# Process all URLs from the DataFrame
def run_all():
    for idx, row in tqdm(url_collection.iterrows(), total=len(url_collection), desc="Processing URLs"):
        url = row.get("hco links")
        Record_id = ""
        if not isinstance(url, str) or not url.strip():
            print("⚠️ No valid URL found, skipping row.")
            continue
        if "justdial" in url:
            continue
        fetch_doctor_details_from_url(url, Record_id)

if __name__ == "__main__":
    run_all()