# Approach 1: two hosts, routed by API path

**Status: chosen** by the developer on 2026-12-30. The plan and task list are in [`PROPOSAL.md`](../PROPOSAL.md), which takes precedence where the two differ. It has since been built in `app/`. Before that, a prototype was built and tested in a scratch copy; what that proved is listed under [Evidence](#evidence).

## Verdict

Choose this when Documents and Printers can stay on a Windows server and clients should keep one URL. It cuts the coupling with little code (13 files, +81/-48 lines), adds no package, and leaves the Windows app complete, so rollback is a routing change. The price is running a Windows server, a container and a router. It is the wrong choice if the goal is to stop running this API on Windows.

## Shape

```text
                      +-> Linux container: JtlDemo.Rest.Host.Linux
client -> router -----|     Items, Customers, Stats
                      +-> Windows server:  JtlDemo.Rest.Host
                            all five modules, as today
```

**The Windows host keeps all five modules.** The router only sends it what Linux does not serve. This costs no extra code, keeps Windows-only installs working without a router, and makes "send everything to Windows" a valid rollback.

**The Windows host also keeps its name.** If `JtlDemo.Rest.Host` became the Linux host, a Windows deployment that still uses that name would silently lose Documents and Printers.

## Code changes

| Where | Change |
| --- | --- |
| `Rest.Server` | Target `net8.0`. Drop the `Modules.Windows` reference. `StatsModule` moves in. `ApiModuleCatalog` returns Items, Customers and Stats. |
| `Rest.Server/RestHost.cs` (new) | Startup shared by both hosts: configuration, `/healthz`, `/api/_config`, module mapping. |
| `Modules.Windows/WindowsModuleCatalog.cs` (new) | Returns Documents and Printers. |
| `Rest.Host` | Stays `net8.0-windows`. Drops the Registry and EventLog packages, references `Modules.Windows`. |
| `Rest.Host.Linux` (new) | `net8.0`, references only `Rest.Server`. |
| `CompositionTests` | One expression changes: it joins both catalogs. It still checks all five modules. |
| `E2ETests` | Starts the host that matches the OS, and passes it a test connection string. No assertion changes. |
| `JtlDemo.sln` | Adds the new host. |

Both `Program.cs` files become one statement:

```csharp
// Windows
RestHost.Run(args, [.. ApiModuleCatalog.BuildApiModules(), .. WindowsModuleCatalog.BuildApiModules()]);
// Linux
RestHost.Run(args, ApiModuleCatalog.BuildApiModules());
```

There is no `#if` and no stub. The compiler enforces the split: a `net8.0` project cannot reference `Modules.Windows` (error `NU1201`).

Not in the line count: the `Dockerfile`, the router configuration, and the project table in `app/README.md`.

## Configuration and logging

**Connection string.** Both hosts read `ConnectionStrings:Wawi` from standard .NET configuration, normally the environment variable `ConnectionStrings__Wawi`. If it is missing, the host stops at startup and names the setting, as the registry version did.

**Existing Windows installs need one step before the upgrade.** The new version no longer reads the registry. Run as administrator, then restart whatever runs the app:

```powershell
$v = (Get-ItemProperty HKLM:\SOFTWARE\JTL\Wawi).ConnectionString
[Environment]::SetEnvironmentVariable('ConnectionStrings__Wawi', $v, 'Machine')
```

Leave the registry value in place, because the old version needs it for rollback. Any local user can read a machine-wide variable. If that matters, set it only for the app's service or IIS app pool; the repository does not say which one is used.

**Logging.** The explicit Event Log call goes. ASP.NET Core already logs startup to the console. On Windows it also sends warnings and errors to the Event Log by default. I would keep that default: it needs no code, and a background app has no visible console. The old "host starting" entry does disappear.

## Routing

Use the reverse proxy or ingress you already run. A proxy written in C# would add a package and code to maintain for something that is only configuration. This nginx version was tested:

```nginx
location ~* ^/(healthz|api/(_config|items|customers|stats))/?$ {
    proxy_pass http://linux-host:8080;
}
location / {
    proxy_pass http://windows-host:8080;
    proxy_connect_timeout 3s;
}
```

It lists what Linux serves and sends **everything else to Windows**. A route nobody listed therefore still works, and each migrated module is one more name in the list. `~*` matters because ASP.NET Core ignores case in paths and nginx normally does not.

| Situation | What the client sees |
| --- | --- |
| Windows down | Items, Customers and Stats work. Documents, Printers and unknown paths give 504 after 3 s, or 502 if the connection is refused. The body is nginx's HTML, not JSON. |
| Linux down | Items, Customers and Stats give 502. Documents and Printers work. |
| Linux host called directly, no router | Documents and Printers give 404, as decided in D10. |

**`/healthz` describes one host, not the system.** Container probes should call the Linux host directly and never depend on Windows; otherwise a Windows outage restarts healthy containers. Through the router, `/healthz` and `/api/_config` describe Linux only. Monitor Windows separately, with `/healthz` on that server plus `/api/printers` through the router.

## Running it

- **Deploy:** migrate the setting and update Windows, start the container, test it directly, then switch the router.
- **Roll back:** send all paths to Windows and reload the router. To undo the Windows update as well, reinstall the old version, which still finds its registry value.
- **Security:** the API has no authentication. Allow only the router through the Windows firewall, and use HTTPS on that link unless the network is trusted. The connection string now has to be stored and rotated in two places.
- **Version differences:** in the real ERP both hosts would presumably share a database, so schema changes must work with both versions during a rollout.
- **Router start:** nginx refuses to start if the Windows server's name does not resolve, which would take the Linux routes down too. Use a fixed IP or a dependable internal name.
- **Cost:** one Windows server to license and patch, two deployments, and a router that everything depends on.

## Fit with the task

| Item | In the task? |
| --- | --- |
| Linux host with Items, Customers, Stats; registry and Event Log calls gone | Required, covered |
| Windows build still serves Documents and Printers | Required, covered |
| No `#if` or stubs, shared library free of Windows | Evaluated, covered |
| Linux image with a health check | Required, still to do |
| Router | **Not required.** It does answer the reflection question on serving Windows-only features in a cloud world. |

In the 2 to 4 hours I would build the split and the image, and describe the router in the README. TLS, high availability, a Windows installer and the Kubernetes version of the routing are out of scope.

## Evidence

**Run on the prototype:**

| Check | Result |
| --- | --- |
| Full build on Linux | 0 errors |
| Linux: composition / end-to-end tests | 2 of 2 / 7 of 7 applicable |
| Windows: composition / end-to-end tests, with the new configuration | 2 of 2 / 8 of 8 applicable |
| End-to-end tests through nginx, with the Linux host on Linux and the Windows host on Windows | 8 of 8 applicable |
| The same tests after rolling back to "everything to Windows" | 8 of 8 applicable |
| Either host stopped; direct 404s; mixed-case paths; missing connection string; unresolvable name | As described above |
| Published Linux host | 180 KB, no Windows-specific DLL |

**Checked later the same day:** the container image builds, passes 7 of 7 applicable end-to-end tests and reports its health correctly; see [`PROPOSAL.md`](../PROPOSAL.md#9-evidence).

**Reasoned, not run:** the PowerShell migration, IIS or Windows service hosting, firewall and HTTPS setup, and Kubernetes. All processes ran on one machine, so nothing here measures a real network.

## Review

Checked against the "lazy senior developer" rules.

**Cut or changed**
- Proxy in C#: replaced by router configuration.
- Combined health check for both hosts: cut, because it would tie Linux to Windows.
- Registry fallback in the Windows host: cut. The task says registry configuration has to go; two commands migrate it.
- Custom logging setup: cut in favour of the framework default.
- Windows host with only two modules: rejected. It is no smaller and loses the easy rollback.

**Kept after questioning**
- `RestHost`: 28 lines, but two hosts use it and the configuration check exists once.
- `WindowsModuleCatalog`: 13 lines, so the provided test checks the real Windows list instead of one written in the test.

**Skipped:** automatic failover to Windows when Linux is down, JSON error bodies from the router, and new tests. The existing suites cover both hosts and the routing.

**Remaining risks**
1. A Windows install upgraded without the migration step will not start.
2. The router's list and the Linux catalog must match. A missing name still works through Windows, so it can go unnoticed; a wrongly added one gives 404.
3. The unauthenticated Windows API is exposed if the firewall rule is forgotten.

## Decisions

[`PROPOSAL.md`](../PROPOSAL.md) uses both suggestions made here:

1. The router is only described, not built.
2. Windows keeps ASP.NET Core's default Event Log logging. Removing it takes one line.
