import logging
from typing import Optional
from supabase import create_client, Client
from app.core.config import settings

logger = logging.getLogger(__name__)

_supabase_admin_client: Optional[Client] = None

def get_supabase_admin() -> Client:
    """
    Returns an isolated administrative Supabase client using SUPABASE_SERVICE_ROLE_KEY.
    This client has BYPASS RLS privileges and is strictly reserved for the backend service.
    It never inherits any user request Authorization header.
    """
    global _supabase_admin_client
    if _supabase_admin_client is None:
        if not settings.SUPABASE_URL or not settings.SUPABASE_SERVICE_ROLE_KEY:
            logger.warning("Supabase credentials not configured. Mock client or local fallback should be used.")
            # Create a placeholder if unconfigured during initialization/mock tests
            try:
                _supabase_admin_client = create_client(
                    settings.SUPABASE_URL or "https://placeholder.supabase.co",
                    settings.SUPABASE_SERVICE_ROLE_KEY or "placeholder-key"
                )
            except Exception as e:
                logger.error(f"Failed to initialize Supabase client: {e}")
                raise
        else:
            _supabase_admin_client = create_client(
                settings.SUPABASE_URL,
                settings.SUPABASE_SERVICE_ROLE_KEY
            )
    return _supabase_admin_client
