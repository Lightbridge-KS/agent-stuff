import { Range, Simulator, useSnapshot } from "@explorable/kit";
import { useState } from "react";
import { queue } from "./model";
import "./queue.css";

function unit(rate: number) {
  return rate === 1 ? "job/min" : "jobs/min";
}

function Comparison({
  arrival,
  service,
}: {
  arrival: number;
  service: number;
}) {
  const samples = [0.5, 0.75, 0.875].map((load) => {
    const rate = service * load;
    // All three examples are strictly below capacity.
    return { rate, jobs: queue(rate, service).jobs ?? 0 };
  });
  const max = Math.max(...samples.map((s) => s.jobs));
  return (
    <section aria-labelledby="comparison">
      <h2 id="comparison">Why the last few jobs matter</h2>
      <p>
        At a service rate of {service} {unit(service)}, compare these three
        arrival rates. Close to capacity, one small increase can more than
        double the mean number of jobs waiting or in service.
      </p>
      <table className="queue-comparison">
        <thead>
          <tr>
            <th scope="col">Arrivals/min</th>
            <th scope="col">Mean jobs in the system</th>
          </tr>
        </thead>
        <tbody>
          {samples.map((s) => (
            <tr key={s.rate} data-current={s.rate === arrival}>
              <th scope="row">
                {s.rate}
                {s.rate === arrival && <small> Current</small>}
              </th>
              <td>
                <div>
                  <svg width="100%" height="12" aria-hidden="true">
                    <rect
                      width={`${(s.jobs / max) * 100}%`}
                      height="12"
                      rx="3"
                    />
                  </svg>
                  <strong>{s.jobs.toFixed(2)}</strong>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

export default function Queue() {
  const [arrival, setArrival] = useState(4);
  const [service, setService] = useState(8);
  const { utilization, jobs } = queue(arrival, service);
  const excess = arrival - service;
  useSnapshot(() => ({ arrival, service, jobs }));
  return (
    <>
      <Simulator
        label="Queue simulator"
        controls={
          <>
            <Range
              id="arrival"
              label="Arrival rate"
              unit={unit(arrival)}
              value={arrival}
              min={0}
              max={20}
              onChange={setArrival}
            />
            <Range
              id="service"
              label="Service rate"
              unit={unit(service)}
              value={service}
              min={1}
              max={20}
              onChange={setService}
            />
          </>
        }
        tone={jobs === null ? "orange" : "teal"}
        interpretation={
          <>
            <strong>{jobs === null ? "Unstable" : "Stable"}</strong>{" "}
            {excess < 0
              ? "Arrivals are below capacity."
              : excess === 0
                ? "Random variation keeps the queue from settling."
                : `Arrivals exceed capacity by ${excess} ${unit(excess)}.`}
          </>
        }
        onReset={() => {
          setArrival(4);
          setService(8);
        }}
      >
        <div>
          <strong className="metric" id="scenario-summary">
            {jobs === null
              ? excess === 0
                ? "At capacity"
                : "Over capacity"
              : jobs.toFixed(2)}
          </strong>
          {jobs === null
            ? "No finite steady-state mean"
            : "Mean jobs in the system"}
        </div>
        <div>
          <strong className="metric" id="offered-load">
            {(utilization * 100).toFixed(0)}%
          </strong>
          Offered load
        </div>
      </Simulator>
      <Comparison arrival={arrival} service={service} />
    </>
  );
}
