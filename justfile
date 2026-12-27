# agent-stuff — task runner
# Python machinery runs via `uv` (self-contained PEP 723 scripts).

# List available recipes
default:
    @just --list

# Validate the SKILL.md + manifest + scripts/hooks contracts
validate:
    uv run bin/validate.py

# List packageable skills
list:
    uv run bin/package.py --list

# Package skills into dist/, validating first (e.g. `just package dcmtk`, `--domain radiology`, `--skill`)
package *args: validate
    uv run bin/package.py {{args}}

# Install skills into agents. Pass flags, e.g. `just install --claude`.
install *args:
    uv run bin/install.py {{args}}

# Run every hermetic Python test suite (live, browser, and the pnpm-based ui-labels overlay suites have their own recipes)
test:
    uv run tests/test_install.py
    uv run tests/test_review_state.py
    uv run tests/test_lightbridge.py
    uv run tests/test_lb_commands.py
    uv run tests/test_lb_graph.py
    uv run tests/test_lb_keys.py
    uv run tests/test_lb_fleet.py
    uv run tests/test_fleet_hook.py
    uv run tests/test_hooks.py
    uv run tests/test_repo_links.py
    uv run tests/test_island_path.py
    uv run tests/test_handoff_hook.py
    uv run tests/test_package.py
    uv run tests/test_research_kit.py
    uv run tests/test_imagegen.py
    uv run tests/test_plan_store.py
    uv run tests/test_notebook_tools.py
    uv run tests/test_codex_plugin.py
    uv run tests/test_skill_vendor.py
    uv run tests/test_skill_health.py
    uv run tests/test_skill_health_telegram_notify.py
    uv run tests/test_validate.py
    uv run tests/test_deidentify.py
    uv run tests/test_ask_form.py
    uv run tests/test_rich_document.py
    uv run tests/test_explorable_document.py
    uv run tests/test_dicom_standard.py
    uv run tests/test_ui_labels.py

# Real Quarto + loopback viewer acceptance (browser interaction checked separately).
test-rich-document-live:
    RICH_DOCUMENT_LIVE=1 uv run tests/test_rich_document.py

# Prepare self-checking browser fixture; open URL and require #rd-test-result PASS.
test-rich-document-browser:
    uv run tests/test_rich_document_browser.py

# Real MDX/TSX, Chromium, receiver, immutable archive, and standalone export acceptance.
test-explorable-document-live:
    EXPLORABLE_DOCUMENT_LIVE=1 uv run tests/test_explorable_document_live.py

# ui-labels overlay template: lint, typecheck, and vitest with pinned tools (needs pnpm).
test-ui-labels-overlay:
    cd tests/ui-labels && pnpm install --frozen-lockfile --ignore-scripts && pnpm lint && pnpm typecheck && pnpm test

# Remove build artifacts
clean:
    rm -rf dist
