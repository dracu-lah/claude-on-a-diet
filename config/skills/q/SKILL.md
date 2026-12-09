---
name: q
description: Quick question on Haiku for one turn (/q <question>). Cheapest way to ask something in a session that runs on Opus or Sonnet.
argument-hint: <question>
disable-model-invocation: true
model: haiku
effort: low
---

Answer this question: $ARGUMENTS

- Read only: grep first, then a line range; read-only commands only. No edits, commits or installs.
- Super compact: at most 8 bullets, `file:line` where it helps, no recap.
- If it needs a code change, a design decision or a bug hunt with an unknown cause, say which model
  fits (`/model sonnet` or `/model opus`) in one line and stop.
