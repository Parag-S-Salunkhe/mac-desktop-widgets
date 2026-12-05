# Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| A widget is blank or frozen after an edit | Übersicht read a half-written file | Save the file again (atomically), or Übersicht menu → Refresh All Widgets |
| Text flickers | `backdrop-filter` blur | Remove it; use the gradient shade instead |
| Disk free doesn't match the Stats app | Stats adds purgeable space | The widget matches Finder (`df` Avail, decimal GB) |
| Network shows `–` | It's the first refresh: rates need two samples | Wait 10 s |
| Speed test says *timed out* | VPN path or slow line | Run it again with the VPN off to test the line itself |
| No **Quit** button for an app | It's in `KEEP`, it's not in an Applications folder, or it's a system process | By design; move the app to `/Applications` if you want it quittable |
| Wallpaper doesn't change | Already done today, or the feed is down | ↻ for a Spotlight picture; it re-checks Bing hourly |
| Battery drains faster after changing the wallpaper | System Settings is still open on the Wallpaper pane | Quit System Settings |
| Clock shows the wrong city as local | No zone in `ZONES` matches the Mac's zone | Expected: the Mac's zone name is shown instead; add it to `ZONES` if you like |
| Claude card says *no reading yet* | The status line isn't set up, or no reply since | Add `statusLine` to `~/.claude/settings.json` (Part 5) and send a message |
| A ring shows `–` | That limit has no reading yet (Claude Code's first status-line run after start-up sends only the weekly one) | It fills in at the next reply; nothing to fix |
| Two rows for one conversation, or a row for a helper process | An older `desk-claude.py` without the background-job fix | Copy the current `desk-claude.py` and `desk-claude.jsx` |
| A session's dot is missing but the session is open | It never got a reply since the status line was added | Send one message in it |
| Claude card is covered by a stats panel | `desk-system.jsx` is an older copy without `reportBottom` | Copy the current `desk-system.jsx` too |
