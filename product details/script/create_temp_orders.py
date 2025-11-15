#!/usr/bin/env python3
import requests
import time
import json
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

TOKEN = "gp_wC67TCERBy3ROJnRDsUDgyL97ligWXY6fqHpm4QTNa4"
BASE_URL = "https://partner-api.goodpass.club/v1/orders/temp"
INPUT_FILE = "product details/script/ids_with_ticket_items.txt"
OUTPUT_FILE = "product details/script/ids_with_order_codes.txt"
MAX_WORKERS = 10  # Number of concurrent threads
USERCODE = "OA5A6F3EB0C4EC11EE8AFE9D8CC3F6167D"

session = requests.Session()
session.headers.update({
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
})

# Thread-safe counter and results list
results_lock = threading.Lock()
processed_count = 0
results = []

def create_temp_order(product_id, date, ticket_item_ids):
    """Create a temporary order and return the order code."""
    
    # Use only the first ticket item ID
    if not ticket_item_ids:
        return None
    
    first_ticket_id = ticket_item_ids[0]
    
    # Create ticket selections dictionary with only the first ticket
    ticket_selections = {
        first_ticket_id: 1  # Quantity of 1 for the first ticket only
    }
    
    payload = {
        "productId": product_id,
        "date": date,
        "ticketSelections": ticket_selections,
        "usercode": USERCODE
    }
    
    try:
        resp = session.post(BASE_URL, json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        
        # Extract order code from the response
        order_code = data.get("orderCode")
        return order_code
        
    except requests.exceptions.RequestException as e:
        print(f"Error creating order for {product_id} on {date}: {e}")
        return None
    except (KeyError, IndexError) as e:
        print(f"Error parsing order response for {product_id} on {date}: {e}")
        return None

def process_order_data(line):
    """Process a single line from the input file."""
    global processed_count
    
    line = line.strip()
    if not line or "No ticket items found" in line:
        return None
    
    try:
        parts = line.split("|")
        if len(parts) != 3:
            print(f"Invalid line format: {line}")
            return None
            
        product_id, date, ticket_items_str = parts
        
        # Parse ticket item IDs
        if ticket_items_str and ticket_items_str != "No ticket items found":
            ticket_item_ids = [tid.strip() for tid in ticket_items_str.split(",") if tid.strip()]
        else:
            return None
        
        # Get the first ticket item ID
        first_ticket_id = ticket_item_ids[0] if ticket_item_ids else None
        if not first_ticket_id:
            return None
        
        # Create temporary order
        order_code = create_temp_order(product_id, date, ticket_item_ids)
        
        with results_lock:
            processed_count += 1
            if processed_count % 50 == 0:
                print(f"Processed {processed_count} orders...")
        
        if order_code:
            return f"{product_id}|{date}|{first_ticket_id}|{order_code}"
        else:
            return f"{product_id}|{date}|{first_ticket_id}|Order creation failed"
            
    except ValueError as e:
        print(f"Error processing line {line}: {e}")
        return None

def main():
    # Read product IDs, dates, and ticket items from the input file
    try:
        with open(INPUT_FILE, "r") as f:
            lines = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"Error: {INPUT_FILE} not found. Please run fetch_pricing_data.py first.")
        return
    
    print(f"Creating temporary orders for {len(lines)} product entries with multithreading...")
    print(f"Using {MAX_WORKERS} concurrent threads")
    
    # Process with multithreading
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        # Submit all tasks
        future_to_line = {executor.submit(process_order_data, line): line for line in lines}
        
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
    print(f"Processed {len(results)} order creation attempts")
    
    # Show some statistics
    successful_orders = sum(1 for r in results if "Order creation failed" not in r)
    failed_orders = len(results) - successful_orders
    
    print(f"Successful orders: {successful_orders}")
    print(f"Failed orders: {failed_orders}")

if __name__ == "__main__":
    main()
