# C# / .NET logging (pinned)

Only the pinned choices. For everything else, standard knowledge and the current library
docs apply. Rule numbers refer to `../SKILL.md`.

Checked on 2026-12-07 with .NET 10, Serilog 4.4, Serilog.Extensions.Hosting 11.0,
Serilog.Sinks.Console 6.1, and Serilog.Formatting.Compact 3.1. `IExceptionHandler` needs
.NET 8 or later. The ASP.NET Core and EF Core lines were not run.

## Library and root configuration

- Code depends on `Microsoft.Extensions.Logging` only: inject `ILogger<T>`.
- **Serilog is the provider, and it appears in `Program.cs` only.** No `Serilog.Log.*`,
  no `LogContext`, no `using Serilog` in application code.
- A class library references `Microsoft.Extensions.Logging.Abstractions` and nothing more.
- Sinks and levels are configuration (`appsettings.json`), not code. JSON to the console
  is the default. A rolling file sink is valid where the host has no collector (for
  example an on-premises Windows service); it is still set only at the root.

```csharp
// Program.cs
// Same events, different renderer: an explicit setting wins, else the terminal decides.
var format = builder.Configuration["LOG_FORMAT"]
    ?? (Console.IsOutputRedirected ? "json" : "console");

builder.Services.AddSerilog((services, lc) =>
{
    lc.ReadFrom.Configuration(builder.Configuration)   // levels and overrides
      .ReadFrom.Services(services)
      .Enrich.FromLogContext()                         // required: carries BeginScope fields
      .Enrich.WithProperty("Service", serviceName);    // the same for Env and Version
    if (format == "console")
        lc.WriteTo.Console(outputTemplate:
            "[{Timestamp:HH:mm:ss} {Level:u3}] {Message:lj} {Properties:j}{NewLine}{Exception}");
    else
        lc.WriteTo.Console(new CompactJsonFormatter());
});
```

**The event name in C# is the message template.** It is constant (see *Event call*), and
`CompactJsonFormatter` keeps it in `@mt`. Do not use `RenderedCompactJsonFormatter`: it
drops the template and writes the values into `@m`. The keys are Serilog's (`@t`, `@l`,
`@mt`), not the default envelope of SKILL.md (`ts`, `level`, `event`). Rename them at the
collector, or settle it under the envelope decision point. `@l` is absent on an Information
record, so the collector must default it.

`LOG_FORMAT` is one configuration key: an environment variable, or a line in
`appsettings.Development.json` (`"LOG_FORMAT": "console"`). The environment variable wins.
Do not switch the renderer by putting a console sink in `appsettings.json` and another in
an environment override. The `WriteTo` arrays merge by index, so one sink receives both
`outputTemplate` and `formatter`, and the text template wins whichever file set it. A
production override that adds a JSON formatter is then ignored, with no error.

Use a bootstrap logger (`CreateBootstrapLogger()`) so a start-up failure is logged, and
call `Log.CloseAndFlush()` in a `finally` at exit.

## Event call

```csharp
logger.LogInformation("Order {OrderId} placed, total {TotalCents}", orderId, totalCents);
```

- The template is a constant. Never `$"..."`. Set `dotnet_diagnostic.CA2254.severity = error`
  in `.editorconfig`.
- Placeholder names are the field names: PascalCase, one name for one thing.
- `{@Order}` destructures the whole object, which breaks rule 7. Use it only on a type
  written for logging.
- For a cataloged event (L4) or a hot path, use source generation. Do not convert every
  call (`CA1848` stays a suggestion):

```csharp
[LoggerMessage(EventId = 1001, EventName = "order.placed", Level = LogLevel.Information,
    Message = "Order {OrderId} placed, total {TotalCents}")]
static partial void OrderPlaced(ILogger logger, string orderId, long totalCents);
```

## Context binding

`ILogger.BeginScope` with a dictionary is the one mechanism. An anonymous object or a
string does not give separate fields.

```csharp
using (logger.BeginScope(new Dictionary<string, object>
       { ["RequestId"] = requestId, ["Route"] = route }))
{
    await next(context);
}
```

Trap: the scope flows through `await`. A hosted service or a channel consumer has no
request scope: it opens its own scope for each item.

## Error once

```csharp
catch (RepoException ex)
{
    throw new OrderUnavailableException(orderId, ex);   // wrap with context; no log call
}
```

- To pass an error on unchanged, use `throw;`. Never `throw ex;`.
- One `IExceptionHandler` (or one exception middleware) is the handling boundary. It logs
  once: `logger.LogError(ex, "Order {OrderId} fetch failed", orderId)`. The exception is
  the first argument, never a placeholder value.
- An expected outcome (validation, not found) is a result and a `ProblemDetails`, logged at
  Information or Warning. It is not an exception plus `LogError`.

## Third-party loggers

Set these in configuration with `MinimumLevel.Override`:

| Source | Default behaviour | Set |
|---|---|---|
| `Microsoft.AspNetCore` | Several Information lines per request | Warning |
| `Microsoft.EntityFrameworkCore.Database.Command` | Each SQL statement at Information | Warning |
| `System.Net.Http.HttpClient` | Each outbound URL at Information | Warning |

- `app.UseSerilogRequestLogging()` replaces the framework's per-request lines with one
  event. Like every Serilog call (the bootstrap logger, `AddSerilog`, `Log.CloseAndFlush()`),
  it stays in `Program.cs`.
- Never call `EnableSensitiveDataLogging()` outside local development. It writes parameter
  values.

## CLI

A console tool sends every record to stderr:
`WriteTo.Console(standardErrorFromLevel: LogEventLevel.Verbose)`. Its terminal test is
`Console.IsErrorRedirected`. stdout carries only the
product. Default level Warning; `-v` Information; `-vv` Debug.
