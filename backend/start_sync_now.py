"""
Direct sync execution script
"""
import requests
import time
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"

def wait_for_backend(max_wait=60):
    """Wait for backend to be ready"""
    print("Waiting for backend to start...")
    for i in range(max_wait):
        try:
            response = requests.get(f"{BASE_URL}/docs", timeout=2)
            if response.status_code == 200:
                print("✅ Backend is ready!")
                return True
        except:
            pass
        if i % 5 == 0:
            print(f"  Waiting... ({i}/{max_wait} seconds)")
        time.sleep(1)
    return False

def run_sync():
    """Run sync"""
    if not wait_for_backend():
        print("❌ Backend is not available. Please start it manually:")
        print("   cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000")
        return
    
    print("\n" + "="*80)
    print("STARTING FULL SYNCHRONIZATION")
    print("="*80)
    print(f"Period: 2025-06-01 to 2025-12-15")
    print(f"Reset: true")
    print()
    
    try:
        # Start sync
        print("Sending sync request...")
        response = requests.post(
            f"{BASE_URL}/amo-events/sync",
            params={
                "start_date": "2025-06-01",
                "end_date": "2025-12-15",
                "reset": "true"
            },
            timeout=30
        )
        response.raise_for_status()
        job_data = response.json()
        job_id = job_data.get("job_id")
        
        if not job_id:
            print("❌ ERROR: No job_id returned")
            print(f"Response: {json.dumps(job_data, indent=2)}")
            return
        
        print(f"✅ Sync started successfully!")
        print(f"Job ID: {job_id}")
        print(f"Status: {job_data.get('status', 'unknown')}")
        print()
        print("Monitoring progress (checking every 30 seconds)...")
        print("-"*80)
        
        # Monitor progress
        last_status = None
        check_count = 0
        max_checks = 200  # Max 100 minutes (200 * 30 sec)
        
        while check_count < max_checks:
            time.sleep(30)
            check_count += 1
            
            try:
                status_response = requests.get(
                    f"{BASE_URL}/amo-events/sync/status",
                    params={"job_id": job_id},
                    timeout=10
                )
                status_response.raise_for_status()
                status_data = status_response.json()
                
                if not status_data.get("success"):
                    print(f"❌ ERROR: {status_data.get('message', 'Unknown error')}")
                    break
                
                job_info = status_data.get("status", {})
                current_status = job_info.get("status", "unknown")
                progress = job_info.get("progress", {})
                
                timestamp = datetime.now().strftime("%H:%M:%S")
                print(f"\n[{timestamp}] Check #{check_count}")
                print(f"  Status: {current_status}")
                print(f"  Processed Leads: {progress.get('leads_processed', 0)}")
                print(f"  Saved Events: {progress.get('events_saved', progress.get('events_processed', 0))}")
                print(f"  Errors: {progress.get('errors', 0)}")
                
                if "last_checkpoint" in job_info and job_info["last_checkpoint"]:
                    print(f"  Last Checkpoint: {job_info['last_checkpoint']}")
                
                if "last_error" in job_info and job_info["last_error"]:
                    print(f"  ⚠️  Last Error: {job_info['last_error']}")
                
                # Check if completed or failed
                if current_status == "completed":
                    print("\n" + "="*80)
                    print("✅ SYNCHRONIZATION COMPLETED SUCCESSFULLY!")
                    print("="*80)
                    result = job_info.get("result", {})
                    print(f"Total Events Processed: {result.get('total', 0)}")
                    print(f"Errors: {result.get('errors', 0)}")
                    print(f"Completed At: {job_info.get('completed_at', 'N/A')}")
                    break
                elif current_status == "failed":
                    print("\n" + "="*80)
                    print("❌ SYNCHRONIZATION FAILED!")
                    print("="*80)
                    if "last_error" in job_info:
                        print(f"Error: {job_info['last_error']}")
                    if "error" in job_info:
                        print(f"Error Details: {job_info['error']}")
                    break
                elif current_status != last_status:
                    print(f"  → Status changed: {last_status} → {current_status}")
                
                last_status = current_status
                
            except requests.exceptions.RequestException as e:
                print(f"⚠️  Failed to get status (attempt {check_count}): {e}")
                if check_count >= 10:
                    print("Too many failed status checks. Stopping monitoring.")
                    break
            except KeyboardInterrupt:
                print("\n⚠️  Monitoring stopped by user.")
                break
        
        if check_count >= max_checks:
            print(f"\n⚠️  Maximum monitoring time reached ({max_checks * 30 / 60} minutes)")
            print("Sync may still be running. Check status manually:")
            print(f"  curl \"{BASE_URL}/amo-events/sync/status?job_id={job_id}\"")
        
    except requests.exceptions.RequestException as e:
        print(f"❌ ERROR: Failed to start sync: {e}")
        print("Make sure the backend is running on http://localhost:8000")
    except KeyboardInterrupt:
        print("\n⚠️  Sync interrupted by user.")
    except Exception as e:
        print(f"❌ UNEXPECTED ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    run_sync()

