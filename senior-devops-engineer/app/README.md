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

Requires the .NET 8 SDK, version 8.0.428 or a later 8.0.4xx patch, as set in `global.json`.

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

## Pipeline

Two GitHub Actions workflows in `.github/workflows/`, at the repository root:

| | Pull request | Build and publish |
| --- | --- | --- |
| File | `.github/workflows/pull-request.yml` | `.github/workflows/build-and-publish.yml` |
| Trigger | Every pull request, when opened, updated or reopened | Every push to `feature/linux-container`, unless it only changes `ai-journey/`, `helm/` or `solutions/` |
| Must pass | `build-and-test`, `format-check` | `verify`, `docker-build`, then `docker-push` |
| Never blocks | `security-scan`, coverage | `security-scan`, `image-scan` |
| New run while one is active | Cancels the old run | Waits; nothing is cancelled |
| Permissions | `contents: read` | `contents: read`; `docker-push` adds `packages: write`; `image-scan` has only `packages: read` |
| Result | Test and coverage summary | `ghcr.io/<owner>/jtl-demo:<full commit SHA>`, no `latest` |

**The branch is for testing only.** The real setup publishes from `main`: replace
`feature/linux-container` with `main` in `build-and-publish.yml` when the work is merged.

### Why it is written this way

| Choice | Reason |
| --- | --- |
| `paths-ignore` for `ai-journey/`, `helm/` and `solutions/` | These folders are not part of the image. A push is skipped only if all its files are in them; otherwise the whole run starts. |
| `queue: max` | By default only one run can wait: a third push cancels the waiting one, so that commit never gets an image. With `queue: max`, up to 100 runs wait in order. See [GitHub's reference](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax). |
| `NuGetAudit=false` in `build-and-test` | Restore also reports known vulnerabilities, as warnings. With warnings as errors, a newly published advisory would fail the required build. `security-scan` reports them instead. |
| A `grep` in the pull request's `security-scan` | `dotnet list package --vulnerable` exits with 0 even when it finds something, so `continue-on-error` alone would show no warning. |
| `--include-transitive` | Also checks packages that our packages bring in. |
| `continue-on-error` on the whole scan job | A failed download or NuGet outage can't fail the run either. |
| Cache key from the `.csproj` files | The setup action expects a NuGet lock file, which this repository doesn't have. All package versions are fixed in the project files. |
| `Code Coverage` collector | It comes with `Microsoft.NET.Test.Sdk`, so no package is added. |
| `-m` | Builds projects in parallel. This is already the default of `dotnet build`; the flag makes it visible. |
| `docker-push` tags the image | The archive holds `jtl-demo:<SHA>`; only this job adds the registry name. |
| Trivy as a container image | One step without another third-party action. The digest protects against a moved tag, which [happened to Trivy's own actions](https://github.com/advisories/GHSA-69fq-xp46-6x23) in March 2026. |
| `ubuntu-24.04` | A fixed version; `ubuntu-latest` already points to 26.04. |

Actions are pinned to a commit. The latest releases on 2026-12-30:

| Action | Version |
| --- | --- |
| `actions/checkout` | v7.0.1 |
| `actions/setup-dotnet` | v6.1.0 |
| `actions/upload-artifact` | v7.0.2 |
| `actions/download-artifact` | v8.0.2 |
| `docker/setup-buildx-action` | v4.4.1 |
| `docker/build-push-action` | v7.4.0 |
| `docker/login-action` | v4.8.0 |
| `dorny/test-reporter` | v3.3.3 |
| `danielpalme/ReportGenerator-GitHub-Action` | 5.6.5 |

### Known limits

- **Windows modules are compiled but not run.** Both workflows run on Linux, so the three Windows end-to-end tests are skipped. Run them on Windows by hand, or add a Windows job later.
- **The published image is not started by the pipeline.** `verify` tests the Linux host directly, not the container.
- **Coverage misses the Windows modules.** The first run showed 97.3% for `JtlDemo.Rest.Server` and 100% for the Linux host, but only 25% for `JtlDemo.Modules.Windows`, because its tests are skipped on Linux. To measure coverage locally on Linux, install `libxml2`: without it, the collector silently leaves out the host that the end-to-end tests start.
- **The image scan reports 13 high findings today.** All are in Alpine packages of the pinned .NET 8 base image. They don't block the run.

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
