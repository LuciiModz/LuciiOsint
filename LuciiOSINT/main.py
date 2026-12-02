#!/usr/bin/env python3
import json
import sys
import time
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt, Confirm
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import box
from rich.rule import Rule

sys.path.insert(0, str(Path(__file__).parent))

from modules.profile_manager import ProfileManager
from modules.breach_check import check_hibp, check_leakcheck, search_dehashed
from modules.google_dorking import run_dorks, custom_dork
from modules.username_search import search_username
from modules.web_scraper import scrape_pastebins, search_darkweb_indexes

console = Console()
CONFIG_PATH = Path(__file__).parent / "config.json"

with open(CONFIG_PATH) as f:
    CONFIG = json.load(f)

db_path = str(Path(CONFIG["db_path"]).expanduser())
pm = ProfileManager(db_path)


def banner():
    console.print()
    console.print("[bold red]  ██╗     ██╗   ██╗ ██████╗██╗██╗ ██████╗ ███████╗██╗███╗   ██╗████████╗[/bold red]")
    console.print("[bold red]  ██║     ██║   ██║██╔════╝██║██║██╔═══██╗██╔════╝██║████╗  ██║╚══██╔══╝[/bold red]")
    console.print("[bold red]  ██║     ██║   ██║██║     ██║██║██║   ██║███████╗██║██╔██╗ ██║   ██║   [/bold red]")
    console.print("[bold red]  ██║     ██║   ██║██║     ██║██║██║   ██║╚════██║██║██║╚██╗██║   ██║   [/bold red]")
    console.print("[bold red]  ███████╗╚██████╔╝╚██████╗██║██║╚██████╔╝███████║██║██║ ╚████║   ██║   [/bold red]")
    console.print("[bold red]  ╚══════╝ ╚═════╝  ╚═════╝╚═╝╚═╝ ╚═════╝ ╚══════╝╚═╝╚═╝  ╚═══╝   ╚═╝ [/bold red]")
    console.print("[dim]  local osint framework — no servers, no logs, your data stays yours[/dim]")
    console.print()


def intake_target():
    """Ask for target identifiers, return dict of what was provided."""
    console.print(Rule("[bold red]new target[/bold red]", style="red"))
    console.print("[dim]fill in what you have — leave blank to skip[/dim]\n")

    alias    = Prompt.ask("[cyan]label / alias[/cyan]  (e.g. john_doe)")
    name     = Prompt.ask("[cyan]full name       [/cyan]", default="")
    username = Prompt.ask("[cyan]username        [/cyan]", default="")
    email    = Prompt.ask("[cyan]email           [/cyan]", default="")
    phone    = Prompt.ask("[cyan]phone           [/cyan]", default="")
    location = Prompt.ask("[cyan]location        [/cyan]", default="")
    extra    = Prompt.ask("[cyan]other info      [/cyan]", default="")

    tid = pm.create_target(alias)

    # save whatever they gave us as manual notes immediately
    # only save each field once — don't re-duplicate on multiple runs
    fields = {
        "name": name, "username": username, "email": email,
        "phone": phone, "location": location, "other": extra
    }
    existing_notes = {n["note"] for n in pm.get_notes(tid)}
    for k, v in fields.items():
        if v:
            note_text = f"[intake] {k}: {v}"
            if note_text not in existing_notes:
                pm.save_note(tid, note_text)

    console.print(f"\n[green]target locked:[/green] [bold]{alias}[/bold]")
    return alias, tid, fields


