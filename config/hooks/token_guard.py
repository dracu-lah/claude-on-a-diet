#!/usr/bin/env python3
"""Token guard (user, 2026-11-02). Hard limits that need no cooperation from the model.
  read   : PreToolUse on Read, blocks a whole-file read of a big text file (no limit given).
  bash   : PreToolUse on Bash, blocks a Gradle run whose full output would land in the history, and
           user-only publishing (prod deploy, main/dev push, force, tags, merge, release).
  stop   : Stop, shows the user a one line context notice (see ctx_notice).
  prompt : UserPromptSubmit, warns on long sessions and blocks very long ones until /clear,
           and adds the model gate (current model and effort, routing from ~/.claude/models.md).
Fails open: any error in here lets the action through."""
import shlex, subprocess, json, os, re, sys, time

READ_MAX_BYTES = 30_000
CTX_WARN, CTX_STOP, TAIL_BYTES = 80_000, 140_000, 400_000
WARN_CALLS, BLOCK_CALLS = 300, 1000
CLAUDE_DIR = os.environ.get('CLAUDE_CONFIG_DIR') or os.path.expanduser('~/.claude')
MODELS_MD = os.path.join(CLAUDE_DIR, 'models.md')
SETTINGS = os.path.join(CLAUDE_DIR, 'settings.json')
SET_MODEL = re.compile(r'Set model to `?([^`<"\\]+)')
SET_EFFORT = re.compile(r'[Ee]ffort(?: level)? (?:set )?to `?(low|medium|high|xhigh|max)')
ALIASES = {'opus': 'claude-opus-5-5', 'sonnet': 'claude-sonnet-5-5', 'haiku': 'claude-haiku-5-5',
           'fable': 'claude-fable-5-1'}
GRADLE = re.compile(r'(^|[\s;&|(])(\./|\S*/)?gradlew(\.bat)?(?=[\s;&|)]|$)|(^|[\s;&|(])gradle\s')
GRADLE_OK = re.compile(r'\|\s*(tail|grep|head|rg|jq|wc|sed|awk)\b|(^|\s)(-q|--quiet|--stop|--status|'
                       r'--version|-v)(\s|$)|(?<![0-9&])>|&>')
# Backs up permissions.deny, whose prefix match misses 'git -C x push', 'npx --yes wrangler deploy',
# 'pnpm exec wrangler deploy'. Read-only forms (gh release list/view) stay allowed here.
PUBLISH = re.compile(
    r'(?P<push>\bgit(?:\s+(?:-[Cc]\s+\S+|--[\w-]+(?:=\S+)?))*\s+push\b)'
    r'|(?P<wr>\bwrangler\b(?:\s+(?!deploy\b|publish\b)[^\s;&|]+)*?\s+(?:pages\s+|versions\s+)?(?:deploy|publish)\b)'
    r'|\bgh\s+release\s+(?:create|upload|edit|delete)\b'
    r'|(?P<dep>\b(?:pnpm|npm|yarn|bun)\s+(?:run\s+)?deploy(?::[\w-]+)?(?![\w:-])|\bopennextjs-cloudflare\s+deploy\b[^;&|]*)')
DEV_TARGET = r'(?:dev|development|staging|preview)'
DEV_DEPLOY = re.compile(r'deploy:' + DEV_TARGET + r'$|--env[ =]' + DEV_TARGET + r'\b')
# Feature-branch pushes are Claude's (rev 2026-11-07); these stay the user's.
PROTECTED = re.compile(r'^(main|master|dev|develop|prod|production|release/.+)$')
TAGLIKE = re.compile(r'^(refs/tags/.+|v?\d+\.\d+.*)$')
BAD_PUSH_FLAG = {'-f', '--force', '--force-with-lease', '--delete', '-d', '--mirror', '--tags', '--all',
                 '--prune', '--follow-tags'}
SKIP_EXT ={'.png', '.jpg', '.jpeg', '.webp', '.gif', '.pdf', '.ipynb', '.svg'}

