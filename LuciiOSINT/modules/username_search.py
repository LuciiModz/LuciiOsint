import httpx
import asyncio

# (platform, url_template, verification_strategy)
# strategy: "200" = status only, "not_contains" = 200 + body must NOT contain string, "contains" = body must contain string
PLATFORMS = [
    ("GitHub",      "https://github.com/{u}",                              "not_contains", "Not Found"),
    ("Twitter",     "https://twitter.com/{u}",                             "not_contains", "page not found"),
    ("Instagram",   "https://www.instagram.com/{u}/",                      "not_contains", "page not found"),
    ("Reddit",      "https://www.reddit.com/user/{u}",                     "not_contains", "Sorry, nobody on Reddit goes by that name"),
    ("TikTok",      "https://www.tiktok.com/@{u}",                         "not_contains", "Couldn\\'t find this account"),
    ("Twitch",      "https://www.twitch.tv/{u}",                           "not_contains", "Sorry. Unless you\\'ve got a time machine"),
    ("YouTube",     "https://www.youtube.com/@{u}",                        "not_contains", "This page isn\\'t available"),
    ("Pinterest",   "https://www.pinterest.com/{u}/",                      "not_contains", "Sorry! We couldn\\'t find that page"),
    ("Snapchat",    "https://www.snapchat.com/add/{u}",                    "not_contains", "Sorry, we couldn\\'t find"),
    ("Steam",       "https://steamcommunity.com/id/{u}",                   "not_contains", "The specified profile could not be found"),
    ("Spotify",     "https://open.spotify.com/user/{u}",                   "200",          ""),
    ("SoundCloud",  "https://soundcloud.com/{u}",                          "not_contains", "We can\\'t find that user"),
    ("Keybase",     "https://keybase.io/{u}",                              "200",          ""),
    ("GitLab",      "https://gitlab.com/{u}",                              "not_contains", "404"),
    ("Bitbucket",   "https://bitbucket.org/{u}/",                          "not_contains", "404"),
    ("Medium",      "https://medium.com/@{u}",                             "not_contains", "PAGE NOT FOUND"),
    ("HackerNews",  "https://news.ycombinator.com/user?id={u}",            "not_contains", "No such user"),
    ("Pastebin",    "https://pastebin.com/u/{u}",                          "not_contains", "Not Found"),
    ("Replit",      "https://replit.com/@{u}",                             "not_contains", "404"),
    ("HackTheBox",  "https://app.hackthebox.com/users/profile/{u}",        "not_contains", "404"),
    ("TryHackMe",   "https://tryhackme.com/p/{u}",                         "not_contains", "404"),
    ("DockerHub",   "https://hub.docker.com/u/{u}/",                       "not_contains", "404"),
    ("NPM",         "https://www.npmjs.com/~{u}",                          "not_contains", "404"),
    ("PyPI",        "https://pypi.org/user/{u}/",                          "not_contains", "We looked everywhere but couldn\\'t find this page"),
    ("Telegram",    "https://t.me/{u}",                                    "not_contains", "If you have Telegram"),
    ("VK",          "https://vk.com/{u}",                                  "not_contains", "This page has either been removed"),
    ("DeviantArt",  "https://www.deviantart.com/{u}",                      "not_contains", "not found"),
    ("Dribbble",    "https://dribbble.com/{u}",                            "not_contains", "Whoops"),
    ("Behance",     "https://www.behance.net/{u}",                         "not_contains", "404"),
    ("Roblox",      "https://www.roblox.com/user.aspx?username={u}",       "not_contains", "Page cannot be found"),
]


async def _check(client: httpx.AsyncClient, name: str, url: str, strategy: str, neg_str: str) -> dict:
    try:
        r = await client.get(url, timeout=10, follow_redirects=True)
        if r.status_code != 200:
            return {"platform": name, "url": url, "found": False, "status": r.status_code}

        if strategy == "200":
            found = True
        elif strategy == "not_contains":
            # found if the "not found" phrase is NOT in the page body
            found = neg_str.lower() not in r.text.lower()
        elif strategy == "contains":
            found = neg_str.lower() in r.text.lower()
        else:
            found = True

        return {"platform": name, "url": url, "found": found, "status": r.status_code}
    except Exception as e:
        return {"platform": name, "url": url, "found": False, "error": str(e)}


async def _run(username: str) -> list:
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    async with httpx.AsyncClient(headers=headers) as client:
        tasks = [
            _check(client, name, url.replace("{u}", username), strategy, neg_str)
            for name, url, strategy, neg_str in PLATFORMS
        ]
        return await asyncio.gather(*tasks)


def search_username(username: str) -> list:
    return asyncio.run(_run(username))
