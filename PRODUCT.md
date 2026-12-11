# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Primary users:** QA engineers and software teams automating test design, API/security/performance testing, and Thai/English document OCR QA across one or more software projects.
- **Roles:** Standard `user` accounts work in the agent menus (the 8 QA agents plus Master Agent and Workflow Builder), scoped to assigned menus and projects. `admin` accounts manage OCR, projects, knowledge base, skills, members, exit criteria, and API collections/usage, and are explicitly denied the Master Agent. Release & Ops Hub is open to any account with at least one menu. Defaults live in `DEFAULT_USER_MENUS` / `DEFAULT_ADMIN_MENUS` (`backend/core/auth.py`, `svelte-app/src/lib/authStore.js`).

## Product Purpose

Spectra QA is a unified AI-powered QA automation and document-verification platform. It exists to help QA engineers and engineering teams turn requirements, live API traffic, and documents into structured test artifacts, automated checks, and verified Thai/English copy from a single workspace. Success means faster, more consistent test coverage, fewer manual handoffs between requirements, API sniffing, execution, and sign-off, and accurate bilingual (Thai/English) document proofreading.

## Positioning

Unlike standalone OCR tools or single-purpose test runners, Spectra QA combines multi-agent QA orchestration (each user menu is one AI agent persona, coordinated by a Master Agent and a DAG Workflow Builder), API/performance/security testing, a Chrome Extension network sniffer (`Spectra QA - Network & API Sniffer`), MCP server integration for external AI clients, and Gemini-powered Thai/English OCR spell-checking in one project-scoped workspace.

## Operating Context

- **Web workspace (`svelte-app/`):** Served via Vite/Svelte during development (`http://localhost:5173`) proxied to a Flask backend (`http://localhost:5000`), used during daily QA planning, execution, document review, and reporting.
- **Browser capture (`chrome-extension/`):** Manifest V3 Chrome Extension ("Spectra QA - Network & API Sniffer") capturing real-time network traffic and APIs and syncing them into Spectra QA.
- **AI & MCP integrations (`backend/mcp_server.py`, `mcp-proxy/`):** Model Context Protocol server (35 tools, stdio or SSE) and proxy allowing external AI tools (e.g., Cursor, Claude Desktop) to invoke OCR, QA consult, automation, and security capabilities.
- **Project-scoped artifacts:** Work is organized by project (`projects` table in PostgreSQL `qa_agent_db`), session groups, exit criteria, knowledge bases (pgvector RAG), custom Thai dictionary (`data/thai_custom_words.txt`), and reusable skills.

## Capabilities and Constraints

- **Agent menus (user):** QA Analysis Diagram, QA Document Creation, QA Consult, QA Performance, QA Test Automation, QA Research, QA Security, QA Board Card — one agent persona each (`svelte-app/src/lib/qaAgentsCatalog.js`) — plus Master Agent and Workflow Builder.
- **Admin & shared modules:** Release & Ops Hub, Exit Criteria Manager, Knowledge Base, Skill Manager, Project Management, Members, API Collection Admin & Usage Dashboard, and Thai/EN Document OCR & Spell Check (`UploadPanel`, `ResultsPanel`, `FormatRules`, `DictStats`).
- **Scope limits as implemented:** QA Performance generates downloadable k6 scripts from a browser-side template (it does not execute load tests). QA Board Card integrates with Trello and GitHub; Jira/Slack/Teams sync lives in the Release & Ops Hub. Self-healing fixes Playwright code from the error log and original code.
- **Bilingual requirement:** Must support both Thai and English UI copy, document OCR, and context-aware spell-checking.
- **Role & project scoping:** Menu visibility and project access are enforced by role (`authAllowedMenus`, `authAllowedProjects`).
- **Technical & deployment constraints:** Local/on-prem friendly stack (Svelte 5 + Vite frontend, Flask backend, PostgreSQL 16 + pgvector with a separate auth database, Playwright, Poppler for PDF rendering, Google Gemini via `google-genai` for all agents and OCR with every agent forced to one low-cost model through `GEMINI_FORCE_MODEL`, SSRF protection and 50MB file limit on OCR URL/file ingestion).

## Brand Commitments

- **Product name:** Spectra QA (preserved across the web app and Chrome Extension).
- **Existing visual assets:** Favicon `/spectra-favicon.svg` and Chrome Extension icons (`chrome-extension/icon16.png`, `icon48.png`, `icon128.png`).
- **Language commitment:** Bilingual Thai + English support must be preserved.

## Evidence on Hand

- `svelte-app/index.html` and `svelte-app/src/` — active Svelte 5 web application with `Spectra QA` branding and full QA + OCR modules.
- `chrome-extension/manifest.json` — Manifest V3 extension ("Spectra QA - Network & API Sniffer").
- `backend/` and `README.md` — Flask API, agent modules, MCP server, PostgreSQL/pgvector persistence (`backend/db_ingestion.py`), and Thai OCR spell-check pipeline. The root `qa_database.db` file is legacy and not used by the current code.
- `data/thai_custom_words.txt` — custom Thai domain dictionary.
- No external customer testimonials, public pricing, or third-party benchmarks are confirmed; future UI work must not fabricate them.

## Product Principles

1. **Project-scoped clarity:** Keep workflows, history, exit criteria, and permissions anchored to the active project and user role.
2. **Evidence-backed QA:** Ground test generation, API collections, and OCR corrections in inspectable inputs (requirements, captured traffic, custom dictionaries, and execution logs).
3. **Bilingual precision:** Treat Thai and English copy, OCR layout parsing, and domain terminology as first-class citizens.
4. **Composable automation:** Support both visual in-app workflows and external agent/browser integrations (Chrome Extension, MCP) without duplicating setup.