def main():
    mode = sys.argv[1]
    d = json.load(sys.stdin)
    if mode == 'read':
        ti = d.get('tool_input') or {}
        p = ti.get('file_path') or ''
        if ti.get('limit') or ti.get('pages') or os.path.splitext(p)[1].lower() in SKIP_EXT:
            return 0
        if os.path.isfile(p) and os.path.getsize(p) > READ_MAX_BYTES:
            print(f"Blocked by token guard: {p} is {os.path.getsize(p)//1000} KB. Grep for what you need, "
                  f"then Read with offset and limit.", file=sys.stderr)
            return 2
    elif mode == 'bash':
        cmd = (d.get('tool_input') or {}).get('command') or ''
        m = None
        for hit in PUBLISH.finditer(cmd):  # every publish command in the line, not just the first
            seg = re.split(r'\s*(?:&&|\|\||;|\|)\s*', cmd[hit.start():])[0]
            dry = re.search(r'(^|\s)--dry-run(\s|$)', seg)
            if hit.group('push') and (dry or push_ok(cmd[hit.start():], d.get('cwd') or '.', cmd[:hit.start()])):
                continue
            if hit.group('dep') and DEV_DEPLOY.search(hit.group('dep').strip()) and 'prod' not in hit.group('dep'):
                continue
            if hit.group('wr') and dry:
                continue
            m = hit
            break
        if m:
            print(f"Blocked by publish guard (LOCKED rule): '{m.group(0).strip()}' is publishing the user "
                  "keeps (direct prod deploy, force or delete push, tag, release). Print the exact "
                  "command for them to run with '!'.",
                  file=sys.stderr)
            return 2
        if GRADLE.search(cmd) and not GRADLE_OK.search(cmd):
            print("Blocked by token guard: raw Gradle output stays in the history and is re-read every "
                  "turn. Rerun with -q, or pipe it (2>&1 | tail -40, or | grep -E 'FAIL|error:|BUILD'), "
                  "or redirect to a scratchpad log and grep that.", file=sys.stderr)
            return 2
    elif mode == 'stop':
        user, _ = ctx_notice(d)
        if user:
            print(json.dumps({"systemMessage": user}))
    elif mode == 'prompt':
        if (d.get('prompt') or '').lstrip().startswith('/'):
            return 0
        n, last_req, switched, set_effort, compacted = 0, None, None, None, False
        try:
            f = open(d.get('transcript_path') or '', errors='ignore')
        except OSError:
            # first prompt of a new session: the transcript file does not exist yet
            f = open(os.devnull)
        with f:
            for line in f:
                if '"role":"assistant"' in line and '"usage"' in line:
                    n += 1
                if '"type":"api-request"' in line:
                    last_req, switched, set_effort = line, None, None
                elif '"subtype":"compact_boundary"' in line:
                    # history is now a summary: cache is cold anyway, so treat it as a fresh session
                    n, compacted = 0, True
                elif '<local-command-stdout>' in line:
                    out = command_stdout(line)
                    m = SET_MODEL.search(out)
                    if m:
                        switched, set_effort = m.group(1).strip(), None
                    m = SET_EFFORT.search(out)
                    if m:
                        set_effort = m.group(1)
        if n >= BLOCK_CALLS:
            print(f"Blocked by token guard: this session has {n} model calls, each one re-reads the whole "
                  f"history. Update the plan's Progress section and move the remaining "
                  f"tasks to worker subagents (or the user runs /clear and the resume prompt).", file=sys.stderr)
            return 2
        ctx, warn = [], None
        if n >= WARN_CALLS:
            ctx.append(f"TOKEN GUARD: session is at {n} model calls (blocks at {BLOCK_CALLS}). "
                "Keep the plan Progress section current and run the remaining work in worker subagents.")
        try:
            g = model_gate(d, n, last_req, switched, set_effort, compacted)
            if g.get('block'):
                # first prompt of a fresh session: a switch is free here, so stop and say how
                print(json.dumps({"decision": "block", "reason": g['block']}))
                return 0
            ctx.append(g['ctx'])
            warn = g.get('warn')
        except Exception:
            pass
        try:
            user, claude = ctx_notice(d)
        except Exception:
            user = claude = None
        if claude:
            ctx.append(claude)
            warn = f"{warn}\n{user}" if warn else user
        ui = ui_gate(d.get('prompt') or '')
        if ui:
            ctx.append(ui)
        out = {}
        if warn:
            out["systemMessage"] = warn
        if ctx:
            out["hookSpecificOutput"] = {"hookEventName": "UserPromptSubmit",
                                         "additionalContext": "\n\n".join(ctx)}
        if out:
            print(json.dumps(out))
    return 0

