# Codex

Honor installed TOML pins for `model` and `model_reasoning_effort` first.
An override cannot displace a pinned reviewer. Resolve only the settings
that the role and caller leave open.

## Provider

Use the running parent's provider. Codex roles inherit it. A different model
does not establish a different provider. For Verify, allow the same provider
by default and disclose it. If provider separation is required, return
`unresolved` unless the runtime can establish a permitted distinct provider.
Also return `unresolved` for an unknown parent provider, an unauthorized
input or a target with unclear provider identity.

## Selectable model and effort

- Use the active session's `list_agent_models` or, if absent, the selectable
  overrides and effort levels advertised by its `spawn_agent` tool. The
  general catalog in `codex debug models`, a reviewer's pins and another
  client's model list cannot establish which overrides a spawn accepts.
- Map **Standard** to Terra and **Advanced** to Sol. Among authorized plain
  IDs of the requested family (`gpt-<version>-terra` or `gpt-<version>-sol`)
  supporting the chosen effort, select the newest numeric version by
  component. Exclude variants. Never fill in a version from memory.
- Return `unresolved` with the reason if the catalog is unavailable, the
  target is missing or ambiguous, or the effort is unsupported. Do not
  downgrade effort or switch families to make a route work.

Return the provider, exact model ID and effort with the route. Distinguish
role pins, requested settings and observed execution. A successful launch,
a completion status or the child's own answer cannot confirm the effective
model and effort. Mark each unobserved setting unverified.
