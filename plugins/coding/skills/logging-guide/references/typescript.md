# TypeScript logging (pinned)

Only the pinned choices. For everything else, standard knowledge and the current library
docs apply. Rule numbers refer to `../SKILL.md`.

Checked on 2026-12-07 with Node 26, pino 10.4, pino-pretty 13.2, and TypeScript 7.0. The
framework option names under *Third-party loggers* were not run.

## Library and root configuration

- **Library:** `pino`, on the server and in the browser.
- One module creates the root logger. The entry point imports it; other modules import
  that instance. No other module calls `pino()`.
- A package written for reuse takes a logger parameter with a small interface
  (`debug`, `info`, `warn`, `error`) and defaults to a no-op. It does not depend on `pino`.
- `pino-pretty` is a `devDependency` and the readable renderer. Production output is JSON
  lines.

```ts
// logger.ts — the composition root for logging
import { AsyncLocalStorage } from "node:async_hooks";
import pino from "pino";

export const logContext = new AsyncLocalStorage<Record<string, unknown>>();

const stream = process.stdout;   // process.stderr for a CLI
// Same events, different renderer: an explicit setting wins, else the terminal decides.
const format = process.env.LOG_FORMAT ?? (stream.isTTY ? "console" : "json");

const options: pino.LoggerOptions = {
  level: process.env.LOG_LEVEL ?? "info",
  messageKey: "event",
  timestamp: () => `,"ts":"${new Date().toISOString()}"`,
  formatters: { level: (label) => ({ level: label }) },
  base: { service: "orders", env: process.env.APP_ENV, version: process.env.APP_VERSION },
  mixin: () => ({ ...logContext.getStore() }),   // a copy: pino merges fields into it
  redact: { paths: ["*.password", "*.token", "req.headers.authorization"], remove: true },
};

export const log =
  format === "console"
    ? pino({
        ...options,
        transport: {
          target: "pino-pretty",
          options: { destination: stream.fd, messageKey: "event", timestampKey: "ts" },
        },
      })
    : pino(options, pino.destination(stream.fd));
```

- A production image has no `pino-pretty`. A container started with a TTY then fails at
  start-up unless the deployment sets `LOG_FORMAT=json`. Set it.
- `mixin` must return a **new** object. pino merges each record's fields into the object
  that `mixin` returns; when that object is the store itself, the fields of one record
  leak into every later record of the request.
- `redact` is the safety net of rule 7, not the control.

## Event call

```ts
log.info({ orderId, totalCents }, "order.placed");   // fields first, constant event second
```

- Never a template literal as the event.
- `log.info("order.placed", { orderId })` is wrong: the object becomes a format argument
  and its fields are not merged.
- Biome `suspicious/noConsole` bans `console.*` in maintained code. Turn it on.

## Context binding

`AsyncLocalStorage` plus the `mixin` above is the one mechanism. At the inbound edge:
`logContext.run({ requestId, route }, next)`. Do not pass child loggers through function
signatures to carry context.

Trap: a queue consumer, a timer, or an event handler registered at start-up runs outside
any `run`. Each one opens its own `logContext.run` per message.

## Error once

```ts
try {
  return await repo.get(orderId);
} catch (err) {
  throw new OrderUnavailable(orderId, { cause: err });   // wrap with context; no log call
}
```

The handling boundary logs once: `log.error({ err, orderId }, "order.fetch_failed")`. The
key must be `err`: it selects pino's error serializer (type, message, stack). `err` is
`unknown` in a `catch`; narrow it before reading a property. `uncaughtException` and
`unhandledRejection` have one handler, in the entry point: `log.fatal`, then exit.

## Third-party loggers

Node has no shared logger registry; each dependency logs its own way.

- Give the framework the root logger (Fastify's logger option; `pino-http` for Express).
  Turn off its automatic per-request lines when you emit your own request event
  (`disableRequestLogging` in Fastify; `autoLogging: false` in `pino-http`).
- ORM query logging (Prisma `log`, TypeORM `logging`) stays off in production. It prints
  statements, and sometimes their parameters.

## CLI

Set `stream` to `process.stderr` in the root above; stdout carries only the product. The
root reads its level when the module loads, before the flags are parsed. So parse the
flags, then set `log.level`: `warn` with no flag, `info` for `-v`, `debug` for `-vv`.

## Client (browser)

The rules hold; the sink changes. There is no stdout and no collector.

```ts
export const log = pino({
  browser: { asObject: true, transmit: { level: "info", send: sendToBackend } },
});
```

- Console in development. `sendToBackend` posts `error` and above, plus an allow-list of
  key event names, to **one** backend endpoint, and drops the rest. `transmit.level` is
  the floor for `send`: at `"error"`, a key event logged at `info` never reaches it.
- Batch the posts, use `navigator.sendBeacon` on page hide, and drop on failure (rule 10).
- No `AsyncLocalStorage` in a browser. Bind session context once at start-up with
  `log.child({ sessionId })`.
- `window.onerror` and `unhandledrejection` are the top-level boundary: log once there.
- Never log a token, a form value, or a URL with its query string.
- The backend treats client records as untrusted input: a size limit, and their own
  `client.*` event names.
