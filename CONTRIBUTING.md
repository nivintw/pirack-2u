<!--
SPDX-FileCopyrightText: © 2026 Tyler Nivin
SPDX-License-Identifier: MIT
-->

# Contributing to Pi Rack 2U

Thanks for contributing!

## Toolchain (`mise` + `uv`)

[mise](https://mise.jdx.dev/) is required to work on this repo (and is what CI uses via
`jdx/mise-action`). `mise.toml` is the single source of truth for repo-level CLIs (`bun`,
`uv`, `prek`, `hawkeye`, `osv-scanner`, `taplo`) and project tasks. Python itself and `.venv`
stay owned by [uv](https://docs.astral.sh/uv/) via `.python-version` and `pyproject.toml` so
the two tools never compete over the interpreter.

If you set `python.uv_venv_auto = "source"` in `~/.config/mise/config.toml`, `mise` also
auto-activates `.venv` whenever you `cd` into the repo.

Run `mise tasks` to see every available task (`setup`, `config`, `compile`, `flash`, `logs`,
`test`, `gate`, `check`, `docs:dev`, `docs:build`, `docs:preview`).

## Workflow

1. Branch off `main` and land changes via a PR.
2. Trust the repo config, install pinned tools, and bootstrap the environment + git hooks:

   ```bash
   mise trust && mise install
   mise run setup   # runs `uv sync`, `bun install`, and `prek install`
   ```

3. Make your change. The pre-commit hooks run the full quality gate — the same checks run in CI.
4. Commit with [Conventional Commits](https://www.conventionalcommits.org), enforced by
   commitizen at commit-msg time. release-please cuts releases from these commits (a
   Release PR → `vX.Y.Z` tag + GitHub Release on merge), so keep the type prefix accurate.
5. Run `mise run check` (pytest + full quality gate), open a PR, and make sure CI is green
   before requesting review.

## Running the quality gate

```bash
mise run check          # pytest + full prek quality gate
mise run gate           # prek hooks only (same task CI runs)
```
