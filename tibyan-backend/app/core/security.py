import logging
from typing import Optional, Dict, Any
import jwt
from jwt import PyJWKClient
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
        if settings.ENVIRONMENT == "development" and not settings.SUPABASE_JWT_SECRET:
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
    db = get_supabase_admin()
    try:
        res = db.table("quiz_sessions").select("*").eq("id", session_id).single().execute()
        if not res.data:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="جلسة الاختبار غير موجودة")
        session = res.data
        if session["user_id"] != current_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="غير مصرح لك بالوصول إلى جلسة مستخدم آخر (Cross-user access denied)"
            )
        if session["status"] != "IN_PROGRESS":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="جلسة الاختبار مكتملة أو منتهية مسبقاً"
            )
        return session
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error verifying session owner: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="خطأ في التحقق من جلسة الاختبار")
