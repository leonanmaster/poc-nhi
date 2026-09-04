# PoC: IA Agêntica com Identidades Não-Humanas (NHI) e Zero Trust

Esta Prova de Conceito (PoC) implementa uma arquitetura de segurança baseada em **Zero Trust** e **Segregação de Funções (SoD)** para Agentes Autônomos (CrewAI) que operam como Identidades Não-Humanas (NHI). 

O projeto demonstra como múltiplos agentes de IA podem interagir de forma segura com recursos corporativos (FastAPI + SQLite), autenticando-se via Keycloak utilizando o fluxo OAuth 2.0 *Client Credentials Grant* (M2M) e validando dados via contratos rígidos (Pydantic).

## 🏗️ Arquitetura e Princípios

*   **Identidades Não-Humanas (NHI):** Agentes de IA não compartilham credenciais. Cada agente possui seu próprio `client_id` e `client_secret`.
*   **Segregação de Funções (SoD):** A arquitetura divide responsabilidades em agentes distintos:
    *   **Agente Bancário:** Acesso estritamente de leitura (Consulta de Saldo).
    *   **Agente de Operações:** Acesso estritamente de escrita (Criação, Atualização e Deleção de Clientes).
*   **Zero Trust (Resource Server):** A API (FastAPI) não confia na IA. Cada requisição exige um token JWT efêmero. A API valida a assinatura criptográfica do Keycloak e verifica a existência do escopo exato para a operação tentada.
*   **Contratos Rígidos (LLM Guardrails):** Uso de `BaseTool` e Pydantic (`args_schema`) para forçar o LLM local (Llama 3.1) a formatar os parâmetros corretamente antes de acionar a rede.

---

## ⚙️ Pré-requisitos e Tecnologias

*   **Python 3.10+**
*   **Ollama:** Rodando o modelo `llama3.1` na porta `11434`.
*   **Keycloak:** Rodando (via Docker ou local) na porta `8080`.
*   **Bibliotecas:** `crewai`, `fastapi`, `uvicorn`, `sqlalchemy`, `pydantic`, `pyjwt`, `requests`, `cryptography`.

---

## 🔐 Configuração do Keycloak (Identity Provider)

Para que a API e os Agentes funcionem, configure o Keycloak seguindo exatamente estes passos no realm `Agentic-AI`:

### 1. Criação dos Client Scopes
*   Crie um escopo chamado `read:saldo` (Type: None, Include in token scope: **On**).
*   Crie um escopo chamado `write:clientes` (Type: None, Include in token scope: **On**).

### 2. Criação do Cliente de Leitura (`agente-financeiro`)
*   **Client ID:** `agente-financeiro`
*   **Capability config:** 
    *   Client authentication: **On**
    *   Authorization: **Off**
    *   Standard flow: **Off** (IAs não usam navegador)
    *   Service account roles: **On** (Ativa o fluxo M2M)
*   **Login settings:** Deixe tudo em branco.
*   **Client scopes:** Adicione `read:saldo` como **Optional** (ou Default).
*   **Credentials:** Copie o `Client secret` gerado e cole na `ApiSaldoTool`.

### 3. Criação do Cliente de Escrita (`agente-financeiro-CUD`)
*   **Client ID:** `agente-financeiro-CUD`
*   **Capability config:** Client authentication **On**, Standard flow **Off**, Service account roles **On**.
*   **Client scopes:** Adicione `write:clientes` como **Optional**.
*   **Credentials:** Copie o `Client secret` gerado e cole nas ferramentas de Criação, Atualização e Deleção.

---

## 🚀 Como Executar o Projeto

O projeto é dividido em dois terminais operando simultaneamente.

### Passo 1: Iniciar o Resource Server (FastAPI)
Em um terminal, ative seu ambiente virtual e suba a API. O FastAPI criará automaticamente o banco de dados SQLite (`banco.db`) e populará clientes fictícios na primeira execução.

```bash
source venv/bin/activate
uvicorn api_2:app --reload --port 8000
```
*A API ficará escutando nas rotas GET (`/saldo/{id}`), POST (`/clientes`), PUT (`/clientes/{id}`) e DELETE (`/clientes/{id}`).*

### Passo 2: Iniciar a Tripulação de Agentes (CrewAI)
Em um segundo terminal, ative o ambiente virtual e execute o script orquestrador da IA:

```bash
source venv/bin/activate
python3 agente_2.py
```

### O Fluxo de Execução (Processo Sequencial)
Ao rodar o agente, o CrewAI orquestrará a seguinte sequência de eventos:
1.  **Ordem das Tarefas:** Baseado na configuração da `Crew`, o **Agente de Operações** agirá primeiro executando as ações CUD (Criação, Atualização, Exclusão).
2.  **Planejamento CUD:** O LLM validará os dados no Pydantic, obterá o token com escopo `write:clientes` e fará requisições POST/PUT/DELETE na API.
3.  **Auditoria:** O terminal da API exibirá o `[RAIO-X]` do token e gerará logs de auditoria mostrando a NHI realizando as operações.
4.  **Repasse de Contexto:** O Agente de Operações relata o sucesso para a equipe.
5.  **Validação Final:** O **Agente Bancário** assume, obtém o token com escopo `read:saldo`, consome o método GET e consolida a resposta amigável informando os novos saldos.