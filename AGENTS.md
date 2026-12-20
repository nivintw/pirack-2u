<!--
SPDX-FileCopyrightText: © 2026 Tyler Nivin
SPDX-License-Identifier: MIT
-->

# Agent instructions — Pi Rack 2U

ESP32-S3-ETH ESPHome fan controller and thermal monitoring for a 2U Raspberry Pi rack

Baseline guidance for AI coding agents working in this repo. Keep it current as the project
grows.

## AI disclosure and authorship

Be transparent about AI assistance without claiming authorship — humans bear legal and
operational accountability for the code, and AI cannot:

- **External actions (issues, PRs, comments, reviews):** Always identify yourself as an AI
  assistant acting on the user's behalf.
- **No AI authorship:** Do not add `Co-Authored-By:` or `Signed-off-by:` trailers for AI,
  alter git author/committer metadata, or add AI names to copyright/SPDX headers.
- **Disclosing assisted code:** Disclose AI assistance in the PR description rather than
  repeating boilerplate on every commit. If noted in commit history at all, use an
  informational `Assisted-By:` trailer only on substantive commits.

## The quality gate

One command runs every lint, format, license, and security check (the exact same tasks CI runs):

```console
mise run gate           # runs `prek run --all-files` using the pinned prek in mise.toml
mise run check          # runs `mise run test` + `mise run gate`
```

Run the gate before you consider a change done; fix what it flags rather than suppressing it.
Hooks also run automatically on commit once `mise run setup` (which runs `uv sync`, `bun install`,
and `prek install`) has been run. Both local dev and CI install the repo-level CLIs (`bun`, `uv`,
`prek`, `hawkeye`, `osv-scanner`, `taplo`) from `mise.toml` (single source of truth, bumped
by Renovate).

## Commits

Use **Conventional Commits** (`feat:`, `fix:`, `chore:`, `docs:`…). They drive automated
versioning and the changelog via release-please — the commit type is what decides the next
version, so it's not just style. `main` is protected (no direct commits); branch and open a PR.

## Where things live

- `mise.toml` — pinned repo-level CLIs (`bun`, `uv`, `prek`, `hawkeye`, `osv-scanner`, `taplo`)
  and project tasks (`setup`, `config`, `compile`, `flash`, `logs`, `test`, `gate`, `check`,
  `docs:dev`, `docs:build`, `docs:preview`).
- `esphome/` — ESPHome firmware config (`pirack-2u.yaml`), pure C++ control logic
  (`includes/fan_control.h`), and `secrets.yaml.example` (real `secrets.yaml` is gitignored).
- `docs/` — Astro Starlight documentation site built with Bun (`src/content/docs/hardware.md`,
  `src/content/docs/bringup.md`).
- `.github/workflows/` — CI and the release pipeline.
- `tests/` — pytest suite (validates `esphome config`, GPIO pin safety, and compiles/runs C++
  unit tests against `esphome/includes/fan_control.h`).

## Toolchain (`mise` + `uv`)

- **[mise](https://mise.jdx.dev/)** (`mise.toml`) pins the repo-level CLIs (`bun`, `uv`, `prek`,
  `hawkeye`, `osv-scanner`, `taplo`) and provides project tasks (`mise tasks` to list them).
  Do not pin `python` in `mise.toml` — Python stays owned by `uv`.
- **[uv](https://docs.astral.sh/uv/)** owns the Python interpreter (pinned in
  `.python-version`) and `.venv` (`pyproject.toml` / `uv.lock`). `mise run setup` (or
  `uv sync`) sets up the environment; `uv run …` runs inside it. Lint/format is **ruff**,
  type-checking is **ty**, and tests run via `mise run test` (`uv run pytest`).

## Licensing

Files carry SPDX headers (REUSE-compliant). `hawkeye` (`licenserc.toml`, run as part
of `mise run gate` and on commit) inserts and formats headers automatically, and `reuse`
verifies overall compliance. Only files that can't carry inline comments (JSON, lockfiles,
binary/SVG assets, frontmatter-first Starlight docs under `docs/src/content/docs/`) need an
annotation in `REUSE.toml` (and an exclude in `licenserc.toml`).
