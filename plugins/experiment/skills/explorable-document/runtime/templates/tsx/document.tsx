import { Walkthrough } from "@explorable/kit";
import { useState } from "react";

const steps = [
  {
    title: "Author",
    detail:
      "Choose the question. Decide what the reader can change and which results should update.",
  },
  {
    title: "Build",
    detail:
      "Compile the document and test its interactions. Check that the first screen shows both the controls and their effects.",
  },
  {
    title: "Explore",
    detail:
      "Change an input and inspect the result. Reloading the page restores the original inputs.",
  },
  {
    title: "Review",
    detail:
      "If the document supports snapshots, inspect a frozen copy before saving or downloading it. Sharing is optional.",
  },
];

export default function Lifecycle() {
  const [step, setStep] = useState(0);
  return (
    <>
      <h1>From explanation to exploration</h1>
      <p>Follow the four stages in order or jump to a stage.</p>
      <Walkthrough
        label="Document lifecycle"
        id="step"
        steps={steps}
        index={step}
        onChange={setStep}
      />
    </>
  );
}
