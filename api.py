
from fastapi import FastAPI, Depends, HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import create_engine, Column, String, Float
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from pydantic import BaseModel
import jwt
import requests

# CONFIGURAÇÃO DO BD (SQLite)
# =================================================================
SQLALCHEMY_DATABASE_URL = "sqlite:///./banco.db"

# connect_args={"check_same_thread": False} é necessário apenas no SQLite com FastAPI
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Define a tabela
class ClienteDB(Base):
    __tablename__ = "clientes"
    id_cliente = Column(String, primary_key=True, index=True)
    saldo = Column(Float, default=0.0)

# Cria o arquivo fisico 'banco.db' e as tabelas
Base.metadata.create_all(bind=engine)

def popular_banco():
    db = SessionLocal()
    # Verifica se a tabela está vazia antes de inserir
    if db.query(ClienteDB).count() == 0:
        db.add_all([
            ClienteDB(id_cliente="123", saldo=5430.00),
            ClienteDB(id_cliente="456", saldo=1200.50),
            ClienteDB(id_cliente="789", saldo=89.90)
        ])
        db.commit()
        print("[SISTEMA] Banco SQLite criado e clientes mock inseridos.")
    db.close()

popular_banco()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
# =================================================================

app = FastAPI()
security = HTTPBearer()

# URL onde o Keycloak publica suas chaves de segurança públicas
KEYCLOAK_CERTS_URL = "http://localhost:8080/realms/Agentic-AI/protocol/openid-connect/certs"

def obter_chave_publica(token):
    """Busca a chave pública correta baseada no 'kid' (Key ID) do token."""
    # Lê o cabeçalho do token para descobrir qual chave o Keycloak usou
    cabecalho = jwt.get_unverified_header(token)
    kid_do_token = cabecalho.get('kid')
    
    # Pega todas as chaves públicas do Keycloak
    resposta = requests.get(KEYCLOAK_CERTS_URL).json()
    
    # Encontra a chave exata que faz o par perfeito
    for chave in resposta['keys']:
        if chave.get('kid') == kid_do_token:
            return jwt.algorithms.RSAAlgorithm.from_jwk(chave)
            
    raise Exception("Chave pública (kid) não encontrada no Keycloak!")

def verificar_token(credenciais: HTTPAuthorizationCredentials = Security(security)):
    """Middleware que intercepta a requisição e valida o JWT."""
    token = credenciais.credentials
    try:
        # Agora passa o token para a função descobrir a chave certa
        chave_publica = obter_chave_publica(token)
        
        payload = jwt.decode(
            token, 
            chave_publica, 
            algorithms=["RS256"], 
            # verify_iss=False previne erros de rede entre localhost e Docker
            options={"verify_aud": False, "verify_iss": False} 
        )
        return payload
    except Exception as erro:
        print(f"[ALERTA] Tentativa de acesso bloqueada: {erro}")
        raise HTTPException(status_code=401, detail="Token inválido, adulterado ou expirado")

class ClienteNovo(BaseModel):
    id_cliente: str
    saldo: float

@app.post("/clientes")
def criar_cliente(
    cliente: ClienteNovo, 
    token_payload: dict = Depends(verificar_token),
    db: Session = Depends(get_db)
):
    nhi_id = token_payload.get('azp', token_payload.get('clientId', 'Identidade Desconhecida'))

    escopos_do_token = token_payload.get("scope", "")
    print(f"\n[RAIO-X] Escopos presentes neste token: {escopos_do_token}")
    if "write:clientes" not in escopos_do_token:
        print(f"[BLOQUEADO] O agente '{nhi_id}' tentou GRAVAR sem o escopo 'write:clientes'.")
        raise HTTPException(status_code=403, detail="Permissão negada. Escopo insuficiente.")

    # verifica se o cliente ja existe
    cliente_existente = db.query(ClienteDB).filter(ClienteDB.id_cliente == cliente.id_cliente).first()
    if cliente_existente:
        raise HTTPException(status_code=400, detail="Cliente já cadastrado.")
    
    novo_cliente_db = ClienteDB(id_cliente=cliente.id_cliente, saldo=cliente.saldo)
    db.add(novo_cliente_db)
    db.commit()
    
    print(f"\n[AUDITORIA] Operação de Escrita (CUD) Autorizada!")
    print(f"[LOG] A Identidade Não-Humana '{nhi_id}' INSERIU o cliente {cliente.id_cliente} no banco.")
    print(f"---------------------------------------------------------\n")
    
    return {"status": "sucesso", "mensagem": f"Cliente {cliente.id_cliente} criado no banco de dados."}

