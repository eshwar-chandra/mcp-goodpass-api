#!/usr/bin/env python3
import requests
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

TOKEN = "gp_wC67TCERBy3ROJnRDsUDgyL97ligWXY6fqHpm4QTNa4"
BASE_URL = "https://partner-api.goodpass.club/v1/products"
LIMIT = 500
OUTFILE = "product details/script/ids.txt"
MAX_WORKERS = 5  # Number of concurrent threads for page fetching

session = requests.Session()
session.headers.update({"Authorization": f"Bearer {TOKEN}"})

# Thread-safe results list
results_lock = threading.Lock()
all_ids = []

def fetch_page(page_num):
    """Fetch a single page of products."""
    params = {"page": page_num, "limit": LIMIT}
    print(f"Fetching page {page_num} ...")
    
    try:
        resp = session.get(BASE_URL, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        
        # get IDs from "data" array
        items = data.get("data", [])
        page_ids = [item["id"] for item in items if "id" in item]
        
        with results_lock:
            all_ids.extend(page_ids)
        
        return page_ids, data.get("total"), data.get("limit", LIMIT)
        
    except Exception as e:
        print(f"Error fetching page {page_num}: {e}")
        return [], None, LIMIT

def main():
    # First, get the total number of pages by fetching page 1
    print("Determining total pages...")
    first_page_ids, total, limit = fetch_page(1)
    
    if not first_page_ids:
        print("No data found on first page")
        return
    
    # Calculate total pages
    total_pages = (total + limit - 1) // limit if total else 1
    print(f"Total pages to fetch: {total_pages}")
    
    # Fetch remaining pages with multithreading
    if total_pages > 1:
        print(f"Fetching remaining pages with {MAX_WORKERS} concurrent threads...")
        
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            # Submit tasks for pages 2 to total_pages
            future_to_page = {executor.submit(fetch_page, page): page for page in range(2, total_pages + 1)}
            
            # Collect results as they complete
            for future in as_completed(future_to_page):
                page_num = future_to_page[future]
                try:
                    page_ids, _, _ = future.result()
                    print(f"Completed page {page_num} with {len(page_ids)} IDs")
                except Exception as e:
                    print(f"Error processing page {page_num}: {e}")

    # write to file (unique IDs only)
    unique_ids = sorted(set(all_ids))
    with open(OUTFILE, "w") as f:
        for id_ in unique_ids:
            f.write(f"{id_}\n")

    print(f"Done. Saved {len(unique_ids)} unique IDs to {OUTFILE}")

if __name__ == "__main__":
    main()