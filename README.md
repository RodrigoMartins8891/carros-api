# 🚗 Carros API

API REST para gerenciamento de veículos com funcionalidades de Inteligência Artificial.  
Construída com **FastAPI**, **SQLAlchemy (async)** e **SQLite** (troca fácil para PostgreSQL).

---

## ✨ Funcionalidades

| Categoria | Detalhe |
|---|---|
| CRUD completo | Marcas, Modelos e Carros |
| Autenticação | JWT Bearer (registro + login) |
| **IA — Descrição** | Gera texto de venda via Anthropic Claude (fallback rule-based) |
| **IA — Análise de preço** | Compara valor anúncio vs FIPE, depreciação por idade, sugestão de preço |
| **IA — Recomendações** | Sugere veículos similares por score de múltiplos fatores |
| Endpoint front-end | `/api/v1/modelos/frontend` — listagem otimizada com valor formatado em BRL |
| CORS | Configurável por env; `*` por padrão |
| Documentação | Swagger (`/docs`) e ReDoc (`/redoc`) |
| Testes | Unitários (ai_service) + integração (API completa com DB in-memory) |
| Docker | `Dockerfile` + `docker-compose.yml` prontos |

---

## 🏗️ Estrutura do Projeto

```
carros-api/
├── app/
│   ├── main.py                  # Entry-point FastAPI + CORS + lifespan
│   ├── core/
│   │   ├── config.py            # Settings via pydantic-settings (.env)
│   │   ├── database.py          # Engine async + sessão + Base declarativa
│   │   └── security.py          # JWT, hash de senha, dependências de autenticação
│   ├── models/
│   │   └── models.py            # ORM: User, Marca, Modelo, Carro (Mapped + tipagem)
│   ├── schemas/
│   │   └── schemas.py           # Pydantic v2: Create / Read / Update / AI / Frontend
│   ├── repositories/
│   │   ├── base.py              # BaseRepository genérico (CRUD)
│   │   ├── marca_repository.py
│   │   ├── modelo_repository.py
│   │   ├── carro_repository.py
│   │   └── user_repository.py
│   ├── services/
│   │   └── ai_service.py        # Descrição (Claude API + template), análise de preço, recomendações
│   └── api/v1/
│       ├── router.py            # Agrupamento de rotas
│       └── endpoints/
│           ├── auth.py          # POST /token, /register, GET /me
│           ├── marcas.py        # CRUD /marcas
│           ├── modelos.py       # CRUD /modelos + /modelos/frontend
│           ├── carros.py        # CRUD /carros (paginado)
│           └── ai.py            # POST /ia/descricao, /ia/analise-preco, /ia/recomendacoes
├── tests/
│   ├── unit/
│   │   └── test_ai_service.py   # Testes do serviço de IA sem I/O externo
│   └── integration/
│       └── test_api.py          # Testes HTTP completos com banco in-memory
├── .env.example
├── Dockerfile
├── docker-compose.yml
├── pytest.ini
└── requirements.txt
```

---

## 🧱 Organização das Camadas

```
HTTP Request
    ↓
Endpoint (FastAPI Router)        ← validação de entrada com Pydantic
    ↓
Repository                       ← acesso ao banco via SQLAlchemy async
    ↓
SQLAlchemy ORM / SQLite (ou PG)  ← persistência relacional
    ↑
Service (ai_service)             ← lógica de negócio e IA (sem acoplamento ao DB)
```

As camadas são mantidas separadas intencionalmente:
- **Endpoints** apenas orquestram — chamam repositórios e serviços.
- **Repositórios** encapsulam toda query SQL.
- **Serviços** são puros (recebem objetos de domínio, não a sessão).

---

## 🤖 Estratégia de IA

### 1. Geração de Descrição (`POST /api/v1/ia/descricao`)
- **Com `ANTHROPIC_API_KEY`**: chama `claude-sonnet-4-20250514` com um prompt estruturado em PT-BR.
- **Sem chave** (fallback automático): gera texto via template parametrizado (quilometragem, preço vs FIPE, combustível, etc.).
- Parâmetro `?salvar=true` persiste a descrição gerada no banco.

### 2. Análise de Preço (`POST /api/v1/ia/analise-preco`)
- Calcula variação percentual entre `valor_anuncio` e `valor_fipe`.
- Aplica modelo de **depreciação por idade** (~8% ao ano, cap 60%).
- Classifica: *Subavaliado* / *Na faixa FIPE* / *Superavaliado*.
- Retorna sugestão de preço ajustado.

### 3. Recomendações (`POST /api/v1/ia/recomendacoes`)
- Score de similaridade [0–1] com pesos: mesmo modelo (+0.4), mesma marca (+0.2), proximidade de ano (+0.2), proximidade de preço (+0.1), mesmo combustível (+0.1).
- Consulta primeiro veículos do mesmo modelo; completa com da mesma marca se necessário.