def ctx_notice(d):
    """(user line, claude line) about context size, read from the transcript tail only. Above CTX_WARN
    tokens, or when the last reply ended a task (it had Tips), the user is told to finish and /clear;
    above CTX_STOP to /clear now. Both None when the context is small and the task is still going."""
    try:
        with open(d.get('transcript_path') or '', 'rb') as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - TAIL_BYTES))
            lines = f.read().decode('utf-8', 'ignore').splitlines()
    except OSError:
        return None, None
    for line in reversed(lines):
        if '"usage"' not in line or '"assistant"' not in line:
            continue
        try:
            m = json.loads(line).get('message') or {}
        except ValueError:
            continue  # first line of the tail may be cut
        u = m.get('usage') or {}
        tokens = sum(u.get(k) or 0 for k in ('input_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens'))
        text = ' '.join(c.get('text', '') for c in (m.get('content') or []) if isinstance(c, dict))
        done = bool(re.search(r'\bTips\b', text)) and tokens >= 20_000
        k = f"{round(tokens / 1000)}k"
        if tokens >= CTX_STOP:
            plan = newest_plan(d.get('cwd'))
            return (f"STOP: /clear now (handoff is in {plan})",
                    f"CONTEXT {k}: end your reply by asking the user to /clear now; the handoff is in {plan}. "
                    "Update the plan's Progress first if it is not current.")
        if tokens >= CTX_WARN or done:
            return (f"CONTEXT {k}: finish this, then /clear",
                    f"CONTEXT {k}: finish this task, update the plan's Progress, and end your reply asking "
                    "the user to /clear before the next task.")
        return None, None
    return None, None

def newest_plan(cwd):
    try:
        base = os.path.join(cwd or '.', 'private', 'plans')
        files = [e for e in os.scandir(base) if e.name.endswith('.md')]
        return max(files, key=lambda e: e.stat().st_mtime).path
    except (OSError, ValueError):
        return "the plan's Progress section"

def push_ok(cmd, cwd, before=''):
    """True for a plain push of feature branches; anything unclear stays blocked."""
    seg = re.split(r'\s*(?:&&|\|\||;|\|)\s*', cmd)[0]
    if re.search(r'\bgit\s+(?:\S+\s+)*?-[Cc]\s', seg):
        return False  # another repo: its branch cannot be resolved safely here
    try:
        toks = shlex.split(seg[seg.index(' push') + 5:])
    except (ValueError, IndexError):
        return False
    if any(t.split('=')[0] in BAD_PUSH_FLAG for t in toks):
        return False
    args = [t for t in toks if not t.startswith('-')]
    refs = args[1:]
    if not refs or refs == ['HEAD']:
        if re.search(r'(^|[\s;&|(])(cd|pushd)\s', before):
            return False  # the hook's cwd is not where this push runs
        try:
            pd = subprocess.run(['git', '-C', cwd, 'config', '--get', 'push.default'],
                                capture_output=True, text=True, timeout=5).stdout.strip()
        except Exception:
            return False
        if pd == 'matching':
            return False  # would push main/dev too
        try:
            refs = [subprocess.run(['git', '-C', cwd, 'symbolic-ref', '--short', '-q', 'HEAD'],
                                   capture_output=True, text=True, timeout=5).stdout.strip()]
        except Exception:
            return False
    for r in refs:
        if not r or r == 'HEAD' or r.startswith('+') or r.startswith(':'):
            return False  # force or a delete (':branch')
        dst = r.split(':')[-1]
        dst = dst[len('refs/heads/'):] if dst.startswith('refs/heads/') else dst
        if TAGLIKE.match(dst):  # main/dev pushes are allowed since 2026-11-08 (local rule)
            return False
    return True

