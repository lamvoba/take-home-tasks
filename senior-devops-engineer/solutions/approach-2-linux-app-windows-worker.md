# Approach 2: one Linux app, with a Windows server behind it

**Status: not chosen.** The developer picked [approach 1](./approach-1-two-hosts.md) on 2026-12-30; the comparison is in [`PROPOSAL.md`](../PROPOSAL.md#2-both-approaches-and-the-decision). This file stays as the record of the alternative.

**Idea:** all API traffic goes to one Linux container. When a request needs Windows, the container asks a small Windows service (the "worker") and returns its answer. Clients never see the Windows server.

**Verdict:** it works, and I ran it. Choose it when clients must keep one address and still get Documents and Printers after the move to Linux. It costs one extra network call and a Windows server to run. For the take-home alone it is slightly more than was asked, but with the worker address unset, the container behaves exactly as the brief wants.

```
client ──> Linux container ── Items, Customers, Stats, /healthz, /api/_config
                 │
                 └─ /api/documents/*, /api/printers ──> Windows worker (GDI+, spooler)
```

## What really needs Windows

| Need | Needs a Windows server? | What changes if it is done on Linux |
|---|---|---|
| Document preview (demo code) | No. It is one line of text in a PNG. | SkiaSharp draws it, but the font and image bytes differ. The image must include a font: without one the preview is blank and **no error is raised**. |
| Document rendering (real product) | For now, probably | The code says the real version uses combit List & Label. Its [cross-platform edition](https://www.combit.com/list-label-cross-platform/) runs on Linux but has no designer yet, needs templates converted, and is expected to be feature complete in Q4 2027. |
| Printer list | **Yes** | The answer *is* the list of printers on that Windows machine. A Linux container would list its own printers, normally none. |
| Print jobs | Not current behaviour | Today the API only lists printers. See "Adding print jobs". |

So only the printer list strictly needs a Windows server. Since that server is needed anyway, Documents should stay there too: same output and no rewrite.

## How the container reaches Windows

| Option | Result |
|---|---|
| **Small HTTP service hosting the existing modules** | **Chosen.** The module code and responses stay the same. |
| IPP (Internet Printing Protocol) | Useful for sending a job to a known printer, but it doesn't cover documents. "List all printers" is a [CUPS extension](https://www.cups.org/doc/spec-ipp.html), so I would not rely on Windows answering it. |
| CUPS with SMB | Needs a print system, Windows credentials and printer setup inside the container. Doesn't cover documents. |
| LPR/LPD | Ruled out: [deprecated by Microsoft, with removal approaching](https://learn.microsoft.com/en-us/windows/whats-new/deprecated-features). |

## Code changes

About **73 lines added and 45 removed in 12 files**, measured on the working prototype.

| Where | Change |
|---|---|
| `Rest.Server` | Target `net8.0`. Drop the `Modules.Windows` reference. `StatsModule` moves here. The catalog keeps Items, Customers and Stats. |
| `Rest.Host` | Target `net8.0`. Remove the Registry and EventLog packages, add `Yarp.ReverseProxy` 2.3.0 (Microsoft's proxy library). Read config from `ConnectionStrings:Wawi`. |
| `Windows.Worker` (new, 2 files) | `net8.0-windows`. A 9-line `Program.cs` that maps `/healthz`, Documents and Printers. |
| `Modules.Windows` | Only loses `StatsModule`. |
| `CompositionTests` | Target `net8.0`. Expect three modules in the catalog. |
| `E2ETests` | On Windows, the fixture also starts the worker. The tests themselves don't change. |

The core of it, in the host:

```csharp
// Without a Windows worker the routes that need one are not served (404).
if (app.Configuration["WindowsWorker:BaseUrl"] is { Length: > 0 } workerUrl)
{
    var limits = new ForwarderRequestConfig { ActivityTimeout = TimeSpan.FromSeconds(5) };
    app.MapForwarder("/api/documents/{**rest}", workerUrl, limits);
    app.MapForwarder("/api/printers/{**rest}", workerUrl, limits);
}
```

## Configuration and logging

- **Container:** `ConnectionStrings__Wawi` and `WindowsWorker__BaseUrl` as environment variables. A missing connection string still stops startup with a clear message.
- **Worker:** needs no connection string; neither module uses one.
- **Existing Windows installs:** the host also runs on Windows, but no longer reads the registry. Copy the value once during the upgrade, as administrator:
  ```powershell
  [Environment]::SetEnvironmentVariable('ConnectionStrings__Wawi', (Get-ItemProperty HKLM:\SOFTWARE\JTL\Wawi).ConnectionString, 'Machine')
  ```
  Restart the service afterwards. Skipping this step means the new version won't start.
- **Logging:** the explicit Event Log call goes away; ASP.NET Core already logs startup to the console. On Windows it also logs to the Event Log by default.

## When the Windows server has a problem

| Situation | Client sees |
|---|---|
| Worker down, connection refused | 502 at once |
| Worker unreachable or hanging | 504 after 5 seconds |
| Worker returns an error | The same error, passed through |
| Items, Customers, Stats, `/healthz` | Not affected |

`/healthz` must describe the container only. If it checked the worker, a Windows outage would make the platform restart healthy containers. Monitor the worker through its own `/healthz`.

Five seconds suits this demo. Real reports may need longer.

## Security

The current API has no login, and neither does the worker, so **network access is the only protection**:

- Allow only the container host through the worker's firewall. Never expose the worker publicly.
- Use HTTPS if the two are not on the same trusted network.
- Before real customer documents or print jobs go through it, add authentication between the two (a shared key or client certificate).

## Operations

- **Service account:** Windows returns local printers plus [connections made by that user](https://learn.microsoft.com/en-us/windows/win32/printdocs/enumprinters). A worker under a different account may return a different list. Compare the lists before switching over.
- **Microsoft's support limit:** `System.Drawing.Printing` is [not supported in a Windows service or ASP.NET app](https://learn.microsoft.com/en-us/dotnet/api/system.drawing.printing?view=windowsdesktop-8.0). The current host already has this problem; this approach keeps it.
- **Where the worker runs:** a normal Windows server is simplest. [Server Core and Nano container images have no printing role](https://learn.microsoft.com/en-us/virtualization/windowscontainers/deploy-containers/print-spooler).
- **Deploy:** worker first, then the container with its address.
- **Roll back:** return to the previous image tag. To switch off only the Windows features, unset `WindowsWorker__BaseUrl` and restart; those routes then return 404. Keep the old registry value until the old version is retired.
- **Cost:** Windows licensing, patching and monitoring remain. One worker is a single point of failure for Documents and Printers. A second one must have the same printers.

## Adding print jobs (not part of this work)

Add a `POST` route to the worker; the proxy already forwards it. Three things must be solved first:

1. Authentication, because printing has a real-world effect.
2. Duplicates: a 504 does not mean nothing was printed, so jobs need an ID and no blind retries.
3. A supported printing method, given Microsoft's limit above.

## Fit with the brief

| Requirement | Fit |
|---|---|
| Shared library free of Windows; Stats kept | Yes |
| Documents and Printers not in the Linux build | Yes. Their code and packages are not in the image. |
| Both return 404 on Linux (D10) | Yes with no worker address. **No once it is set:** they then work, which is the purpose of this approach. |
| No `#if`, no stubs | Yes. The routes are absent or really served. |
| Windows build still works | Yes, but as **two programs** instead of one. An all-in-one install needs both. |
| "A slice, not a redesign" | Borderline. The proxy and worker connection go beyond the required part. |

Out of scope for 2 to 4 hours: print jobs, worker authentication, a second worker, rendering documents on Linux.

## Review against the "least code" rules

**Changed by the review**
- My first version had its own forwarding class with error handling and a test: 156 lines added. YARP does the same in 73, so I replaced it. That adds one dependency, but removes error handling we would have to maintain.
- Dropped rendering documents on Linux: a second implementation with different output, and it doesn't remove the Windows server.
- Dropped a registry fallback in the host: one PowerShell line during the upgrade replaces it.

**Skipped on purpose:** retries, caching, circuit breaker, worker discovery, a worker check in `/healthz`, a Windows service wrapper (the current host has none either).

**Remaining risks:** no authentication on the worker, a printer list that depends on the account, Microsoft's unsupported-in-services warning, and Windows installs that skip the configuration step.

**Found afterwards by the main agent:** the prototype's test setup waits for the app but not for the worker, so tests could fail at random. Fix that first if this approach is ever built.

## What was checked

**By running the prototype** (scratch copy; the project code is unchanged)

| Check | Result |
|---|---|
| Linux, no worker | 2 of 2 composition and 7 of 7 applicable E2E tests pass, including the 404 checks |
| Windows, app and worker | 2 of 2 and 8 of 8 applicable pass, including the printer list compared with Windows |
| App on Linux (WSL), worker on Windows | 8 of 8 applicable E2E tests pass, over real HTTP |
| Worker stopped, refused, hanging | 504, 502, 504 as described above |
| SkiaSharp without fonts | Blank image, no error |
| Registry copy command | Works for a single process; the machine-wide form was not run |

**From documentation or reasoning only:** the IPP, SMB and LPR limits, List & Label status, account differences, and Windows container limits.

**Not checked:** a real container image (this user had no Docker access at the time), two separate machines, HTTPS and firewall rules, a service account, load, Windows Server itself (tests ran on the developer's Windows machine).
