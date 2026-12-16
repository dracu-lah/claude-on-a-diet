# claude-on-a-diet 🥗

My Claude Code setup, packed so a fresh machine (or a friend) gets it in one prompt:
global rules, a token-budget hook with a model gate, settings, my own skills, and a list of
third-party skills and plugins that are installed **fresh** (so you always get their latest version).

Works on Windows, macOS and Linux, from bash, zsh, PowerShell or cmd.

## Use it

Needs [Claude Code](https://claude.com/claude-code), Node.js 18+ and git. Python 3 is optional
(only for the token guard hook).

```sh
git clone https://github.com/dracu-lah/claude-on-a-diet
cd claude-on-a-diet
claude
```

Then send this prompt:

```text
start configuring
```

Claude checks your machine and asks one round of questions: what to install, which skills,
your name and git author (for the `{{PLACEHOLDERS}}`), which MCP servers stay on, and which of my
personal rules to drop. It shows a dry run, backs up your current `~/.claude`, then installs.
Restart Claude Code afterwards.

Later, to pull in new rules and the newest skills:

```text
git pull, then start configuring again
```

## What's inside

| Path | What |
| --- | --- |
| `config/CLAUDE.md` | Global rules: working method, reply format, hands-free plan runs (orchestrator + worker subagents), publishing split (feature-branch push, PR and dev deploy are Claude's; prod, merge, release are yours) |
| `config/ref/` | On-demand rule files (shell, UI skills, devices, releases); `CLAUDE.md` stays a short core and points at them; installed with `--rules` |
| `config/models.md` | Which model and effort for which task (read by the model gate) |
| `config/hooks/token_guard.py` | Hook: blocks wasteful reads/commands and user-only publishing (prod, main/dev push, force, tags, merge), adds a model gate to each prompt: on a fresh session it blocks a prompt the model does not fit (a question on Opus, a plan on Sonnet) and says what to type, mid-session it shows a warning when the task tier changes; `--stay` skips it |
| `config/agents/quick.md` | Haiku subagent the gate hands pure questions to; `config/skills/q` is `/q <question>`, one turn on Haiku (both installed with `--own-skills`) |
| `config/settings.json` | Settings (merged into yours, never replaces them) |
| `config/settings.remove.json` | Retired values the installer takes out of yours first (merge alone only adds) |
| `config/skills/` | My own skills (`dsr`, `figma-reading`) |
| `manifest/skills.json` | Third-party skills (`default: true` = my everyday set), installed with `npx skills` |
| `manifest/tools.json` | Pinned CLI tools (graphify 0.9.130 via pipx, code graph only), installed with `--tools` |
| `manifest/plugins.json` | Plugin marketplaces and plugins |
| `manifest/mcp.json` | MCP servers that stay on; every other one found is turned off |
| `scripts/test-guard.py` | Runs the hook cases (`python3 scripts/test-guard.py`); run it after any hook edit |
| `scripts/setup.mjs` | The installer (`status`, `install`, `set`, `mcp-list`, `update`, `restore`, `capture`, `check-private`) |

## Without Claude

```sh
node scripts/setup.mjs status
node scripts/setup.mjs install --all --dry-run   # see what it would do
node scripts/setup.mjs install --all             # rules, hooks, settings, own skills, default skills, plugins,
                                                 # and MCP allowlist (servers not in manifest/mcp.json go off)
node scripts/setup.mjs install --rules --skills=impeccable,wrangler
node scripts/setup.mjs set DISPLAY_NAME="Your Name" GIT_AUTHOR=your-git-name   # fills {{PLACEHOLDERS}}
node scripts/setup.mjs mcp-list                  # MCP servers found and whether they are on
node scripts/setup.mjs install --mcp --mcp-keep="claude.ai Figma"   # everything else off
node scripts/setup.mjs update                    # newest third-party skills and plugins
node scripts/setup.mjs restore                   # undo: put back the latest backup
```

Every install first copies whatever it will touch into `~/.claude/backups/claude-on-a-diet-<time>/`.

## Not included (log in per machine)

Claude login, `gh auth login`, MCP connectors (Figma, Linear...), project memories and per-project
permissions.

## Usage cuts (2026-12-15)

Measured over 14 days: subagents were 66% of tokens (Opus subagents 46%, 192 turns on average), plus about
10k polling calls. What changed:

- `maxTurns` in every agent (`builder` 80, `deep` 60, `quick` 20, `reviewer` 30); `deep` only plans or diagnoses.
- `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=50` in `settings.json` env; one task per session, `/clear` after it.
- Polling rule in the locked block: `run_in_background` and the finish notification, no sleep loops.
- `CLAUDE.md` is a short core; the rest lives in `config/ref/` and is read on demand.
- The model gate text is two lines per prompt.
- `skillOverrides` turns off Remotion, Cloudflare and SEO skills globally; turn them on per project in
  `.claude/settings.local.json` (`{"skillOverrides": {"wrangler": "on"}}`). Skills in `manifest/skills.json`
  `bundles` are folded into one host skill (`architecture`, `better-interface`, `emil-design-eng`) by
  `install --tidy`; `retired` skills move to `skills/.disabled`.
- ccusage 20.1.2 and ccstatusline 2.2.34 (npm, `--prefix ~/.local`) install with `--tools`; `--settings` sets the one-line
  status line (left: model, context %, tokens, cost, 5-hour usage block timer; right: project path (~/...), git branch, +/- lines changed, ahead/behind) and places `config/ccstatusline.json`. Restart Claude Code after.
- Graphify (`manifest/tools.json`): `node scripts/setup.mjs install --tools` runs `pipx install graphifyy==0.9.130` and
  `graphify install`, then strips the CLAUDE.md block it appends. It adds no hooks. Build a graph per project with
  `graphify update .` (tree-sitter, no LLM) and gitignore `graphify-out/`. Never `graphify extract` or `/graphify` on docs.
