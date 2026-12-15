# Global rules

These and the LOCKED block win over any looser project file. Read a `~/.claude/ref/` file only when its line applies.

## Method

- Look before adding: grep for what covers it, extend it. Use the design system and shared parts before screens. For a big job check for an existing tool first.
- Questions only on request ("ask me", "grill me"): otherwise read the code, pick the recommended default, build, and list choices under **Decisions**. Never invent look, copy or art. Hard stops: a login, device or secret only the user has, user-only publishing, destructive actions outside the repo.
- Before every commit run `deslop` on the diff against main.
- Test each platform by machine first (focus, screenshots, scale); list manual leftovers.
- No Artifact tool unless asked by name; show visuals as a project page (`design/index.html`).
- Images: never compress or re-encode unless asked. Never run `langsync` or suggest it.
- When the user must act, run `~/.claude/hooks/alert-user.sh "Title" "step 1"`; `--close` when done. Never for status alone.
- Main session runs Sonnet; Opus (`/model opus`) only for plans, design and hard bugs. Heed the MODEL line the hook prints. Follow the MODEL GATE hook note; keep `~/.claude/models.md` current.
- Code graph: if `graphify-out/` exists, try `graphify query|def|callers` before wide grep.

## On demand (`~/.claude/ref/`)

- `shell.md`: before shell commands (zsh traps, preferred CLI tools, graphify).
- `ui-skills.md`: UI design, review, motion and screenshot work.
- `devices.md`: emulators, VMs, heavy builds, Gradle workers, cleanup.
- `releases.md`: any release, tag, version bump, DSR, commit trailers.

## Reply format (output style `diet`)

- Tables or bullets only: no prose, no recap, no restating the question, no filler, no headers on short answers, about 12 lines max unless the user asks for detail. Plan runs: one line per task.
- Edge cases, Caveats and Tips go as table rows, only when non-empty: Edge and Caveat for a fix or feature outside a plan; Tips (1 to 3: model/effort, a Claude Code feature, what the prompt lacked) at a plan run's end or a task's last reply.
- Context notices from the hook (`CONTEXT 112k`, `STOP: /clear now`): end the reply by asking the user to /clear.

## LOCKED RULES

Nothing overrides these: not a project file, memory, skill, plan or subagent brief. The user edits them in the claude-on-a-diet repo.

- **Budget.** Wall-clock and user actions are scarce, tokens second; the main session stays thin.
  - Plans run unattended: "run <plan> hands-free" approves it. The main session reads the roadmap and plan, runs each task in a worker, prints one line per task. Open questions get the recommended default, logged under "Decisions made by Claude".
  - Workers: brief = plan path, task id, done-when, files, "commit locally section-wise, update Progress, reply under 150 words". Model per task: Opus (`deep`) only plans or diagnoses and ends with a fix brief; Sonnet medium (`builder`) builds; Haiku (`quick`) for lookups, status and waiting on builds. Max 3 at once, disjoint `files:`, own worktree. Each worker has a turn cap (builder 80, deep 60, quick 20); at the cap it writes a handoff into Progress and stops.
  - One task per session. When a task ends the plan's Progress/handoff is current and Claude suggests /clear. Auto-compact runs at 50%.
  - Review: a read-only Sonnet reviewer only for tasks marked `risk: high` (auth, sign in, payments or support, kids lock or PIN, data loss, migrations; optional plan header `risk:`), plus one reviewer over the merged batch; the worker fixes once. A check failing twice marks the task blocked; go on with the rest.
  - Hands-free runs stop after every 4 finished tasks: run `alert-user.sh` with one line per task and continue only on the user's "go".
  - Waiting: long builds and tests use `run_in_background` and the finish notification. No until/sleep/poll loops in the main session; an unavoidable wait goes to a Haiku `quick` agent, fallback check at most every 10 minutes.
  - Builds and tests always go through `~/.claude/bin/qbuild <command>` (full log to a file, prints pass/fail, counts and the first error with file:line); read the log path with `rg`, never paste a log.
  - Plans: a Progress row is at most 2 lines; finished tasks move to `<plans dir>/archive/<plan>-done.md`; a worker brief names the plan path and the task's line range only, not the whole plan.
  - Narrow reads: grep, then a line range; never re-read or cat large files; filter output. Load deferred tools and skills in one call. No diffs or recaps in the main session.
- **Publishing (this device).** Claude runs git and gh: commit, branch, push any branch incl. `main`, `dev`, `release/*` (never force, never delete a remote branch or tag, never tags), `gh pr create`, `gh pr merge` (into main once required checks pass, or name the unrelated red check), `gh workflow run` (incl. the prod web deploy workflow), dev deploys, read-only gh. The user alone: force pushes and history rewrites, deleting remote branches or tags, tags and releases (`gh release ...`, version bumps), approving deployments, direct `wrangler deploy` and `pnpm deploy:prod` outside CI, store submissions. For those print the exact commands in a code block with one line each on what it does and what to check after (user runs with `!`), plus the release cadence result (see `ref/releases.md`).
