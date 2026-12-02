import requests
from bs4 import BeautifulSoup

try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


def scrape_pastebins(query: str) -> list:
    results = []
    try:
        with DDGS() as ddgs:
            dork = f'site:pastebin.com OR site:paste.ee OR site:ghostbin.com "{query}"'
            try:
                hits = list(ddgs.text(dork, max_results=30))
            except Exception:
                hits = []
            for h in hits:
                results.append({
                    "url":     h.get("href"),
                    "title":   h.get("title"),
                    "snippet": h.get("body"),
                    "source":  "paste_dork"
                })
    except Exception:
        pass
    return results


def search_darkweb_indexes(query: str) -> list:
    results = []
    try:
        r = requests.get(f"https://ahmia.fi/search/?q={query}", headers=HEADERS, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        for item in soup.select(".result")[:20]:
            link    = item.select_one("a")
            snippet = item.select_one(".onion-site-description")
            if link:
                results.append({
                    "url":     link.get("href"),
                    "title":   link.text.strip(),
                    "snippet": snippet.text.strip() if snippet else "",
                    "source":  "ahmia"
                })
    except Exception as e:
        results.append({"error": str(e)})
    return results
