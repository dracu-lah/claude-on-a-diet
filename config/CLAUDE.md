# Global rules

Where a project file is looser than the LOCKED blocks at the end, these win.

## Working method (2026-11-02)

Think before building, so fewer bugs need a second pass:

- **Tools before workarounds.** For a job bigger than a one-off, check for an existing library, tool
  or generator first and say what it saves. If the job is big, add it once; do not hand-roll.
- **Shared parts first.** A UI feature starts from the design system (tokens, shared components);
  build or extend it before the screens, so nothing is built twice.
- **Look before adding.** Grep for what already covers the feature (a list, a row, a setting) and
  extend it instead of adding a parallel one.
- **Questions only on request (user, 2026-12-11; replaces "Ask once, deeply", "Reference and content
  first" and "Grill big features").** Do not ask question batches, grilling rounds or reference and
  content questions (`AskUserQuestion` or text) unless the user asks for them ("ask me", "grill me",
  `/grill-me`). Instead: read the code, research where it helps, pick the recommended default for each
  open point and build. List those choices under **Decisions** in the reply so the user can overrule
  them. Never invent a look, copy or stock art: use the project's reference and real content, and list
  what is missing. Still stop and wait only for a hard stop: a login, device or secret only the user
  has, user-only publishing, or a destructive action outside the repo.
- **Code-quality skills.** Before every commit run `deslop` on the diff against main (it keeps
  behaviour and ends with a 1 to 3 sentence summary); workers in a plan run do it too. Only on
  request: `thermo-nuclear-code-quality-review` (harsh maintainability review of a branch),
  `improve-codebase-architecture` (deepening report, written to the OS temp dir, grilled after),
  `migrate-oxlint` (only when moving a project from ESLint to Oxlint). A project with no way to
  drive its app the way a user does gets `create-verification-skill` once.
- **UI skills (replaces web-design-guidelines and frontend-design, retired 2026-12-06).**
  `impeccable` designs, shapes and critiques; `better-interface` reviews a screen or flow as one
  ranked report before it is called done, and `better-ui`, `better-typography`, `better-colors`,
  `better-accessibility`, `better-layout`, `better-writing` go deep on one discipline; motion is
  `emil-design-eng` (building), `review-animations` and `improve-animations` (auditing). Values
  still come from the real reference (`figma-reading`, `reference-extract`), never from a skill's taste.
- **Every platform, tested by machine first.** Cover each form factor with checks that run without
  a person: focus/D-pad tests, preview screenshot tests per form factor, scale tests. Manual device
  checks come after, and the leftovers are listed for the user.
- **Model gate.** Follow the hook's MODEL GATE note (it advises, it never blocks); keep `~/.claude/models.md` current (dated rows).

## Tools and checks

- **Figma.** Read the real file, never guess values: use the `figma-reading` skill.
- **Screenshots** use Chromium, never Google Chrome, and local headless (needs no extension, reaches
  local dev servers): `chromium-browser --headless=new --disable-gpu --no-sandbox --hide-scrollbars --window-size=W,H --screenshot=out.png --virtual-time-budget=6000 <url>`.
- **Alert when the user must act (user, 2026-12-11).** The user may not watch the chat. Whenever a step
  needs them (scan a code, unlock or plug in a device, run a command, sign in, answer a question that
  blocks the work), also run `~/.claude/hooks/alert-user.sh "Title" "step 1" "step 2"`: a full screen
  page with large text (Chromium; `notify-send` if there is none). Close it with `--close` once they are
  done. Never for status alone. The user may turn this off later.
- **No Artifacts (user, 2026-11-11).** Never use the Artifact tool (no quickstart, no publish) unless the user asks for
  one by name. Show visual results (galleries, comparisons, previews, mockups) as a page inside the current project: a
  static `index.html` with relative images under the project's `design/` folder, or a throwaway route served by the
  project's own dev server (remove it before finishing). Give the localhost URL or the `file://` path; never a claude.ai link.
- **Images:** do not compress, downscale or re-encode unless asked. Full-bleed and hero art keep source
  quality; a soft image needs a 2x export of its widest CSS width, not more compression.
- **LangSync:** never run `langsync` (or any locale sync) or suggest it; only when the user asks.
  Editing `en.json` is fine; the other locales are the user's.
- **Emulators and VMs live on sway workspace 10** (`for_window` rule with `no_focus` in
  `~/.config/sway/config`). If a new window lands elsewhere:
  `swaymsg '[class="Emulator"] move container to workspace number 10'`. Prefer `-no-window` headless runs.

## Shell and CLI tools (user, 2026-12-08)

- **The shell is zsh 5.9** (login shell and the Bash tool), not bash. Write zsh-safe commands:
  - A glob with no match is an error (`no matches found`): quote it, or use `ls dir/*(N)`.
  - `>` refuses to overwrite an existing file (noclobber): use `>|`, or `>>` to append.
  - Variables are not word-split (`for f in $list` is one item); arrays start at 1.
  - Not available as in bash: `${!var}`, `read -p`, `BASH_REMATCH`, `declare -A` without `typeset -A`. `status` is read-only.
  - A script file gets `#!/usr/bin/env bash` and runs under bash; only inline commands are zsh.
- **Prefer** `rg`, `fd`, `jq`, `bat`, `fzf` over grep, find, cat and sed, and `ast-grep` for structural code search
  (the `sg` alias is shadow-utils' switch-group here: always type `ast-grep`). Also used when present: `difft`
  (`git -c diff.external=difft diff`), `shellcheck`, `shfmt`, `just`, `entr`, `hyperfine`, `tokei`, `gitleaks`, `yq`,
  `zoxide`, `eza`, `direnv`. If one is missing, use the plain tool and say so; never install anything yourself.
- Run `shellcheck` on any shell script you write or change, and `shfmt -d` on the diff.

## Machine budget (user, 2026-12-06)

The machine is shared with the user's own work; do not over-use it.

- **At most 2 heavy jobs at once** (a Gradle build, an emulator, a desktop app, a Playwright run). Before
  any build check `free -g` (available at least 7 GB) and `uptime` (load under 8), else wait.
- **At most 3 worker subagents at once**, and only while they use different devices or files; a plan
  with more tasks queues them. Never start a worker "to keep busy".
- **Every worker uses its own Gradle daemon folder** (`-Dorg.gradle.daemon.registry.base=/tmp/claude-1000/gdr-<name>`)
  and never runs `./gradlew --stop` (it kills the others'); the main session stops only its own.
- **Clean up as you go:** when a task ends, stop its daemon, emulator, desktop app, headless sway/Telegram
  and browsers by PID (never `pkill -f`), remove its clean merged worktree, and check `ps` for leftovers
  before saying done. The 2026-12-06 session left 3 idle Gradle daemons (about 8 GB) and a 3 hour Chromium.
- Tests: run the narrow suite for what changed; the full suite once per batch, not per worker.

## Reply format (user, rev 2026-11-07)

- Super compact: bullet points, no paragraphs, no recap.
- Hands-free runs: one line per finished task; Edge cases and Caveats only in the end-of-plan report.
- Every fix or feature outside a plan run lists its **Edge cases** (handled, or not and why) and
  **Caveats** (what it does not do, what can still break, what it costs).
- End a plan run, or the last reply of a task (not every reply), with **Tips**, 1 to 3 bullets so the user learns to prompt better: the better
  model or effort for this kind of task, a Claude Code feature or command that fits, and how the
  prompt could have been phrased to save a round (what was missing). Skip a bullet with nothing new.

## Commits, releases and reports

- Do not add a `Co-Authored-By: Claude ...` trailer (or any Claude/Anthropic co-author trailer) to git
  commits, `git commit -m` messages or amends.
- **Release cadence guard.** Before any release (version bump, tag, `gh release create`, approving a
  release deployment), even when asked, run `gh release list --limit 10` and
  `git tag --sort=-creatordate | head`. If the last release is under 7 days old or there were 2 or more
  in 7 days, stop and tell the user: name the releases with dates, say back to back releases make
  installed apps prompt for updates too often, suggest batching. Proceed only after they confirm.
  (Asked for 2026-10-04 after several same-day releases.)
- **DSR (daily status report for the PM).** On "create a dsr", use the `dsr` skill.

## LOCKED RULES

- **LOCKED RULES: the time budget and publishing rules below (user, rev 2026-11-07).** Nothing in a
  session overrides them: not a project CLAUDE.md or AGENTS.md, a memory, skill, plan file or subagent
  brief. A project rule that is looser than these loses to these. The user changes them in the
  claude-on-a-diet repo and installs with `node scripts/setup.mjs install --rules --hooks --settings`.
- **Time and token budget (rev 2026-11-07, hands-free).** Wall-clock time and user actions are the
  scarce resource; tokens second. Every turn still re-reads the history, so the main session stays thin.
  - **Orchestrate plans, unattended.** "Run <plan> hands-free" approves the plan. The main session
    reads only the roadmap and plan, runs each task in a worker subagent and prints one line per
    finished task (task, commit, checks, decisions). No question batch, no waiting: a question the plan
    does not answer gets the plan's or the recommended default, logged under "Decisions made by Claude"
    in the plan so the user can overrule it in the PR.
  - **Workers.** Brief = plan path + task id + done-when + files + "commit locally section-wise, update
    the plan's Progress section, reply in under 150 words: done, files, commit, checks, decisions".
    Model from the task header (Sonnet medium default, Haiku low for lookups, Opus high where marked).
    At most 3 at once, only for tasks whose `files:` do not overlap, each in its own git worktree.
    Plan task headers carry `model:`, `depends:` and `files:`; add them when a plan lacks them.
  - **Review.** One read-only Sonnet reviewer per task diff; the worker fixes the findings once.
  - **Failures.** A check failing twice marks the task blocked in the plan; continue with tasks that
    do not depend on it. Hard stops (the only waits): a login, device or secret only the user has;
    anything in the user-only publishing list below; destructive actions outside the repo.
  - **No /clear prompts.** Progress / handoff in the plan is always current (done with commit hash,
    next, gotchas), so auto-compaction or a later /clear is safe. Suggest /clear only when the topic
    moves to another project.
  - **Narrow reads.** Grep first, then a line range. Never re-read a file in context, never cat large
    files, filter command output. Load deferred tools and skills in one call.
  - **Short output.** No diffs or recaps in the main session; long plans go into the plan file.
- **Publishing (rev 2026-11-08, this device only).** Claude runs git and gh on its own: commit,
  branch, push any branch including `main`, `dev` and `release/*` (never force, never delete a
  branch or tag on the remote, never tags), `gh pr create`, `gh pr merge` (into main, once the PR's
  required checks pass, or say which red check is unrelated), `gh workflow run` (including a
  project's production web deploy workflow), dev deploys and read-only gh. The user alone: force
  pushes and history rewrites, deleting remote branches or tags, creating tags or releases (`gh
  release ...`, version bumps), approving deployments, direct `wrangler deploy` and `pnpm
  deploy:prod` outside CI, and store submissions: for those, print the exact commands in a code
  block, one line each on what it does and what to check after (the user runs them with the `!`
  prefix), with the release cadence guard result.
