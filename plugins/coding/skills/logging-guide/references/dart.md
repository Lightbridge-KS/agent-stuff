# Dart / Flutter logging (pinned)

Only the pinned choices. For everything else, standard knowledge and the current library
docs apply. Rule numbers refer to `../SKILL.md`.

Checked on 2026-12-07 with Dart 3.8 and `package:logging` 1.3. `Error.throwWithStackTrace`
needs Dart 2.16 or later. The Flutter client section was not run.

## Library and root configuration

- **Library:** `package:logging`. Each file holds a named logger:
  `final _log = Logger('orders.repository');`
- **One listener, in `main()`,** decides the level and the sink. A package never listens
  and never sets a level.
- No `print()` in maintained code. Keep the `avoid_print` lint on.

```dart
void configureLogging({
  required Level level,
  required Map<String, Object?> base, // service, env, version
  required void Function(Map<String, Object?>) sink,
}) {
  Logger.root.level = level;
  Logger.root.onRecord.listen((r) => sink({...base, ...toEvent(r)}));
}

Map<String, Object?> toEvent(LogRecord r) {
  final fields = r.object is Map ? (r.object as Map).cast<String, Object?>() : null;
  return {
    'ts': r.time.toUtc().toIso8601String(),
    'level': r.level.name,
    'logger': r.loggerName,
    ...?(r.zone?[#logContext] as Map<String, Object?>?),
    ...fields ?? {'event': 'log.message', 'message': r.message},
    if (r.error != null) 'error': r.error.toString(),
    if (r.stackTrace != null) 'stack': r.stackTrace.toString(),
  };
}
```

Level map for the policy of rule 6:

| Policy | `package:logging` |
|---|---|
| DEBUG | `FINE` |
| INFO | `INFO` |
| WARN | `WARNING` |
| ERROR | `SEVERE` |
| FATAL | `SEVERE`, then exit. There is no fatal level |

Do not use `SHOUT` (it means loud debugging), `CONFIG`, `FINER`, or `FINEST`.

## Event call

The package has a message, not fields. Pass a `Map`; the record keeps it in
`LogRecord.object`, and `toEvent` reads it.

```dart
_log.info({'event': 'order.placed', 'order_id': orderId, 'total_cents': total});
```

- Never an interpolated string: `'Order $orderId placed'`.
- For a record that is costly to build, pass a closure. It runs only when the level is on:
  `_log.fine(() => {'event': 'cache.dump', 'keys': cache.keys.length});`

## Context binding

`LogRecord.zone` carries the zone of the caller. Bind with a zone value, and let `toEvent`
merge it:

```dart
runZoned(() => handle(request), zoneValues: {#logContext: {'request_id': id}});
```

In a Flutter client, UI callbacks do not run inside a request zone. Session context (app
version, session ID, a pseudonymous user ID) lives in the root sink and is set in one
place, at sign-in and sign-out.

## Error once

```dart
try {
  return await api.fetchOrder(id);
} on ApiException catch (e, st) {
  Error.throwWithStackTrace(OrderUnavailable(id, cause: e), st);   // wrap; no log call
}
```

- To pass an error on unchanged, use `rethrow`.
- The handling boundary logs once, with the error and the stack trace as arguments:
  `_log.severe({'event': 'order.fetch_failed', 'order_id': id}, e, st);`
- In a Flutter client, the handler is the place that turns the failure into UI state. The
  repository below it does not log.

## Third-party loggers

- Packages that use `package:logging` reach the root listener. To set a level by name,
  set `hierarchicalLoggingEnabled = true`, then `Logger('some_pkg').level = Level.WARNING`.
- HTTP log interceptors (for example Dio's `LogInterceptor`) print headers and bodies,
  tokens included. Add them in debug builds only (`kDebugMode`).

## CLI

For a command-line Dart program, the sink writes to stderr; stdout carries only the
product. Same events, different renderer: an explicit setting wins, else the terminal
decides.

```dart
// A sink never throws (rule 10). Plain jsonEncode throws on a DateTime, a Duration, or an
// enum in a field, and the uncaught error ends the program.
String encode(Map<String, Object?> e) => jsonEncode(e, toEncodable: (o) => o.toString());

final format = Platform.environment['LOG_FORMAT'] ?? (stderr.hasTerminal ? 'console' : 'json');
final sink = format == 'console'
    ? (Map<String, Object?> e) => stderr.writeln('${e['level']} ${e['event']} ${encode(e)}')
    : (Map<String, Object?> e) => stderr.writeln(encode(e));
```

Default level `WARNING`; `-v` `INFO`; `-vv` `FINE`.

## Client (Flutter)

The rules hold; the sink changes. There is no stdout and no collector.

- The renderer switch of rule 9 is the build mode here (`kDebugMode`), chosen once in
  `main()`. Emit sites never test it.
- **Debug build:** the sink writes to `dart:developer` `log()`.
- **Release build:** the sink sends `SEVERE` records, plus chosen key events, to **one**
  backend endpoint. Use a bounded queue, send in batches, drop the oldest on overflow, and
  never block the UI (rule 10). Encode with a `toEncodable` fallback, as in the CLI
  section: a sink never throws.
- `FlutterError.onError` and `PlatformDispatcher.instance.onError` are the top-level
  boundary. Set both in `main()`; each logs once.
- Never log a token, form input, or free text that a user typed.
- A web build has no `dart:io`. The sink must not import it; use a conditional import.
- The backend treats client records as untrusted input: a size limit, and their own
  `client.*` event names.
