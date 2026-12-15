#!/usr/bin/env python3
"""Run config/hooks/token_guard_cases.txt (want|command) against the repo's hook.
Bare pushes resolve the branch of a throwaway git repo on `main`. Usage: python3 scripts/test-guard.py"""
import json, os, subprocess, sys, tempfile
repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
hook = os.path.join(repo, 'config', 'hooks', 'token_guard.py')
tmp = tempfile.mkdtemp()
subprocess.run(['git', 'init', '-q', '-b', 'main', tmp], check=True)
bad = 0
for line in open(os.path.join(repo, 'config', 'hooks', 'token_guard_cases.txt'), encoding='utf-8'):
    line = line.rstrip('\n')
    if '|' not in line:
        continue
    want, cmd = line.split('|', 1)
    p = subprocess.run([sys.executable, '-I', hook, 'bash'], capture_output=True, text=True,
                       input=json.dumps({'tool_input': {'command': cmd}, 'cwd': tmp}))
    if str(p.returncode) != want:
        bad += 1
        print(f'MISMATCH want {want} got {p.returncode}: {cmd}')
def run(cmd, cwd):
    return subprocess.run([sys.executable, '-I', hook, 'bash'], capture_output=True, text=True,
                          input=json.dumps({'tool_input': {'command': cmd}, 'cwd': cwd})).returncode

# bare push depends on the repo's state: feature branch ok, push.default=matching blocked
feat = tempfile.mkdtemp()
subprocess.run(['git', 'init', '-q', '-b', 'feat/y', feat], check=True)
for want, setup in ((0, None), (2, 'matching')):
    if setup:
        subprocess.run(['git', '-C', feat, 'config', 'push.default', setup], check=True)
    got = run('git push', feat)
    if got != want:
        bad += 1
        print(f'MISMATCH want {want} got {got}: bare push on feat/y, push.default={setup}')

# UI ask-first reminder: fires on UI work, stays quiet on a small fix and on non-UI prompts
import importlib.util
sys.dont_write_bytecode = True  # a __pycache__ under config/ holds the home path (privacy check)
spec = importlib.util.spec_from_file_location('token_guard', hook)
tg = importlib.util.module_from_spec(spec); spec.loader.exec_module(tg)
# ui_gate is off since 2026-12-11 (questions only on request): every prompt returns empty
for want, prompt in ((False, 'add a testimonials section to the home page'), (False, 'redesign the hero card'),
                     (False, 'fix the typo in the footer'), (False, 'bump the dependency and run tests'),
                     (False, 'git log since friday')):
    if bool(tg.ui_gate(prompt)) != want:
        bad += 1
        print(f'MISMATCH ui_gate want {want}: {prompt}')

# loud model gate: tier guess, then block / warn / quiet per model, mode and session state
for want, prompt in (('haiku', 'if i ask a question will it automatically switch model? i thought opus plan ran it cheap.'),
                     ('haiku', 'what does the token guard block'), ('haiku', 'git log since friday?'),
                     ('sonnet', 'fix the typo in the footer and add a test'), ('sonnet', 'go ahead as written'),
                     ('opus', 'plan the export feature for every platform'), ('opus', 'the app crashes on resume'),
                     ('opus', 'why does it crash on TV?'), ('sonnet', 'implement task 3 from the plan file'),
                     (None, 'ok'), (None, 'continue')):
    if tg.tier(prompt) != want:
        bad += 1
        print(f'MISMATCH tier want {want} got {tg.tier(prompt)}: {prompt}')
O, S, H, P = 'claude-opus-5-5', 'claude-sonnet-5-5', 'claude-haiku-5-5', 'opusplan'
Q, B, D = 'what does the token guard block?', 'fix the login bug and add a test', 'plan the export feature'
# (want, prompt, model, mode, fresh, switched, last_tier); want: warn | quiet (the gate never blocks)
for want, *a in (('warn', Q, O, 'default', True, False, None), ('quiet', Q, P, 'default', True, False, None),
                 ('quiet', Q, H, 'default', True, False, None), ('warn', D, S, 'default', True, False, None),
                 ('warn', D, P, 'default', True, False, None), ('quiet', D, P, 'plan', True, False, None),
                 ('quiet', B, P, 'plan', True, False, None), ('quiet', B, S, 'default', True, False, None),
                 ('warn', B, O, 'default', True, False, None), ('warn', D, H, 'default', True, False, None),
                 ('warn', Q, O, 'default', False, False, 'sonnet'), ('warn', Q, O, 'default', False, False, 'haiku'),
                 ('quiet', D, O, 'default', False, False, 'opus'), ('quiet', Q + ' --stay', O, 'default', True, False, None),
                 ('quiet', 'run private/plans/x.md hands-free', O, 'default', True, False, None),
                 ('quiet', Q, 'unknown', 'default', True, False, None)):
    _, block, warn, _ = tg.verdict(*a)
    got = 'block' if block else 'warn' if warn else 'quiet'
    if got != want:
        bad += 1
        print(f'MISMATCH verdict want {want} got {got}: {a}')
