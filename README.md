# 🛡️ Agentic AI & Zero Trust: Autenticação M2M com Keycloak

Este repositório contém uma Prova de Conceito (PoC) que demonstra como aplicar princípios de **Zero Trust** e **Privilégio Mínimo (PoLP)** em agentes autônomos de Inteligência Artificial. 

Em vez de conceder à IA acesso irrestrito a bancos de dados, este projeto implementa uma **Identidade Não-Humana (NHI)** gerenciada por um Provedor de Identidade (IdP). A IA utiliza ferramentas que solicitam credenciais efêmeras via OAuth 2.0 antes de consumir uma API protegida.

## 🚀 Arquitetura e Tecnologias
* **Cérebro (IA):** Llama 3.1 rodando localmente via [Ollama](https://ollama.com/).
* **Orquestração Agêntica:** CrewAI.
* **Provedor de Identidade (IdP):** Keycloak (Docker).
* **Recurso Protegido (API):** FastAPI + Python + JWT Validation.
* **Banco de Dados:** SQLite integrado via ORM SQLAlchemy.
* **Protocolos:** OAuth 2.0 (Client Credentials Grant) e OpenID Connect (OIDC).

## ⚙️ Como executar este projeto localmente

### Pré-requisitos
* [Docker](https://www.docker.com/) e Docker Compose instalados.
* [Python 3.12+](https://www.python.org/) instalado.
* [Ollama](https://ollama.com/) instalado com o modelo Llama 3.1 (`ollama pull llama3.1`).

### Passo 1: Subir a Infraestrutura (Keycloak)
1. Clone este repositório:
   ```bash
   git clone [https://github.com/SEU_USUARIO/poc-nhi.git](https://github.com/SEU_USUARIO/poc-nhi.git)
   cd poc-nhi
   ```
2. Inicie o contêiner do Keycloak:
   ```bash
   docker compose up -d
   ```
3. Acesse `http://localhost:8080` (Usuário: `admin`, Senha: `admin`).
4. **Configure o Keycloak:**
   * Crie um Realm chamado `Agentic-AI`.
   * Crie um Client scope chamado `read:saldo` (Ative a opção *Include in token scope*).
   * Crie um Client chamado `agente-financeiro` (Ative *Client authentication* e *Service accounts roles*).
   * Vá na aba *Client scopes* do `agente-financeiro`, adicione o `read:saldo` e torne-o **Default**.
   * Vá na aba *Credentials* do cliente e copie o **Client Secret**.

### Passo 2: Configurar e Subir a API (Resource Server)
1. Crie um ambiente virtual e ative-o:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
2. Instale as dependências da API:
   ```bash
   pip install fastapi uvicorn PyJWT cryptography requests sqlalchemy
   ```
3. Inicie o servidor da API (ela fará o download das chaves públicas do Keycloak para validar o JWT):
   ```bash
   uvicorn api:app --reload --port 8000
   ```

### Passo 3: Executar a IA Agêntica
1. Abra um novo terminal, ative o ambiente virtual e instale as dependências da IA:
   ```bash
   pip install crewai pydantic requests
   ```
2. Edite o arquivo `agente.py` e cole o **Client Secret** copiado do Keycloak na variável indicada na ferramenta `ApiSaldoTool`.
3. Execute o agente:
   ```bash
   python3 agente.py
   ```

## 🗄️ Persistência de Dados (SQLite)
A API não utiliza dados mockados estáticos. Ela se conecta a um banco de dados relacional SQLite (`banco.db`) utilizando o ORM SQLAlchemy. A injeção de dependência (`Depends`) garante que o ciclo de vida da conexão com o banco seja gerenciado de forma segura a cada requisição HTTP da IA.

## 🔒 Trilha de Auditoria (O que observar)
Ao executar o agente, observe o terminal onde a API está rodando. Você não verá um acesso anônimo, mas sim um log de auditoria criptograficamente validado comprovando o conceito:
`[LOG] A Identidade Não-Humana 'agente-financeiro' (Escopos: read:saldo) consultou o saldo do cliente 123.`