def run_full_scan(alias, tid, fields):
    """Run every available module against whatever identifiers we have."""
    console.print()
    console.print(Rule(f"[bold red]scanning {alias}[/bold red]", style="red"))

    # build query list from what was provided
    queries = {}
    if fields.get("email"):    queries["email"]    = fields["email"]
    if fields.get("username"): queries["username"] = fields["username"]
    if fields.get("name"):     queries["name"]     = fields["name"]
    if fields.get("phone"):    queries["phone"]    = fields["phone"]

    if not queries:
        console.print("[yellow]no queries to run — add some info first.[/yellow]")
        return

    total_found = 0

    with Progress(SpinnerColumn(spinner_name="dots", style="red"),
                  TextColumn("[progress.description]{task.description}"),
                  console=console, transient=False) as prog:

        # ── BREACH CHECKS (email) ──────────────────────────────────────────
        if "email" in queries:
            task = prog.add_task("[yellow]breach databases (HIBP)...[/yellow]")
            result = check_hibp(queries["email"], CONFIG.get("hibp_api_key", ""))
            pm.save_intel(tid, "HIBP", "breach", result)
            if result: total_found += 1
            prog.update(task, description="[green]✓ HIBP done[/green]", completed=True)

            task = prog.add_task("[yellow]breach databases (LeakCheck)...[/yellow]")
            result = check_leakcheck(queries["email"])
            pm.save_intel(tid, "LeakCheck", "breach", result)
            if result: total_found += 1
            prog.update(task, description="[green]✓ LeakCheck done[/green]", completed=True)

            if CONFIG.get("dehashed_api_key"):
                task = prog.add_task("[yellow]DeHashed deep search...[/yellow]")
                result = search_dehashed(queries["email"], "email",
                    CONFIG["dehashed_api_key"], CONFIG.get("dehashed_email", ""))
                pm.save_intel(tid, "DeHashed", "breach", result)
                if result: total_found += 1
                prog.update(task, description="[green]✓ DeHashed done[/green]", completed=True)

        # ── USERNAME SCAN (30+ platforms) ──────────────────────────────────
        if "username" in queries:
            task = prog.add_task("[yellow]platform scan (30+ sites)...[/yellow]")
            result = search_username(queries["username"])
            pm.save_intel(tid, "UsernameScan", "social", result)
            if result: total_found += 1
            prog.update(task, description="[green]✓ platform scan done[/green]", completed=True)

        # ── GOOGLE DORKING (all queries) ───────────────────────────────────
        for qtype, qval in queries.items():
            task = prog.add_task(f"[yellow]web dorks ({qtype}: {qval})...[/yellow]")
            result = run_dorks(qval, CONFIG.get("max_results", 20))
            # store actual query value in source name for relevance filtering
            pm.save_intel(tid, f"Dork:{qtype}:{qval}", "web", result)
            if result: total_found += 1
            prog.update(task, description=f"[green]✓ dorks done ({qtype})[/green]", completed=True)
            time.sleep(0.3)

        # ── PASTE SITES ────────────────────────────────────────────────────
        for qtype, qval in queries.items():
            task = prog.add_task(f"[yellow]paste sites ({qval})...[/yellow]")
            result = scrape_pastebins(qval)
            # store source name as "Paste:email:wearehackers4life@icloud.com" so display can filter by actual value
            pm.save_intel(tid, f"Paste:{qtype}:{qval}", "leaked", result)
            if result: total_found += 1
            prog.update(task, description=f"[green]✓ paste sites done ({qtype})[/green]", completed=True)

        # ── DARK WEB INDEXES ───────────────────────────────────────────────
        primary = list(queries.values())[0]
        task = prog.add_task("[yellow]dark web indexes (Ahmia)...[/yellow]")
        result = search_darkweb_indexes(primary)
        pm.save_intel(tid, "DarkWeb", "darkweb", result)
        if result: total_found += 1
        prog.update(task, description="[green]✓ dark web index done[/green]", completed=True)

    console.print()
    console.print(f"[bold green]scan complete.[/bold green] [dim]{total_found} sources returned data — all saved.[/dim]")


