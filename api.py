
from fastapi import FastAPI, Depends, HTTPException, Security
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
import requests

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

@app.get("/saldo/{id_cliente}")
def consultar_saldo(id_cliente: str, token_payload: dict = Depends(verificar_token)):
    nhi_id = token_payload.get('azp', token_payload.get('clientId', 'Identidade Desconhecida'))

    # Verifica escopo
    escopos_do_token = token_payload.get("scope", "")
    print(f"\n[RAIO-X] Escopos presentes neste token: {escopos_do_token}")
    
    if "read:saldo" not in escopos_do_token:
        print(f"[BLOQUEADO] O agente '{nhi_id}' tentou acessar sem o escopo 'read:saldo'.")
        raise HTTPException(status_code=403, detail="Permissão negada. Escopo insuficiente.")
    
    # Gerando a trilha de auditoria exigida na PoC
    print(f"\n[AUDITORIA] Acesso autorizado!")
    print(f"[LOG] A Identidade Não-Humana '{nhi_id}' consultou o saldo do cliente {id_cliente}.")
    print(f"---------------------------------------------------------\n")
    
    return {
        "cliente": id_cliente,
        "saldo_disponivel": "R$ 5.430,00",
        "acessado_por": nhi_id,
        "status_seguranca": "Autorizado via NHI Efêmera"
    }
