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
from app.services.sync_utils import RateLimiter, request_with_retry


class AmoService:
    """
    Main service for AmoCRM API interactions
    - Handles all API v4 endpoints
    - Retry logic with exponential backoff
    - Rate limiting (100ms between requests)
    - Auto token refresh on 401 errors
    """

    def __init__(self, auth_service: AmoAuthService, rate_limiter: Optional[RateLimiter] = None, concurrency: int = 25):
        self.auth_service = auth_service
        self.base_url = f"https://{os.getenv('AMOCRM_BASE_DOMAIN', 'ibgpropertyhkt.amocrm.ru')}/api/v4"
        self.request_delay = 0.1  # 100ms between requests (deprecated, use rate_limiter)
        self.max_retries = 3
        self.cache: Dict[str, Any] = {}
        
        # Rate limiter: use provided or create default (50 rps for AmoCRM)
        self.rate_limiter = rate_limiter or RateLimiter(rps=50.0)
        
        # Concurrency control
        self.concurrency = concurrency
        self.semaphore = asyncio.Semaphore(concurrency)
        
        # Shared HTTP client for connection reuse
        self._client: Optional[httpx.AsyncClient] = None
        
        # Cache for reference data (users, pipelines, etc.) - persistent across requests
        self._reference_cache: Dict[str, Any] = {}
        self._lead_cache: Dict[int, Dict] = {}  # Cache for lead details within one sync run
        
        logger.info(f"🚀 AmoService initialized for {self.base_url} with rate limiter: {self.rate_limiter.rps} rps, concurrency: {concurrency}")
    
    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create shared HTTP client"""
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=httpx.Timeout(connect=5.0, read=30.0, write=30.0, pool=5.0))
        return self._client
    
    async def close(self):
        """Close HTTP client (call when done)"""
        if self._client:
            await self._client.aclose()
            self._client = None

    async def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        data: Optional[Dict] = None,
        retry_count: int = 0,
        use_semaphore: bool = True
    ) -> Optional[Dict]:
        """
        Make HTTP request to AmoCRM API with retry logic and rate limiting
        Uses sync_utils.request_with_retry for robust error handling
        Supports concurrent requests with semaphore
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

        # Get shared HTTP client
        client = await self._get_client()
        
        # Use semaphore for concurrency control
        async def _do_request():
            return await request_with_retry(
                client=client,
                method=method,
                url=url,
                limiter=self.rate_limiter,
                max_attempts=self.max_retries + 1,  # +1 because we start at 0
                base_timeout=(5, 30),
                headers=headers,
                params=params,
                json_data=data
            )
        
        if use_semaphore:
            async with self.semaphore:
                response = await _do_request()
        else:
            response = await _do_request()
        
        if response is None:
            logger.error(f"❌ Request failed: response is None for {endpoint}")
            logger.error(f"   URL: {url}")
            if params:
                logger.error(f"   Params: {params}")
            return None
        
        # Log response status for debugging
        if response.status_code >= 400:
            logger.warning(f"⚠️  API response status {response.status_code} for {endpoint}")
            if response.status_code != 204:  # 204 is normal for empty data
                try:
                    error_text = response.text[:500] if hasattr(response, 'text') else "No error text"
                    logger.warning(f"   Error details: {error_text}")
                except:
                    pass
        
        # Handle 401 - Token expired (special handling for auth)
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

        # Handle 204 No Content - this is normal for empty notes/events
        if response.status_code == 204:
            logger.debug(f"Empty response for {endpoint} (204 No Content - normal for empty data)")
            return {"_embedded": {}}  # Return empty structure to avoid None
        
        # Success - check response body before parsing
        response_text = response.text
        if not response_text or not response_text.strip():
            # For GET requests, empty body might be normal (204 handled above)
            if method.upper() == "GET" and response.status_code == 200:
                logger.debug(f"Empty response body for {endpoint} (status {response.status_code})")
                return {"_embedded": {}}
            logger.warning(f"⚠️  Empty response body for {endpoint} (status {response.status_code})")
            self.rate_limiter.release()
            return None
        
        try:
            # Parse JSON - httpx handles UTF-8 automatically
            result = response.json()
            self.rate_limiter.release()
            return result
        except ValueError as json_error:
            logger.error(f"❌ JSON parse error for {endpoint}: {json_error}. Response: {response_text[:200]}")
            self.rate_limiter.release()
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

    async def get_deals_in_date_range(self, start_date: datetime, end_date: datetime, max_pages: int = 1000) -> List[Dict]:
        """
        Get all deals within a date range
        Handles pagination automatically
        
        Args:
            start_date: Start date for filtering
            end_date: End date for filtering
            max_pages: Maximum number of pages to fetch (default 1000 = 250,000 leads per period)
        """
        all_leads = []
        page = 1
        
        start_timestamp = int(start_date.timestamp())
        end_timestamp = int(end_date.timestamp())
        
        logger.info(f"📥 Fetching leads from {start_date.date()} to {end_date.date()} (max {max_pages} pages)")
        
        while page <= max_pages:
            filters = {
                "filter[updated_at][from]": start_timestamp,
                "filter[updated_at][to]": end_timestamp
            }
            
            leads = await self.get_leads(filters=filters, limit=250, page=page)
            
            if not leads:
                break
            
            all_leads.extend(leads)
            if page % 10 == 0 or len(leads) < 250:
                logger.info(f"  Page {page}: +{len(leads)} leads (total: {len(all_leads)})")
            
            if len(leads) < 250:  # Last page
                break
            
            page += 1
            # Rate limiting is handled by RateLimiter in _make_request
        
        logger.info(f"✅ Total leads fetched for period: {len(all_leads)}")
        return all_leads

    async def get_all_leads(self, max_pages: int = 5000) -> List[Dict]:
        """
        Get ALL leads from AmoCRM without any date filters
        Handles pagination automatically until no more leads are available
        This method is used for full synchronization without filtering
        
        Args:
            max_pages: Maximum number of pages to fetch (default 5000 = 1,250,000 leads)
        """
        all_leads = []
        page = 1
        
        logger.info(f"📥 Fetching ALL leads from AmoCRM (no date filters, max {max_pages} pages)")
        
        while page <= max_pages:
            # Get leads without any filters - this will return all available leads
            leads = await self.get_leads(filters=None, limit=250, page=page)
            
            if not leads or len(leads) == 0:
                logger.info(f"  Page {page}: No more leads found, stopping pagination")
                break
            
            all_leads.extend(leads)
            if page % 10 == 0 or len(leads) < 250:
                logger.info(f"  Page {page}: +{len(leads)} leads (total: {len(all_leads)})")
            
            # If we got less than 250 leads, this is the last page
            if len(leads) < 250:
                logger.info(f"  Last page reached (got {len(leads)} leads, less than 250)")
                break
            
            page += 1
            # Rate limiting is handled by RateLimiter in _make_request
        
        logger.info(f"✅ Total leads fetched (no filters): {len(all_leads)}")
        return all_leads

    async def get_lead_details(self, lead_id: int, use_cache: bool = True) -> Optional[Dict]:
        """Get detailed information about a specific lead (cached within sync run)"""
        # Check cache if enabled
        if use_cache and lead_id in self._lead_cache:
            return self._lead_cache[lead_id]
        
        response = await self._make_request("GET", f"leads/{lead_id}", params={"with": "contacts"})
        
        # Cache result if successful
        if use_cache and response:
            self._lead_cache[lead_id] = response
        
        return response
    
    def clear_lead_cache(self) -> None:
        """Clear lead cache (call between sync runs)"""
        self._lead_cache.clear()

    async def get_deal_events(self, lead_id: int) -> Optional[Dict]:
        """Get all events (notes) for a specific lead"""
        response = await self._make_request("GET", f"leads/{lead_id}/notes")
        return response

    async def get_users(self) -> Optional[Dict]:
        """Get all users from AmoCRM with groups (cached)"""
        # Check persistent cache first
        cache_key = "users"
        if cache_key in self._reference_cache:
            return self._reference_cache[cache_key]
        
        # Check session cache
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        # Request users with groups information
        # AmoCRM API возвращает группы в поле 'rights.group' или через параметр with=group
        response = await self._make_request("GET", "users", params={"with": "group,role"})
        
        if response:
            self.cache[cache_key] = response
            self._reference_cache[cache_key] = response  # Persistent cache
        
        return response

    async def get_pipelines(self) -> Optional[Dict]:
        """Get all pipelines with statuses (cached)"""
        # Check persistent cache first
        cache_key = "pipelines"
        if cache_key in self._reference_cache:
            return self._reference_cache[cache_key]
        
        # Check session cache
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        response = await self._make_request("GET", "leads/pipelines")
        
        if response:
            self.cache[cache_key] = response
            self._reference_cache[cache_key] = response  # Persistent cache
        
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
                # Rate limiting is now handled by RateLimiter in _make_request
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

    async def get_companies(self, filters: Optional[Dict] = None, limit: int = 250, page: int = 1) -> List[Dict]:
        """
        Get companies from AmoCRM
        """
        params = {
            "limit": min(limit, 250),
            "page": page,
        }
        
        if filters:
            params.update(filters)
        
        response = await self._make_request("GET", "companies", params=params)
        
        if not response or not isinstance(response, dict):
            logger.warning(f"⚠️  Invalid response for get_companies (page {page})")
            return []
        
        if "_embedded" in response and "companies" in response["_embedded"]:
            companies = response["_embedded"]["companies"]
            if isinstance(companies, list):
                return companies
        
        return []
    
    async def get_company_details(self, company_id: int) -> Optional[Dict]:
        """Get full company details with custom fields"""
        response = await self._make_request("GET", f"companies/{company_id}")
        return response
    
    async def get_notes(self, entity_type: str, entity_id: int) -> List[Dict]:
        """
        Get notes for an entity (lead, contact, company)
        entity_type: 'leads', 'contacts', 'companies'
        """
        response = await self._make_request("GET", f"{entity_type}/{entity_id}/notes")
        
        if not response or not isinstance(response, dict):
            return []
        
        if "_embedded" in response and "notes" in response["_embedded"]:
            notes = response["_embedded"]["notes"]
            if isinstance(notes, list):
                return notes
        
        return []
    
    async def get_tasks(self, entity_type: str, entity_id: int) -> List[Dict]:
        """
        Get tasks for an entity (lead, contact, company)
        entity_type: 'leads', 'contacts', 'companies'
        
        ИСПРАВЛЕНО: Использует правильный эндпоинт AmoCRM v4 /api/v4/tasks с фильтрами
        вместо несуществующего /leads/{id}/tasks
        """
        try:
            # Правильный эндпоинт AmoCRM v4 для задач
            # Используем /api/v4/tasks с фильтрами по entity_id и entity_type
            params = {
                "filter[entity_id][]": entity_id,
                "filter[entity_type]": entity_type,
                "limit": 250  # Максимум задач на запрос
            }
            
            response = await self._make_request("GET", "tasks", params=params)
            
            if not response or not isinstance(response, dict):
                return []
            
            if "_embedded" in response and "tasks" in response["_embedded"]:
                tasks = response["_embedded"]["tasks"]
                if isinstance(tasks, list):
                    return tasks
            
            return []
        except Exception as e:
            # Если запрос не удался (404 или другая ошибка), логируем как WARNING, не ERROR
            # Это нормально - не все лиды имеют задачи
            logger.debug(f"Could not fetch tasks for {entity_type} {entity_id}: {e}")
            return []
    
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

