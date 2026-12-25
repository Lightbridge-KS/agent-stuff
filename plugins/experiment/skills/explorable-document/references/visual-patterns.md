# Neutral Canvas

Lead with the question and one short thing to try. For an opening interaction,
keep the controls, result, interpretation and way back visible together. Put
derivations and longer assumptions below. Keep units, key limits and data
provenance near the result. Use [first-screen checks](verification.md) to test
the initial view, then try a changed state with a keyboard.

Use the system font and tokens in `runtime/theme.css`. The viewer owns the title,
Details, reader theme, check warnings and optional snapshot action. Start the
article with its question. Avoid repeating viewer metadata in the article.
The same layout works in both themes.

- `--canvas`, `--panel`, `--raised` and `--border` group related elements. Use
  normal document flow between groups. Reserve borders for real boundaries.
- `--text`, `--muted` and `--measure` give prose and captions their hierarchy.
  Use `.metric` for a primary number with tabular digits.
- `--panel-padding`, `--panel-radius` and `--control-height` keep spacing and
  hit areas consistent. Keep keyboard outlines clear of clipped containers.
- Pair `--blue`, `--teal`, `--orange` or `--red` with a word, symbol or shape.
  Reserve `--focus` for the current keyboard target. A selected row should
  remain legible when focus moves to a sort or filter control.

## Choose a reader pattern

Import from `@explorable/kit`. Each component takes a descriptive `label` for its
region. Keep state, calculations, data and snapshot providers in authored code.
The three [starters](source.md) include complete working examples.

### Simulator · MDX starter

Use when a change in assumptions produces a new result. Supply `controls`
as a fragment of native controls or [fields](forms-code.md). For each result
pass a direct child with a prominent value and a caption. Add a short
`interpretation` and an `onReset` callback that restores all inputs. The
results and interpretation share a polite, atomic live region. Use the optional
`tone` (`neutral` by default, or `teal`, `orange`, `red`) to reinforce a named state.

```tsx
<Simulator
  label="Travel time"
  controls={<Range label="Distance" unit="km" min={1} max={120}
    value={distance} onChange={setDistance} />}
  interpretation="Assumes a constant speed of 60 km/h with no stops."
  onReset={() => setDistance(30)}
>
  <div><strong className="metric">{distance}</strong> Minutes in transit</div>
</Simulator>
```

Show an explicit unavailable or overload state for an undefined result. Keep the
input editable. Use one computed model for the value, explanation and any figure.

### Inspector · dataset starter

Use for a selection in a plot or table. Pass the visual as `children`, a nearby
`readout` for the selection or empty state, and optional navigation as `controls`.
The readout comes first below the visual. It announces changes politely by default.
Set `announce={false}` for hover previews and announce explicit selections separately.
[ChartFrame](charts.md) already does this for XY plots.

Give sortable columns a real button inside the header and put `aria-sort` on
the active header. Key selection by row ID across sorts. Mark the selected row in
words as well as color. Explain the denominator when filtering. Offer Clear filter
for no matches and return focus to the field.

### Walkthrough · TSX starter

Use for an ordered explanation. Supply `steps` with unique nonempty `title`
strings and React `detail` content, a zero-based `index` and `onChange(index)`.
An optional stable `id` gives the current title and detail the IDs
`<id>-title` and `<id>-detail`. Otherwise IDs are generated. The component
shows the step count and Back, Next and Reset actions. Navigation to a boundary
moves focus from the newly disabled button to the current heading.

Up to four steps appear in one row when there is room. Narrow containers and
longer sequences use a native picker. For an unordered gallery, keep the current
example ID in one place. Show a labeled select on narrow screens and a list of
buttons on wide screens. Hide the unused control from the tab order with
`display: none`. Test both paths and reset any comparison tied to the old example.

## Other compositions

Use `Figure`, `ExplorePanel`, `.grid` and `.node` for labeled groups and comparisons.
Use [Flow, Node, Connector and Boundary](diagrams.md) for named relationships.
The queue starter shows a reflowing diagram inside its model disclosure. Provide
a title and equivalent text for custom SVG. Reflow before resorting to a bounded
scroll area. Preserve reading order and check arrows after resize.

Theme changes arrive without a remount. Keep drafts in memory, respect reduced
motion, and keep each submitted snapshot behind an explicit reader action.
