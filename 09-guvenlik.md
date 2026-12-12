# 09 - Guvenlik ve Gizlilik

- Never commit `.env*` (except `.env.example`), SQLite/database files, user uploads, `vendor`, `node_modules`, build/runtime output.
- Do not read `.env` unless needed; never echo secret values back.
- Token reports and trimmed-output files contain prompt quotes and command output: git-ignore them.
- Memory: never store passwords, tokens, keys; store where they are kept instead.
- Stage files selectively (no `git add .`); review `git status` + `git diff` before commit; no commit/push/history rewrite unless asked.
- This guide repo is private; it may contain project structure but never secrets or real credentials.
- Hook scripts run with `python -I` (isolated mode: no imports from the script or current directory).
