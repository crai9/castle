"""A read-only, auto-refreshing local page. No network listener or remote assets."""

from datetime import datetime
from html import escape
import os
from pathlib import Path
import time
import uuid

from src.refinement.routing import queue_snapshot
from src.thermal import thermal_state

STYLE = """
:root {color-scheme:dark; font:15px/1.5 -apple-system,BlinkMacSystemFont,system-ui,sans-serif;color:#e3edf2;background:#0f181e}
body{margin:0 auto;padding:4vw;max-width:1180px}header,.row,.status,footer{display:flex;align-items:center;gap:16px;flex-wrap:wrap}
header,footer{justify-content:space-between}header{border-bottom:1px solid #40515a;padding-bottom:20px}
h1{font:normal 40px Georgia,serif;margin:3px 0}h2{font-size:17px;font-weight:550;margin-top:34px}
small,footer,details{color:#9db0ba}small{font-size:13px}strong{font-weight:550}
.eyebrow{color:#c7af80;text-transform:uppercase;font-size:12px;letter-spacing:2px}
.status{margin:22px 0;gap:12px}.card,.row{border:1px solid #32444e;background:#16242c;border-radius:10px;padding:17px 20px}
.card{flex:1;min-width:150px}.card strong{display:block;font-size:21px;margin-top:3px}
.row{margin:8px 0;gap:10px 18px}.title{flex:1;min-width:235px;overflow-wrap:anywhere}.tag{width:94px;font-size:13px;color:#e7c284}
.done,.ok{color:#79d3ad}.failed,.held,.warn{color:#ffac92}
code{font-size:12px}details{flex-basis:100%;font-size:13px;overflow-wrap:anywhere}
a{color:#94cee5;text-underline-offset:3px}footer{margin:28px 0;font-size:12px}
"""


def stamp(t):
    return datetime.fromtimestamp(t).strftime("%d %b · %H:%M:%S")


def row(j):
    path = Path(j["work"])
    state = j["state"]
    log = path / "worker.log"
    board = path / "review/cycles.html"
    if j.get("host") == "Metal" and any((path / f).is_file() for f in ("cycles.html", "cycles.review.json")):
        board = path / "cycles.html"
    elapsed = j.get("seconds")
    note = escape(j.get("message", ""))
    if state == "sending" and log.exists():
        lines = log.read_bytes()[-65536:].decode(errors="replace").splitlines()
        count = sum("Saved:" in line for line in lines)
        note = f"{count} new frames saved" if count else "Waiting for Blender or checking cache"
        state = "rendering" if count or any("Starting " in line for line in lines) else state
    if state == "done":
        note = f"{j.get('cached', 0)} reused" if "cached" in j else "Finished"
        if j.get("recovered"):
            note = "Recovered"
        if elapsed is not None:
            note += f" · {elapsed:.1f} s"
    link = board if state == "done" and board.exists() else log
    anchor = (
        f'<a href="{escape(link.as_uri())}">{"Open board" if link == board else "Log"}</a>'
        if link.exists()
        else ""
    )
    # New reviews have a JSON manifest. Old self-contained HTML stays readable.
    manifest = board.with_suffix(".review.json")
    if state == "done" and manifest.is_file():
        from src.studio import HOME
        anchor = f'<a href="{HOME}#renders?job={escape(j["id"])}">Review in Studio</a>'
    return f"""<div class="row"><strong class="tag {escape(state)}">{escape(state.title())}</strong>
    <div class="title"><strong>{escape(j["title"])}</strong><br><small>{escape(j.get("host", "RTX"))} · {j["frames"]} frames · {stamp(j["created"])}</small></div>
    <small>{note}</small>{anchor}
    <details><summary>Job details</summary><code>{escape(j["id"])}</code><br>{escape(str(path))}</details></div>"""


def render(base, folder, jobs):
    folder.mkdir(exist_ok=True, parents=True)
    heartbeat = folder / "heartbeat"
    live = heartbeat.exists() and time.time() - heartbeat.stat().st_mtime < 140
    status = queue_snapshot(base).split(" · ")
    level = thermal_state()
    paused = (folder / "paused").exists()
    state = "Paused" if paused else "Ready" if live else "Check runner"
    cards = [
        ("RTX 4080 · OptiX", status[1].split()[-1].title()),
        ("Mac · Metal", status[2].split()[-1].title()),
        ("Thermal pressure", level.title()),
        ("Overnight runner", state),
    ]
    sections = []
    busy = []
    if "busy" in status[2] and not any(j["state"] == "local" for j in jobs):
        busy.append("Mac queue occupied by other Blender work")
    if "busy" in status[1] and not any(j["state"] in ("retrieving", "sending") for j in jobs):
        busy.append("RTX queue reserved by another process")
    if busy:
        sections.append("<small>" + " · ".join(busy) + "</small>")
    for title, states in [
        ("Active and waiting", ("queued", "sending", "retrieving", "local", "waiting")),
        ("Needs attention", ("failed", "held")),
        ("Recent results", ("done", "cancelled")),
    ]:
        selected = [j for j in jobs if j["state"] in states]
        if title == "Recent results":
            selected = selected[::-1][:30]
        sections.append(
            f"<h2>{title} · {len(selected)}</h2>"
            + ("".join(row(j) for j in selected) or "<small>None</small>")
        )
    html = (
        """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <meta http-equiv="refresh" content="8"><title>Castle · Render desk</title><style>"""
        + STYLE
        + """</style>
    <header><div><div class="eyebrow">Gothic Hilltop Castle</div><h1>Render desk</h1></div>
    <div>"""
        + status[0].title()
        + "<br><small>Snapshot "
        + stamp(time.time())
        + f"""</small><small id="fresh"></small></div></header>
    <script>if(Date.now()/1000-{int(time.time())}>140)document.getElementById('fresh').textContent=" · Snapshot stale. Check runner."</script>
    <div class="status">"""
        + "".join(
            f'<div class="card"><small>{k}</small><strong class="{"ok" if v in ("Free", "Ready", "Nominal") else "warn" if v in ("Critical", "Serious", "Check runner") else ""}">{v}</strong></div>'
            for k, v in cards
        )
        + """</div>"""
        + "".join(sections)
        + """
    <footer><span>Local queue locks · Connectivity is checked on submission</span>
    <span>Review only · No automatic promotion</span></footer></html>"""
    )
    tmp = folder / (uuid.uuid4().hex + ".html.tmp")
    tmp.write_text(html)
    os.replace(tmp, folder / "index.html")
