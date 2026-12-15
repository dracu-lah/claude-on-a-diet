# Releases, commits and reports

- No `Co-Authored-By: Claude` (or any Claude/Anthropic co-author) trailer in commits or amends.
- Release cadence guard: before any release (version bump, tag, `gh release create`, approving a release deployment), even when asked, run `gh release list --limit 10` and `git tag --sort=-creatordate | head`. If the last release is under 7 days old or there were 2 or more in 7 days, stop: name the releases with dates, say back to back releases make installed apps prompt for updates too often, suggest batching, proceed only after the user confirms.
- "create a dsr": use the `dsr` skill.