class ClienteAtualizar(BaseModel):
    novo_saldo: float

@app.put("/clientes/{id_cliente}")
def atualizar_saldo(
    id_cliente: str, 
    dados: ClienteAtualizar,
    token_payload: dict = Depends(verificar_token),
    db: Session = Depends(get_db)
):
    nhi_id = token_payload.get('azp', token_payload.get('clientId', 'Identidade Desconhecida'))

    escopos_do_token = token_payload.get("scope", "")
    print(f"\n[RAIO-X] Escopos presentes neste token: {escopos_do_token}")
    if "write:clientes" not in escopos_do_token:
        print(f"[BLOQUEADO] O agente '{nhi_id}' tentou ATUALIZAR sem o escopo 'write:clientes'.")
        raise HTTPException(status_code=403, detail="Permissão negada. Escopo insuficiente.")

    cliente = db.query(ClienteDB).filter(ClienteDB.id_cliente == id_cliente).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente não encontrado.")
    
    cliente.saldo = dados.novo_saldo
    db.commit()
    
    print(f"\n[AUDITORIA] Operação de Atualização (CUD) Autorizada!")
    print(f"[LOG] A Identidade Não-Humana '{nhi_id}' ATUALIZOU o saldo do cliente {id_cliente} para {dados.novo_saldo}.")
    print(f"---------------------------------------------------------\n")
    
    return {"status": "sucesso", "mensagem": f"Saldo do cliente {id_cliente} atualizado para {dados.novo_saldo}."}

@app.get("/saldo/{id_cliente}")
def consultar_saldo(
    id_cliente: str, 
    token_payload: dict = Depends(verificar_token),
    db: Session = Depends(get_db)
):
    nhi_id = token_payload.get('azp', token_payload.get('clientId', 'Identidade Desconhecida'))

    # Verifica escopo
    escopos_do_token = token_payload.get("scope", "")
    print(f"\n[RAIO-X] Escopos presentes neste token: {escopos_do_token}")
    if "read:saldo" not in escopos_do_token:
        print(f"[BLOQUEADO] O agente '{nhi_id}' tentou acessar sem o escopo 'read:saldo'.")
        raise HTTPException(status_code=403, detail="Permissão negada. Escopo insuficiente.")

    # Consulta ao BD
    cliente = db.query(ClienteDB).filter(ClienteDB.id_cliente == id_cliente).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente não encontrado.")
    
    # Gerando a trilha de auditoria exigida na PoC
    print(f"\n[AUDITORIA] Acesso autorizado!")
    print(f"[LOG] A Identidade Não-Humana '{nhi_id}' consultou o saldo do cliente {id_cliente}.")
    print(f"---------------------------------------------------------\n")
    
    return {
        "cliente": cliente.id_cliente,
        "saldo_disponivel": f"R$ {cliente.saldo:.2f}",
        "acessado_por": nhi_id,
        "status_seguranca": "Autorizado via NHI Efêmera"
    }

@app.delete("/clientes/{id_cliente}")
def deletar_cliente(
    id_cliente: str, 
    token_payload: dict = Depends(verificar_token),
    db: Session = Depends(get_db)
):
    nhi_id = token_payload.get('azp', token_payload.get('clientId', 'Identidade Desconhecida'))

    escopos_do_token = token_payload.get("scope", "")
    print(f"\n[RAIO-X] Escopos presentes neste token: {escopos_do_token}")
    if "write:clientes" not in escopos_do_token:
        print(f"[BLOQUEADO] O agente '{nhi_id}' tentou DELETAR sem o escopo 'write:clientes'.")
        raise HTTPException(status_code=403, detail="Permissão negada. Escopo insuficiente.")

    cliente = db.query(ClienteDB).filter(ClienteDB.id_cliente == id_cliente).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente não encontrado.")
    
    db.delete(cliente)
    db.commit()
    
    print(f"\n[AUDITORIA] Operação de Exclusão (CUD) Autorizada!")
    print(f"[LOG] A Identidade Não-Humana '{nhi_id}' DELETOU o cliente {id_cliente} do banco.")
    print(f"---------------------------------------------------------\n")
    
    return {"status": "sucesso", "mensagem": f"Cliente {id_cliente} removido do banco de dados."}