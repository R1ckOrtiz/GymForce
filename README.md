# Gym Forge API + Frontend

Backend robusto para app de academia com frontend integrado (Painel + Chat).

## Funcionalidades
- Autenticacao JWT (`/auth/register` e `/auth/token`)
- Controle de papeis: `admin`, `coach`, `member`
- CRUD de exercicios
- Planos de treino com itens (series, reps, descanso)
- Sessoes de treino (inicio, atualizacao e conclusao)
- Metricas corporais (peso, gordura, massa muscular)
- Dashboard do aluno (ultimos 30 dias)
- Chat interno:
  - contatos (`/api/v1/chat/contacts`)
  - threads (`/api/v1/chat/threads`)
  - mensagens por thread
  - marcacao de leitura
- Frontend web servido pela propria API em `/app`:
  - aba Painel (resumo da aplicacao)
  - aba Chat (contatos, conversas e mensagens)

## Stack
- Python 3.13
- FastAPI
- SQLAlchemy 2.0
- SQLite
- Pytest
- Frontend em HTML/CSS/JS puro (sem dependencias extras)

## Estrutura
```text
app/
  api/
  core/
  db/
  models/
  schemas/
  services/
  static/      # frontend (painel + chat)
tests/
```

## Como rodar
1. Criar e ativar ambiente virtual:
```bash
python -m venv .venv
.venv\Scripts\activate
```

2. Instalar dependencias:
```bash
pip install -r requirements.txt
```

3. (Opcional) Criar `.env`:
```env
SECRET_KEY=troque-esta-chave
DATABASE_URL=sqlite:///./gym_forge.db
BOOTSTRAP_ADMIN_EMAIL=admin@example.com
BOOTSTRAP_ADMIN_PASSWORD=Admin123!
BOOTSTRAP_ADMIN_NAME=Administrador
```

4. Iniciar API:
```bash
uvicorn app.main:app --reload
```

5. Abrir:
- Swagger: `http://127.0.0.1:8000/docs`
- Frontend: `http://127.0.0.1:8000/app`

## Testes
```bash
pytest -q
```
