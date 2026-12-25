import { type ReactNode, useId, useLayoutEffect, useRef } from "react";
import "./patterns.css";

export interface SimulatorProps {
  label: string;
  controls: ReactNode;
  children: ReactNode;
  interpretation: ReactNode;
  tone?: "neutral" | "teal" | "orange" | "red";
  onReset: () => void;
}

/** Keep a change, its consequences and the way back in one panel. */
export function Simulator({
  label,
  controls,
  children,
  interpretation,
  tone = "neutral",
  onReset,
}: SimulatorProps) {
  return (
    <section className="ed-simulator" aria-label={label} data-tone={tone}>
      <div className="ed-sim-inputs">{controls}</div>
      <div className="ed-sim-response">
        <div className="ed-sim-results" aria-live="polite" aria-atomic="true">
          <div className="ed-sim-values">{children}</div>
          <div className="ed-sim-meaning">{interpretation}</div>
        </div>
        <button type="button" onClick={onReset}>
          Reset
        </button>
      </div>
    </section>
  );
}

export interface InspectorProps {
  label: string;
  children: ReactNode;
  readout: ReactNode;
  controls?: ReactNode;
  announce?: boolean;
}

/** Keep the readout next to the view. Hover previews use a separate announcement policy. */
export function Inspector({
  label,
  children,
  readout,
  controls,
  announce = true,
}: InspectorProps) {
  return (
    <section className="ed-inspector" aria-label={label}>
      {children}
      <div
        className="ed-inspector-readout"
        aria-live={announce ? "polite" : "off"}
        aria-atomic="true"
      >
        {readout}
      </div>
      {controls}
    </section>
  );
}

export interface WalkthroughProps {
  label: string;
  id?: string;
  steps: readonly { title: string; detail: ReactNode }[];
  index: number;
  onChange: (index: number) => void;
}

export function Walkthrough({
  label,
  id,
  steps,
  index,
  onChange,
}: WalkthroughProps) {
  const generated = useId();
  const prefix = id ?? generated;
  const heading = useRef<HTMLHeadingElement>(null);
  const boundary = useRef<number | null>(null);
  useLayoutEffect(() => {
    if (index === boundary.current) heading.current?.focus();
    boundary.current = null;
  }, [index]);
  if (
    !Array.isArray(steps) ||
    !steps[index] ||
    !Number.isInteger(index) ||
    typeof onChange !== "function" ||
    steps.some(
      (step) => typeof step?.title !== "string" || !step.title.trim(),
    ) ||
    new Set(steps.map((step) => step.title)).size !== steps.length
  )
    return (
      <p role="status">
        Supply steps with unique titles, a valid zero-based index and an
        onChange callback.
      </p>
    );

  function advance(next: number): void {
    // A disabled native button loses focus. Keep repeat navigation on the
    // same button until it reaches its boundary, then announce the new step.
    boundary.current = next === 0 || next === steps.length - 1 ? next : null;
    onChange(next);
  }
  return (
    <section className="ed-walkthrough" aria-label={label} id={prefix}>
      {steps.length <= 4 && (
        <ol className="ed-step-list">
          {steps.map((step, i) => (
            <li key={step.title}>
              <button
                type="button"
                onClick={() => onChange(i)}
                aria-current={i === index ? "step" : undefined}
              >
                <span>{i + 1}</span>
                {step.title}
              </button>
            </li>
          ))}
        </ol>
      )}
      <label className="ed-step-picker">
        Jump to step
        <select
          value={index}
          onChange={(e) => onChange(Number(e.target.value))}
        >
          {steps.map((step, i) => (
            <option key={step.title} value={i}>
              {i + 1}. {step.title}
            </option>
          ))}
        </select>
      </label>
      <div aria-live="polite" aria-atomic="true">
        <h2 tabIndex={-1} ref={heading}>
          <span>
            Step {index + 1} of {steps.length}
          </span>
          <span id={`${prefix}-title`}>{steps[index].title}</span>
        </h2>
        <div id={`${prefix}-detail`}>{steps[index].detail}</div>
      </div>
      <div className="actions">
        <button
          type="button"
          disabled={index === 0}
          onClick={() => advance(index - 1)}
        >
          Back
        </button>
        <button
          type="button"
          className="ed-step-next"
          disabled={index === steps.length - 1}
          onClick={() => advance(index + 1)}
        >
          Next
        </button>
        <button type="button" onClick={() => onChange(0)}>
          Reset
        </button>
      </div>
    </section>
  );
}
