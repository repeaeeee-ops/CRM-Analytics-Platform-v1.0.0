"""
AmoCRM Authentication Service
Handles OAuth 2.0 token management, auto-refresh, and token storage
Converted from TypeScript NestJS service
"""
import os
import json
import time
import asyncio
import httpx
from typing import Dict, Optional
from datetime import datetime
from loguru import logger
from pathlib import Path


class AmoAuthService:
    """
    Manages AmoCRM OAuth 2.0 authentication
    - Token storage in tokens.json
    - Auto-refresh every 12 hours
    - Fallback on 401 errors
    """

    def __init__(self):
        self.base_url = f"https://{os.getenv('AMOCRM_BASE_DOMAIN', 'ibgpropertyhkt.amocrm.ru')}"
        self.client_id = os.getenv('AMOCRM_CLIENT_ID')
        self.client_secret = os.getenv('AMOCRM_CLIENT_SECRET')
        self.redirect_uri = os.getenv('AMOCRM_REDIRECT_URI', '')
        
        # Tokens file path (same location as TypeScript version)
        self.tokens_file = Path(__file__).parent.parent.parent / "tokens.json"
        
        self.access_token: Optional[str] = None
        self.refresh_token: Optional[str] = None
        self.expires_at: int = 0
        
        # Validate environment variables
        self._validate_credentials()
        
        # Load existing tokens
        self._load_tokens()
        
        logger.info(f"🔐 AmoAuthService initialized for {self.base_url}")
    
    def _validate_credentials(self) -> None:
        """Validate that all required credentials are set"""
        missing = []
        
        if not self.client_id:
            missing.append('AMOCRM_CLIENT_ID')
        else:
            logger.info(f"✅ AMOCRM_CLIENT_ID loaded: {self.client_id[:10]}...{self.client_id[-4:]}")
        
        if not self.client_secret:
            missing.append('AMOCRM_CLIENT_SECRET')
        else:
            logger.info(f"✅ AMOCRM_CLIENT_SECRET loaded: {len(self.client_secret)} chars")
        
        if not self.redirect_uri:
            logger.warning("⚠️  AMOCRM_REDIRECT_URI is empty (using default)")
        else:
            logger.info(f"✅ AMOCRM_REDIRECT_URI loaded: {self.redirect_uri}")
        
        logger.info(f"✅ AMOCRM_BASE_DOMAIN: {os.getenv('AMOCRM_BASE_DOMAIN', 'ibgpropertyhkt.amocrm.ru')}")
        
        if missing:
            error_msg = f"❌ Missing required environment variables: {', '.join(missing)}"
            logger.error(error_msg)
            logger.error("❌ Please set these variables in .env file or environment")
            logger.error("❌ Example:")
            logger.error("   AMOCRM_CLIENT_ID=your-client-id")
            logger.error("   AMOCRM_CLIENT_SECRET=your-client-secret")
            logger.error("   AMOCRM_REDIRECT_URI=https://your-domain.amocrm.ru")
            raise ValueError(error_msg)

    def _load_tokens(self) -> None:
        """Load tokens from tokens.json file"""
        try:
            if self.tokens_file.exists():
                with open(self.tokens_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.access_token = data.get('access_token')
                    self.refresh_token = data.get('refresh_token')
                    
                    # Handle expires_at - can be timestamp (int) or date string
                    expires_at = data.get('expires_at', 0)
                    if isinstance(expires_at, str):
                        # Try to parse date string
                        try:
                            dt = datetime.fromisoformat(expires_at.replace('Z', '+00:00'))
                            self.expires_at = int(dt.timestamp())
                        except:
                            # If parsing fails, calculate from expires_in
                            expires_in = data.get('expires_in', 0)
                            if expires_in:
                                created_at = data.get('created_at')
                                if isinstance(created_at, str):
                                    try:
                                        dt = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                                        self.expires_at = int(dt.timestamp()) + expires_in
                                    except:
                                        self.expires_at = int(time.time()) + expires_in
                                else:
                                    self.expires_at = int(time.time()) + expires_in
                            else:
                                self.expires_at = 0
                    elif isinstance(expires_at, (int, float)):
                        self.expires_at = int(expires_at)
                    else:
                        # Calculate from expires_in if available
                        expires_in = data.get('expires_in', 0)
                        if expires_in:
                            created_at = data.get('created_at')
                            if isinstance(created_at, str):
                                try:
                                    from datetime import datetime
                                    dt = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                                    self.expires_at = int(dt.timestamp()) + expires_in
                                except:
                                    self.expires_at = int(time.time()) + expires_in
                            else:
                                self.expires_at = int(time.time()) + expires_in
                        else:
                            self.expires_at = 0
                    
                    logger.info(f"✅ Tokens loaded from {self.tokens_file}")
                    if self.expires_at > 0:
                        try:
                            expires_dt = datetime.fromtimestamp(self.expires_at)
                            logger.info(f"   Token expires at: {expires_dt.strftime('%Y-%m-%d %H:%M:%S')}")
                        except:
                            logger.info(f"   Token expires at: timestamp {self.expires_at}")
                    else:
                        logger.info("   Token expires at: Never")
            else:
                logger.warning(f"⚠️  Tokens file not found: {self.tokens_file}")
        except Exception as e:
            logger.error(f"❌ Error loading tokens: {e}")
            import traceback
            logger.error(traceback.format_exc())

    def _save_tokens(self, access_token: str, refresh_token: str, expires_in: int) -> None:
        """Save tokens to tokens.json file"""
        try:
            self.access_token = access_token
            self.refresh_token = refresh_token
            self.expires_at = int(time.time()) + expires_in
            
            data = {
                "access_token": access_token,
                "refresh_token": refresh_token,
                "expires_at": self.expires_at
            }
            
            with open(self.tokens_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"✅ Tokens saved to {self.tokens_file}")
        except Exception as e:
            logger.error(f"❌ Error saving tokens: {e}")

    async def get_access_token(self) -> Optional[str]:
        """
        Get valid access token
        Auto-refreshes if expired (but only once per call to avoid infinite loops)
        """
        # Check if token exists
        if not self.access_token or not self.refresh_token:
            logger.error("❌ No tokens available. Please authenticate first.")
            return None

        # Check if token is expired (with 5 minute buffer)
        if time.time() >= (self.expires_at - 300):
            # Only try to refresh once per call to avoid infinite loops
            logger.warning("⚠️  Access token expired or expiring soon")
            logger.warning("⚠️  Attempting ONE refresh, then continuing with existing token...")
            
            success = await self.refresh_access_token()
            
            if not success:
                logger.error("❌ Token refresh failed - continuing with expired token")
                logger.error("❌ API calls may fail until token is manually refreshed")
                logger.error(f"❌ To refresh manually, visit: {self.get_auth_url()}")
                # Return the existing token anyway - some cached/DB operations can still work
            else:
                logger.info("✅ Token refreshed successfully")

        return self.access_token

    async def refresh_access_token(self, retry_count: int = 0) -> bool:
        """
        Refresh access token using refresh token
        Returns True if successful
        Implements retry mechanism with exponential backoff
        """
        if not self.refresh_token:
            logger.error("❌ No refresh token available")
            return False

        # Validate required credentials
        if not self.client_id or not self.client_secret:
            logger.error("❌ Missing client_id or client_secret in environment variables")
            return False

        max_retries = 3
        retry_delay = 2 ** retry_count  # Exponential backoff: 1s, 2s, 4s

        try:
            # AmoCRM OAuth v2 endpoint - use account subdomain, not developers.amocrm.ru
            # The endpoint should be on the account's subdomain
            oauth_url = f"{self.base_url}/oauth2/access_token"
            
            payload = {
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "grant_type": "refresh_token",
                "refresh_token": self.refresh_token,
                "redirect_uri": self.redirect_uri
            }
            
            logger.info(f"🔄 Attempting token refresh (attempt {retry_count + 1}/{max_retries + 1})...")
            logger.debug(f"   client_id: {self.client_id[:10]}... (masked)")
            logger.debug(f"   grant_type: refresh_token")
            logger.debug(f"   redirect_uri: {self.redirect_uri}")
            
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(
                    oauth_url,
                    json=payload,
                    headers={
                        "Content-Type": "application/json",
                        "User-Agent": "CRM Analytics Platform/1.0"
                    }
                )

                logger.info(f"   Response status: {response.status_code}")
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Validate response contains required fields
                    if not data.get('access_token') or not data.get('refresh_token'):
                        logger.error(f"❌ Invalid response: missing access_token or refresh_token")
                        logger.debug(f"   Response data: {data}")
                        return False
                    
                    self._save_tokens(
                        access_token=data['access_token'],
                        refresh_token=data['refresh_token'],
                        expires_in=data.get('expires_in', 86400)  # Default 24h if not provided
                    )
                    logger.info("✅ Access token refreshed successfully")
                    logger.info(f"   New token expires in {data.get('expires_in', 'unknown')} seconds")
                    return True
                    
                elif response.status_code == 400:
                    # Bad request - log details for debugging
                    response_text = response.text
                    logger.error(f"❌ Token refresh failed with 400 Bad Request")
                    logger.error(f"   Response: {response_text}")
                    
                    # Try to parse error details
                    try:
                        error_data = response.json()
                        error_hint = error_data.get('hint', 'No hint provided')
                        error_message = error_data.get('message', 'No message')
                        logger.error(f"   Error: {error_message}")
                        logger.error(f"   Hint: {error_hint}")
                    except:
                        pass
                    
                    # Retry with delay if we haven't exceeded max retries
                    if retry_count < max_retries:
                        logger.warning(f"⏳ Retrying in {retry_delay} seconds...")
                        await asyncio.sleep(retry_delay)
                        return await self.refresh_access_token(retry_count + 1)
                    else:
                        logger.error("❌ Max retries exceeded for token refresh")
                        return False
                        
                elif response.status_code == 401:
                    # Unauthorized - refresh token is invalid
                    logger.error(f"❌ Token refresh failed with 401 Unauthorized")
                    logger.error(f"   Refresh token is invalid or expired")
                    logger.error(f"   Manual re-authentication required")
                    logger.error(f"   Visit: {self.get_auth_url()}")
                    # Don't retry on 401 - it won't help
                    return False
                    
                else:
                    logger.error(f"❌ Token refresh failed: {response.status_code}")
                    logger.error(f"   Response: {response.text}")
                    
                    # Retry for server errors (5xx)
                    if response.status_code >= 500 and retry_count < max_retries:
                        logger.warning(f"⏳ Server error, retrying in {retry_delay} seconds...")
                        await asyncio.sleep(retry_delay)
                        return await self.refresh_access_token(retry_count + 1)
                    
                    return False

        except httpx.TimeoutException:
            logger.error(f"❌ Token refresh timeout")
            if retry_count < max_retries:
                logger.warning(f"⏳ Retrying in {retry_delay} seconds...")
                await asyncio.sleep(retry_delay)
                return await self.refresh_access_token(retry_count + 1)
            return False
            
        except Exception as e:
            logger.error(f"❌ Error refreshing token: {e}")
            logger.exception(e)  # Log full stack trace
            
            if retry_count < max_retries:
                logger.warning(f"⏳ Retrying in {retry_delay} seconds...")
                await asyncio.sleep(retry_delay)
                return await self.refresh_access_token(retry_count + 1)
            
            return False

    async def get_token_from_code(self, code: str) -> bool:
        """
        Exchange authorization code for access token
        Used for initial authentication
        """
        if not self.client_id or not self.client_secret:
            logger.error("❌ Missing client_id or client_secret in environment variables")
            return False
            
        try:
            # AmoCRM OAuth v2 endpoint - use account subdomain
            oauth_url = f"{self.base_url}/oauth2/access_token"
            
            payload = {
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": self.redirect_uri
            }
            
            logger.info("🔐 Exchanging authorization code for access token...")
            logger.debug(f"   client_id: {self.client_id[:10]}... (masked)")
            logger.debug(f"   redirect_uri: {self.redirect_uri}")
            
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(
                    oauth_url,
                    json=payload,
                    headers={
                        "Content-Type": "application/json",
                        "User-Agent": "CRM Analytics Platform/1.0"
                    }
                )

                logger.info(f"   Response status: {response.status_code}")
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Validate response
                    if not data.get('access_token') or not data.get('refresh_token'):
                        logger.error(f"❌ Invalid response: missing access_token or refresh_token")
                        return False
                    
                    self._save_tokens(
                        access_token=data['access_token'],
                        refresh_token=data['refresh_token'],
                        expires_in=data.get('expires_in', 86400)
                    )
                    logger.info("✅ Successfully authenticated with AmoCRM")
                    return True
                else:
                    logger.error(f"❌ Authentication failed: {response.status_code}")
                    logger.error(f"   Response: {response.text}")
                    
                    # Try to parse error details
                    try:
                        error_data = response.json()
                        logger.error(f"   Error: {error_data.get('message', 'No message')}")
                        logger.error(f"   Hint: {error_data.get('hint', 'No hint')}")
                    except:
                        pass
                    
                    return False

        except Exception as e:
            logger.error(f"❌ Error during authentication: {e}")
            logger.exception(e)
            return False

    def get_auth_url(self) -> str:
        """
        Generate OAuth authorization URL
        User should visit this URL to get authorization code
        """
        return (
            f"{self.base_url}/oauth"
            f"?client_id={self.client_id}"
            f"&redirect_uri={self.redirect_uri}"
            f"&response_type=code"
        )

    def is_token_valid(self) -> bool:
        """Check if current token is valid (not expired)"""
        return (
            self.access_token is not None and
            self.refresh_token is not None and
            time.time() < (self.expires_at - 300)  # 5 minute buffer
        )

    def get_token_info(self) -> Dict:
        """Get information about current tokens"""
        return {
            "has_access_token": self.access_token is not None,
            "has_refresh_token": self.refresh_token is not None,
            "expires_at": self.expires_at,
            "is_valid": self.is_token_valid(),
            "time_until_expiry": max(0, self.expires_at - int(time.time())) if self.expires_at else 0
        }

    async def revoke_tokens(self) -> bool:
        """
        Revoke current access and refresh tokens
        Returns True if successful
        """
        if not self.access_token:
            logger.warning("⚠️  No access token to revoke")
            return False
        
        try:
            revoke_url = f"{self.base_url}/oauth2/revoke"
            
            payload = {
                "token": self.access_token,
                "token_type_hint": "access_token"
            }
            
            logger.info("🔄 Revoking access token...")
            
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    revoke_url,
                    json=payload,
                    headers={
                        "Content-Type": "application/json",
                        "User-Agent": "CRM Analytics Platform/1.0"
                    }
                )
                
                if response.status_code in [200, 204]:
                    logger.info("✅ Tokens revoked successfully")
                    self.clear_tokens()
                    return True
                else:
                    logger.warning(f"⚠️  Token revocation returned status {response.status_code}")
                    # Clear tokens anyway
                    self.clear_tokens()
                    return False
                    
        except Exception as e:
            logger.error(f"❌ Error revoking tokens: {e}")
            # Clear tokens anyway
            self.clear_tokens()
            return False

    def clear_tokens(self) -> None:
        """Clear all tokens from memory and file"""
        try:
            self.access_token = None
            self.refresh_token = None
            self.expires_at = 0
            
            # Remove tokens file if it exists
            if self.tokens_file.exists():
                self.tokens_file.unlink()
                logger.info(f"✅ Tokens file removed: {self.tokens_file}")
            
            logger.info("✅ All tokens cleared")
        except Exception as e:
            logger.error(f"❌ Error clearing tokens: {e}")

    def needs_authentication(self) -> bool:
        """Check if authentication is needed (no tokens or tokens expired)"""
        if not self.access_token or not self.refresh_token:
            return True
        
        # Check if token is expired (with 5 minute buffer)
        if time.time() >= (self.expires_at - 300):
            return True
        
        return False

    def get_auth_status(self) -> Dict:
        """Get detailed authentication status"""
        token_info = self.get_token_info()
        
        return {
            **token_info,
            "needs_authentication": self.needs_authentication(),
            "auth_url": self.get_auth_url() if self.needs_authentication() else None,
            "base_url": self.base_url,
            "has_credentials": bool(self.client_id and self.client_secret),
            "tokens_file_exists": self.tokens_file.exists()
        }