# orchestrate mode: never blocks, routes each tier to its agent
for orch, prompt, agent in (('auto', Q, '`quick`'), ('auto', B, '`builder`'), ('auto', D, '`deep`'),
                            ('orchestrate', 'should we use room or sqldelight?', '`deep`'),
                            ('plan', D, 'agent:'), ('plan', B, 'agent:'), ('plan', Q, '`quick`')):
    _, block, warn, extra = tg.verdict(prompt, O, 'default', True, False, None, orch)
    if block or agent not in (extra or ''):
        bad += 1
        print(f'MISMATCH orchestrate want {agent}: {prompt} -> {extra}')

# whole hook: a question on Opus comes back as one visible warning line, never a block
cfg = tempfile.mkdtemp()
p = subprocess.run([sys.executable, '-I', hook, 'prompt'], capture_output=True, text=True,
                   env={**os.environ, 'CLAUDE_CONFIG_DIR': cfg},
                   input=json.dumps({'prompt': Q, 'model': O, 'session_id': 't1', 'permission_mode': 'default',
                                     'transcript_path': os.path.join(cfg, 'none.jsonl')}))
try:
    out = json.loads(p.stdout)
except ValueError:
    out = {}
if out.get('decision') == 'block' or '/model sonnet' not in out.get('systemMessage', ''):
    bad += 1
    print(f'MISMATCH hook warning: {p.stdout!r} {p.stderr!r}')

# context guard: size from the transcript tail, finished task, small context quiet
def transcript(tokens, text='working'):
    f = os.path.join(cfg, f't{tokens}{len(text)}.jsonl')
    with open(f, 'w') as fh:
        fh.write('{"cut\n')
        fh.write(json.dumps({'message': {'role': 'assistant', 'content': [{'type': 'text', 'text': text}],
                 'usage': {'input_tokens': 10, 'cache_read_input_tokens': tokens, 'cache_creation_input_tokens': 0}}}) + '\n')
    return f
for want, tokens, text in (('', 30_000, 'ok'), ('finish this, then /clear', 90_000, 'ok'),
                           ('STOP: /clear now', 150_000, 'ok'), ('finish this, then /clear', 30_000, '**Tips**\n- x')):
    user, claude = tg.ctx_notice({'transcript_path': transcript(tokens, text), 'cwd': cfg})
    if (want not in (user or '')) or (bool(want) != bool(claude)):
        bad += 1
        print(f'MISMATCH ctx_notice want {want!r}: {tokens} {text!r} -> {user!r}')
if tg.ctx_notice({'transcript_path': os.path.join(cfg, 'missing.jsonl')}) != (None, None):
    bad += 1
    print('MISMATCH ctx_notice missing transcript')
p = subprocess.run([sys.executable, '-I', hook, 'stop'], capture_output=True, text=True,
                   input=json.dumps({'transcript_path': transcript(100_000), 'cwd': cfg}))
if 'CONTEXT 100k' not in p.stdout:
    bad += 1
    print(f'MISMATCH stop hook: {p.stdout!r}')
p = subprocess.run([sys.executable, '-I', hook, 'prompt'], capture_output=True, text=True,
                   env={**os.environ, 'CLAUDE_CONFIG_DIR': cfg},
                   input=json.dumps({'prompt': B, 'model': S, 'session_id': 't2', 'permission_mode': 'default',
                                     'transcript_path': transcript(150_000)}))
if 'STOP: /clear now' not in p.stdout or 'asking the user to /clear' not in p.stdout:
    bad += 1
    print(f'MISMATCH prompt context notice: {p.stdout!r}')

print('guard cases:', 'all pass' if not bad else f'{bad} failed')
sys.exit(1 if bad else 0)
