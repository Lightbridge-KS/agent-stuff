---
name: ui-labels
description: >-
  Name the parts of a web screen with `data-ui` labels so that a person and an
  agent point at the same place in the code: a naming contract, a pasteable
  reference, a development overlay that copies
  references, and a checker. Use when the user pastes such a reference, when a
  repo carries `data-ui` names, or when adopting UI labels in a web repo. DOM
  only.
metadata:
  version: "2026-12-06"
---

# UI labels

A Contract skill. A UI label is the name that a person and an agent use for one part
of a screen, so that "make the counters in `board.card.facts` larger" points at one
place in the code. The names are attributes in the source. A checker keeps them
unique, and a development overlay lets a person copy a name from the running app.

A repo has UI labels when its screens carry `data-ui="…"` and it has the checker
(usually `scripts/ui-labels.mjs`, behind a `ui:labels` script). The repo's own docs
override this file where they differ.

## The contract

**Names.** Every region and component of a screen that someone might point at
carries `data-ui="area.part"` or `data-ui="area.part.detail"`, in lower-case words
joined by hyphens.

- The area is the screen or feature that owns the part. The areas are a closed list
  in the checker; a new screen adds its area there.
- The words come from the repo's glossary (`CONTEXT.md`) when it has one.
- A single control (a button, a field) gets no name. Say "the Archive button in
  `admin.role-set`".

**One place.** A name is a quoted literal, and it is in one place in the code, so
that a search finds it.

- A part that repeats (a card, a table row) keeps the one name and says which one
  it is with `data-ui-key`.
- A component that takes its name from where it is used declares a `"data-ui"`
  prop of type `string` and puts it on its own element. The checker allows a
  computed `data-ui` only in a file that declares that prop.

**Reference.** What a person pastes is a name, which one, and the page:

```text
board.card[PRJ-42] on /p/PRJ
board.card.facts in board.card[PRJ-42] on /p/PRJ
```

The second form is a detail inside a part that repeats: the detail has no key of
its own, so the reference names the nearest part that has one.

**Keys are public text.** A key goes into chats, issues, and commits. Use an
identifier that is safe there: a work item key, a slug, a row number. Never use a
patient identifier or other personal data.

**Production.** The `data-ui` attributes are part of every screen, in production
too; tests may select on them. The overlay is not: a production build must not
contain it, and the checker proves that.

## Work in a repo that has UI labels

- **Resolve a reference.** Run the lister with the name. It prints
  `name<TAB>file:line`. The key selects the instance, and the page is where to look
  at the result.

  ```bash
  node scripts/ui-labels.mjs board.card
  ```

- **Find the part in a browser.** Select on the attributes:
  `[data-ui="board.card"][data-ui-key="PRJ-42"]`.
- **Report by name.** When a change touches a labelled part, name the part by its
  label in the report, so that the person can find it with the overlay.
- **Add or change a screen.** Give each new region and component a name, then run
  `--check`. Fix a failure; do not weaken the check.
- **Rename.** A name is also in tests, docs, and old references. Search for the old
  name and change every use in the same change.
- **Show the names.** In a development build, Alt+L steps through off, `hover`
  (the part under the pointer), and `all` (every part with a two-word name). Click a
  name, or Alt+click a part, to copy its reference. `?labels=hover` and
  `?labels=all` in the address do the same from a link.

## Adopt UI labels in a repo

The two files in `<skill_dir>/assets/` are templates (`<skill_dir>` is the directory
that contains this file). After the copy, the repo owns them: format them with the
repo's formatter and change them there, not here.

1. **Agree on the areas** with the person: usually one per screen or feature folder.
2. **Copy the checker** `assets/ui-labels.mjs` to `scripts/ui-labels.mjs`. Set
   `ROOT`, `EXTENSIONS`, `EXCLUDE`, and `AREAS` in its configuration block. It needs
   Node 20.1 or later and git.
3. **Copy the overlay** `assets/ui-labels.ts` to a folder that only development
   code imports, for example `src/dev/ui-labels.ts`. In a JavaScript repo, remove
   the type annotations.
4. **Load the overlay** from the app's entry file, through a dynamic import inside a
   condition that the bundler resolves at build time. With Vite:

   ```ts
   if (import.meta.env.DEV) {
   	void import("./dev/ui-labels").then(({ installUiLabels }) => installUiLabels());
   }
   ```

   With no argument, the mode lives in `sessionStorage` and the app's router needs
   no change. To keep the mode in the router's address instead, pass a `LabelsHost`.
   The router must then accept the `labels` search parameter and keep it across
   links. App code must not import from the development folder: copy
   `parseLabelMode` into app code if the router needs it.
5. **Add the commands** to the repo's task runner, and put the checks in the dry
   gate:

   | Command | When |
   |---|---|
   | `node scripts/ui-labels.mjs [text]` | On demand: list the names |
   | `node scripts/ui-labels.mjs --check` | With lint, on every change |
   | `node scripts/ui-labels.mjs --absent-from <build dir>` | After the production build |

6. **Label the screens.** Start with the regions, then the components inside them.
7. **Write the contract into the repo.** Put the section above, with the repo's
   areas, in the repo's design or structure doc. Add the commands and the rule "a
   new screen gets names" to its agent instructions. The repo must not depend on
   this skill being installed.
8. **Verify.** `--check` passes. A production build passes `--absent-from`. In the
   development app, Alt+L shows the names, a click copies a reference, and the
   lister resolves that reference to a file and line.

The overlay's colours come from CSS custom properties with fixed fallbacks
(`--ui-labels-accent`, `--ui-labels-on-accent`, `--ui-labels-panel`,
`--ui-labels-panel-text`, `--ui-labels-panel-line`). Set them on `:root` to use the
app's palette.

## Checker exit codes

| Code | Meaning |
|---|---|
| 0 | The check passed, or the lister printed names |
| 1 | A check failed, or no name matched the text |
| 2 | Wrong usage, or the script cannot read the sources (not a git repository, no source file under `ROOT`, no build folder) |

## Limits

- **DOM only.** The names are HTML attributes. Flutter, native, and canvas screens
  need a different mechanism.
- **Source literals.** The checker reads attributes as text in source files. It is
  verified with JSX and TSX. For another template language, set `EXTENSIONS` and
  test the checker on a file with a known name before the repo relies on it.