def _render_breach(source, data):
    """Render breach/leak data fully."""
    if not data or data in ("None", {}, [], ""):
        return
    if isinstance(data, dict):
        # HIBP error
        if "error" in data:
            console.print(f"  [red]{source}:[/red] [dim]{data['error']}[/dim]")
            return
        # LeakCheck format: {success, found, fields, sources}
        if "found" in data and "sources" in data:
            count = data['found']
            colour = "bold red" if count > 0 else "dim"
            console.print(f"  [red]{source}:[/red] [{colour}]{count} breach(es) found[/{colour}]")
            if data.get("fields"):
                console.print(f"  [dim]exposed fields:[/dim] {', '.join(data['fields'])}")
            sources = data.get("sources", [])
            if sources:
                for src in sources:
                    # LeakCheck sources can be dicts or strings
                    if isinstance(src, dict):
                        name = src.get("name", src.get("Name", "?"))
                        date = src.get("date", src.get("Date", ""))
                        console.print(f"    [yellow]•[/yellow] [bold]{name}[/bold]  [dim]{date}[/dim]")
                        for field in ("password", "hash", "email", "username", "ip", "phone", "address"):
                            val = src.get(field)
                            if val:
                                label_colour = "red" if field == "password" else "cyan"
                                console.print(f"      [{label_colour}]{field}:[/{label_colour}] [bold white]{val}[/bold white]")
                    else:
                        console.print(f"    [yellow]•[/yellow] {src}")
            else:
                console.print(f"  [dim](free API — upgrade LeakCheck key for full records)[/dim]")
            return
        # HIBP breach list (list of breach objects inside a dict)
        if "breaches" in data:
            for b in data["breaches"]:
                console.print(f"    [yellow]•[/yellow] [bold]{b.get('Name', '?')}[/bold]  [dim]{b.get('BreachDate', '')}[/dim]")
                if b.get("DataClasses"):
                    console.print(f"      exposed: {', '.join(b['DataClasses'])}")
            return
        # generic dict
        for k, v in data.items():
            if v:
                console.print(f"  [dim]{k}:[/dim] {v}")
    elif isinstance(data, list):
        # HIBP returns list of breach names or objects
        for item in data:
            if isinstance(item, str):
                console.print(f"    [yellow]•[/yellow] {item}")
            elif isinstance(item, dict):
                console.print(f"    [yellow]•[/yellow] [bold]{item.get('Name', item.get('name', '?'))}[/bold]  [dim]{item.get('BreachDate', item.get('date', ''))}[/dim]")
                dc = item.get("DataClasses", item.get("data_classes", []))
                if dc:
                    console.print(f"      exposed: {', '.join(dc)}")
                pw = item.get("password", "")
                if pw:
                    console.print(f"      [red]password:[/red] [bold white]{pw}[/bold white]")
    else:
        console.print(f"  [dim]{data}[/dim]")


def _render_social(source, data):
    """Render platform username hits."""
    if not data:
        return
    found = [r for r in data if r.get("found")]
    not_found = [r for r in data if not r.get("found")]
    if found:
        t = Table(box=box.SIMPLE, show_header=False, padding=(0,1))
        t.add_column("", style="green", width=3)
        t.add_column("platform", style="bold")
        t.add_column("url", style="cyan")
        for r in found:
            t.add_row("✓", r["platform"], r["url"])
        console.print(t)
    console.print(f"  [dim]checked {len(data)} platforms — {len(found)} found, {len(not_found)} not found[/dim]")


