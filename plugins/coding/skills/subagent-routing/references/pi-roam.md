# Pi Roam

- `change-review` asks for the other provider through its Pi Roam reviewer
  file. That file owns the fallback: when the route is `unresolved`, the
  reviewer inherits the parent's model and thinking level.
- Read the parent from `pi__sessions__session__config()`: `model` holds the
  running conversation's `provider`, `model` and `thinking`. A provider is an
  installation-specific id. Read `pi__providers__model_provider__models()` and
  match that id to learn the provider's name and its models. Never take a
  provider id from a skill, a record or another installation.
- For a selectable route, use this mapping. Match a family by the model's
  `name`; a provider's own name can differ (for example "OpenAI Codex"). The
  parent's family does not need to be in the table.

  | Provider | Standard | Advanced |
  |---|---|---|
  | OpenAI | Terra | Sol |
  | Anthropic | Sonnet | Opus |

- A route names one provider. Return `unresolved` when a provider in the
  session offers models of both table rows (OpenAI and Anthropic), as a gateway
  does. Return it also when more than one provider offers the wanted row's
  models (for example two logins), unless the route is ordinary work on the
  parent's own provider. Do not choose between providers.
- Take the newest version of the wanted family in the live catalog, by the
  version in `name`. If several ids carry that version, take the id with no suffix: no
  date and no variant such as `-healthcare`. If none is plain, return
  `unresolved`. Also return `unresolved` when the provider or family is absent,
  the newest version is unclear, or the target is outside the permitted set.
  Never write a version from memory.
- The effort must be one of the model's `thinkingLevels`. Check before dispatch:
  Pi Roam accepts an unsupported level without an error and afterwards reports
  the level that was asked for. Flag the requirement; do not pick a nearby level.
- A fresh subagent also receives the session's instruction files, including the
  user-level one. Count them as inputs when deciding which providers may
  receive the data.
- Return the provider's name, the model id and the effort. The caller passes
  `model: { provider, model, thinking }` with the provider's id to
  `pi__subagents__tools__spawn`. An unknown model fails the spawn. Do not retry
  a refused route under another name.
- After the return, compare the subagent's row in
  `pi__subagents__tools__list({ archived: true })` with the route. The row is
  the configured model, which Pi Roam does not replace; record it as
  configured, not as a statement by the model. A person can change a subagent's
  model from its tab, so a different row is a mismatch. Record effort as
  requested: the row cannot confirm the level in effect.
