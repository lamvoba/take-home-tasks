# JtlDemo REST service

A small ASP.NET Core service, deliberately coupled to Windows. It is a scaled-down
stand-in for a real service we are moving off Windows and onto Linux containers. Your
task is to slice out the Windows coupling and ship a Linux image; the task
description is in [`../instructions.md`](../instructions.md).

## Projects

| Project | Target | Role |
| --- | --- | --- |
| `JtlDemo.Abstractions` | `net8.0` | The `IApiModule` contract. Uses no Windows API. |
| `JtlDemo.Rest.Server` | `net8.0-windows` | Shared library: the `Items` and `Customers` modules and the composition root `ApiModuleCatalog`. |
| `JtlDemo.Modules.Windows` | `net8.0-windows` | Three modules: `Documents`, `Printers`, `Stats`. |
| `JtlDemo.Rest.Host` | `net8.0-windows` | The runnable host: reads config, composes the catalog, maps routes. |
| `JtlDemo.CompositionTests` | `net8.0-windows` | The standing test gate. |
| `JtlDemo.E2ETests` | `net8.0` | Calls every endpoint of a running host over HTTP and checks the returned data. |

## Where the Windows coupling is

- **The composition root.** `ApiModuleCatalog` constructs every module directly, so
  `JTL.Rest.Server` references the Windows module assembly and is dragged to
  `net8.0-windows`, even though most of it needs nothing from Windows.
- **The host.** `Program.cs` reads its connection profile from the Windows registry
  (`HKLM\SOFTWARE\JTL\Wawi`) and writes startup to the Windows Event Log. Both throw
  on a non-Windows host, so the service cannot start in a Linux container as-is.
- **Two modules that genuinely need Windows.** `DocumentExportModule` renders with
  GDI+ (`System.Drawing`); `PrinterModule` enumerates installed printers.
- **One module that does not.** `StatsModule` ships in the Windows assembly and is
  composed next to the other two, but its code calls no Windows API.

## Endpoints

- `GET /healthz`, `GET /api/_config` (host).
- `GET /api/items`, `GET /api/customers`, `GET /api/stats` (no Windows API).
- `GET /api/documents/{id}/preview`, `GET /api/printers` (Windows-only at runtime).

## Build and test

Requires the .NET 8 SDK.

```sh
dotnet build
dotnet test tests/JtlDemo.CompositionTests   # passes on any OS
dotnet test tests/JtlDemo.E2ETests           # needs a host that can start
```

The solution builds everywhere and the composition tests pass everywhere, because the
Windows APIs are only reached at runtime. Running `JtlDemo.Rest.Host` off Windows, or
calling the two Windows endpoints, is where it breaks. That gap is the task.

### End-to-end tests

The suite builds `JtlDemo.Rest.Host`, starts it on a free port and calls it over HTTP.
**It fails on Linux until the registry and Event Log calls are gone**, and shows the
host's crash output as the reason. On Windows, the original host needs
`HKLM\SOFTWARE\JTL\Wawi\ConnectionString` to be set.

A 200 is not enough to pass; the response must also carry the right data:

| Endpoint | Expected | Runs against |
| --- | --- | --- |
| `/healthz` | exactly `{"status":"ok"}` | both |
| `/api/_config` | exactly `{"configured":true}`, so the connection string is not exposed | both |
| `/api/items`, `/api/customers`, `/api/stats` | exactly the original records and value | both |
| `/api/documents/{id}/preview` | a complete 240x60 PNG that differs per document; 400 for a non-numeric id | Windows |
| `/api/printers` | the printers Windows itself reports | Windows |
| `/api/documents/1/preview`, `/api/printers` | 404, because the modules are left out | Linux |

The host inherits the environment of the test run, so configuration can be passed as
environment variables. To test a host that is already running, such as the container:

```sh
E2E_BASE_URL=http://localhost:8080 dotnet test tests/JtlDemo.E2ETests
```

With `E2E_BASE_URL` the target is assumed to be Linux; set `E2E_TARGET=windows` if it is
not. The printer list is then only checked for its shape.