def _render_web(source, data):
    """Render dork results — only show hits that actually mention the query term."""
    if not data:
        return

    def _is_relevant(r, query_hint=""):
        href  = (r.get("href", r.get("url", "")) or "").lower()
        body  = (r.get("body", r.get("snippet", "")) or "").lower()
        title = (r.get("title", "") or "").lower()
        if not query_hint:
            return True
        q = query_hint.lower()
        return q in href or q in body or q in title

    # source is "Dork:email:wearehackers4life@icloud.com" — third part is the actual value
    parts = source.split(":", 2)
    query_hint = parts[2] if len(parts) == 3 else (parts[1] if len(parts) == 2 else "")

    if isinstance(data, dict):
        any_results = False
        for template, results in data.items():
            if not results or not isinstance(results, list):
                continue
            relevant = [r for r in results if _is_relevant(r, query_hint)]
            if not relevant:
                continue
            any_results = True
            console.print(f"  [yellow]{template}:[/yellow]")
            for r in relevant[:5]:
                title = r.get("title", "")
                href  = r.get("href", r.get("url", ""))
                body  = r.get("body", r.get("snippet", ""))[:120]
                console.print(f"    [green]→[/green] [cyan]{href}[/cyan]")
                if title:
                    console.print(f"      [bold]{title}[/bold]")
                if body:
                    console.print(f"      [dim]{body}[/dim]")
        if not any_results:
            console.print("  [dim]no results[/dim]")
    elif isinstance(data, list):
        relevant = [r for r in data if _is_relevant(r, query_hint)]
        if not relevant:
            console.print("  [dim]no results[/dim]")
            return
        for r in relevant[:10]:
            href  = r.get("href", r.get("url", ""))
            title = r.get("title", "")
            body  = r.get("body", r.get("snippet", ""))[:120]
            console.print(f"    [green]→[/green] [cyan]{href}[/cyan]")
            if title:
                console.print(f"      [bold]{title}[/bold]")
            if body:
                console.print(f"      [dim]{body}[/dim]")


def _render_leaked(source, data):
    """Render paste site hits — filter out generic homepage/nav results."""
    if data is None:
        return

    # source is "Paste:email:wearehackers4life@icloud.com" — third part is the actual query value
    parts = source.split(":", 2)
    query_hint = parts[2].lower() if len(parts) == 3 else ""

    # these URL patterns are pastebin's own nav pages, never actual paste content
    _JUNK_SUFFIXES = (
        "pastebin.com/", "pastebin.com/languages", "pastebin.com/pro",
        "pastebin.com/site/", "pastebin.com/doc_api", "pastebin.com/passmailer",
        "pastebin.com/faq", "paste.ee/", "ghostbin.com/",
    )

    def _is_real_paste(r):
        url  = (r.get("url", r.get("href", "")) or "").lower()
        body = (r.get("snippet", r.get("body", "")) or "").lower()
        # reject generic homepage/nav URLs
        for junk in _JUNK_SUFFIXES:
            if url.rstrip("/").endswith(junk.rstrip("/")):
                return False
        # must actually contain the query term somewhere
        if query_hint and query_hint not in url and query_hint not in body:
            return False
        return True

    if isinstance(data, list):
        relevant = [r for r in data if _is_real_paste(r)]
        if not relevant:
            console.print("  [dim]no hits[/dim]")
            return
        for r in relevant[:10]:
            url   = r.get("url", r.get("href", ""))
            title = r.get("title", "")
            snip  = r.get("snippet", r.get("body", ""))[:120]
            console.print(f"    [yellow]→[/yellow] [cyan]{url}[/cyan]")
            if title:
                console.print(f"      [bold]{title}[/bold]")
            if snip:
                console.print(f"      [dim]{snip}[/dim]")
    elif isinstance(data, dict):
        for k, v in data.items():
            if v:
                console.print(f"  [dim]{k}:[/dim] {v}")


def _render_darkweb(source, data):
    """Render dark web index hits."""
    if not data:
        console.print("  [dim]no hits[/dim]")
        return
    if isinstance(data, list):
        for r in data[:10]:
            url   = r.get("url", r.get("href", ""))
            title = r.get("title", "")
            snip  = r.get("snippet", r.get("body", ""))[:120]
            console.print(f"    [magenta]→[/magenta] [bold]{title}[/bold]")
            console.print(f"      [dim]{url}[/dim]")
            if snip:
                console.print(f"      {snip}")
    else:
        console.print(f"  [dim]{data}[/dim]")