def command_stdout(line):
    """Text of a real slash-command output entry, '' for anything else (summaries, tool results
    and prompts that only quote 'Set model to' must not count as a switch)."""
    try:
        msg = json.loads(line).get('message') or {}
    except Exception:
        return ''
    if msg.get('role') != 'user':
        return ''
    c = msg.get('content')
    if isinstance(c, list):
        c = next((b.get('text') for b in c if isinstance(b, dict) and b.get('type') == 'text'), '')
    return c if isinstance(c, str) and c.lstrip().startswith('<local-command-stdout>') else ''

def find_key(o, k):
    if isinstance(o, dict):
        if isinstance(o.get(k), str):
            return o[k]
        o = list(o.values())
    if isinstance(o, list):
        for v in o:
            r = find_key(v, k)
            if r:
                return r
    return None

def model_id(name):
    """'Opus 5.5' or 'Default (Opus 5.5)' -> 'claude-opus-5-5'; aliases stay as they are."""
    if 'opusplan' in name.lower():
        return 'opusplan'
    m = re.search(r'(Fable|Opus|Sonnet|Haiku)\s*([\d.]+)', name, re.I)
    return f"claude-{m.group(1).lower()}-{m.group(2).replace('.', '-')}" if m else name

UI_WORDS = re.compile(r'\b(ui|ux|page|screen|section|component|hero|card|navbar|header|footer|layout|landing|'
                      r'design|redesign|restyle|mockup|modal|sidebar|form|button|animation|theme)s?\b', re.I)
SMALL_FIX = re.compile(r'\b(typo|colou?r|padding|margin|font size|spelling|rename)\b', re.I)

def ui_gate(prompt):
    """Advisory reminder of the reference-and-content rule on UI-sounding prompts (never blocks)."""
    return ''  # off (user, 2026-12-11): questions only when the user asks for them
    if not UI_WORDS.search(prompt) or (SMALL_FIX.search(prompt) and len(prompt) < 160):
        return ''
    return ("ASK FIRST (hook, advisory): this looks like UI work. Unless it is a clear small fix, ask the user for the "
            "REFERENCE (URL, Figma node, screenshot, or 'free design') and the CONTENT (real copy, images, numbers "
            "per section, who supplies them, what is placeholder) before building. Never invent copy, stock art or "
            "a look; list what is missing for the client. A feature touching 3+ files or a new screen is grilled "
            "(`grilling` skill, rounds via AskUserQuestion). Hands-free plan runs log the gaps instead of asking.")

# Prompt tier guess for the loud gate (2026-12-09). Keyword based, so it errs towards None (no check).
BUG = re.compile(r'\b(crash\w*|freez\w*|hangs?|race|deadlock\w*|concurren\w*|data loss|corrupt\w*|security|'
                 r'vulnerab\w*|root cause|unknown cause|investigate|leak\w*|anr)\b', re.I)
DESIGN = re.compile(r'\b(plan|planning|architect\w*|design(?!\s+system)|redesign|hooks?|release risk|grill\w*|'
                    r'strategy|approach)\b', re.I)
FROM_PLAN = re.compile(r'\b(from|in|per|follow(?:ing)?|run|execute|resume)\s+(?:the\s+|this\s+|my\s+|a\s+)?'
                       r'(?:written\s+)?plan\b|\bplan\s+file\b|\bplan\.md\b|\bprogress section\b', re.I)
BUILD = re.compile(r'\b(fix|add|implement|build|refactor|make|create|change|update|write|remove|delete|rename|'
                   r'migrate|port|install|bump|ship|wire|convert|rewrite|move|replace|set up|deploy|merge|commit|'
                   r'go ahead|start (?:working|on))\b', re.I)
