"""LLM provider — Groq (free) → OpenAI → local fallback."""

from openai import AsyncOpenAI, OpenAI, APIStatusError

from app.config import get_settings
from app.agents.crew_orchestrator import AGENT_LABELS, AGENT_PROMPTS, classify_query

GROQ_BASE = "https://api.groq.com/openai/v1"


def resolve_provider() -> str:
    s = get_settings()
    if s.ai_mode == "local":
        return "local"
    if s.ai_mode == "groq" and s.has_groq_key:
        return "groq"
    if s.ai_mode == "openai" and s.has_openai_key:
        return "openai"
    if s.has_groq_key:
        return "groq"
    if s.has_openai_key:
        return "openai"
    return "local"


def _should_fallback(exc: Exception) -> bool:
    if isinstance(exc, APIStatusError):
        return exc.status_code in (401, 402, 429, 500, 503)
    return True


def _async_client(provider: str) -> tuple[AsyncOpenAI, str]:
    s = get_settings()
    timeout = _client_timeout()
    if provider == "groq":
        return AsyncOpenAI(api_key=s.groq_api_key, base_url=GROQ_BASE, timeout=timeout), s.groq_model
    return AsyncOpenAI(api_key=s.openai_api_key, timeout=timeout), s.openai_model


def _sync_client(provider: str) -> tuple[OpenAI, str]:
    s = get_settings()
    timeout = _client_timeout()
    if provider == "groq":
        return OpenAI(api_key=s.groq_api_key, base_url=GROQ_BASE, timeout=timeout), s.groq_model
    return OpenAI(api_key=s.openai_api_key, timeout=timeout), s.openai_model


def _build_messages(message: str, agent_type: str, context: str, history: list[dict]) -> tuple[list[dict], str, str]:
    routed = classify_query(message) if agent_type == "auto" else agent_type
    system = AGENT_PROMPTS.get(routed, AGENT_PROMPTS["web"])
    system += (
        "\n\nBe concise and responsive. Give complete runnable code in markdown when asked. "
        "Start answering immediately — no long preambles."
    )
    if context:
        system += f"\n\nMemory context:\n{context}"

    messages = [{"role": "system", "content": system}]
    for msg in history[-6:]:
        messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": message})
    label = AGENT_LABELS.get(routed, AGENT_LABELS["auto"])
    return messages, label, routed


def _client_timeout() -> float:
    return 45.0


async def stream_llm(message: str, agent_type: str, context: str, history: list[dict]):
    from app.services.local_ai import stream_local_response

    provider = resolve_provider()
    if provider == "local":
        async for token, label in stream_local_response(message, agent_type, context, history):
            yield token, label
        return

    messages, label, _ = _build_messages(message, agent_type, context, history)
    client, model = _async_client(provider)

    try:
        stream = await client.chat.completions.create(
            model=model,
            messages=messages,
            stream=True,
            temperature=0.6,
            max_tokens=2048,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta, label
    except Exception as exc:
        if provider == "groq" and get_settings().has_openai_key:
            yield "*Groq limit reached — trying OpenAI...*\n\n", label
            client, model = _async_client("openai")
            try:
                stream = await client.chat.completions.create(
                    model=model, messages=messages, stream=True, temperature=0.6, max_tokens=2048,
                )
                async for chunk in stream:
                    delta = chunk.choices[0].delta.content
                    if delta:
                        yield delta, label
                return
            except Exception as exc2:
                exc = exc2
        if not _should_fallback(exc):
            raise
        yield "*API limit reached — using local code assistant...*\n\n", label
        async for token, lbl in stream_local_response(message, agent_type, context, history):
            yield token, lbl


async def generate_llm(message: str, agent_type: str, context: str) -> tuple[str, str]:
    from app.services.local_ai import generate_local_response

    provider = resolve_provider()
    if provider == "local":
        return await generate_local_response(message, agent_type, context)

    messages, label, _ = _build_messages(message, agent_type, context, [])
    client, model = _sync_client(provider)
    try:
        res = client.chat.completions.create(
            model=model, messages=messages, temperature=0.7, max_tokens=4096,
        )
        text = res.choices[0].message.content or ""
        return text.strip(), label
    except Exception as exc:
        if not _should_fallback(exc):
            raise
        return await generate_local_response(message, agent_type, context)
