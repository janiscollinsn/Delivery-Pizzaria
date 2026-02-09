from fastapi import APIRouter, Depends
from dependencies import verificar_token
from models import Usuario

order_router = APIRouter(prefix="/orders", tags=["orders"])

@order_router.get("/")
def listar_pedidos(usuario: Usuario = Depends(verificar_token)):
    return {
        "mensagem": f"Pedidos do usuário {usuario.email}"
    }
