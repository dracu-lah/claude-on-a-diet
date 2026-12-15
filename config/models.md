# Models: which one for which task

Read by the model gate in `~/.claude/hooks/token_guard.py` (it injects the Routing section on the
first prompt of a session). Edit the table here; the hook picks it up on the next session.
When a session shows a model is better or worse at something than this says, update this file and
date the line.

## Routing

| Task | Model (`/model ...`) | Effort |
| --- | --- | --- |
| Question, lookup, status, DSR, commit message, no code change | `haiku` (claude-haiku-5-5) | low |
| Small fix with a known cause, strings and en.json, docs, tests for existing code | `sonnet` (claude-sonnet-5-5) | low or medium |
| Feature or refactor from a written plan, UI from the design system, build and test loops | `sonnet` | medium |
| Large multi-file build from a plan, understood but fiddly | `sonnet` | high |
| Plan a feature (each platform, edge cases), architecture, design or UX direction, bug with an unknown cause, crash, TV performance, security, hooks and config design, release risk (2026-12-15: Opus ends with a fix brief, a Sonnet builder builds) | `opus` (claude-opus-5-5) | high |
| Opus at high failed once, or a concurrency or data-loss bug | `opus` | xhigh |
| Plan and then build in one session | `opusplan` (Opus in plan mode, Sonnet after you approve) | as set |
| Opus in plan mode, else Sonnet (the name `/model opusplan` shows, added 2026-11-04) | same as the `opusplan` row: Opus plans, Sonnet builds | as set (high in plan mode, medium after) |
| claude-fable-5-1 | not profiled yet: the gate never picks it until a row is added here | |

Gate rules (rev 2026-12-09, loud gate): no hook can switch the model, so the gate makes the switch
cheap to do by hand. The hook guesses the prompt's tier from keywords (question, build, or plan,
design and unknown-cause bug).
- **Fresh session** (first prompt, or after `/clear`, with no `/model` typed yet): a prompt the model
  does not fit is blocked with the exact command (`/q <question>`, `/model haiku`, `/model opus`,
  Shift+Tab into plan mode on `opusplan`). A stronger model on a build only warns (a fix may hide an
  unknown cause). `--stay` in the prompt keeps the model.
- **Mid-session and after `/compact`**: never blocks; shows a visible warning only when the tier
  changes from the last prompt, and a pure question is handed to the `quick` subagent (Haiku) when it
  needs reads, or answered from context in a few lines.
- **Plan and auto mode route by themselves** (or any mode with `CLAUDE_GATE_MODE=orchestrate`): no
  block, no warning; you talk to the orchestrator (best: Opus at medium effort) and the gate tells it
  which agent takes the prompt. Plan mode: research via `quick` or `deep`, ask, then write the plan
  with `agent:`, `model:`, `depends:`, `files:` per task. Auto mode: question to `quick`, build or fix
  to `builder` (worktree) then `reviewer`, plan, design or unknown cause to `deep`.
- **Tier agents** (2026-12-15, usage cut; `~/.claude/agents`, frontmatter beats `CLAUDE_CODE_SUBAGENT_MODEL`, each has `maxTurns`): `deep` Opus high, 60 turns, only plans or diagnoses and ends with a fix brief; `builder` Sonnet medium, 80 turns, builds; `quick` Haiku low, 20 turns, lookups, status and waiting on builds; `reviewer` Sonnet medium, 30 turns, read only. At the cap a worker writes a handoff into the plan's Progress and stops. Measured before this change: Opus subagents were 46% of tokens (avg 192 turns). A plan task's `agent:` header names one; without it, pick by the routing table above.
- `opusplan` fits builds always and plans in plan mode. Hands-free plan runs are never checked; they
  pick the model per task in worker subagents. Mid-task, never switch yourself: a switch makes the
  whole history re-read without the prompt cache.

Main session default (2026-12-15): Sonnet medium (`model: sonnet`); Opus only by `/model opus`. The gate prints one MODEL line when Opus gets a non-plan prompt or Sonnet gets a plan, design or bug hunt; it never blocks.

Effort follows the model: `modelSettings` in `~/.claude/settings.json` sets opus-5-5 to medium
(`deep` runs Opus at high through its frontmatter) and
sonnet-5-5 to medium (2026-12-15, main session default), so `/model` alone usually sets both. On a new release, update ALIASES in
the hook too (it resolves `opus` in settings.json to an ID for a fresh session). Use `/effort <level>` to change it.

## Claude Code features that save repeated work

- **`opusplan`**: one session, Opus thinks in plan mode (Shift+Tab), Sonnet does the edits after
  approval. Saves the manual switch on every feature.
- **Skills** (`~/.claude/skills/<name>/SKILL.md`): any procedure done twice (release checklist,
  emulator test pass, screenshot set) becomes a skill, loaded only when used. `dsr` is the model.
- **Hooks**: rules that must always hold go here, not in prose (token guard, this gate).
- **Plan files with Progress / handoff**: `/clear` often, resume from the file alone.
- **Monitor and `/loop`**: wait for a build, CI or emulator without polling turns.
- **Worktrees** (`EnterWorktree`): a second feature in parallel without stashing.
- **Workflows / ultracode, subagents**: multi-agent, costly; off unless the locked token rules allow.
- To evaluate before relying on: `advisorModel` (a server-side advisor for the main model),
  `fastMode` (faster Opus output), `PostModelSwitch` hook event.
