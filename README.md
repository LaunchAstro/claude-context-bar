# Claude Context Bar

A dependency free status line for [Claude Code](https://claude.com/claude-code).
An unaffiliated community project, not made by or endorsed by Anthropic.

One line at the bottom of every pane, showing what the session is actually
costing you:

```
Opus 5 (1M) │ my-project │ ██████░░░░ 66% │ $3.37 │ alex · 5h 54% exp 2h · 7d 44% exp 3d
```

| Segment | Meaning |
|---|---|
| `Opus 5 (1M)` | The model, and the size of the context window it's actually running with |
| `my-project` | Working directory (basename) |
| `██████░░░░ 66%` | Context consumed, rescaled onto the *usable* window |
| `$3.37` | Cumulative cost for this session |
| `alex` | The seat, meaning which account's subscription this pane is spending |
| `5h 54% exp 2h · 7d 44% exp 3d` | Burn against the 5 hour and 7 day quotas, and how long each window has left before it resets |

The bar and the quota figures share one colour ramp: green under 50%, amber to
65%, orange to 80%, red above. The context bar flashes once it goes red.

## Requirements

Node 18 or newer. Nothing else. No packages, no install step, no network.

## Install

```sh
git clone https://github.com/LaunchAstro/claude-context-bar.git
```

Put `claude-statusline.js` anywhere you like and point Claude Code at it in
`~/.claude/settings.json`:

```json
"statusLine": {
  "type": "command",
  "command": "node /path/to/claude-context-bar/claude-statusline.js"
}
```

If `node` isn't on the PATH Claude Code sees, give the absolute path to it
(`/usr/local/bin/node`, `/opt/homebrew/bin/node`, and so on). Claude Code
expands `$HOME`, so a path under your home directory stays portable across
machines.

Restart a session to pick up changes. A running pane keeps the version it
booted with.

## The context cap

`Opus 5 (1M)` is the real window size for that session. The bar reads it from
the payload instead of guessing it from the model's name. Boot on a 200k model and it says
`(200k)`. The figure and the percentage bar come from the same number, so they
can't drift apart.

Claude Code already spells the cap into the display name for some models
(`Sonnet 5 (1M context)`) and not others. The bar strips that suffix and
restates the cap, so every model reads the same way.

If a payload declares no window size, the bar shows no cap at all rather than a
guessed one.

## The countdown

`exp 2h` is how long that quota window has left. It always rounds **down**, so
the bar never claims more room than there is: 1.9 days left reads `1d`, not
`2d`. The last minute reads `<1m` rather than `0m`, which would look expired.
Once a window's reset stamp passes, the bar drops its countdown.

## The seat name

Claude Code puts no account anywhere in the status line payload, so the bar
works the seat out from the config directory the session booted with, in this
order:

1. The local part of the signed in email in `.claude.json`, so
   `alex@example.com` becomes `alex`.
2. The config directory's own name, when `CLAUDE_CONFIG_DIR` points at one
   called `.claude-seat-<name>`. That's the fallback for a seat that signed in
   with a long lived token and never cached a profile.
3. `api`, when there's no subscription behind the session at all.

This earns its keep if you run several subscriptions side by side, each under
its own `CLAUDE_CONFIG_DIR`, and want to know which one a pane is spending.

## Narrow panes

Claude Code passes the pane's width in `COLUMNS`, and the line gives up detail
until it fits, least useful first:

| Order | Given up |
|---|---|
| 1 | The context cap |
| 2 | The bar glyphs (the percentage and its colour stay) |
| 3 | Cost |
| 4 | Directory |
| 5 | Model |
| 6 | The countdowns |

The bar never gives up the quota figures or the seat name, because they're what
it's for. Below roughly 30 columns even those won't fit, and the line runs long
rather than say nothing useful.

If `COLUMNS` isn't set, the bar gives up nothing. An unknown width isn't a
reason to render less than you asked for.

## Why the percentage looks lower than you expect

Claude Code reserves a slice of the window for auto compaction, so the raw
remaining percentage never reaches zero. The bar rescales onto what you can
actually use, so 100% means "out of room now", not "out of room eventually". Override
the reserve with `CLAUDE_CODE_AUTO_COMPACT_WINDOW` if it ever changes.

## Degrading

Every segment stands on its own, and the bar leaves out any segment with no data
rather than guessing at it. A session with no subscription behind it shows no
quota figures. A payload with no cost shows no dollars.

If the script can't parse the payload at all, it exits quietly and Claude Code
falls back to its own default, because a status line that fails is worth less
than no status line.

## Context files

Each statusline input with a valid session id and context reading publishes
`~/.claude/ctx/<session_id>.json`. With `HERDR_PANE_ID` set to a valid pane id
(such as `wAb:p1`), it also replaces `~/.claude/ctx/by-pane/<pane_id>.json`.
All seats share this location, independently of `CLAUDE_CONFIG_DIR`.

The record has `session_id`, `pane_id`, `percent`, `raw_percent`, `tokens`,
`context_window_size` and `time` (ISO UTC). `percent` uses the same calculation
as the displayed bar; `raw_percent` is the unscaled window usage and `tokens`
is its estimated token count. The usable-window percentage is not the raw
percentage used by `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE`.

Writes replace each file atomically with user-only permissions. Invalid payloads
publish nothing; disk failures leave the display working. The timestamp changes
only when the statusline receives input. A quiet session's old record can still
be accurate, so consumers should combine age with activity when raising alerts.

## Tests

```
node --test test.js
python3 test_context.py
```

No packages or running session needed. Writer tests use Python 3 and temporary homes. `render()` is a pure function of
the payload, the clock and the environment, and the process only touches stdin,
the clock and the disk inside `main()`.

## Licence

MIT. See [LICENSE](LICENSE).
