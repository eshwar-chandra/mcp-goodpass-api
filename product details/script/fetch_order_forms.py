#!/usr/bin/env python3
import requests
import time
import json
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

TOKEN = "gp_wC67TCERBy3ROJnRDsUDgyL97ligWXY6fqHpm4QTNa4"
BASE_URL = "https://partner-api.goodpass.club/v1/orders"
INPUT_FILE = "product details/script/ids_with_order_codes.txt"
OUTPUT_FILE = "product details/script/ids_with_order_forms.txt"
MAX_WORKERS = 10  # Number of concurrent threads

session = requests.Session()
session.headers.update({"Authorization": f"Bearer {TOKEN}"})

# Thread-safe counter and results list
results_lock = threading.Lock()
processed_count = 0
results = []

def get_order_forms(order_id):
    """Fetch order forms for an order ID and return the response data."""
    url = f"{BASE_URL}/{order_id}/forms"
    
    try:
        resp = session.get(url, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        
        # Return the response data if it's not empty
        if data and len(data) > 0:
            return data
        else:
            return None
            
    except requests.exceptions.RequestException as e:
        print(f"Error fetching forms for order {order_id}: {e}")
        return None
    except (KeyError, IndexError) as e:
        print(f"Error parsing forms response for order {order_id}: {e}")
        return None

def process_order_forms(line):
    """Process a single line from the input file."""
    global processed_count
    
    line = line.strip()
    if not line or "Order creation failed" in line:
        return None
    
    try:
        parts = line.split("|")
        if len(parts) != 4:
            print(f"Invalid line format: {line}")
            return None
            
        product_id, date, ticket_id, order_code = parts
        
        # Skip if order creation failed
        if order_code == "Order creation failed":
            return None
        
        # Fetch order forms
        forms_data = get_order_forms(order_code)
        
        with results_lock:
            processed_count += 1
            if processed_count % 50 == 0:
                print(f"Processed {processed_count} order forms...")
        
        if forms_data:
            # Convert forms data to JSON string for storage
            forms_json = json.dumps(forms_data, separators=(',', ':'))
            return f"{product_id}|{date}|{ticket_id}|{order_code}|{forms_json}"
        else:
            return f"{product_id}|{date}|{ticket_id}|{order_code}|No forms data"
            
    except ValueError as e:
        print(f"Error processing line {line}: {e}")
        return None

def main():
    # Read product IDs, dates, ticket IDs, and order codes from the input file
    try:
        with open(INPUT_FILE, "r") as f:
            lines = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"Error: {INPUT_FILE} not found. Please run create_temp_orders.py first.")
        return
    
    print(f"Fetching order forms for {len(lines)} orders with multithreading...")
    print(f"Using {MAX_WORKERS} concurrent threads")
    
    # Process with multithreading
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # Submit all tasks
        future_to_line = {executor.submit(process_order_forms, line): line for line in lines}
        
        # Collect results as they complete
        for future in as_completed(future_to_line):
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
    print(f"Processed {len(results)} order forms requests")
    
    # Show some statistics
    with_forms = sum(1 for r in results if "No forms data" not in r)
    without_forms = len(results) - with_forms
    
    print(f"Orders with forms data: {with_forms}")
    print(f"Orders without forms data: {without_forms}")

if __name__ == "__main__":
    main()
