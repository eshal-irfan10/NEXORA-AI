"""Fast chunk streaming helpers."""

CHUNK_SIZE = 64


async def stream_text_chunks(text: str, label: str):
    """Yield text in chunks immediately — no artificial delays."""
    if not text:
        return
    for i in range(0, len(text), CHUNK_SIZE):
        yield text[i : i + CHUNK_SIZE], label