QUESTION = re.compile(r'^\s*(what|what\'?s|how|why|where|which|who|when|is|are|was|were|does|do|did|can|could|'
                      r'will|would|should|has|have|explain|show me|tell me|list)\b'
                      r'|\b(status|dsr|look ?up|summari[sz]e)\b', re.I)
CHOICE = re.compile(r'\bshould (?:i|we) (?:use|pick|go with)\b|\bwhich (?:one|library|approach|database|framework)\b'
                    r'|\btrade-?offs?\b|\bversus\b|\bvs\.?\s', re.I)  # a choice between options is design
HANDS_FREE = re.compile(r'hands[- ]?free', re.I)
RANK = {'haiku': 0, 'sonnet': 1, 'opus': 2}
STATE_DIR = os.path.join(CLAUDE_DIR, 'cache', 'model-gate')

def tier(prompt):
    """'haiku' (question, lookup), 'sonnet' (build), 'opus' (plan, design, unknown-cause bug) or None."""
    p = prompt.strip()
    if len(p) < 12 and '?' not in p:
        return None  # 'ok', 'continue', 'yes'
    if BUG.search(p) or CHOICE.search(p):
        return 'opus'
    build = BUILD.search(p)
    if ('?' in p or QUESTION.search(p)) and not build:
        return 'haiku' if len(p) < 600 else None
    if DESIGN.search(p) and not FROM_PLAN.search(p):
        return 'opus'
    return 'sonnet' if build else None

def family(model, mode):
    """Model the turn really runs on: opusplan is Opus in plan mode, Sonnet otherwise."""
    m = (model or '').lower()
    if 'opusplan' in m:
        return 'opus' if mode == 'plan' else 'sonnet'
    return next((f for f in RANK if f in m), None)

def pretty(model):
    m = re.match(r'claude-(\w+)-(\d+)(?:-(\d+))?', model or '')
    return f"{m.group(1).capitalize()} {m.group(2)}{'.' + m.group(3) if m.group(3) else ''}" if m else model

ROUTE = {
    'haiku': "question or lookup: answer from context in a few lines if you can, else hand it to `quick` (Haiku).",
    'sonnet': "build or fix: `builder` (worktree if another runs), then `reviewer`; edit here only a one-line change.",
    'opus': "plan, design or unknown-cause bug: `deep` plans or diagnoses and ends with a fix brief; `builder` builds.",
}

def reminder(t, fam, model, plan):
    """One loud line when the model does not fit the prompt: Opus is for plans, design and hard bugs only."""
    if not t or not fam:
        return None
    if fam == 'opus' and t != 'opus' and not plan:  # opusplan in plan mode may plan a build
        return f"MODEL: {pretty(model).split()[0]} on {'a question' if t == 'haiku' else 'a build task'} -> /model sonnet"
    if fam != 'opus' and t == 'opus':
        return f"MODEL: {pretty(model).split()[0]} on a plan, design or bug hunt -> /model opus" + (" (or plan mode)" if plan else "")
    return None

def verdict(prompt, model, mode, fresh, switched, last_tier, orch=False):
    """(tier, block reason or None, visible warning or None, extra context or None). Pure, for tests.
    Never blocks (2026-12-15): a mismatch prints one loud line. orch: plan or auto mode routes each prompt to a tier agent."""
    t = tier(prompt)
    fam = family(model, mode)
    warn = None
    if fam and '--stay' not in prompt and not HANDS_FREE.search(prompt):
        warn = reminder(t, fam, model, 'opusplan' in model.lower())
    if orch == 'plan' and t != 'haiku':
        return t, None, warn, (
            "ROUTE (plan): research via `quick`/`deep` (read only); write the plan with per-task `agent:`, "
            "`model:`, `depends:`, `files:`, optional `risk: high` and a `reviewer` step for high-risk tasks.")
    if orch:
        hint = ROUTE.get(t, "continue the current task; delegate new work by tier.")
        return t, None, warn, f"ROUTE ({orch}): " + hint
    extra = None
    if warn and t == 'haiku':
        extra = "QUICK ANSWER: pure question; if it needs reads or commands use `quick` (Haiku), else answer briefly."
    return t, None, warn, extra

