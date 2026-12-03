from crewai import Agent, Task, Crew, LLM
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from dotenv import load_dotenv
import logging
import requests
import os

load_dotenv()

# Configuração do log padrão do Python
logging.basicConfig(
    filename='auditoria_agentes.log', 
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Configurando o cérebro do agente
llm_local = LLM(
    model="ollama/llama3.1",
    base_url="http://localhost:11434"
)

class ApiSaldoTool(BaseTool):
    name: str = "Consultar Saldo"
    description: str = "Usa a Identidade Não-Humana (NHI) para consultar o saldo de um cliente na API."
    
    def _run(self, id_cliente: str) -> str:
        # O agente se autentica no Keycloak (Fluxo M2M)
        url_token = "http://localhost:8080/realms/Agentic-AI/protocol/openid-connect/token"
        dados_auth = {
            "grant_type": "client_credentials",
            "client_id": "agente-financeiro",
            "client_secret": os.getenv("SECRET_LEITURA"),
            "scope": "read:saldo" # Agente pede que seu escopo venha no token
        }
        
        try:
            # Pede o token efêmero
            resp_token = requests.post(url_token, data=dados_auth)
            resp_token.raise_for_status()
            token = resp_token.json().get("access_token")
            
            # O agente consome a API enviando o Token
            url_api = f"http://localhost:8000/saldo/{id_cliente}"
            headers = {"Authorization": f"Bearer {token}"}
            
            resp_api = requests.get(url_api, headers=headers)
            return resp_api.text
        except Exception as e:
            return f"Erro de acesso: {str(e)}"

# Contrato Pydantic 
class CriarClienteSchema(BaseModel):
    id_cliente: str = Field(..., description="O ID único para o novo cliente.")
    saldo: float = Field(..., description="O saldo inicial do cliente.")

class ApiCriarClienteTool(BaseTool):
    name: str = "Criar Cliente"
    description: str = "Usa a Identidade Não-Humana (NHI) para criar um cliente na API."
    args_schema: type[BaseModel] = CriarClienteSchema # Define o contrato para a IA
    
    def _run(self, id_cliente: str, saldo: float) -> str:
        # O agente se autentica no Keycloak (Fluxo M2M)
        url_token = "http://localhost:8080/realms/Agentic-AI/protocol/openid-connect/token"
        dados_auth = {
            "grant_type": "client_credentials",
            "client_id": "agente-financeiro-CUD",
            "client_secret": os.getenv("SECRET_CUD"),
            "scope": "write:clientes" # Agente pede que seu escopo venha no token
        }
        
        try:
            # Pede o token efêmero
            resp_token = requests.post(url_token, data=dados_auth)
            resp_token.raise_for_status()
            token = resp_token.json().get("access_token")
            
            # O agente consome a API enviando o Token
            url_api = "http://localhost:8000/clientes"
            headers = {"Authorization": f"Bearer {token}"}
            
            resp_api = requests.post(url_api, headers=headers, json={"id_cliente": id_cliente, "saldo": saldo})
            return resp_api.text
        except Exception as e:
            return f"Erro de acesso: {str(e)}"

# Contrato Pydantic 
class AtualizarClienteSchema(BaseModel):
    id_cliente: str = Field(..., description="O ID único do cliente que será atualizado.")
    novo_saldo: float = Field(..., description="O novo valor numérico do saldo do cliente.")

class ApiAtualizarClienteTool(BaseTool):
    name: str = "Atualizar Saldo do Cliente"
    description: str = "Usa a Identidade Não-Humana (NHI) para alterar/atualizar o saldo de um cliente já existente."
    args_schema: type[BaseModel] = AtualizarClienteSchema
    
    def _run(self, id_cliente: str, novo_saldo: float) -> str:
        url_token = "http://localhost:8080/realms/Agentic-AI/protocol/openid-connect/token"
        dados_auth = {
            "grant_type": "client_credentials",
            "client_id": "agente-financeiro-CUD",
            "client_secret": os.getenv("SECRET_CUD"),
            "scope": "write:clientes" 
        }
        
        try:
            resp_token = requests.post(url_token, data=dados_auth)
            resp_token.raise_for_status()
            token = resp_token.json().get("access_token")
            
            # Aponta para a nova rota PUT
            url_api = f"http://localhost:8000/clientes/{id_cliente}"
            headers = {"Authorization": f"Bearer {token}"}
            
            resp_api = requests.put(url_api, headers=headers, json={"novo_saldo": novo_saldo})
            return resp_api.text
        except Exception as e:
            return f"Erro de acesso: {str(e)}"

# Contrato Pydantic 
class DeletarClienteSchema(BaseModel):
    id_cliente: str = Field(..., description="O ID único do cliente que será deletado do sistema.")

class ApiDeletarClienteTool(BaseTool):
    name: str = "Deletar Cliente"
    description: str = "Usa a Identidade Não-Humana (NHI) para deletar um cliente existente no banco de dados."
    args_schema: type[BaseModel] = DeletarClienteSchema
    
    def _run(self, id_cliente: str) -> str:
        url_token = "http://localhost:8080/realms/Agentic-AI/protocol/openid-connect/token"
        dados_auth = {
            "grant_type": "client_credentials",
            "client_id": "agente-financeiro-CUD",
            "client_secret": os.getenv("SECRET_CUD"),
            "scope": "write:clientes" 
        }
        
        try:
            resp_token = requests.post(url_token, data=dados_auth)
            resp_token.raise_for_status()
            token = resp_token.json().get("access_token")
            
            # Aponta para a nova rota DELETE
            url_api = f"http://localhost:8000/clientes/{id_cliente}"
            headers = {"Authorization": f"Bearer {token}"}
            
            resp_api = requests.delete(url_api, headers=headers)
            return resp_api.text
        except Exception as e:
            return f"Erro de acesso: {str(e)}"
        
# Instancia a ferramenta
ferramenta_saldo = ApiSaldoTool()
ferramenta_CUD_criar_cliente = ApiCriarClienteTool()
ferramenta_CUD_editar_saldo = ApiAtualizarClienteTool()
ferramenta_CUD_deletar_cliente = ApiDeletarClienteTool()

def log_auditoria_leitor(passo):
    logging.info(f"[AGENTE LEITOR - agente-financeiro] Ação interceptada: {passo}")

def log_auditoria_escritor(passo):
    logging.info(f"[AGENTE ESCRITOR - agente-financeiro-CUD] Ação interceptada: {passo}")

# Definindo os Agentes
agente_bancario = Agent(
    role='Assistente Financeiro Autônomo',
    goal='Consultar saldos de clientes de forma segura',
    backstory='Você é uma IA de leitura em um ambiente restrito.',
    tools=[ferramenta_saldo], # APENAS LEITURA
    llm=llm_local,
    verbose=True,
    step_callback=log_auditoria_leitor # Injeta a função de auditoria aqui
)

agente_operacoes = Agent(
    role='Operador de Banco de Dados Autônomo',
    goal='Criar, atualizar e deletar registros de clientes no banco',
    backstory='Você é uma IA restrita focada apenas em modificação de dados autorizados.',
    tools=[ferramenta_CUD_criar_cliente, ferramenta_CUD_editar_saldo, ferramenta_CUD_deletar_cliente], # APENAS ESCRITA
    llm=llm_local,
    verbose=True,
    step_callback=log_auditoria_escritor # Injeta a função de auditoria aqui
)

# Criando as Tarefas
tarefa_consulta = Task(
    description='Consulte o saldo do cliente de ID "2" usando a sua ferramenta correta e faça um breve resumo amigável do resultado.',
    expected_output='Um texto informando o saldo atual do cliente.',
    agent=agente_bancario,
    output_file='logs/relatorio_consulta.txt'
)

tarefa_criacao = Task(
    description='Crie um cliente de ID "2" e saldo "0" usando a ferramenta correta.',
    expected_output='Um texto informando se o cliente foi criado',
    agent=agente_operacoes,
    output_file='logs/relatorio_criacao.txt'
)

tarefa_edicao = Task(
    description='Edite o saldo do cliente de ID "2" para "1000" usando a ferramenta correta.',
    expected_output='Um texto informando se o saldo foi alterado',
    agent=agente_operacoes,
    output_file='logs/relatorio_edição.txt'
)

tarefa_delete = Task(
    description='Delete o cliente de ID "2" usando a ferramenta correta.',
    expected_output='Um texto informando se o cliente foi deletado',
    agent=agente_operacoes,
    output_file='logs/relatorio_delecao.txt'
)

# Iniciando a Execução
equipe = Crew(
    agents=[agente_operacoes, agente_bancario], 
    tasks=[tarefa_criacao, tarefa_edicao, tarefa_delete, tarefa_consulta] 
)

print("\n Iniciando a IA Agêntica...\n")
resultado = equipe.kickoff()

print("\n================================================")
print(" RESPOSTA FINAL DO AGENTE:")
print(resultado)
print("================================================\n")
