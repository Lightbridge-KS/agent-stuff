# Research or analysis?

## The answer depends on outside evidence

- For a single cited answer while other work continues, use
  `research/research-bg`. Say whether the findings belong in the current
  conversation or in a note for future readers.
- For a source ledger, multiple research questions that need verification,
  or work that must resume across sessions, use `research/research-deep`.
  It writes session files. If a research plan already exists, suggest
  resuming that session at its recorded phase.

A large document alone does not require a research session. If the job
ends at extracting the text, use `documents/parse-to-md`. Keep sensitive
input local.

## The answer depends on data

A single count or sanity check can be a direct query. For a result that
someone else must reproduce, choose by what that reader needs.

- **A project** with inputs, transformations, exported tables or plots and
  validation belongs to `experiment/reproducible-data-analysis`.
- **A Python notebook** with narrative and checked outputs belongs to
  `experiment/notebook-literate-python`. For cell edits or execution in
  Codex, `notebook-tools/notebook-tools` supplies the operations when the
  matching MCP tools are available. Check for the tools separately.
- **A batch job or CI check** usually needs a script. For an R report,
  consider Quarto. A notebook is optional in both cases.

The installed package version is a local lookup. Whether that version
deprecated an option calls for primary sources. Whether the option changes
results on a dataset calls for a reproducible comparison.
