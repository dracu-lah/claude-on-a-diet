# Shell and CLI tools

- The shell is zsh 5.9 (login shell and Bash tool), not bash:
  - A glob with no match is an error: quote it or use `ls dir/*(N)`.
  - `>` refuses to overwrite (noclobber): use `>|`, or `>>`.
  - Variables are not word-split (`for f in $list` is one item); arrays start at 1.
  - Not available: `${!var}`, `read -p`, `BASH_REMATCH`, `declare -A` (use `typeset -A`); `status` is read-only.
  - A script file gets `#!/usr/bin/env bash`; only inline commands are zsh.
- Prefer `rg`, `fd`, `jq`, `bat`, `fzf` over grep, find, cat, sed; `ast-grep` for structural search (type it in full: `sg` is shadow-utils' switch-group). Also used: `difft`, `shellcheck`, `shfmt`, `just`, `entr`, `hyperfine`, `tokei`, `gitleaks`, `yq`, `zoxide`, `eza`, `direnv`. If one is missing, use the plain tool and say so; never install anything yourself.
- Run `shellcheck` on any shell script you write or change, and `shfmt -d` on the diff.
- Screenshots: Chromium, never Google Chrome, local headless: `chromium-browser --headless=new --disable-gpu --no-sandbox --hide-scrollbars --window-size=W,H --screenshot=out.png --virtual-time-budget=6000 <url>`.
- Figma: read the real file with the `figma-reading` skill, never guess values.
- Code graph (graphify, code only, local): `graphify update <path>` builds `graphify-out/` with no LLM; then `graphify def NAME`, `callers NAME`, `outline FILE`, `query "<question>"`. Rebuild with `graphify update .` after big changes. Never run `graphify extract` (it calls an LLM).
