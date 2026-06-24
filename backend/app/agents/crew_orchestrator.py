"""Multi-agent orchestration using OpenAI (lightweight, no CrewAI/ChromaDB deps)."""

import os
from openai import OpenAI, AsyncOpenAI, APIStatusError

from app.config import get_settings, use_openai

AGENT_LABELS = {
    "web": "Web Development Agent",
    "data_science": "Data Science Agent",
    "research": "Research Agent",
    "auto": "Multi-Agent Team",
}

AGENT_PROMPTS = {
    "web": (
        "You are the Nexora AI Web Development Agent — expert in React, Next.js, TypeScript, "
        "Tailwind CSS, FastAPI, HTML/CSS/JS, debugging, and full-stack architecture. "
        "Give production-ready code examples in markdown."
    ),
    "data_science": (
        "You are the Nexora AI Data Science Agent — expert in Python, Pandas, NumPy, "
        "Scikit-learn, EDA, ML models, and data visualization. Provide clear code examples."
    ),
    "research": (
        "You are the Nexora AI Research Agent — provide accurate technical research, "
        "compare technologies, explain best practices, and cite reliable approaches."
    ),
}

REVIEWER_SUFFIX = (
    "\n\n[Reviewer Agent]: Verify accuracy, fix errors, remove hallucinations, "
    "and ensure the answer is complete and well-structured."
)


def _client() -> OpenAI:
    settings = get_settings()
    if not use_openai():
        raise ValueError("OpenAI is disabled — using local mode")
    return OpenAI(api_key=settings.openai_api_key)


def classify_query(message: str) -> str:
    msg = message.lower()
    web_kw = ["react", "next.js", "nextjs", "javascript", "html", "css", "frontend", "backend", "fastapi", "tailwind", "typescript", "debug", "component", "website", "web"]
    ds_kw = ["pandas", "numpy", "machine learning", "ml", "dataset", "csv", "model", "sklearn", "data science", "eda", "python", "jupyter"]
    research_kw = ["latest", "news", "search", "documentation", "compare", "best practice", "2024", "2025", "2026", "research", "who is", "what is", "capital", "weather", "price", "history of"]

    if any(k in msg for k in ds_kw):
        return "data_science"
    if any(k in msg for k in web_kw):
        return "web"
    if any(k in msg for k in research_kw):
        return "research"
    return "research" if "?" in msg else "web"


def _should_fallback_local(exc: Exception) -> bool:
    if isinstance(exc, APIStatusError):
        return exc.status_code in (401, 402, 429, 500, 503)
    return True


def run_crew(message: str, agent_type: str = "auto", context: str = "") -> tuple[str, str]:
    """Multi-agent pipeline: Specialist → Reviewer (2 OpenAI calls)."""
    settings = get_settings()
    client = _client()
    routed = classify_query(message) if agent_type == "auto" else agent_type
    specialist_prompt = AGENT_PROMPTS.get(routed, AGENT_PROMPTS["web"])

    user_content = message
    if context:
        user_content = f"Context from memory:\n{context}\n\nUser question:\n{message}"

    specialist = client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": specialist_prompt},
            {"role": "user", "content": user_content},
        ],
        temperature=0.7,
        max_tokens=2048,
    )
    draft = specialist.choices[0].message.content or ""

    reviewer = client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": (
                "You are the Nexora AI Reviewer Agent. Review the specialist's answer for accuracy, "
                "completeness, and clarity. Fix any errors and return the polished final answer in markdown."
            )},
            {"role": "user", "content": f"Original question: {message}\n\nSpecialist draft:\n{draft}"},
        ],
        temperature=0.3,
        max_tokens=2048,
    )
    final = reviewer.choices[0].message.content or draft
    return final.strip(), AGENT_LABELS.get(routed, AGENT_LABELS["auto"])


async def stream_openai_response(message: str, agent_type: str, context: str, history: list[dict]):
    """Stream AI response — Groq → OpenAI → local code assistant."""
    from app.services.llm_provider import stream_llm

    async for token, label in stream_llm(message, agent_type, context, history):
        yield token, label
