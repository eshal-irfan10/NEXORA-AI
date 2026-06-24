"""Free AI image generation via Pollinations (no API key)."""

from urllib.parse import quote


def generate_image_url(prompt: str, width: int = 768, height: int = 768) -> str:
    safe = quote(prompt.strip()[:500])
    return f"https://image.pollinations.ai/prompt/{safe}?width={width}&height={height}&nologo=true&enhance=true"
