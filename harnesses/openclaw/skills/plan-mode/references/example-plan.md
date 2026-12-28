# Example: a small plan

The following is the Markdown body supplied to plan-store, without frontmatter.
The project and paths are illustrative.

```markdown
# Preview a catalog import

## Context

Operators need to find invalid rows before touching the catalog. The importer
already validates the entire input before opening its write transaction.

## Approach

In src/catalog/importer.py, return the existing validation report before the
write transaction when the CLI requests a preview. Keep normal imports unchanged.
💡 Should a preview with invalid rows fail? Recommend the existing validation
exit code so scripts can use the same check in either mode.

## Steps

- [ ] Record the agreed behavior in docs/progress/imports.md · check: preview and import outcomes are distinct.
- [ ] Expose --preview in src/catalog/cli.py · check: the write spy records zero calls for valid and invalid previews.
- [ ] Document the flag · check: the README example agrees with CLI help.

## Verification

Run the existing import suite and compare catalog contents before and after
a preview using a disposable fixture. Production data and large-file performance
are out of scope.
```

Example follow-up: “What about partial imports?” is a question. “Use a separate
exit code” changes the design: save revision 2, show the changed contract and
wait again. Approval of revision 1 cannot authorize revision 2.
