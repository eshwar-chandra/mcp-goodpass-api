#!/usr/bin/env python3
import requests
import time
import json
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from queue import Queue

TOKEN = "gp_wC67TCERBy3ROJnRDsUDgyL97ligWXY6fqHpm4QTNa4"
BASE_URL = "https://partner-api.goodpass.club/v1/products"
INPUT_FILE = "product details/script/ids_with_dates.txt"
OUTPUT_FILE = "product details/script/ids_with_ticket_items.txt"
MAX_WORKERS = 10  # Number of concurrent threads

session = requests.Session()
session.headers.update({"Authorization": f"Bearer {TOKEN}"})

# Thread-safe counter and results list
results_lock = threading.Lock()
processed_count = 0
results = []

def get_ticket_item_id(product_id, date):
    """Fetch pricing data for a product and date, extract ticket item ID."""
    url = f"{BASE_URL}/{product_id}/prices"
    params = {"date": date}
    
    try:
        resp = session.get(url, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        
        ticket_item_ids = []
        
        # Extract ticket item IDs from the response
        slots = data.get("slots", {})
        for slot_id, slot_data in slots.items():
            options = slot_data.get("options", {})
            for option_id, option_data in options.items():
                items = option_data.get("items", [])
                for item in items:
                    if item.get("type") == "TICKET":
                        return item.get("id")
        
        return None
        
    except requests.exceptions.RequestException as e:
        print(f"Error fetching pricing for {product_id} on {date}: {e}")
        return None
    except (KeyError, IndexError) as e:
        print(f"Error parsing pricing response for {product_id} on {date}: {e}")
        return None

def process_product_data(line):
    """Process a single line from the input file."""
    global processed_count
    
    line = line.strip()
    if not line or "No dates available" in line:
        return None
    
    try:
        product_id, date = line.split("|")
        ticket_item_id = get_ticket_item_id(product_id, date)
        
        with results_lock:
            processed_count += 1
            if processed_count % 100 == 0:
                print(f"Processed {processed_count} products...")
        
        if ticket_item_ids:
            return f"{product_id}|{date}|{','.join(ticket_item_ids)}"
        else:
            return f"{product_id}|{date}|No ticket items found"
            
    except ValueError:
        print(f"Invalid line format: {line}")
        return None

def main():
    # Read product IDs and dates from the input file
    try:
        with open(INPUT_FILE, "r") as f:
            lines = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"Error: {INPUT_FILE} not found. Please run fetch_available_dates.py first.")
        return
    
    print(f"Processing {len(lines)} product entries with multithreading...")
    print(f"Using {MAX_WORKERS} concurrent threads")
    
    # Process with multithreading
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # Submit all tasks
        future_to_line = {executor.submit(process_product_data, line): line for line in lines}
        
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
    print(f"Processed {len(results)} products with pricing data")
    
    # Show some statistics
    with_tickets = sum(1 for r in results if "No ticket items found" not in r)
    without_tickets = len(results) - with_tickets
    
    print(f"Products with ticket items: {with_tickets}")
    print(f"Products without ticket items: {without_tickets}")

if __name__ == "__main__":
    main()
