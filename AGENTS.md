# Agent Instructions

This repository provides the **`chatgpt-marketplace-aso`** agent skill at `.agents/skills/chatgpt-marketplace-aso/SKILL.md`.

## Conventions

- Keep all skill instructions, scripts, examples, and tests generic and project-agnostic (no private app IDs, credentials, or product-specific secrets).
- Keep `scripts/bm25_audit.py` zero-dependency (Python 3 standard library only).
- Run `python3 -m unittest discover -s tests` after any change to scripts or tests.
- Marketplace checks performed with this skill must stay strictly read-only and never bypass login, 2FA, CAPTCHA, or anti-bot gates.