def display_intel(tid, alias):
    """Pretty-print everything saved for this target."""
    import ast

    intel = pm.get_all_intel(tid)
    notes = pm.get_notes(tid)

    console.print()
    console.print(Rule(f"[bold red]intel — {alias}[/bold red]", style="red"))

    if not intel and not notes:
        console.print("[dim]nothing on file yet.[/dim]")
        return

    cat_order  = ["breach", "social", "web", "leaked", "darkweb"]
    cat_labels = {
        "breach":  ("BREACH / LEAKS",    "red"),
        "social":  ("SOCIAL PROFILES",   "cyan"),
        "web":     ("WEB DORK RESULTS",  "green"),
        "leaked":  ("PASTE SITES",       "yellow"),
        "darkweb": ("DARK WEB INDEXES",  "magenta"),
    }
    renderers = {
        "breach":  _render_breach,
        "social":  _render_social,
        "web":     _render_web,
        "leaked":  _render_leaked,
        "darkweb": _render_darkweb,
    }

    # dedupe: keep only the most recent entry per source name
    seen_sources = {}
    for i in intel:
        key = i["source"]
        if key not in seen_sources or i["found_at"] > seen_sources[key]["found_at"]:
            seen_sources[key] = i

    by_cat = {}
    for i in seen_sources.values():
        by_cat.setdefault(i["category"], []).append(i)

    for cat in cat_order:
        items = by_cat.get(cat, [])
        if not items:
            continue
        label, colour = cat_labels[cat]
        console.print(f"\n[bold {colour}]{'─'*4} {label} {'─'*4}[/bold {colour}]")

        for i in items:
            raw = i["data"]
            # data is stored as string repr — safely parse back
            if isinstance(raw, str):
                try:
                    data = ast.literal_eval(raw)
                except Exception:
                    data = raw
            else:
                data = raw

            # strip the embedded query value from source label for clean display
            display_source = ":".join(i["source"].split(":")[:2])
            console.print(f"[dim]source: {display_source}  •  {i['found_at'][:16]}[/dim]")
            renderers[cat](i["source"], data)
            console.print()

    if notes:
        console.print(f"[bold white]{'─'*4} NOTES {'─'*4}[/bold white]")
        # dedupe: show each unique note text once only, keeping the earliest timestamp
        seen_notes = {}
        for n in notes:
            key = n["note"]
            if key not in seen_notes:
                seen_notes[key] = n
        for n in seen_notes.values():
            tag  = ""
            text = n["note"]
            if text.startswith("[intake]"):
                tag, text = "[dim cyan][intake][/dim cyan]", text[9:]
            elif text.startswith("[manual]"):
                tag, text = "[dim yellow][manual][/dim yellow]", text[9:]
            elif text.startswith("[note]"):
                tag, text = "[dim green][note][/dim green]", text[7:]
            console.print(f"  [dim]{n['added_at'][:16]}[/dim]  {tag}  {text}")


def add_manual_info(tid):
    """Let user append extra info / notes to an existing target."""
    console.print()
    console.print(Rule("[bold red]add info[/bold red]", style="red"))
    console.print("[dim]type any info to save — press enter on blank line to finish[/dim]\n")

    # structured fields first
    want_structured = Confirm.ask("add structured fields? (name / email / etc)", default=False)
    if want_structured:
        fields_map = {
            "name": "full name",
            "username": "username",
            "email": "email",
            "phone": "phone",
            "location": "location",
            "ip": "IP address",
            "address": "physical address",
            "vehicle": "vehicle info",
        }
        for key, label in fields_map.items():
            val = Prompt.ask(f"  [cyan]{label:16}[/cyan]", default="")
            if val:
                pm.save_note(tid, f"[manual] {key}: {val}")
                console.print(f"  [green]saved.[/green]")

    # free text notes
    console.print("\n[dim]free notes (blank to stop):[/dim]")
    while True:
        note = Prompt.ask("  [red]>[/red]", default="")
        if not note:
            break
        pm.save_note(tid, f"[note] {note}")
        console.print("  [green]saved.[/green]")

    console.print("[green]info added.[/green]")


