#!/usr/bin/env python3
"""
Master script to install dependencies and run all data fetching scripts in order.
This script will:
1. Install required dependencies
2. Run all scripts in the correct sequence
3. Show progress and results for each step
"""

import subprocess
import sys
import os
import time
from pathlib import Path

# Script configuration
SCRIPT_DIR = Path(__file__).parent
SCRIPTS = [
    {
        "name": "Fetch Product IDs",
        "file": "fetch_ids.py",
        "description": "Fetching all product IDs from the API",
        "output": "ids.txt"
    },
    {
        "name": "Fetch Available Dates", 
        "file": "fetch_available_dates.py",
        "description": "Getting first available date for each product",
        "output": "ids_with_dates.txt"
    },
    {
        "name": "Fetch Pricing Data",
        "file": "fetch_pricing_data.py", 
        "description": "Extracting ticket item IDs from pricing data",
        "output": "ids_with_ticket_items.txt"
    },
    {
        "name": "Create Temporary Orders",
        "file": "create_temp_orders.py",
        "description": "Creating temporary orders and getting order codes",
        "output": "ids_with_order_codes.txt"
    },
    {
        "name": "Fetch Order Forms",
        "file": "fetch_order_forms.py",
        "description": "Getting order forms data for each order",
        "output": "ids_with_order_forms.txt"
    }
]

def run_command(command, description):
    """Run a command and return success status."""
    print(f"\n{'='*60}")
    print(f"🔄 {description}")
    print(f"{'='*60}")
    print(f"Command: {command}")
    print("-" * 60)
    
    try:
        result = subprocess.run(command, shell=True, check=True, 
                              capture_output=False, text=True)
        print(f"✅ {description} - SUCCESS")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} - FAILED")
        print(f"Error: {e}")
        return False

def check_file_exists(filepath):
    """Check if a file exists and show its size."""
    if os.path.exists(filepath):
        size = os.path.getsize(filepath)
        lines = sum(1 for line in open(filepath, 'r'))
        print(f"📄 {filepath} - {lines:,} lines, {size:,} bytes")
        return True
    else:
        print(f"❌ {filepath} - NOT FOUND")
        return False

def install_dependencies():
    """Install required Python dependencies."""
    print("🔧 Installing Dependencies")
    print("=" * 60)
    
    dependencies = [
        "requests>=2.32.0",
        "concurrent-futures"  # Usually built-in, but just in case
    ]
    
    for dep in dependencies:
        print(f"Installing {dep}...")
        success = run_command(f"pip install {dep}", f"Install {dep}")
        if not success:
            print(f"⚠️  Warning: Failed to install {dep}")
    
    print("✅ Dependency installation completed")

def run_scripts():
    """Run all scripts in sequence."""
    print("\n🚀 Starting Data Fetching Pipeline")
    print("=" * 60)
    
    total_scripts = len(SCRIPTS)
    successful_scripts = 0
    
    for i, script in enumerate(SCRIPTS, 1):
        print(f"\n📋 Step {i}/{total_scripts}: {script['name']}")
        print(f"📝 {script['description']}")
        
        script_path = SCRIPT_DIR / script['file']
        output_path = SCRIPT_DIR / script['output']
        
        # Check if script exists
        if not script_path.exists():
            print(f"❌ Script not found: {script_path}")
            continue
        
        # Run the script
        start_time = time.time()
        success = run_command(f"python {script_path}", script['name'])
        end_time = time.time()
        
        if success:
            # Check if output file was created
            if check_file_exists(output_path):
                successful_scripts += 1
                duration = end_time - start_time
                print(f"⏱️  Completed in {duration:.1f} seconds")
            else:
                print(f"⚠️  Script completed but output file not found")
        else:
            print(f"❌ Script failed - stopping pipeline")
            break
    
    return successful_scripts, total_scripts

def show_summary(successful, total):
    """Show final summary."""
    print("\n" + "=" * 60)
    print("📊 PIPELINE SUMMARY")
    print("=" * 60)
    print(f"✅ Successful scripts: {successful}/{total}")
    print(f"❌ Failed scripts: {total - successful}/{total}")
    
    if successful == total:
        print("\n🎉 ALL SCRIPTS COMPLETED SUCCESSFULLY!")
        print("\n📁 Generated Files:")
        for script in SCRIPTS:
            output_path = SCRIPT_DIR / script['output']
            if output_path.exists():
                size = os.path.getsize(output_path)
                lines = sum(1 for line in open(output_path, 'r'))
                print(f"   📄 {script['output']} - {lines:,} lines, {size:,} bytes")
    else:
        print(f"\n⚠️  Pipeline incomplete - {total - successful} script(s) failed")
    
    print("\n" + "=" * 60)

def main():
    """Main function to run the entire pipeline."""
    print("🚀 GoodPass API Data Fetching Pipeline")
    print("=" * 60)
    print("This script will:")
    print("1. Install required dependencies")
    print("2. Run all data fetching scripts in sequence")
    print("3. Show progress and results")
    print("=" * 60)
    
    # Change to script directory
    os.chdir(SCRIPT_DIR)
    print(f"📁 Working directory: {os.getcwd()}")
    
    # Install dependencies
    install_dependencies()
    
    # Run scripts
    successful, total = run_scripts()
    
    # Show summary
    show_summary(successful, total)
    
    # Exit with appropriate code
    if successful == total:
        print("\n🎯 Pipeline completed successfully!")
        sys.exit(0)
    else:
        print(f"\n💥 Pipeline failed - {total - successful} script(s) failed")
        sys.exit(1)

if __name__ == "__main__":
    main()
