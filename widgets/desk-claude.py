#!/usr/bin/python3
"""Data for desk-claude.jsx.

Reads the per-session files the Claude Code status line script writes
(statusline/claude-statusline.py -> ~/Library/Caches/desk-claude/status-<session>.json)
and Claude Code's own list of running sessions (~/.claude/sessions/<pid>.json: sessionId + busy/idle;
a session counts as open only while its pid is alive).
Prints one JSON object: plan limits (newest reading), open sessions, closed sessions (last 24 h), today's total.
Plan limits = newest reading per limit across those files.
Local files only, no network. Paths/cwd are NOT passed on to the widget.
"""
import glob, json, os, time

CACHE = os.path.expanduser("~/Library/Caches/desk-claude")
LIVE = os.path.expanduser("~/.claude/sessions")
now = time.time()
midnight = time.mktime(time.localtime(now)[:3] + (0, 0, 0, 0, 0, -1))


def g(d, *path):
    for p in path:
        if not isinstance(d, dict):
            return None
        d = d.get(p)
    return d


def load(p):
    try:
        with open(p) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


# running Claude Code sessions: sessionId -> busy/idle
# Skip "spare" processes (pre-started by the Claude Code daemon for the next background job, not sessions);
# a terminal whose conversation moved to a background job has parkedJobId = that job's id -> show only the job,
# and keep the terminal's row out of every list + today's total (the job's cost already includes it).
# The terminal -> job map is kept in parked.json so the row stays hidden after the terminal closes (pruned after 3 days).
PARKED = os.path.join(CACHE, "parked.json")
parked = load(PARKED) or {}
parked_before = json.dumps(parked, sort_keys=True)
running, spares = {}, set()
for p in glob.glob(os.path.join(LIVE, "*.json")):
    s = load(p) or {}
    pid, sid = s.get("pid"), s.get("sessionId")
    if not isinstance(pid, int) or not sid:
        continue
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        continue
    except PermissionError:
        pass
    if s.get("spare"):
        spares.add(sid)
        continue
    job = s.get("parkedJobId")
    if isinstance(job, str) and job:
        parked[sid] = {"job": job, "at": now}
    running[sid] = {"status": s.get("status") or "", "name": s.get("name") or "", "bg": s.get("kind") == "bg"}
parked = {k: v for k, v in parked.items() if isinstance(v, dict) and now - (v.get("at") or 0) < 3 * 86400}
if json.dumps(parked, sort_keys=True) != parked_before:
    try:
        os.makedirs(CACHE, mode=0o700, exist_ok=True)
        with open(PARKED + ".tmp", "w") as f:
            json.dump(parked, f)
        os.replace(PARKED + ".tmp", PARKED)
    except OSError:
        pass

rows = [d for d in (load(p) for p in glob.glob(os.path.join(CACHE, "status-*.json"))) if d]
rows.sort(key=lambda d: d.get("_saved") or 0, reverse=True)
all_sids = [d.get("session_id") or "" for d in rows]
hidden = set(spares) | {t for t, v in parked.items() if any(x.startswith(v.get("job") or "\0") for x in all_sids)}

# Plan limits: newest reading PER LIMIT across the Claude Code status-line saves. Per limit, because Claude Code's
# first status-line run after start-up sends only seven_day — taking the newest file whole blanked the 5-hour ring.
best = {}  # key -> (saved, value)
for d in rows:
    for k in ("five_hour", "seven_day"):
        v = g(d, "rate_limits", k)
        if isinstance(v, dict) and (d.get("_saved") or 0) > best.get(k, (0,))[0]:
            best[k] = (d.get("_saved") or 0, v)


def lim(k):
    if k not in best:
        return None
    t, v = best[k]
    return {**v, "at": t}


def item(d):
    ctx = d.get("_ctx") or {}
    sid = d.get("session_id")
    return {
        "name": (d.get("session_name") or g(running, sid, "name") or "")[:60],
        "model": g(d, "model", "display_name") or "",
        "ctx": ctx.get("pct"),
        "ctxUsed": ctx.get("used"),
        "ctxSize": ctx.get("size"),
        "cost": g(d, "cost", "total_cost_usd"),
        "mins": round((g(d, "cost", "total_duration_ms") or 0) / 60000),
        "saved": d.get("_saved") or 0,
        "busy": g(running, sid, "status") == "busy",
        "bg": bool(g(running, sid, "bg")),
    }


# plan limits above use every row; the lists and today's total skip spares + parked terminals,
# and the closed list skips sessions that never ran (no context reading, $0)
shown = [d for d in rows if d.get("session_id") not in hidden]
used = lambda d: g(d, "_ctx", "pct") is not None or (g(d, "cost", "total_cost_usd") or 0) > 0
open_s = [item(d) for d in shown if d.get("session_id") in running]
closed = [item(d) for d in shown if d.get("session_id") not in running and used(d) and now - (d.get("_saved") or 0) < 86400][:8]
today = [d for d in shown if (d.get("_saved") or 0) >= midnight]

print(json.dumps({
    "limits": {"five": lim("five_hour"), "week": lim("seven_day"), "at": min(b[0] for b in best.values())} if best else None,
    "open": open_s,
    "closed": closed,
    "todayCost": round(sum(g(d, "cost", "total_cost_usd") or 0 for d in today), 2),
}))
