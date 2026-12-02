import requests
import hashlib


def check_hibp(email: str, api_key: str = "") -> dict:
    headers = {"hibp-api-key": api_key, "user-agent": "LuciiOSINT/1.0"}
    try:
        r = requests.get(
            f"https://haveibeenpwned.com/api/v3/breachedaccount/{email}",
            headers=headers, timeout=10
        )
        if r.status_code == 200:
            return {"found": True, "breaches": r.json()}
        elif r.status_code == 404:
            return {"found": False, "breaches": []}
        return {"error": f"status {r.status_code}"}
    except Exception as e:
        return {"error": str(e)}


def check_leakcheck(email: str) -> dict:
    try:
        r = requests.get(f"https://leakcheck.io/api/public?check={email}", timeout=10)
        return r.json() if r.status_code == 200 else {"error": f"status {r.status_code}"}
    except Exception as e:
        return {"error": str(e)}


def search_dehashed(query: str, query_type: str, api_key: str, account_email: str) -> dict:
    if not api_key or not account_email:
        return {"error": "dehashed requires api_key + account email in config.json"}
    try:
        r = requests.get(
            "https://api.dehashed.com/search",
            params={"query": f"{query_type}:{query}", "size": 100},
            auth=(account_email, api_key),
            headers={"Accept": "application/json"},
            timeout=10
        )
        return r.json() if r.status_code == 200 else {"error": f"status {r.status_code}"}
    except Exception as e:
        return {"error": str(e)}


def check_password_pwned(password: str) -> dict:
    sha1 = hashlib.sha1(password.encode()).hexdigest().upper()
    prefix, suffix = sha1[:5], sha1[5:]
    try:
        r = requests.get(f"https://api.pwnedpasswords.com/range/{prefix}", timeout=10)
        hashes = {line.split(":")[0]: int(line.split(":")[1]) for line in r.text.splitlines()}
        count = hashes.get(suffix, 0)
        return {"pwned": count > 0, "count": count}
    except Exception as e:
        return {"error": str(e)}
