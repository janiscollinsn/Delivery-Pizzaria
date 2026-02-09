from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from fastapi.security import OAuth2PasswordRequestForm
from datetime import datetime, timedelta, timezone
from jose import jwt

from models import Usuario
from schemas import UsuarioSchema, LoginSchema
from dependencies import pegar_sessao, verificar_token
from main import bcrypt_context, SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES

auth_router = APIRouter(prefix="/auth", tags=["auth"])


def criar_token(id_usuario: int, duracao=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)):
    expira = datetime.now(timezone.utc) + duracao
    payload = {
        "sub": str(id_usuario),
        "exp": expira,
        "iat": datetime.now(timezone.utc)
    }
    return jwt.encode(payload, SECRET_KEY, ALGORITHM)


def autenticar_usuario(email: str, senha: str, session: Session):
    usuario = session.query(Usuario).filter(Usuario.email == email).first()
    if not usuario:
        return None
    if not bcrypt_context.verify(senha, usuario.senha):
        return None
    return usuario


@auth_router.post("/criar_conta")
def criar_conta(usuario_schema: UsuarioSchema, session: Session = Depends(pegar_sessao)):
    existe = session.query(Usuario).filter(Usuario.email == usuario_schema.email).first()
    if existe:
        raise HTTPException(status_code=400, detail="E-mail já cadastrado")

    senha_hash = bcrypt_context.hash(usuario_schema.senha)

    novo_usuario = Usuario(
        nome=usuario_schema.nome,
        email=usuario_schema.email,
        senha=senha_hash,
        ativo=usuario_schema.ativo,
        admin=usuario_schema.admin
    )
    session.add(novo_usuario)
    session.commit()
    return {"mensagem": "Usuário criado com sucesso"}


@auth_router.post("/login")
def login(dados: LoginSchema, session: Session = Depends(pegar_sessao)):
    usuario = autenticar_usuario(dados.email, dados.senha, session)
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciais inválidas"
        )

    access_token = criar_token(usuario.id)
    refresh_token = criar_token(usuario.id, timedelta(days=7))
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "Bearer"
    }


@auth_router.post("/login-form")
def login_form(dados: OAuth2PasswordRequestForm = Depends(), session: Session = Depends(pegar_sessao)):
    usuario = autenticar_usuario(dados.username, dados.password, session)
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciais inválidas"
        )
    token = criar_token(usuario.id)
    return {"access_token": token, "token_type": "Bearer"}


@auth_router.get("/refresh")
def refresh(usuario: Usuario = Depends(verificar_token)):
    token = criar_token(usuario.id)
    return {"access_token": token, "token_type": "Bearer"}