def last_tier(sid, new=None):
    """Tier of the previous prompt in this session (mid-session warnings fire on a tier change only)."""
    sid = re.sub(r'[^\w-]', '', sid or '')[:80]
    if not sid:
        return None
    p = os.path.join(STATE_DIR, sid)
    try:
        old = open(p).read().strip() or None
    except OSError:
        old = None
    if new and new != old:
        try:
            os.makedirs(STATE_DIR, exist_ok=True)
            with open(p, 'w') as f:
                f.write(new)
            now = time.time()
            for e in os.scandir(STATE_DIR):
                if now - e.stat().st_mtime > 7 * 86400:
                    os.remove(e.path)
        except OSError:
            pass
    return old

def model_gate(d, n, last_req, switched, set_effort, compacted=False):
    try:
        st = json.load(open(SETTINGS))
    except Exception:
        st = {}
    model = d.get('model')
    if isinstance(model, dict):
        model = model.get('id') or model.get('display_name')
    effort = None
    if not isinstance(model, str) or not model:
        model = None
        if switched:
            model = model_id(switched)
        elif last_req:
            params = json.loads(last_req).get('params') or {}
            model, effort = params.get('model'), find_key(params, 'effort')
        model = model or st.get('model') or 'unknown'
    model = ALIASES.get(model, model)
    live = d.get('effort')  # hook input carries the live level on newer builds
    live = live.get('level') if isinstance(live, dict) else None
    effort = (set_effort or os.environ.get('CLAUDE_CODE_EFFORT_LEVEL') or live or effort
              or ((st.get('modelSettings') or {}).get(model) or {}).get('effortLevel')
              or st.get('effortLevel') or 'default')
    prompt = d.get('prompt') or ''
    head = f"MODEL GATE (hook): current model {model}, effort {effort}."
    if '--stay' in prompt:
        return {'ctx': head + " The user added --stay: work on this model, no model check."}
    prev = last_tier(d.get('session_id'))
    # plan and auto mode route by themselves; CLAUDE_GATE_MODE=orchestrate does the same in any mode
    pm = d.get('permission_mode')
    orch = pm if pm in ('plan', 'auto') else None
    if not orch and (os.environ.get('CLAUDE_GATE_MODE') or (st.get('env') or {}).get('CLAUDE_GATE_MODE')) == 'orchestrate':
        orch = 'orchestrate'
    t, block, warn, extra = verdict(prompt, model, d.get('permission_mode'), n == 0 and not compacted,
                                    bool(switched), prev, orch)
    if block:
        return {'block': block}
    last_tier(d.get('session_id'), t)
    try:
        md = open(MODELS_MD).read()
    except Exception:
        md = ''
    out = [head]
    base = re.sub(r'-\d{8}$|\[1m\]$', '', model)
    if md and base not in md and base not in ('opusplan', 'unknown', 'opus', 'sonnet', 'haiku', 'fable'):
        out.append(f"NEW MODEL: {base} is not in ~/.claude/models.md. Tell the user in one line and "
                   "offer to add its row (strengths, effort) after this task.")
    if n == 0 or switched:
        sec = md.split('## Routing', 1)[1].split('\n## ', 1)[0].strip() if '## Routing' in md else ''
        out.append("Routing: if this task needs another model or effort, say so in one line and start anyway; "
                   "workers pick per task.\n\n" + sec)
    else:
        out.append("Mid-session: never switch model mid-task; for a new task of another tier use a worker.")
    if warn:
        out.append(f"The user was shown: \"{warn}\" Begin your reply with one line asking the user to switch "
                   "(copy that line), then do the work anyway unless they said --stay.")
    if extra:
        out.append(extra)
    return {'ctx': "\n".join(out), 'warn': warn}

if __name__ == '__main__':
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception:
        sys.exit(0)