---

## 🚀 Como Executar

### Opção A — Local (Python)

```bash
# 1. Clone o repositório e entre na pasta
cd carros-api

# 2. Crie e ative o virtualenv
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Configure as variáveis de ambiente
cp .env.example .env
# Edite .env se quiser adicionar ANTHROPIC_API_KEY, alterar SECRET_KEY, etc.

# 5. Inicie o servidor
uvicorn app.main:app --reload

# A API estará disponível em http://localhost:8000
# Swagger UI: http://localhost:8000/docs
```

### Opção B — Docker Compose

```bash
cp .env.example .env
docker-compose up --build
# API em http://localhost:8000
```

---

## 🧪 Testes

```bash
pytest -v
```

Os testes de integração usam SQLite in-memory — nenhuma configuração extra necessária.

---

## 📡 Consumindo os Endpoints

### Autenticação

```bash
# Obter token (usuário padrão criado no startup)
curl -X POST http://localhost:8000/api/v1/auth/token \
  -d "username=admin@carros.api&password=admin123"

# Resposta: {"access_token": "eyJ...", "token_type": "bearer"}
```

### CRUD — Exemplo Completo

```bash
TOKEN="Bearer eyJ..."

# 1. Criar marca
curl -X POST http://localhost:8000/api/v1/marcas/ \
  -H "Authorization: $TOKEN" -H "Content-Type: application/json" \
  -d '{"nome_marca": "Toyota"}'

# 2. Criar modelo
curl -X POST http://localhost:8000/api/v1/modelos/ \
  -H "Authorization: $TOKEN" -H "Content-Type: application/json" \
  -d '{"nome": "Corolla", "valor_fipe": 120000, "marca_id": 1}'

# 3. Criar carro
curl -X POST http://localhost:8000/api/v1/carros/ \
  -H "Authorization: $TOKEN" -H "Content-Type: application/json" \
  -d '{
    "modelo_id": 1, "ano": 2021, "combustivel": "Flex",
    "num_portas": 4, "cor": "Prata",
    "quilometragem": 45000, "valor_anuncio": 115000
  }'

# 4. Listar carros (paginado)
curl "http://localhost:8000/api/v1/carros/?page=1&page_size=20"
```

### Endpoint Front-end (sem autenticação)

```bash
curl http://localhost:8000/api/v1/modelos/frontend
# Retorna: {"total": N, "modelos": [{"id":1,"nome_modelo":"Corolla","marca":"Toyota","valor_fipe":120000,"valor_fipe_formatado":"R$ 120.000,00"},...]}
```

### Funcionalidades de IA

```bash
# Gerar descrição e salvar no banco
curl -X POST "http://localhost:8000/api/v1/ia/descricao?salvar=true" \
  -H "Content-Type: application/json" -d '{"carro_id": 1}'

# Análise de preço vs FIPE
curl -X POST http://localhost:8000/api/v1/ia/analise-preco \
  -H "Content-Type: application/json" -d '{"carro_id": 1}'

# Veículos similares (top 5)
curl -X POST http://localhost:8000/api/v1/ia/recomendacoes \
  -H "Content-Type: application/json" -d '{"carro_id": 1, "limite": 5}'
```

---

## 🔧 Decisões Técnicas

| Decisão | Motivo |
|---|---|
| **FastAPI** | Performance async nativa, geração automática de OpenAPI, tipagem moderna |
| **SQLAlchemy 2 async** | ORM robusto com suporte a async/await; abstrai o banco com tipagem |
| **SQLite (dev) / PostgreSQL (prod)** | SQLite para zero-config local; basta mudar `DATABASE_URL` para PG |
| **Pydantic v2** | Validação rápida, schemas claros, serialização e `from_attributes` |
| **pydantic-settings** | Config via `.env` com tipagem e validação |
| **JWT + passlib/bcrypt** | Padrão da indústria para autenticação stateless |
| **Repository Pattern** | Isola queries SQL dos endpoints; facilita testes e trocas de banco |
| **Layered services** | `ai_service.py` recebe objetos do domínio, não sessão — testável sem DB |
| **Cascade delete** | `ondelete="CASCADE"` garante integridade: deletar marca remove modelos e carros |

---

## 🌐 CORS

O middleware CORS aceita `*` por padrão.  
Em produção, defina no `.env`:

```
CORS_ORIGINS=["https://meusite.com","https://admin.meusite.com"]
```

---

## 📖 Documentação Interativa

- **Swagger UI**: http://localhost:8000/docs  
- **ReDoc**: http://localhost:8000/redoc  
- **OpenAPI JSON**: http://localhost:8000/api/v1/openapi.json
"# carros-api" 
