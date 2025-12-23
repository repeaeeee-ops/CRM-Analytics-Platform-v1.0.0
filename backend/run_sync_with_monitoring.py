"""
Script to run sync and monitor progress
"""
import requests
import time
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"

def check_backend():
    """Check if backend is running"""
    try:
        response = requests.get(f"{BASE_URL}/docs", timeout=5)
        return response.status_code == 200
    except:
        return False

def run_sync():
    """Run sync and monitor progress"""
    if not check_backend():
        print("ERROR: Backend is not running. Please start it first.")
        print("Command: cd backend && python app/main.py")
        return
    
    print("=" * 80)
    print("Starting Full Synchronization")
    print("=" * 80)
    print(f"Period: 2025-06-01 to 2025-12-15")
    print(f"Reset: true (checkpoint will be reset)")
    print()
    
    # Start sync
    try:
        response = requests.post(
            f"{BASE_URL}/amo-events/sync",
            params={
                "start_date": "2025-06-01",
                "end_date": "2025-12-15",
                "reset": "true"
            },
            timeout=10
        )
        response.raise_for_status()
        job_data = response.json()
        job_id = job_data.get("job_id")
        
        if not job_id:
            print("ERROR: No job_id returned")
            print(f"Response: {json.dumps(job_data, indent=2)}")
            return
        
        print(f"✅ Sync started successfully!")
        print(f"Job ID: {job_id}")
        print(f"Status: {job_data.get('status', 'unknown')}")
        print()
        print("Monitoring progress (checking every 30 seconds)...")
        print("-" * 80)
        
        # Monitor progress
        last_status = None
        check_count = 0
        while True:
            time.sleep(30)
            check_count += 1
            
            try:
                status_response = requests.get(
                    f"{BASE_URL}/amo-events/sync/status",
                    params={"job_id": job_id},
                    timeout=5
                )
                status_response.raise_for_status()
                status_data = status_response.json()
                
                if not status_data.get("success"):
                    print(f"ERROR: {status_data.get('message', 'Unknown error')}")
                    break
                
                job_info = status_data.get("status", {})
                current_status = job_info.get("status", "unknown")
                progress = job_info.get("progress", {})
                
                timestamp = datetime.now().strftime("%H:%M:%S")
                print(f"[{timestamp}] Check #{check_count}")
                print(f"  Status: {current_status}")
                print(f"  Processed Leads: {progress.get('leads_processed', 0)}")
                print(f"  Saved Events: {progress.get('events_saved', progress.get('events_processed', 0))}")
                print(f"  Errors: {progress.get('errors', 0)}")
                
                if "last_checkpoint" in job_info:
                    print(f"  Last Checkpoint: {job_info['last_checkpoint']}")
                
                if "last_error" in job_info:
                    print(f"  Last Error: {job_info['last_error']}")
                
                print()
                
                # Check if completed or failed
                if current_status == "completed":
                    print("=" * 80)
                    print("✅ Synchronization completed successfully!")
                    print("=" * 80)
                    result = job_info.get("result", {})
                    print(f"Total Events: {result.get('total', 0)}")
                    print(f"Errors: {result.get('errors', 0)}")
                    break
                elif current_status == "failed":
                    print("=" * 80)
                    print("❌ Synchronization failed!")
                    print("=" * 80)
                    if "last_error" in job_info:
                        print(f"Error: {job_info['last_error']}")
                    break
                elif current_status != last_status:
                    print(f"Status changed: {last_status} → {current_status}")
                
                last_status = current_status
                
            except requests.exceptions.RequestException as e:
                print(f"ERROR: Failed to get status: {e}")
                if check_count >= 10:  # Stop after 10 failed checks
                    print("Too many failed status checks. Stopping monitoring.")
                    break
            except KeyboardInterrupt:
                print("\nMonitoring stopped by user.")
                break
        
    except requests.exceptions.RequestException as e:
        print(f"ERROR: Failed to start sync: {e}")
        print("Make sure the backend is running on http://localhost:8000")
    except KeyboardInterrupt:
        print("\nSync interrupted by user.")

if __name__ == "__main__":
    run_sync()

