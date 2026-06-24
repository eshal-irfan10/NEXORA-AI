"""Free web search — DuckDuckGo + Wikipedia (no API key)."""

import re
from html import unescape
from urllib.parse import quote, unquote

import httpx

_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}


def _clean(text: str) -> str:
    text = unescape(re.sub(r"<[^>]+>", " ", text))
    return re.sub(r"\s+", " ", text).strip()


async def search_wikipedia(query: str) -> dict | None:
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            search = await client.get(
                "https://en.wikipedia.org/w/api.php",
                params={"action": "opensearch", "search": query, "limit": 1, "format": "json"},
                headers=_HEADERS,
            )
            if search.status_code != 200:
                return None
            titles, descriptions, urls = search.json()[1:4]
            if not titles or not descriptions:
                return None
            return {
                "title": titles[0],
                "snippet": descriptions[0],
                "url": urls[0] if urls else "",
                "source": "Wikipedia",
            }
    except Exception:
        return None


async def search_duckduckgo(query: str, max_results: int = 6) -> list[dict]:
    results: list[dict] = []
    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
            res = await client.post(
                "https://html.duckduckgo.com/html/",
                data={"q": query, "b": "", "kl": ""},
                headers=_HEADERS,
            )
            if res.status_code != 200:
                return results

            blocks = re.split(r'<div class="result\s', res.text)
            for block in blocks[1 : max_results + 1]:
                title_m = re.search(r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', block, re.S)
                snippet_m = re.search(r'class="result__snippet"[^>]*>(.*?)</(?:a|td|div)>', block, re.S)
                if not title_m:
                    continue
                href = unquote(title_m.group(1))
                if "uddg=" in href:
                    uddg = re.search(r"uddg=([^&]+)", href)
                    href = unquote(uddg.group(1)) if uddg else href
                results.append({
                    "title": _clean(title_m.group(2)),
                    "snippet": _clean(snippet_m.group(1)) if snippet_m else "",
                    "url": href,
                    "source": "DuckDuckGo",
                })
    except Exception:
        pass
    return results


async def search_web(query: str, max_results: int = 6) -> list[dict]:
    combined: list[dict] = []
    wiki = await search_wikipedia(query)
    if wiki and wiki.get("snippet"):
        combined.append(wiki)

    ddg = await search_duckduckgo(query, max_results=max_results)
    seen = {r.get("url") for r in combined}
    for item in ddg:
        if item.get("url") not in seen:
            combined.append(item)
            seen.add(item.get("url"))
    return combined[:max_results]
