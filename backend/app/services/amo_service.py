"""
AmoCRM Service - Main API integration
Handles all AmoCRM API v4 calls with retry logic and rate limiting
Converted from TypeScript NestJS service
"""
import os
import asyncio
import httpx
from typing import Dict, List, Optional, Any
from datetime import datetime
from loguru import logger
from app.services.amo_auth_service import AmoAuthService


class AmoService:
    """
    Main service for AmoCRM API interactions
    - Handles all API v4 endpoints
    - Retry logic with exponential backoff
    - Rate limiting (100ms between requests)
    - Auto token refresh on 401 errors
    """

    def __init__(self, auth_service: AmoAuthService):
        self.auth_service = auth_service
        self.base_url = f"https://{os.getenv('AMOCRM_BASE_DOMAIN', 'ibgpropertyhkt.amocrm.ru')}/api/v4"
        self.request_delay = 0.1  # 100ms between requests
        self.max_retries = 3
        self.cache: Dict[str, Any] = {}
        
        logger.info(f"🚀 AmoService initialized for {self.base_url}")

    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        data: Optional[Dict] = None,
        retry_count: int = 0
    ) -> Optional[Dict]:
        """
        Make HTTP request to AmoCRM API with retry logic
        """
        # Get valid access token
        token = await self.auth_service.get_access_token()
        if not token:
            logger.error("❌ No valid access token available")
            return None

        url = f"{self.base_url}/{endpoint}"
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                if method.upper() == "GET":
                    response = await client.get(url, headers=headers, params=params)
                elif method.upper() == "POST":
                    response = await client.post(url, headers=headers, json=data)
                else:
                    logger.error(f"❌ Unsupported HTTP method: {method}")
                    return None

                # Handle 401 - Token expired
                if response.status_code == 401:
                    # Only try to refresh once to avoid infinite loops
                    if retry_count == 0:
                        logger.warning("⚠️  Token expired (401), attempting ONE refresh...")
                        if await self.auth_service.refresh_access_token():
                            logger.info("✅ Token refreshed, retrying request...")
                            # Retry with new token
                            return await self._make_request(method, endpoint, params, data, retry_count + 1)
                        else:
                            logger.error("❌ Failed to refresh token - stopping retries")
                            logger.error(f"❌ Manual re-auth required: {self.auth_service.get_auth_url()}")
                            return None
                    else:
                        logger.error("❌ Token refresh already attempted - stopping to prevent loop")
                        return None

                # Handle 429 - Rate limit
                if response.status_code == 429:
                    retry_after = int(response.headers.get('Retry-After', 5))
                    logger.warning(f"⚠️  Rate limited (429), waiting {retry_after}s...")
                    await asyncio.sleep(retry_after)
                    if retry_count < self.max_retries:
                        return await self._make_request(method, endpoint, params, data, retry_count + 1)

                # Handle other errors
                if response.status_code >= 400:
                    response_text = response.text[:200] if response.text else "(empty response)"
                    logger.error(f"❌ API error {response.status_code} for {endpoint}: {response_text}")
                    if retry_count < self.max_retries:
                        await asyncio.sleep(2 ** retry_count)  # Exponential backoff
                        return await self._make_request(method, endpoint, params, data, retry_count + 1)
                    return None

                # Handle 204 No Content - this is normal for empty notes/events
                if response.status_code == 204:
                    logger.debug(f"Empty response for {endpoint} (204 No Content - normal for empty data)")
                    return {"_embedded": {}}  # Return empty structure to avoid None
                
                # Success - check response body before parsing
                # Ensure UTF-8 encoding for proper text decoding
                response_text = response.text
                if not response_text or not response_text.strip():
                    # For GET requests, empty body might be normal (204 handled above)
                    if method.upper() == "GET" and response.status_code == 200:
                        logger.debug(f"Empty response body for {endpoint} (status {response.status_code})")
                        return {"_embedded": {}}
                    logger.warning(f"⚠️  Empty response body for {endpoint} (status {response.status_code})")
                    return None
                
                try:
                    # Parse JSON - httpx handles UTF-8 automatically
                    return response.json()
                except ValueError as json_error:
                    logger.error(f"❌ JSON parse error for {endpoint}: {json_error}. Response: {response_text[:200]}")
                    return None

        except httpx.TimeoutException:
            logger.error(f"❌ Request timeout for {endpoint}")
            if retry_count < self.max_retries:
                await asyncio.sleep(2 ** retry_count)
                return await self._make_request(method, endpoint, params, data, retry_count + 1)
            return None

        except Exception as e:
            logger.error(f"❌ Request error: {e}")
            return None

    async def get_leads(self, filters: Optional[Dict] = None, limit: int = 250, page: int = 1) -> List[Dict]:
        """
        Get leads from AmoCRM
        """
        params = {
            "limit": min(limit, 250),  # AmoCRM max limit is 250
            "page": page,
            "with": "contacts"  # Include contacts in response
        }
        
        if filters:
            params.update(filters)

        response = await self._make_request("GET", "leads", params=params)
        
        if not response or not isinstance(response, dict):
            logger.warning(f"⚠️  Invalid response for get_leads (page {page}): {type(response)}")
            return []
        
        if "_embedded" in response and "leads" in response["_embedded"]:
            leads = response["_embedded"]["leads"]
            if isinstance(leads, list):
                return leads
            else:
                logger.warning(f"⚠️  Invalid leads type in response: {type(leads)}")
                return []
        
        logger.debug(f"⚠️  No leads in response for page {page}")
        return []

    async def get_deals_in_date_range(self, start_date: datetime, end_date: datetime) -> List[Dict]:
        """
        Get all deals within a date range
        Handles pagination automatically
        """
        all_leads = []
        page = 1
        max_pages = 40  # Safety limit
        
        start_timestamp = int(start_date.timestamp())
        end_timestamp = int(end_date.timestamp())
        
        logger.info(f"📥 Fetching leads from {start_date} to {end_date}")
        
        while page <= max_pages:
            filters = {
                "filter[updated_at][from]": start_timestamp,
                "filter[updated_at][to]": end_timestamp
            }
            
            leads = await self.get_leads(filters=filters, limit=250, page=page)
            
            if not leads:
                break
            
            all_leads.extend(leads)
            logger.info(f"  Page {page}: +{len(leads)} leads (total: {len(all_leads)})")
            
            if len(leads) < 250:  # Last page
                break
            
            page += 1
            await asyncio.sleep(self.request_delay)  # Rate limiting
        
        logger.info(f"✅ Total leads fetched: {len(all_leads)}")
        return all_leads

    async def get_lead_details(self, lead_id: int) -> Optional[Dict]:
        """Get detailed information about a specific lead"""
        response = await self._make_request("GET", f"leads/{lead_id}", params={"with": "contacts"})
        return response

    async def get_deal_events(self, lead_id: int) -> Optional[Dict]:
        """Get all events (notes) for a specific lead"""
        response = await self._make_request("GET", f"leads/{lead_id}/notes")
        return response

    async def get_users(self) -> Optional[Dict]:
        """Get all users from AmoCRM with groups"""
        # Check cache
        if "users" in self.cache:
            return self.cache["users"]
        
        # Request users with groups information
        # AmoCRM API возвращает группы в поле 'rights.group' или через параметр with=group
        response = await self._make_request("GET", "users", params={"with": "group,role"})
        
        if response:
            self.cache["users"] = response
        
        return response

    async def get_pipelines(self) -> Optional[Dict]:
        """Get all pipelines with statuses"""
        # Check cache
        if "pipelines" in self.cache:
            return self.cache["pipelines"]
        
        response = await self._make_request("GET", "leads/pipelines")
        
        if response:
            self.cache["pipelines"] = response
        
        return response

    async def get_custom_fields(self, entity_type: str = "leads") -> Optional[Dict]:
        """
        Get custom fields for an entity type
        entity_type: 'leads', 'contacts', 'companies', 'customers'
        """
        cache_key = f"custom_fields_{entity_type}"
        
        # Check cache
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        response = await self._make_request("GET", f"{entity_type}/custom_fields")
        
        if response:
            self.cache[cache_key] = response
        
        return response

    async def get_groups(self) -> Optional[Dict]:
        """
        Get all groups from AmoCRM
        NOTE: This endpoint may not be available in all AmoCRM accounts (returns 404).
        Groups are usually included in /users response with with=group parameter.
        """
        # Check cache
        if "groups" in self.cache:
            return self.cache["groups"]
        
        # AmoCRM API v4 endpoint for groups (may return 404 - this is normal)
        # Try to get groups, but don't log as error if 404
        response = await self._make_request("GET", "groups")
        
        # If 404, this is expected - groups come with users instead
        if not response:
            logger.debug("⚠️  /groups endpoint not available (404 is normal) - groups will be loaded from /users")
            return None
        
        if response:
            self.cache["groups"] = response
        
        return response

    def clear_cache(self) -> None:
        """Clear all cached data"""
        self.cache.clear()
        logger.info("🗑️  Cache cleared")

    async def get_contacts(self, lead_id: int) -> List[Dict]:
        """Get contacts associated with a lead"""
        response = await self._make_request("GET", f"leads/{lead_id}/links")
        
        if response and "_embedded" in response and "contacts" in response["_embedded"]:
            return response["_embedded"]["contacts"]
        
        return []
    
    async def get_contact_details(self, contact_id: int) -> Optional[Dict]:
        """Get full contact details with custom fields"""
        response = await self._make_request("GET", f"contacts/{contact_id}")
        return response

    async def get_user_details(self, user_id: int) -> Optional[Dict]:
        """Get user details including group information from AmoCRM API"""
        # Используем with=group чтобы получить информацию о группе пользователя
        response = await self._make_request("GET", f"users/{user_id}", params={"with": "group"})
        return response

    async def get_last_1200_leads(self) -> List[Dict]:
        """
        Get the last 1200 most recent leads from AmoCRM, sorted by updated_at DESC.
        This is used for the live dashboard to show the most recent deals directly from AmoCRM.
        
        Strategy:
        1. Fetch leads from last 180 days to TODAY (current moment)
        2. Use pagination to get enough leads (up to 1200)
        3. Sort all leads by updated_at DESC
        4. Return top 1200 most recent (up to today)
        """
        from datetime import datetime, timedelta
        
        # Get leads from the last 180 days up to TODAY (current moment)
        # This ensures we get the most recent deals including today
        end_date = datetime.now()  # Current moment (today, right now)
        start_date = end_date - timedelta(days=180)  # 180 days ago (6 months)
        
        start_timestamp = int(start_date.timestamp())
        end_timestamp = int(end_date.timestamp())  # Up to current moment (today)
        
        all_leads = []
        page = 1
        max_pages = 10  # Safety limit: max 10 pages = 2500 leads (enough for 1200)
        
        logger.info(f"📥 Fetching last 1200 leads from AmoCRM (from {start_date.date()} to {end_date.strftime('%Y-%m-%d %H:%M:%S')})")
        
        while page <= max_pages and len(all_leads) < 1500:  # Stop if we have enough leads (1500 to ensure we get 1200 after sorting)
            # Use filter by updated_at to get only recent leads
            params = {
                "limit": 250,  # AmoCRM max limit per request
                "page": page,
                "with": "contacts",  # Include contacts in response
                "filter[updated_at][from]": start_timestamp,
                "filter[updated_at][to]": end_timestamp
            }
            
            response = await self._make_request("GET", "leads", params=params)
            
            if not response or not isinstance(response, dict):
                logger.warning(f"⚠️  Invalid response for get_last_1200_leads (page {page})")
                break
            
            if "_embedded" in response and "leads" in response["_embedded"]:
                leads = response["_embedded"]["leads"]
                if not isinstance(leads, list):
                    logger.warning(f"⚠️  Invalid leads type in response: {type(leads)}")
                    break
                
                if not leads:  # No more leads
                    break
                
                all_leads.extend(leads)
                logger.debug(f"  Page {page}: +{len(leads)} leads (total: {len(all_leads)})")
                
                # If we got less than 250 leads, this is the last page
                if len(leads) < 250:
                    break
                
                page += 1
                await asyncio.sleep(self.request_delay)  # Rate limiting
            else:
                break
        
        if not all_leads:
            logger.warning("⚠️  No leads returned from AmoCRM API")
            return []
        
        logger.info(f"✅ Fetched {len(all_leads)} leads total, sorting by updated_at...")
        
        # Sort by updated_at DESC (most recent first)
        # Handle None values by putting them at the end
        leads_sorted = sorted(
            all_leads,
            key=lambda x: x.get('updated_at') or x.get('created_at') or 0,
            reverse=True
        )
        
        # Limit to exactly 1200 most recent
        result = leads_sorted[:1200]
        
        if result:
            # Log sample timestamps for debugging
            first_updated = result[0].get('updated_at')
            last_updated = result[-1].get('updated_at')
            if first_updated and last_updated:
                first_date = datetime.fromtimestamp(first_updated).strftime('%Y-%m-%d %H:%M:%S')
                last_date = datetime.fromtimestamp(last_updated).strftime('%Y-%m-%d %H:%M:%S')
                now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                logger.info(f"📊 Top 1200 leads: {first_date} (newest, up to {now_str}) to {last_date} (oldest)")
        
        return result

    async def health_check(self) -> Dict:
        """
        Check AmoCRM API connectivity and token validity
        """
        try:
            users = await self.get_users()
            
            return {
                "status": "healthy" if users else "unhealthy",
                "connected": users is not None,
                "token_valid": self.auth_service.is_token_valid(),
                "base_url": self.base_url,
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            logger.error(f"❌ Health check failed: {e}")
            return {
                "status": "unhealthy",
                "connected": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

