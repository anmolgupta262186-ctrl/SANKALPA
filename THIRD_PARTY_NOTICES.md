# Third-Party Notices & Attributions

SANKALPA is licensed under the **GNU Affero General Public License v3.0 (`AGPL-3.0-only`)** (see [LICENSE](LICENSE)).

> **Important Legal Note:** Licensing SANKALPA itself under AGPL-3.0 does **not** automatically satisfy the licensing, copyright notice, or attribution obligations of third-party dependencies or bundled assets. Each third-party component remains governed by its own respective license.

When redistributing SANKALPA source code, built frontend bundles (`frontend/dist/`), or packaged binaries, retain the applicable notices and attributions listed below.

---

## 1. Bundled Fonts (Self-Hosted in `frontend/dist/`)

The production frontend bundle self-hosts web font files via `@fontsource` so the application makes zero outbound calls to Google Fonts.

| Package | Version | License | Copyright / Attribution |
| :--- | :--- | :--- | :--- |
| `@fontsource/inter` | `5.3.2` | **SIL Open Font License 1.1 (`OFL-1.1`)** | Copyright 2016 The Inter Project Authors (`https://github.com/rsms/inter`). |
| `@fontsource/jetbrains-mono` | `5.3.1` | **SIL Open Font License 1.1 (`OFL-1.1`)** | Copyright 2020 The JetBrains Mono Project Authors (`https://github.com/JetBrains/JetBrainsMono`). |

**OFL-1.1 Obligation:** Retain the copyright notice and OFL-1.1 license text (`node_modules/@fontsource/inter/LICENSE` and `node_modules/@fontsource/jetbrains-mono/LICENSE`) when redistributing the font files. Fonts may not be sold by themselves, and modified versions must comply with OFL-1.1 Reserved Font Name requirements.

---

## 2. Icons & Visual Assets

| Asset / Package | Version | License | Attribution |
| :--- | :--- | :--- | :--- |
| `lucide-react` | `1.94.0` | **ISC** | Copyright (c) 2026 Lucide Icons and Contributors. Retain copyright and ISC permission notice in copies or substantial portions. |
| `frontend/public/favicon.svg`, `apple-touch-icon.png`, `pwa-192.png`, `pwa-512.png` | `1.0.0` | **AGPL-3.0-only** | First-party SANKALPA brand icons. |

---

## 3. Weak-Copyleft & Creative Commons Dependencies

| Ecosystem | Package | Version | License | Notes / Obligations |
| :--- | :--- | :--- | :--- | :--- |
| Python (runtime transitive) | `certifi` | `2026.11.20` | **MPL-2.0** | Mozilla Public License 2.0 (Mozilla CA certificate bundle). If modifying files covered by MPL-2.0, distribute modifications to those files under MPL-2.0 and inform recipients how to obtain the source. |
| Python (dev transitive) | `pathspec` | `1.1.1` | **MPL-2.0** | Development/tooling dependency (via `ruff`/`mypy` ecosystem). |
| Node (build/dev transitive) | `lightningcss` | `1.33.0` | **MPL-2.0** | Used by Tailwind CSS v4 / Vite build pipeline. Not shipped as a runtime JS dependency, but preserve notice if redistributing the package. |
| Node (build/dev transitive) | `caniuse-lite` | `1.0.30001835` | **CC-BY-4.0** | Browser compatibility dataset used by build tools (Browserslist/Vite). Attribution required if redistributed: data from [Can I Use](https://caniuse.com/) under CC-BY-4.0. |

---

## 4. Notable Permissive Dependencies

All remaining core runtime and build dependencies are permissively licensed. The tables below summarize key direct dependencies (exact resolved versions are recorded in `backend/uv.lock` and `frontend/package-lock.json`).

### Backend (Python `3.12`)

| License | Packages |
| :--- | :--- |
| **MIT** | `fastapi`, `sqlalchemy`, `alembic`, `pydantic`, `pydantic-settings`, `argon2-cffi`, `PyJWT`, `anyio`, `h11`, `Mako`, `PyYAML`, `httptools`, `watchfiles`, `pytest`, `ruff`, `mypy` |
| **BSD-3-Clause** | `uvicorn`, `starlette`, `httpx`, `httpcore`, `idna`, `click`, `MarkupSafe`, `python-dotenv`, `websockets`, `pycparser` |
| **Apache-2.0** | `tzdata`, `opentelemetry-api` |
| **ISC** | `dnspython` |
| **Unlicense** | `email-validator` |
| **MIT AND PSF-2.0 / PSF-2.0** | `greenlet`, `typing_extensions` |
| **MIT-0** | `cffi` |
| **Apache-2.0 OR BSD-2-Clause** | `packaging` |

### Frontend (Node / TypeScript)

| License | Packages |
| :--- | :--- |
| **MIT** | `react`, `react-dom`, `react-is`, `react-router`, `recharts`, `tailwindcss`, `vite`, `vite-plugin-pwa`, `vitest`, `eslint`, `prettier` |
| **Apache-2.0** | `typescript` (`6.0.3`) |

*(For the complete machine-readable list of transitive licenses, inspect `backend/uv.lock` and `frontend/package-lock.json` or run license inspection commands against the installed environments.)*

---

## 5. Redistribution Guidance

If you distribute SANKALPA in binary or bundled form (including a built `frontend/dist/` archive or container image):
1. Include SANKALPA's [LICENSE](LICENSE) (`AGPL-3.0-only`) and offer corresponding source code per AGPL-3.0 Section 13 where applicable.
2. Include this `THIRD_PARTY_NOTICES.md` file.
3. Include the upstream license texts for bundled fonts (`OFL-1.1` for Inter and JetBrains Mono), `lucide-react` (`ISC`), and any MPL-2.0 / CC-BY-4.0 components included in the distributed artifact.
