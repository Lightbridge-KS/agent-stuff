# Example: a small plan

The following is the Markdown body supplied to plan-store and shown in the
document, without frontmatter. The project and paths are illustrative.

```markdown
# Preview a catalog import

## Context

Operators need to find invalid rows before touching the catalog. The importer
already validates the entire input before opening its write transaction.

## Approach

In src/catalog/importer.py, return the existing validation report before the
write transaction when the CLI requests a preview. Keep normal imports unchanged.

## Steps

- [ ] Record the agreed behavior in docs/progress/imports.md · check: preview and import outcomes are distinct.
- [ ] Expose --preview in src/catalog/cli.py · check: the write spy records zero calls for valid and invalid previews.
- [ ] Document the flag · check: the README example agrees with CLI help.

## Decisions for you

- 💡 **Exit code:** should a preview with invalid rows fail? Recommend the
  existing validation exit code, so scripts can use the same check in either mode.

## Out of scope

Production data and large-file performance.

## Verification

Run the existing import suite and compare catalog contents before and after
a preview using a disposable fixture.
```

Example follow-up: "What about partial imports?" is a question: answer it and
stay in the mode. "Use a separate exit code" changes the plan: save revision 2,
update the document, withdraw the card of revision 1 and raise a new one. An
answer to the card of revision 1 cannot approve revision 2.
