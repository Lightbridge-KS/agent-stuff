import { Inspector } from "@explorable/kit";
import { useRef, useState } from "react";
import "./dataset.css";

const rows = [
  { id: "alpha", name: "Alpha", count: 12 },
  { id: "beta", name: "Beta", count: 5 },
  { id: "gamma", name: "Gamma", count: 9 },
];
const total = rows.reduce((sum, row) => sum + row.count, 0);

export default function Dataset() {
  const input = useRef<HTMLInputElement>(null);
  const [filter, setFilter] = useState("");
  const [ascending, setAscending] = useState(true);
  const [selected, setSelected] = useState<string | null>(null);
  const shown = rows
    .filter((row) => row.name.toLowerCase().includes(filter.toLowerCase()))
    .sort((a, b) => (ascending ? a.count - b.count : b.count - a.count));
  const current = shown.find((row) => row.id === selected);
  function changeFilter(value: string) {
    setFilter(value);
    setSelected(null);
  }
  return (
    <>
      <h1>Which group has the most items?</h1>
      <p>
        Sort the three synthetic groups by count. Select a row to see its share
        of all {total} items.
      </p>
      <div className="filter-bar">
        <label htmlFor="filter">Filter by name</label>
        <input
          id="filter"
          type="text"
          ref={input}
          value={filter}
          maxLength={200}
          onChange={(e) => changeFilter(e.target.value)}
        />
        <button
          type="button"
          id="clear"
          disabled={!filter}
          onClick={() => {
            changeFilter("");
            input.current?.focus();
          }}
        >
          Clear filter
        </button>
      </div>
      <Inspector
        label="Group counts"
        readout={
          <span id="selection">
            {current
              ? `${current.name} has ${current.count} of ${total} items (${((100 * current.count) / total).toFixed(1)}%).`
              : shown.length
                ? "No record selected."
                : "No matching records. Clear the filter to show all groups."}
          </span>
        }
      >
        <div id="records">
          {shown.length > 0 && (
            <table>
              <caption>Synthetic counts</caption>
              <thead>
                <tr>
                  <th scope="col">Group</th>
                  <th
                    scope="col"
                    aria-sort={ascending ? "ascending" : "descending"}
                  >
                    <button
                      id="sort"
                      type="button"
                      aria-label={
                        ascending
                          ? "Count, sort descending"
                          : "Count, sort ascending"
                      }
                      onClick={() => setAscending(!ascending)}
                    >
                      Count{" "}
                      <span aria-hidden="true">{ascending ? "↑" : "↓"}</span>
                    </button>
                  </th>
                  <th scope="col">Details</th>
                </tr>
              </thead>
              <tbody>
                {shown.map((row) => (
                  <tr key={row.id} data-selected={selected === row.id}>
                    <th scope="row">{row.name}</th>
                    <td>
                      <span className="count">{row.count}</span>
                      <span
                        className="bar"
                        aria-hidden="true"
                        style={{ width: `${(100 * row.count) / total}%` }}
                      />
                    </td>
                    <td>
                      <button
                        type="button"
                        aria-pressed={row.id === selected}
                        aria-label={`${row.id === selected ? "Selected" : "Select"} ${row.name}`}
                        onClick={() => setSelected(row.id)}
                      >
                        {row.id === selected ? "Selected" : "Select"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </Inspector>
    </>
  );
}
