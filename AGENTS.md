# `estack` Repository Rules (`~/.agent-stack`)

- **Always commit and push changes to GitHub (`origin/main`)** whenever `estack` is updated, after running verification (`scripts/sync-models.py` when `models.json` changes, `scripts/doctor.py`, and `python3 -m unittest discover -s tests`).
- **Never commit machine-local runtime files** (`telemetry.jsonl`, `.agents/handoff.md`, `upstream-pstack/`).
- Use Conventional Commits (`feat:`, `fix:`, `chore:`, etc.) and run `install.sh` / `install.ps1` if global rules or hook wiring changed.