def pick_existing_target():
    targets = pm.list_targets()
    if not targets:
        return None, None
    console.print("\n[bold]saved targets:[/bold]")
    for i, t in enumerate(targets, 1):
        console.print(f"  [cyan]{i}.[/cyan] {t['alias']}  [dim]{t['created_at'][:10]}[/dim]")
    c = Prompt.ask("select", default="1")
    if c.isdigit() and 1 <= int(c) <= len(targets):
        t = targets[int(c)-1]
        return t["alias"], pm.get_target_id(t["alias"])
    return None, None


def main():
    banner()

    # ── entry: new target or existing ─────────────────────────────────────
    targets = pm.list_targets()
    if targets:
        console.print("[bold]what do you want to do?[/bold]")
        console.print("  [cyan]1[/cyan]  new target")
        console.print("  [cyan]2[/cyan]  load existing target")
        choice = Prompt.ask("[red]>[/red]", choices=["1", "2"], default="1")
    else:
        choice = "1"

    if choice == "1":
        alias, tid, fields = intake_target()
        # auto-run scan right after intake
        if Confirm.ask("\n[yellow]run full scan now?[/yellow]", default=True):
            run_full_scan(alias, tid, fields)
            display_intel(tid, alias)
    else:
        alias, tid = pick_existing_target()
        if not alias:
            console.print("[red]no target selected.[/red]")
            sys.exit(0)
        display_intel(tid, alias)

    # ── post-scan loop ─────────────────────────────────────────────────────
    while True:
        console.print()
        console.print(f"[dim]active: [bold]{alias}[/bold][/dim]")
        console.print("[bold]options:[/bold]")
        console.print("  [cyan]1[/cyan]  add / edit info")
        console.print("  [cyan]2[/cyan]  run scan again")
        console.print("  [cyan]3[/cyan]  view all intel")
        console.print("  [cyan]4[/cyan]  custom dork")
        console.print("  [cyan]5[/cyan]  switch target")
        console.print("  [cyan]0[/cyan]  exit")
        c = Prompt.ask("[red]>[/red]", default="0")

        if c == "1":
            add_manual_info(tid)

        elif c == "2":
            # re-gather queries from notes
            notes = pm.get_notes(tid)
            fields = {}
            for n in notes:
                note_text = n["note"]
                for key in ("name", "username", "email", "phone"):
                    prefix = f"[intake] {key}: "
                    if note_text.startswith(prefix):
                        fields[key] = note_text[len(prefix):]
                    mprefix = f"[manual] {key}: "
                    if note_text.startswith(mprefix):
                        fields[key] = note_text[len(mprefix):]
            q = Prompt.ask("[cyan]search query[/cyan]", default=list(fields.values())[0] if fields else "")
            qtype = Prompt.ask("type", choices=["email","username","name","phone"], default="email")
            fields[qtype] = q
            run_full_scan(alias, tid, fields)
            display_intel(tid, alias)

        elif c == "3":
            display_intel(tid, alias)

        elif c == "4":
            dork = Prompt.ask("[cyan]dork string[/cyan]")
            console.print()
            results = custom_dork(dork)
            if not results:
                console.print("[dim]no results.[/dim]")
            for r in results:
                console.print(f"  [green]{r.get('href')}[/green]")
                console.print(f"  [dim]{r.get('body', '')[:120]}[/dim]\n")

        elif c == "5":
            alias, tid = pick_existing_target()
            if alias:
                console.print(f"[green]switched to:[/green] {alias}")
                display_intel(tid, alias)

        elif c == "0":
            console.print("[dim]out.[/dim]")
            sys.exit(0)


if __name__ == "__main__":
    main()
