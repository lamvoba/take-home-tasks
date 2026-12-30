# JtlDemo REST service

A small ASP.NET Core service that runs on Linux and on Windows. It is a scaled-down
stand-in for a real service that is moving off Windows and onto Linux containers. The task
is described in [`../instructions.md`](../instructions.md), the solution in
[`../README.md`](../README.md), and operation in [`../RUNBOOK.md`](../RUNBOOK.md).

## Projects

| Project | Target | Role |
| --- | --- | --- |
| `JtlDemo.Abstractions` | `net8.0` | The `IApiModule` contract. |
| `JtlDemo.Rest.Server` | `net8.0` | Shared library: the `Items`, `Customers` and `Stats` modules, their list in `ApiModuleCatalog`, and the startup code in `RestHost`. |
| `JtlDemo.Modules.Windows` | `net8.0-windows` | The `Documents` and `Printers` modules, and their list in `WindowsModuleCatalog`. |
| `JtlDemo.Rest.Host.Linux` | `net8.0` | Linux host: the three shared modules. This is what the container runs. |
| `JtlDemo.Rest.Host` | `net8.0-windows` | Windows host: all five modules. |
| `JtlDemo.CompositionTests` | `net8.0-windows` | Checks that both lists together hold all five modules. |
| `JtlDemo.E2ETests` | `net8.0` | Calls every endpoint of a running host over HTTP and checks the returned data. |

## Where Windows is still needed

Only in `JtlDemo.Modules.Windows`: `DocumentExportModule` draws with GDI+ and
`PrinterModule` lists installed printers. Only the Windows host references that project.
`JtlDemo.Rest.Server` and the Linux host can't: a `net8.0` project that references a
`net8.0-windows` one fails to restore with error `NU1201`.

The original coupling is described in [`../CURRENT_STATE.md`](../CURRENT_STATE.md).

## Endpoints

- `GET /healthz`, `GET /api/_config`, `GET /api/items`, `GET /api/customers` and
  `GET /api/stats` on both hosts.
- `GET /api/documents/{id}/preview` and `GET /api/printers` on the Windows host only. The
  Linux host answers 404.

## Configuration and logging

Both hosts read the connection string from `ConnectionStrings:Wawi` in the standard .NET
configuration, normally the environment variable `ConnectionStrings__Wawi`. If it is
missing, the host stops at startup and names the setting. The registry is no longer read;
the runbook explains [how to move an existing install](../RUNBOOK.md#move-an-existing-windows-install).

Logs go to the console. On Windows, ASP.NET Core also sends warnings and errors to the
Event Log by default.

## Build and test

Requires the .NET 8 SDK.

```sh
dotnet build
dotnet test
```

This works on Linux and on Windows. Both hosts build on either system, but the Windows
modules only run on Windows. To build and run the container, see the
[runbook](../RUNBOOK.md).

### End-to-end tests

The suite starts the host that matches the system, on a free port, and calls it over HTTP.
If `ConnectionStrings__Wawi` isn't set, it passes a test value.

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

## Design notes

The source and configuration carry no comments; the explanations are here.

### Modules

- A module (`IApiModule`) is one unit of API surface and maps its own routes onto the host.
- `DocumentExportModule` draws with GDI+ (`System.Drawing`), which only runs on Windows. The
  real product renders PDFs with combit List & Label.
- `PrinterModule` lists the printers of the machine it runs on, which means nothing inside a
  container.

### Test suite

- The end-to-end tests only use HTTP and compile against none of the service's code, so one
  suite judges both hosts and the image. The build compiles the right host for the system
  first and records the path of its DLL in the test assembly.
- The previews of documents 1 and 2 must differ. The id is the only difference between them,
  so equal images would mean that no text was drawn.
- The PNG check reads the 8-byte signature, the width and height at bytes 16 and 20, and the
  `IEND` marker, which shows that the file is complete.
- An empty printer list is only right if Windows also reports none. That can only be checked
  when the tests started the host themselves, on the same machine.
- Any HTTP response ends the startup wait; the tests judge whether it is the right one. After
  a crash, the fixture waits for the process a second time so that all its output is captured.
- Tests for the other system are reported as skipped, not left out.

### Hosts

- The Windows host keeps its original name and all five modules. A Windows deployment
  therefore loses no routes, and sending all traffic to Windows is a valid rollback.
- `RestHost.Run` holds the startup code for both hosts, so the configuration check and the
  host endpoints exist once.

### Container

- The image is built in two stages, so the SDK isn't in the final image. Both base images
  are pinned by version and digest.
- Alpine keeps the image small and includes `wget` for the health check. The app runs as the
  base image's non-root user, 1654.
- The health check sends `GET`, because `/healthz` answers `HEAD` with 405. It never depends
  on the Windows host; otherwise a Windows outage would make healthy containers look broken.
- There is no separate restore step. The Linux host has no NuGet packages, so there is
  nothing worth caching.
- `.dockerignore` leaves out `bin` and `obj`, so build output from another system can't get
  into the image.
