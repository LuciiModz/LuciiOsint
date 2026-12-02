try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS
import time

DORK_TEMPLATES = {
    "email_exposure":    'site:pastebin.com OR site:paste.ee "{query}"',
    "social_profiles":   '"{query}" site:twitter.com OR site:instagram.com OR site:facebook.com OR site:linkedin.com',
    "leaked_data":       '"{query}" "leaked" OR "dump" OR "breach" OR "database"',
    "forum_mentions":    '"{query}" site:reddit.com OR site:hackforums.net OR site:nulled.to',
    "document_exposure": '"{query}" filetype:pdf OR filetype:doc OR filetype:xls',
    "phone_lookup":      '"{query}" "phone" OR "mobile" OR "contact"',
    "address_lookup":    '"{query}" "address" OR "location" OR "lives in"',
    "image_search":      '"{query}" profile picture OR photo',
}


def run_dorks(query: str, max_results: int = 10) -> dict:
    results = {}
    with DDGS() as ddgs:
        for cat, template in DORK_TEMPLATES.items():
            dork = template.replace("{query}", query)
            try:
                results[cat] = list(ddgs.text(dork, max_results=max_results))
                time.sleep(0.8)
            except Exception as e:
                results[cat] = {"error": str(e)}
    return results


def custom_dork(dork_string: str, max_results: int = 20) -> list:
    with DDGS() as ddgs:
        return list(ddgs.text(dork_string, max_results=max_results))
