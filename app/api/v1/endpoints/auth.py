from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import (
    verify_password,
    create_access_token,
    get_password_hash,
    get_current_active_user,
)
from app.repositories.user_repository import UserRepository
from app.schemas.schemas import Token, UserCreate, UserRead

router = APIRouter()


@router.post("/token", response_model=Token, summary="Obter token JWT")
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    """Autentica com email e senha, retorna Bearer token."""
    repo = UserRepository(db)
    user = await repo.get_by_email(form_data.username)
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou senha inválidos",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Usuário inativo")

    token = create_access_token({"sub": user.email})
    return Token(access_token=token)


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar usuário",
)
async def register(data: UserCreate, db: AsyncSession = Depends(get_db)):
    """Cria um novo usuário (sem admin — apenas usuário comum)."""
    repo = UserRepository(db)
    if await repo.get_by_email(data.email):
        raise HTTPException(status_code=409, detail="Email já cadastrado")
    user = await repo.create(
        {
            "email": data.email,
            "hashed_password": get_password_hash(data.password),
            "full_name": data.full_name,
        }
    )
    return user


@router.get("/me", response_model=UserRead, summary="Dados do usuário logado")
async def me(current_user=Depends(get_current_active_user)):
    return current_user
