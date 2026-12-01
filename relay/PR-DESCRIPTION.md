# PR title

Apply v2.1.0 updates (RBAC alignment, engine discovery, Vite frontend migration)

# PR body (paste below)

## Summary

Applies the `CALIBRATION-SYSTEM-v2.1.0-updates.zip` snapshot on top of `main` (`a2c709f`).

The snapshot tree was verified **byte-identical** (105/105 files, git blob SHA-1 match) to commit
`d863a7455e2f343716f28f3091035c6aaa84a370` from the accompanying
`CALIBRATION-SYSTEM-v2.1.0-feature.bundle`, whose `main` ref equals the current remote `main`.
The 11 original commits are preserved; merge commit `6ea3065` integrates them into
`feature/apply-v2.1.0-updates`.

**Diff:** 103 files changed, 8077 insertions(+), 746 deletions(-).

## What changed

- **RBAC alignment:** `system_admin` / `lab_analysis` / `cal_manager` / `auditor` across Keycloak realm, backend guards, and frontend; legacy roles fail closed; auditor scoped to audit trail + own profile.
- **Engine discovery refactor:** legacy `protocol_registry.py` removed; runtime discovery restores all **24 protocol engines** (9 chromatography + 15 metrology) with signature-validated dynamic dispatch. Protocol semantics unchanged.
- **Frontend migration:** Next.js `services/web-ui` removed; new Vite + React 18 + TS + Refine/AntD app in `services/frontend` with Keycloak OIDC (PKCE), schema-driven forms for all 24 test codes, Arabic-default RTL shell.
- **Security/reliability:** RS256/JWKS bearer validation, scoped audit access, pure audit-HMAC module, fail-closed WORM/certificate/Documenso paths (fake-success fallbacks removed), upload validation, configured CORS.
- **Database:** tracked migrations `0002_domain_tables.sql`, `0003_audit_immutability.sql`, `database/migrate.sh`, hardened schema ownership.
- **CI:** backend tests + compose validation + frontend `npm ci`/typecheck/build (no deploy jobs).
- **Docs:** validation reports, protocol-engine matrix, OCI free-tier runbook, Vercel deployment guide, role migration guide.

## Verification actually run (local, pre-push)

| Check | Result |
|---|---|
| `python -m compileall -q app ../openchrom-parser` (Python 3.12.16) | PASS |
| `python -m pytest -v` (backend) | **PASS — 36 passed**, 19 deprecation warnings |
| Engine discovery count | **24 protocols**; frontend contract tests cover all 24 |
| `npm ci --no-audit --no-fund` (services/frontend) | PASS |
| `npm run typecheck` (`tsc --noEmit`) | PASS |
| `npm run build` (`tsc --noEmit && vite build`) | PASS (Node 20.20.2 locally; CI uses Node 24 — not yet run) |
| `docker compose --env-file .env.example config` (Compose v5.8.1) | PASS — 11 services |
| `infra/keycloak/realm-export.json` JSON parse | PASS |

## Not run / BLOCKED in the verification environment

- Live PostgreSQL migration execution (no database instance).
- Full Docker stack startup (no Docker daemon).
- Live Keycloak login and role-by-role HTTP authorization tests (no running deployment).

## Important notes

- **Vercel settings intentionally NOT changed.** Current Vercel project still points at `services/web-ui` (Next.js), which this PR removes. Update Vercel root/framework settings separately before any deployment (see `docs/vercel-deployment.md` and `services/frontend/vercel.json`).
- No production deployment performed. No fake calibration results or data added.
- No secrets added: `.env.example` contains `ChangeMe` placeholders only; diff scanned for token/key patterns — none found.
- Project is **not production-ready**; independent scientific validation of the 24 engines remains outstanding (see `docs/SCIENTIFIC_VALIDATION_GAPS.md`).
