from crewai import Agent, Task, Crew, LLM
from crewai.tools import BaseTool
import requests
from pydantic import BaseModel, Field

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
            "client_secret": "",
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
            "client_secret": "",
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

# Instancia a ferramenta
ferramenta_saldo = ApiSaldoTool()
ferramenta_CUD_criar_cliente = ApiCriarClienteTool()

# Definindo os Agentes
agente_bancario = Agent(
    role='Assistente Financeiro Autônomo',
    goal='Consultar saldos de clientes de forma segura',
    backstory='Você é uma IA de leitura em um ambiente restrito.',
    tools=[ferramenta_saldo], # APENAS LEITURA
    llm=llm_local,
    verbose=True
)

agente_operacoes = Agent(
    role='Operador de Banco de Dados Autônomo',
    goal='Criar, atualizar e deletar registros de clientes no banco',
    backstory='Você é uma IA restrita focada apenas em modificação de dados autorizados.',
    tools=[ferramenta_CUD_criar_cliente], # APENAS ESCRITA
    llm=llm_local,
    verbose=True
)

# Criando as Tarefas
tarefa_consulta = Task(
    description='Consulte o saldo do cliente de ID "1" usando a sua ferramenta correta e faça um breve resumo amigável do resultado.',
    expected_output='Um texto informando o saldo atual do cliente.',
    agent=agente_bancario
)

tarefa_criacao = Task(
    description='Crie um cliente de ID "1" e saldo "0" usando a sua ferramenta correta.',
    expected_output='Um texto informando se o cliente foi criado',
    agent=agente_operacoes
)

# Iniciando a Execução
equipe = Crew(
    agents=[agente_operacoes, agente_bancario], 
    tasks=[tarefa_criacao, tarefa_consulta] 
)

print("\n Iniciando a IA Agêntica...\n")
resultado = equipe.kickoff()

print("\n================================================")
print(" RESPOSTA FINAL DO AGENTE:")
print(resultado)
print("================================================\n")
