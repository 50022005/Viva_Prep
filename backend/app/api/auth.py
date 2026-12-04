from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import User, UserGitHubCredential
from app.schemas import AuthResponse, GitHubTokenRequest, LoginRequest, RegisterRequest, UserResponse
from app.security import (
    create_access_token,
    encrypt_github_token,
    get_current_user,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["authentication"])


def _normalize_email(email: str) -> str:
    normalized = email.strip().lower()
    if len(normalized) > 320 or normalized.count("@") != 1:
        raise HTTPException(status_code=422, detail="Enter a valid email address")
    local, domain = normalized.split("@", 1)
    if not local or "." not in domain or any(char.isspace() for char in normalized):
        raise HTTPException(status_code=422, detail="Enter a valid email address")
    return normalized


def _response(user: User) -> AuthResponse:
    return AuthResponse(
        access_token=create_access_token(user.id),
        user=UserResponse(id=user.id, email=user.email, created_at=user.created_at),
    )


@router.post("/register", response_model=AuthResponse, status_code=201)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if settings.ENVIRONMENT == "production" and len(settings.JWT_SECRET) < 32:
        raise HTTPException(status_code=503, detail="Authentication signing secret is not configured")
    email = _normalize_email(payload.email)
    if len(payload.password) < 10:
        raise HTTPException(status_code=422, detail="Password must be at least 10 characters")
    if db.query(User.id).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="An account with that email already exists")
    user = User(email=email, password_hash=hash_password(payload.password))
    db.add(user)
    try:
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="An account with that email already exists") from exc
    db.refresh(user)
    return _response(user)


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = _normalize_email(payload.email)
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is incorrect")
    return _response(user)


@router.get("/me", response_model=UserResponse)
def get_me(user: User = Depends(get_current_user)):
    return UserResponse(id=user.id, email=user.email, created_at=user.created_at)


@router.get("/github-token")
def get_github_token_status(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    configured = db.query(UserGitHubCredential.user_id).filter(UserGitHubCredential.user_id == user.id).first()
    return {"configured": configured is not None}


@router.put("/github-token")
def save_github_token(
    payload: GitHubTokenRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    token = payload.token.strip()
    if len(token) < 20 or any(char.isspace() for char in token):
        raise HTTPException(status_code=422, detail="Enter a valid GitHub access token")
    encrypted = encrypt_github_token(token)
    credential = db.query(UserGitHubCredential).filter(UserGitHubCredential.user_id == user.id).first()
    if credential is None:
        credential = UserGitHubCredential(user_id=user.id, encrypted_token=encrypted)
        db.add(credential)
    else:
        credential.encrypted_token = encrypted
    db.commit()
    return {"configured": True}


@router.delete("/github-token", status_code=204)
def delete_github_token(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.query(UserGitHubCredential).filter(UserGitHubCredential.user_id == user.id).delete(synchronize_session=False)
    db.commit()
