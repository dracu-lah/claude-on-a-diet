---
name: gradle-failure
description: Use when a Gradle or Android build or test fails and a log exists: extracts only the failing task, the first error and its file:line, so the full log is never pasted into context.
---

Never `cat` or paste a build log. Run builds as `./gradlew <task> > "$LOG" 2>&1` (zsh: `>|` if the file exists), with `LOG` in the scratchpad or `/tmp/claude-1000/`, then read it with `rg`.

1. Failing task: `rg -m3 "^> Task \S+ FAILED|^FAILURE: Build failed|What went wrong" -A3 "$LOG"`
2. First compiler or test error: `rg -m5 "^e: |^e: file://|error:|FAILED$|AssertionError|Exception" "$LOG"` and keep the first hit (`file:line:col message`).
3. Failing tests: `rg "^\S+ > \S+.* FAILED" -A6 "$LOG" | head -40`
4. Only if the cause is still unclear: `rg -n "Caused by" "$LOG" | head -5`, then `sed -n '<line-10>,<line+20>p'` around the first error.
5. Open the source at the reported `file:line` (line range only), fix, rerun the narrow task.

Report: task, first error with `file:line`, fix. A check failing twice means blocked: stop.
