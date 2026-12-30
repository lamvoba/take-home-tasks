# Current state

**This is the starting point, kept as a record. For the result, see [`README.md`](./README.md).**

Reviewed 2026-12-30 at commit `6d860d3`, by reading all source and running it on Linux.
Compares the code with [`instructions.md`](./instructions.md) and
[`app/README.md`](./app/README.md).

## Summary

**The task has not been started: the code is the unmodified starter.** It builds and
passes its tests on Linux, but the service crashes at startup there. There is no
Dockerfile, pipeline, Helm chart, runbook or `ai-journey/` folder yet.

The coupling is small. With the registry and Event Log calls removed in a throwaway
copy, the host started on Linux and all the endpoints we need to keep returned 200.

## How it fits together today

```text
JtlDemo.Rest.Host          net8.0-windows   registry + Event Log
 └─ JtlDemo.Rest.Server    net8.0-windows   Items, Customers, ApiModuleCatalog
     ├─ JtlDemo.Abstractions      net8.0            IApiModule
     └─ JtlDemo.Modules.Windows   net8.0-windows    Stats, Documents, Printers
         └─ JtlDemo.Abstractions

JtlDemo.CompositionTests   net8.0-windows   references Rest.Server + Modules.Windows
```

The reference from `Rest.Server` to `Modules.Windows` is what forces the shared library,
and everything above it, onto `net8.0-windows`.

## Where the Windows coupling is

| Location | Coupling | Real or accidental |
| --- | --- | --- |
| `Rest.Host/Program.cs:10-12` | Connection string read from `HKLM\SOFTWARE\JTL\Wawi` | Accidental: it is only configuration |
| `Rest.Host/Program.cs:15` | Startup message written to the Event Log | Accidental: it is only logging |
| `Rest.Server/ApiModuleCatalog.cs:11-18` | Constructs the Windows modules directly | Accidental: a composition choice |
| `Modules.Windows/StatsModule.cs` | None; it only lives in the Windows assembly | Accidental: wrong project |
| `Modules.Windows/DocumentExportModule.cs` | GDI+ through `System.Drawing` | **Real** |
| `Modules.Windows/PrinterModule.cs` | Installed printers through `System.Drawing.Printing` | **Real** |

`Items`, `Customers` and `Abstractions` use no Windows API.

## What happens on Linux

Tested with .NET SDK 8.0.428 on copies of the source.

| Check | Result |
| --- | --- |
| `dotnet build` | Succeeds, 0 errors |
| `dotnet test` | 2 of 2 pass |
| Start the host, unmodified | Crashes: `NullReferenceException` at `Program.cs:10` |
| Start with only the registry read removed | Crashes: `PlatformNotSupportedException` from `EventLog.WriteEntry` |
| Start with both removed | Starts and listens |

Endpoints with both calls removed:

| Endpoint | Status | Needed in the Linux image |
| --- | --- | --- |
| `/healthz`, `/api/_config` | 200 | Yes |
| `/api/items`, `/api/customers`, `/api/stats` | 200 | Yes |
| `/api/documents/1/preview` | 500 | No |
| `/api/printers` | 500 | No |

This matches the module table in `instructions.md`.

**Not tested:** anything on Windows, and anything in a container.

## Progress against the instructions

| Requirement | Status |
| --- | --- |
| Shared library free of Windows references | Not started |
| Registry configuration and Event Log removed | Not started |
| `Stats` kept in the Linux build | Not started (still in the Windows assembly) |
| `Documents` and `Printers` separate, still working on Windows | Not started (separate assembly, but wired into the shared catalog) |
| Linux container with a working health check | Not started (`/healthz` exists; no Dockerfile or `.dockerignore`) |
| Bonus: GitHub Actions **or** Helm chart | Not started |
| Solution README, runbook, reflection | Not started (`app/README.md` describes the starter only) |
| `ai-journey/` folder (required, heavily weighted) | Not started |

## Findings that affect the work

1. **.NET 8 is out of support.** Support ended on 2026-11-10; the last release is 8.0.34.
   The task specifies .NET 8, but a pinned .NET 8 base image will get no more security
   fixes. .NET 10 is the current LTS, supported until 2028-11-14.
2. **Passing tests do not show that the service runs.** They check module names and one
   constant. Nothing starts the host or calls an endpoint, so they pass while it crashes.
3. **One existing test conflicts with the split.**
   `Catalog_composes_the_expected_modules` expects all five modules from the shared
   catalog. Once `Rest.Server` is Windows-free, that check has to move to the Windows
   composition, with a separate check for the three Linux modules.
4. **Moving `Stats` affects the tests too.** `StatsModule` is in the
   `JtlDemo.Modules.Windows` namespace, which the tests import.
5. **The host must be separated as well.** A `net8.0` host cannot reference the
   `net8.0-windows` module assembly, and the instructions discourage `#if` guards.
6. **`/healthz` is static.** It always returns `ok`, which suits a liveness check but says
   nothing about whether dependencies are ready.
7. **The connection string is only checked for presence.** Nothing connects to a database;
   `/api/_config` reports whether a value is set and does not expose it.

Minor points:

- `app/README.md:21` says `JTL.Rest.Server`; the project is `JtlDemo.Rest.Server`.
- On Linux the crash is a bare `NullReferenceException`, not the "Missing HKLM…" message
  in the code.
- `xunit` 2.9.2 is marked legacy on NuGet in favour of `xunit.v3`. No packages have known
  vulnerabilities.
- There is no `global.json`, so the SDK version is not pinned.

## Decisions to make

| Decision | Suggestion |
| --- | --- |
| Stay on .NET 8 or move to .NET 10 | Stay on .NET 8 as the task specifies, and document the upgrade as the first production step. Ask the contact if unsure. |
| How to keep the Windows build | Two thin hosts: a `net8.0` one for Linux, and a `net8.0-windows` one that adds `Documents` and `Printers`. |
| Configuration on Windows | Use standard .NET configuration (environment variables) in both hosts. Existing installs would need their registry value migrated; mention this in the README. |
| Which bonus | GitHub Actions: a Windows job can also cover the Windows build, which cannot be run on Linux. |

## Suggested order of work

1. Move `Stats` into `Rest.Server`, remove the reference to `Modules.Windows`, and target
   `net8.0`.
2. Split the hosts; replace the registry with .NET configuration and the Event Log with
   `ILogger` to the console.
3. Split the composition tests, and add one that starts the Linux host and calls its
   endpoints.
4. Add the Dockerfile: multi-stage, pinned, non-root, with a health check.
5. Add the bonus, then the README, runbook and reflection.

Record the `ai-journey/` material during each step rather than at the end.
