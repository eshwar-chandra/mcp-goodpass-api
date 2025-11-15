#!/usr/bin/env python3
import requests
import time
import json
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

TOKEN = "gp_wC67TCERBy3ROJnRDsUDgyL97ligWXY6fqHpm4QTNa4"
BASE_URL = "https://partner-api.goodpass.club/v1/products"
INPUT_FILE = "product details/script/ids.txt"
OUTPUT_FILE = "product details/script/ids_with_dates.txt"
MAX_WORKERS = 10  # Number of concurrent threads

session = requests.Session()
session.headers.update({"Authorization": f"Bearer {TOKEN}"})

# Thread-safe counter and results list
results_lock = threading.Lock()
processed_count = 0
results = []

def get_first_available_date(product_id):
    """Fetch available dates for a product and return the first date."""
    url = f"{BASE_URL}/{product_id}/available-dates"
    
    try:
        resp = session.get(url, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        
        # Extract available dates from the response
        available_dates = data.get("availableDates", [])
        
        if available_dates:
            # Return the first available date
            return available_dates[0]
        else:
            return None
            
    except requests.exceptions.RequestException as e:
        print(f"Error fetching dates for {product_id}: {e}")
        return None
    except (KeyError, IndexError) as e:
        print(f"Error parsing response for {product_id}: {e}")
        return None

def process_product_data(product_id):
    """Process a single product ID."""
    global processed_count
    
    first_date = get_first_available_date(product_id)
    
    with results_lock:
        processed_count += 1
        if processed_count % 100 == 0:
            print(f"Processed {processed_count} products...")
    
    if first_date:
        return f"{product_id}|{first_date}"
    else:
        return f"{product_id}|No dates available"

def main():
    # Read product IDs from the input file
    try:
        with open(INPUT_FILE, "r") as f:
            product_ids = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"Error: {INPUT_FILE} not found. Please run fetch_ids.py first.")
        return
    
    print(f"Processing {len(product_ids)} product IDs with multithreading...")
    print(f"Using {MAX_WORKERS} concurrent threads")
    
    # Process with multithreading
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # Submit all tasks
        future_to_id = {executor.submit(process_product_data, product_id): product_id for product_id in product_ids}
        
        # Collect results as they complete
        for future in as_completed(future_to_id):
            result = future.result()
            if result:
                results.append(result)
    
    # Sort results by product ID for consistency
    results.sort()
    
    # Write results to output file
    with open(OUTPUT_FILE, "w") as f:
        for result in results:
            f.write(f"{result}\n")
    
    print(f"\nDone! Results saved to {OUTPUT_FILE}")
    print(f"Processed {len(results)} products")

if __name__ == "__main__":
    main()
