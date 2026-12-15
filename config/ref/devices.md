# Devices, builds and cleanup

The machine is shared with the user's own work.

- At most 2 heavy jobs at once (Gradle build, emulator, desktop app, Playwright run). Before a build check `free -g` (available at least 7 GB) and `uptime` (load under 8), else wait.
- Emulators and VMs live on sway workspace 10 (`for_window` rule with `no_focus`). If a window lands elsewhere: `swaymsg '[class="Emulator"] move container to workspace number 10'`. Prefer `-no-window` headless runs.
- Every worker uses its own Gradle daemon folder (`-Dorg.gradle.daemon.registry.base=/tmp/claude-1000/gdr-<name>`) and never runs `./gradlew --stop`; the main session stops only its own.
- When a task ends: stop its daemon, emulator, desktop app, headless sway/Telegram and browsers by PID (never `pkill -f`), remove its clean merged worktree, check `ps` for leftovers.
- Tests: the narrow suite for what changed; the full suite once per batch, not per worker.
