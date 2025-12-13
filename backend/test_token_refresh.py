import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.amo_auth_service import AmoAuthService

async def main():
    print("=" * 60)
    print("Testing Token Refresh")
    print("=" * 60)
    print()
    
    auth = AmoAuthService()
    
    info = auth.get_token_info()
    print(f"Token valid: {info['is_valid']}")
    print(f"Has refresh_token: {info['has_refresh_token']}")
    print(f"Expires at: {info['expires_at']}")
    print(f"Time until expiry: {info['time_until_expiry']}s")
    print()
    
    print("Attempting refresh...")
    print()
    
    success = await auth.refresh_access_token()
    
    print()
    if success:
        print("SUCCESS - Token refreshed!")
        new_info = auth.get_token_info()
        print(f"New expiry: {new_info['time_until_expiry']}s")
    else:
        print("FAILED - Could not refresh token")
        print()
        print("Reason: Refresh token is expired or invalid")
        print()
        print("Authorization URL:")
        print(auth.get_auth_url())

if __name__ == "__main__":
    asyncio.run(main())

