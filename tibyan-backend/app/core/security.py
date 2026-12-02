import logging
from typing import Optional, Dict, Any
import jwt
from jwt import PyJWKClient
from postgrest.exceptions import APIError
from fastapi import HTTPException, Security, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.config import settings
from app.core.database import get_supabase_admin

logger = logging.getLogger(__name__)

security = HTTPBearer(auto_error=False)

_jwks_client: Optional[PyJWKClient] = None

def get_jwks_client() -> Optional[PyJWKClient]:
    global _jwks_client
    if _jwks_client is None and settings.SUPABASE_URL and settings.SUPABASE_USE_JWKS:
        jwks_url = f"{settings.SUPABASE_URL}/auth/v1/.well-known/jwks.json"
        try:
            _jwks_client = PyJWKClient(jwks_url)
        except Exception as e:
            logger.warning(f"Could not initialize PyJWKClient: {e}")
            _jwks_client = None
    return _jwks_client

async def get_current_user_id(credentials: Optional[HTTPAuthorizationCredentials] = Security(security)) -> str:
    """
    Validates Supabase JWT and extracts student user_id (sub).
    Supports modern JWKS asymmetric signatures (RS256, ES256) and symmetric HS256 fallback.
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="رمز التفويض مفقود (Authorization header missing)",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials
    jwks = get_jwks_client()
    payload: Dict[str, Any] = {}

    if jwks:
        try:
            signing_key = jwks.get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256", "ES256"],
                audience="authenticated",
                issuer=f"{settings.SUPABASE_URL}/auth/v1",
                options={"verify_exp": True, "verify_aud": True, "verify_iss": True}
            )
        except Exception as e:
            logger.debug(f"JWKS verification failed, trying fallback: {e}")
            payload = {}

    if not payload and settings.SUPABASE_JWT_SECRET:
        try:
            payload = jwt.decode(
                token,
                settings.SUPABASE_JWT_SECRET,
                algorithms=["HS256"],
                audience="authenticated",
                options={"verify_exp": True, "verify_aud": True}
            )
        except jwt.PyJWTError as e:
            logger.error(f"JWT HS256 verification failed: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"رمز المصادقة غير صالح أو منتهي الصلاحية: {str(e)}",
                headers={"WWW-Authenticate": "Bearer"},
            )

    if not payload:
        # Development fallback only if unconfigured
        if (
            settings.ENVIRONMENT == "development"
            and not settings.SUPABASE_JWT_SECRET
            and not settings.SUPABASE_URL
        ):
            try:
                unverified = jwt.decode(token, options={"verify_signature": False})
                return unverified.get("sub", "dev-user-id")
            except Exception:
                pass
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="فشل التحقق من صحة رمز الدخول",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="معرف المستخدم غير موجود في الرمز",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user_id

async def get_current_admin_user_id(user_id: str = Depends(get_current_user_id)) -> str:
    """
    Ensures the user has is_admin=True in student_profiles.
    """
    db = get_supabase_admin()
    try:
        res = db.table("student_profiles").select("is_admin").eq("id", user_id).single().execute()
        if not res.data or not res.data.get("is_admin"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="غير مصرح لك بالوصول: يتطلب حساب مسؤول (Admin privileges required)"
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error checking admin status: {e}")
        # In dev mode allow if no profiles table exists yet
        if settings.ENVIRONMENT != "development":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="فشل التحقق من صلاحيات المسؤول"
            )
    return user_id

async def verify_quiz_session_owner(session_id: str, current_user_id: str) -> Dict[str, Any]:
    """
    Ensures the quiz session exists, is owned by current_user_id, and is IN_PROGRESS.
    """
    from app.services.quiz_engine import _LOCAL_QUIZ_STORE

    def _check(session: Dict[str, Any]) -> Dict[str, Any]:
        if session.get("user_id") != current_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="غير مصرح لك بالوصول إلى جلسة مستخدم آخر (Cross-user access denied)"
            )
        if session.get("status") != "IN_PROGRESS":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="جلسة الاختبار مكتملة أو منتهية مسبقاً"
            )
        return session

    try:
        db = get_supabase_admin()
        res = db.table("quiz_sessions").select("*").eq("id", session_id).single().execute()
        if not res.data:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="جلسة الاختبار غير موجودة")
        return _check(res.data)
    except HTTPException:
        raise
    except APIError as e:
        if getattr(e, "code", None) in ("PGRST116", "22P02"):
            # DB has no such session: it may live only in this process's memory (ownership still enforced)
            local = _LOCAL_QUIZ_STORE.get(session_id)
            if local is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="جلسة الاختبار غير موجودة")
            return _check(local)
        logger.error(f"Database error verifying session owner: {e}")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="تعذر التحقق من جلسة الاختبار حالياً")
    except Exception as e:
        logger.error(f"Error verifying session owner: {e}")
        local = _LOCAL_QUIZ_STORE.get(session_id)
        if local is None:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="خطأ في التحقق من جلسة الاختبار")
        return _check(local)

async def verify_tree_access(tree_id: str, current_user_id: str) -> Dict[str, Any]:
    """
    Ensures the requested tree exists and current_user_id is authorized to access it.

    Authorization rules:
    - Owner may access their private or public tree.
    - Any authenticated student may access a tree with is_public=True.
    - Cross-user access to a private tree raises 403 Forbidden.
    - Non-existent tree raises 404 Not Found.

    Lookup and authorization strategy (fail-closed):
    1. Database is always queried first when reachable.
       - Ownership metadata (user_id, is_public) is read from top-level DB row columns,
         NEVER from full_graph_json (which is the graph payload and does not carry auth metadata).
       - If DB returns a row: authorization is decided from the row. Local cache CANNOT
         override a confirmed DB denial.
       - If DB returns no row: local cache is consulted as an offline/dev fallback.
    2. If DB returns a row but ownership metadata (user_id) is missing or malformed,
       access is DENIED (fail-closed). Do not guess or assume public access.
    3. If neither DB nor local cache has the tree, 404 is raised.
    4. The graph payload returned for quiz generation comes from full_graph_json (DB) or
       the local cache entry — but authorization is always decided from separate metadata.
    """
    from app.api.v1.trees import _SAVED_TREES_LOCAL

    # --- Phase 1: Query the live database first ---
    db_row: Optional[Dict[str, Any]] = None
    db_available = False

    try:
        db = get_supabase_admin()
        res = db.table("knowledge_trees").select("*").eq("id", tree_id).single().execute()
        db_available = True
        if (
            res
            and hasattr(res, "data")
            and isinstance(res.data, dict)
            and res.data.get("id") == tree_id
        ):
            db_row = res.data
    except HTTPException:
        raise
    except APIError as e:
        # The DB answered. "No row" (PGRST116) or an invalid UUID (22P02) is a definitive 404.
        # Any other DB error means we cannot verify ownership -> fail closed (never use the cache).
        if getattr(e, "code", None) in ("PGRST116", "22P02"):
            db_available = True
            db_row = None
        else:
            logger.error(f"Database error during tree lookup for '{tree_id}': {e}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="تعذر التحقق من صلاحية الوصول للشجرة حالياً"
            )
    except Exception as e:
        # Network-level failure only — will fall back to local cache below.
        logger.debug(f"Database unreachable during tree lookup for '{tree_id}': {e}")
        db_available = False

    # --- Phase 2: Authorize from DB row (authoritative path) ---
    if db_available:
        if db_row is None:
            # DB responded but tree does not exist — definitive 404.
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"الشجرة الفقهية المطلوبة غير موجودة (Knowledge tree not found: {tree_id})"
            )

        # Authorization metadata MUST come from top-level DB row columns.
        db_owner_id: Optional[str] = db_row.get("user_id")
        db_is_public: bool = db_row.get("is_public") is True  # strict: "false"/1/"yes" are NOT public

        # Fail-closed: if user_id is missing or malformed in the DB row, deny access.
        if not db_owner_id or not isinstance(db_owner_id, str) or not db_owner_id.strip():
            logger.warning(
                f"Tree '{tree_id}' has missing or malformed user_id in DB row. "
                f"Denying access to user '{current_user_id}' (fail-closed)."
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="لا يمكن التحقق من ملكية الشجرة الفقهية. تم رفض الوصول (Ownership metadata missing — access denied)"
            )

        # Confirmed DB denial: private tree owned by someone else.
        if db_owner_id != current_user_id and not db_is_public:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="غير مصرح لك بالوصول إلى هذه الشجرة الفقهية الخاصة (Access denied to private tree)"
            )

        # Authorization passed — return graph payload from DB.
        # full_graph_json holds the graph structure; fall back to full row only if absent.
        graph_payload = db_row.get("full_graph_json")
        if isinstance(graph_payload, dict) and graph_payload:
            # Inject top-level auth metadata into the returned payload so callers
            # (e.g., quiz_engine) can reference tree_id, user_id, is_public.
            return {
                **graph_payload,
                "tree_id": db_row["id"],
                "user_id": db_owner_id,
                "is_public": db_is_public,
            }
        # full_graph_json absent — return the entire row (also contains graph fields).
        return {**db_row, "tree_id": db_row["id"]}

    # --- Phase 3: DB unavailable — offline/dev fallback via local cache ---
    # This path is only reached when the database is genuinely unreachable.
    # A confirmed DB denial (db_available=True with denial) never reaches here.
    logger.warning(
        f"Database unavailable. Attempting local cache fallback for tree '{tree_id}'."
    )
    cache_entry: Optional[Dict[str, Any]] = _SAVED_TREES_LOCAL.get(tree_id)

    if not cache_entry or not isinstance(cache_entry, dict):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"الشجرة الفقهية المطلوبة غير موجودة (Knowledge tree not found: {tree_id})"
        )

    # Fail-closed: if cache entry lacks ownership metadata, deny access.
    cache_owner_id: Optional[str] = cache_entry.get("user_id")
    cache_is_public: bool = cache_entry.get("is_public") is True

    if not cache_owner_id or not isinstance(cache_owner_id, str) or not cache_owner_id.strip():
        logger.warning(
            f"Tree '{tree_id}' found in local cache but has missing/malformed user_id. "
            f"Denying access (fail-closed)."
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="لا يمكن التحقق من ملكية الشجرة الفقهية. تم رفض الوصول (Ownership metadata missing — access denied)"
        )

    if cache_owner_id != current_user_id and not cache_is_public:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="غير مصرح لك بالوصول إلى هذه الشجرة الفقهية الخاصة (Access denied to private tree)"
        )

    return {**cache_entry, "tree_id": tree_id}
