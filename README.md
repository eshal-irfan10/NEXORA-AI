# Nexora AI

**Your Intelligent Development Partner**

Advanced multi-agent AI assistant built with **Next.js**, **FastAPI**, **CrewAI**, and **OpenAI**.

## Architecture

| Layer | Tech |
|-------|------|
| Frontend | Next.js 15, TypeScript, Tailwind CSS, Shadcn-style UI |
| Backend | FastAPI, CrewAI, OpenAI |
| Database | PostgreSQL |
| Vector DB | ChromaDB (conversation memory) |

## AI Agents

1. **Web Development Agent** — React, Next.js, FastAPI, debugging
2. **Data Science Agent** — Python, Pandas, ML, EDA
3. **Research Agent** — Technical research & documentation
4. **Reviewer Agent** — Verifies answers, reduces hallucinations

## Quick Start

### 1. Start PostgreSQL (Docker)

```bash
docker compose up postgres -d
```

### 2. Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
copy .env.example .env       # Add OPENAI_API_KEY
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend

```bash
cd frontend
npm install
copy .env.local.example .env.local
npm run dev
```

Open **http://localhost:3000**

## Environment Variables

### backend/.env

```env
OPENAI_API_KEY=sk-your-key-here
DATABASE_URL=postgresql+asyncpg://nexora:nexora123@localhost:5432/nexora_ai
JWT_SECRET_KEY=your-secret-key
```

### frontend/.env.local

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Docker (Full Stack)

```bash
# Set OPENAI_API_KEY in .env at root
docker compose up --build
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/register` | Create account |
| POST | `/login` | Login |
| POST | `/chat` | Send message (CrewAI) |
| POST | `/chat/stream` | Streaming response |
| GET | `/history` | Chat history |
| GET | `/chat/{id}` | Get conversation |
| DELETE | `/chat/{id}` | Delete chat |
| GET | `/profile` | User profile |

## Tagline

**Nexora AI — Your Intelligent Development Partner**
