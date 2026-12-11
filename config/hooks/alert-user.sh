#!/usr/bin/env bash
# Shows a full screen page with large text when the user has to do something.
# Usage: alert-user.sh "Title" "Line 1" "Line 2" ...   |   alert-user.sh --close
# The page opens in its own Chromium (separate profile) on the current sway workspace.
set -euo pipefail

umask 077
base="${XDG_RUNTIME_DIR:-}"
[[ -n "$base" && -d "$base" ]] || base="$HOME/.cache"
dir="$base/claude-alert-user"
pidfile="$dir/pid"
mkdir -p "$dir"
# A private folder this user owns, never a symlink planted by someone else.
if [[ -L "$dir" || ! -O "$dir" ]]; then
	echo "alert-user: unsafe folder $dir" >&2
	exit 1
fi
chmod 700 "$dir"
rm -f "$dir/index.html.tmp"

close() {
	if [[ -f "$pidfile" ]]; then
		pid="$(cat "$pidfile")"
		if [[ "$pid" =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then kill "$pid" 2>/dev/null || true; fi
		rm -f "$pidfile"
	fi
}

if [[ "${1:-}" == "--close" ]]; then
	close
	exit 0
fi

title="${1:?title needed}"
shift

esc() { sed -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g' <<<"$1"; }

items=""
n=1
for line in "$@"; do
	items+="<li><span class=\"n\">$n</span><span>$(esc "$line")</span></li>"
	n=$((n + 1))
done

cat >"$dir/index.html.tmp" <<EOF
<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Action needed: $(esc "$title")</title>
<style>
  :root { color-scheme: dark; }
  html, body { margin: 0; height: 100%; background: #0e1116; color: #f4f6fa;
    font-family: system-ui, sans-serif; }
  body { display: flex; flex-direction: column; justify-content: center; padding: 6vh 7vw;
    box-sizing: border-box; animation: pulse 2s ease-in-out 3; }
  @keyframes pulse { 50% { background: #3a2a05; } }
  .tag { font-size: 3vw; font-weight: 700; color: #ffb020; letter-spacing: .08em; }
  h1 { font-size: 6.5vw; line-height: 1.1; margin: 2vh 0 5vh; }
  ol { list-style: none; padding: 0; margin: 0; display: grid; gap: 3vh; }
  li { display: flex; gap: 2.5vw; align-items: baseline; font-size: 4vw; line-height: 1.25; }
  .n { flex: none; width: 5.5vw; height: 5.5vw; border-radius: 50%; background: #ffb020; color: #0e1116;
    display: grid; place-items: center; font-weight: 800; font-size: 3.2vw; }
  .foot { margin-top: 6vh; font-size: 2vw; color: #9aa4b2; }
  @media (prefers-reduced-motion: reduce) { body { animation: none; } }
</style></head>
<body>
  <div class="tag">CLAUDE NEEDS YOU</div>
  <h1>$(esc "$title")</h1>
  <ol>$items</ol>
  <div class="foot">Shown $(date '+%H:%M'). Then reply in the chat. Esc or F11 leaves full screen.</div>
</body></html>
EOF
mv -f "$dir/index.html.tmp" "$dir/index.html"

close
browser="$(command -v chromium-browser || command -v chromium || true)"
if [[ -z "$browser" ]]; then
	command -v notify-send >/dev/null && notify-send -u critical "Claude needs you: $title" "$*"
	exit 0
fi
"$browser" --user-data-dir="$dir/profile" --no-first-run --no-default-browser-check \
	--start-fullscreen --app="file://$dir/index.html" >/dev/null 2>&1 &
echo $! >"$pidfile"
