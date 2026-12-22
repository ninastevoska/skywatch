"""API endpoints for user authentication."""
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    Response,
    status,
)
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.dependencies import (
    get_current_user,
    require_trusted_origin,
)
from app.models import User
from app.schemas.auth import UserRegister, UserLogin, UserResponse
from app.services.auth import (
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    register_user,
    authenticate_user,
    create_user_session,
    revoke_user_session,
)
from app.rate_limit import (
    limit_login_attempts,
    limit_registration_attempts,
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_trusted_origin)],
)
def register(
    data: UserRegister,
    request: Request,
    db: Session = Depends(get_db),
) -> UserResponse:
    """Register a new SkyWatch user."""

    limit_registration_attempts(request)

    try:
        user = register_user(db, data)
    except EmailAlreadyRegisteredError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to register with the provided details.",
        )

    return UserResponse.model_validate(user)


@router.post(
    "/login",
    response_model=UserResponse,
    dependencies=[Depends(require_trusted_origin)],
)
def login(
    data: UserLogin,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> UserResponse:
    """Authenticate a user and create a session."""

    limit_login_attempts(request, str(data.email))

    try:
        user = authenticate_user(db, data)
    except InvalidCredentialsError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_user_session(db, user)
    settings = get_settings()

    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=settings.session_max_age_seconds,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/",
    )

    response.headers["Cache-Control"] = "no-store"

    return UserResponse.model_validate(user)


@router.get("/me", response_model=UserResponse)
def get_me(
    response: Response,
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """Return the currently authenticated user."""

    response.headers["Cache-Control"] = "no-store"

    return UserResponse.model_validate(current_user)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_trusted_origin)],
)
def logout(
    request: Request,
    db: Session = Depends(get_db),
) -> Response:
    """Revoke the current session and remove its cookie."""

    settings = get_settings()
    token = request.cookies.get(settings.session_cookie_name)

    if token:
        revoke_user_session(db, token)

    response = Response(
        status_code=status.HTTP_204_NO_CONTENT
    )

    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
    )

    response.headers["Cache-Control"] = "no-store"

    return response