# Is every `claude -p` really a clean agent? (checked before step 8)

The same question, "list everything you were given besides this message", was sent to haiku twice from this folder.

| call | context tokens | what the agent could see |
|---|---:|---|
| `claude -p --system-prompt ...` | 32,247 | global CLAUDE.md, the CLAUDE.md of an unrelated project in the parent folder, skills, git rules, account e-mail |
| same + `--safe-mode --tools "" --no-session-persistence` | 654 | only technical environment lines (folder, OS, date), account e-mail |

So `run_loop.py` uses the second form and runs every agent from an empty temporary folder.
A default `claude -p` is a new session, but not an empty context.
