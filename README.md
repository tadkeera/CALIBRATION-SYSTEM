# CALIBRATION SYSTEM — Enterprise Analytical Instrument Qualification (AIQ) & Metrology Platform

**CALIBRATION SYSTEM** is an independent, open-source-powered, regulatory-grade Analytical Instrument Qualification (`IQ / OQ / PQ`) and Metrology management platform designed for pharmaceutical quality control laboratories (aligned with **ISO/IEC 17025**, **USP `<1058>` / `<621>` / `<857>`**, **GUM JCGM 100/101**, **ALCOA+**, and **21 CFR Part 11**).

> **Architectural Independence:** This repository is completely decoupled from legacy systems and operates on its own isolated PostgreSQL database (`aiq_metrology_platform`) using multi-schema role isolation (`gauge_core`, `metrology_calc`, `audit_vault`, `keycloak_auth`, `documenso_sign`).

---

## 1. Integrated Open-Source Ecosystem

| Layer | Component / Open-Source Stack | Responsibility |
| :--- | :--- | :--- |
| **Gateway & TLS** | `Nginx 1.27` | Unified reverse proxy, TLS termination, internal network isolation |
| **Core Asset & Limit Engine** | `FastAPI (Python 3.12)` + `Open-Gauge` Architecture | Instrument registry, QR asset tags, multi-source QA acceptance limit matrix (`S1–S5`) |
| **Chromatography Parser** | `Eclipse OpenChrom` (Headless) | Vendor-neutral conversion of raw binary files (`Shimadzu .lcd`, `Agilent`, `Waters`) to standardized CSV/JSON |
| **Metrology & HPLC Worker** | `Celery` + `hplc-py` + `SciPy` + `Statsmodels` + `PyDynamic (GUM)` | Automated peak integration (`S/N`, `Asymmetry`, `Plates`, `Resolution`), linear regression ($R^2$), `RSD%`, and GUM Expanded Uncertainty ($U$) |
| **Database & Audit Vault** | `PostgreSQL 16` (Multi-Schema + Triggers) | Schema-isolated storage + `SHA-256` hash-chained immutable audit log (`21 CFR Part 11`) |
| **WORM Evidence Storage** | `MinIO` (`Object Lock Compliance`) | Tamper-proof retention of raw instrument files and signed PDF certificates |
| **IAM & RBAC** | `Keycloak 26` | Multi-factor authentication (`MFA`), OIDC tokens, and multi-branch laboratory isolation |
| **Dual E-Signatures** | `Documenso` | Cryptographic dual sign-off (`Validated by` & `Approved by`) |
| **Web Workbench** | `Next.js 14` + `TypeScript` + `Tailwind CSS` | Bilingual (Arabic/English) engineering and QA workbench |

---

## 2. Quick Start Deployment

1. **Configure environment secrets:**
   ```bash
   cp .env.example .env
   ```

2. **Launch the entire 10-container stack:**
   ```bash
   docker compose up -d --build
   ```

3. **Access the endpoints (via Nginx Gateway):**
   - **Web Workbench UI:** `http://localhost/`
   - **Core API Interactive Docs (Swagger):** `http://localhost/api/docs`
   - **Keycloak IAM Console:** `http://localhost/auth/`
   - **Documenso E-Signature Portal:** `http://localhost/sign/`
