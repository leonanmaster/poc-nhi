from crewai import Agent, Task, Crew, LLM
from crewai.tools import BaseTool
import requests

# Configurando o cérebro do agente
llm_local = LLM(
    model="ollama/llama3.1",
    base_url="http://localhost:11434"
)

# Criando a Ferramenta com Identidade Não-Humana (NHI)
class ApiSaldoTool(BaseTool):
    name: str = "Consultar Saldo"
    description: str = "Usa a Identidade Não-Humana (NHI) para consultar o saldo de um cliente na API."
    
    def _run(self, id_cliente: str) -> str:
        # O agente se autentica no Keycloak (Fluxo M2M)
        url_token = "http://localhost:8080/realms/Agentic-AI/protocol/openid-connect/token"
        dados_auth = {
            "grant_type": "client_credentials",
            "client_id": "agente-financeiro",
            "client_secret": "COLE_O_SECRET_DO_KEYCLOAK_AQUI",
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

# Instancia a ferramenta
ferramenta_saldo = ApiSaldoTool()

# Definindo o Agente Autônomo
agente_bancario = Agent(
    role='Assistente Financeiro Autônomo',
    goal='Consultar saldos de clientes de forma segura usando ferramentas autenticadas',
    backstory='Você é uma IA agêntica operando em um ambiente corporativo restrito. Você deve usar sua ferramenta para buscar os dados reais do cliente e repassá-los.',
    tools=[ferramenta_saldo],
    llm=llm_local,
    verbose=True # Mostra o agente no terminal
)

# Criando a Tarefa
tarefa_consulta = Task(
    description='Consulte o saldo do cliente de ID "123" usando a sua ferramenta e faça um breve resumo amigável do resultado.',
    expected_output='Um texto informando o saldo atual do cliente.',
    agent=agente_bancario
)

# Iniciando a Execução
equipe = Crew(
    agents=[agente_bancario],
    tasks=[tarefa_consulta]
)

print("\n Iniciando a IA Agêntica...\n")
resultado = equipe.kickoff()

print("\n================================================")
print(" RESPOSTA FINAL DO AGENTE:")
print(resultado)
print("================================================\n")
