# Proposal: split the service into a Linux host and a Windows host

**Date:** 2026-12-30. **Branch:** `feature/linux-container`. **Status:** approach 1 agreed by the developer; tasks 0 to 5 done.

This document is enough to do the work in a fresh session. It holds the decision, the rules, the exact code and an ordered task list. The code in it was built and tested in a scratch copy before it was written down; see [Evidence](#9-evidence).

**Fresh session: read sections 3 to 5, then start at [task 0](#task-0-prepare).**

## Contents

1. [The problem](#1-the-problem)
2. [Both approaches and the decision](#2-both-approaches-and-the-decision)
3. [Rules for the work](#3-rules-for-the-work)
4. [Target design](#4-target-design)
5. [Open decisions](#5-open-decisions)
6. [Task list](#6-task-list)
7. [Risks](#7-risks)
8. [Out of scope](#8-out-of-scope)
9. [Evidence](#9-evidence)

## 1. The problem

The service can't start on Linux. Only four places call Windows APIs, and only two of them need to.

| Place in `app/src` | Uses | Needs Windows? |
| --- | --- | --- |
| `JtlDemo.Rest.Host/Program.cs` | Registry, for the connection string | No, it is only configuration |
| `JtlDemo.Rest.Host/Program.cs` | Event Log, for a startup message | No, it is only logging |
| `JtlDemo.Modules.Windows/DocumentExportModule.cs` | GDI+ drawing | **Yes** |
| `JtlDemo.Modules.Windows/PrinterModule.cs` | Installed printers | **Yes** |

Two structural problems add to this:

- `ApiModuleCatalog` in `Rest.Server` creates the Windows modules directly. That project reference forces the shared library, the host and the composition tests onto `net8.0-windows`.
- `StatsModule` calls no Windows API but sits in the Windows project.

Background: [`CURRENT_STATE.md`](./CURRENT_STATE.md). The brief: [`instructions.md`](./instructions.md).

## 2. Both approaches and the decision

| | 1. Two hosts, routed by path | 2. Linux app, Windows worker behind it |
| --- | --- | --- |
| Full write-up | [approach 1](./solutions/approach-1-two-hosts.md) | [approach 2](./solutions/approach-2-linux-app-windows-worker.md) |
| Idea | A Linux host serves Items, Customers and Stats. The Windows host serves everything. A reverse proxy picks the host by path. | All traffic goes to the Linux app, which forwards Documents and Printers to a small Windows service. |
| Windows side | The current host, still one complete program | Two programs: the app and the worker |
| New package | None | `Yarp.ReverseProxy` |
| Windows server down | Linux routes still work; Windows routes give 502 or 504 | Same |
| Rollback | Route everything to Windows | Return to the previous image |
| Provided composition test | Still checks all five modules | Loses its Documents and Printers checks |

**Decision: approach 1, by the developer** ("i agree with the approach 1").

The agent recommended it for these reasons:

- The brief requires the Windows build to stay functional. Here it stays one complete program.
- The router isn't required, so the split and the image can be delivered first and the routing described.
- It keeps approach 2 possible. The Linux host could later forward to the existing Windows host with about 10 lines and one package.

**When to reconsider approach 2:** clients must reach every endpoint through the Linux app, and no proxy can be placed in front.

**Print jobs:** nothing in the app prints today; `/api/printers` only lists printers. Sending jobs to a Windows spooler would be a new feature in either approach. It would need authentication, protection against printing twice, and a supported printing method.

## 3. Rules for the work

1. **No comments in source code or configuration.** The developer's rule: "no comment in the source code or configuration everything goes out to the document".
   - It covers everything under `app/` and every new file: C#, project files, `Dockerfile`, `.dockerignore`, and any YAML or proxy configuration.
   - It includes `///`, `//`, `/* */`, `<!-- -->` and `#` comments.
   - Explanations go into a Markdown document. [Task 2](#task-2-remove-the-existing-comments) says where.
   - `# Visual Studio Version 17` in `JtlDemo.sln` is part of the file format and stays.
   - The rule replaces any guide that asks for comments, such as a `shortcut:` note.
2. **No `#if` guards and no stubs.** The brief evaluates this.
3. **Write the least code that fully works.** No extra options, layers or packages. Use the code in this document as it is, unless a test shows it is wrong.
4. **Don't change what the end-to-end tests expect.** The endpoints stay as they are.
5. **Keep `main` as the original.** Work on `feature/linux-container`. Commit or push only when the developer asks.
6. **Load the `ai-journey` skill first** and record decisions in the turn they are made. Never edit `ai-journey/log/` by hand.
7. **Keep secrets out.** Never print or commit the real connection string. Use `Server=demo` in examples. Don't change the Windows registry.
8. **Write documents in plain English**, and report what was not checked.

## 4. Target design

```text
                      +-> Linux container: JtlDemo.Rest.Host.Linux (new)
client -> router -----|     Items, Customers, Stats
                      +-> Windows server:  JtlDemo.Rest.Host
                            all five modules, as today

JtlDemo.Rest.Host.Linux    net8.0           -> Rest.Server
JtlDemo.Rest.Host          net8.0-windows   -> Rest.Server, Modules.Windows
JtlDemo.Rest.Server        net8.0           Items, Customers, Stats, shared startup
JtlDemo.Modules.Windows    net8.0-windows   Documents, Printers
JtlDemo.Abstractions       net8.0           IApiModule
```

| Topic | Design | Why |
| --- | --- | --- |
| Windows host | Keeps its name and all five modules | A Windows deployment doesn't lose routes, and "send everything to Windows" is a valid rollback |
| Shared startup | One `RestHost.Run` in `Rest.Server` | The configuration check and host endpoints exist once |
| Enforcing the split | A `net8.0` project can't reference `Modules.Windows` (error `NU1201`) | The compiler guards it, not a convention |
| Configuration | `ConnectionStrings:Wawi`, normally the environment variable `ConnectionStrings__Wawi`. The host stops at startup if it is missing. | Standard .NET, no new package |
| Logging | The Event Log call goes. ASP.NET Core logs to the console. On Windows it also sends warnings and errors to the Event Log by default; that stays. | No code. A background app on Windows has no visible console. |
| Container base | Alpine, pinned by version and digest, runs as the image's non-root user (1654) | Small, and it includes `wget` for the health check |
| Health check | `GET /healthz` with `wget -qO /dev/null` | `/healthz` answers a `HEAD` request with 405, so a `HEAD`-based check would always fail |
| Router | Described in the documents, not built | The brief doesn't ask for it |

**`/healthz` describes one host only.** The Linux health check must not depend on Windows, or a Windows outage would restart healthy containers.

## 5. Open decisions

Ask the developer before the task that needs the answer. None of them blocks tasks 0 to 5.

| # | Question | Suggestion | Needed for |
| --- | --- | --- | --- |
| 1 | Which bonus, if any: GitHub Actions or a Helm chart? The brief allows one. | GitHub Actions: a Windows job can prove the Windows build on every change | Task 6 |
| 2 | Stay on .NET 8? Its support ended on 2026-11-10, so the pinned image gets no more security fixes. | **Decided: stay** (developer, 2026-12-30). The move to .NET 10 is named as the first production step. | Task 5 |
| 3 | The developer's own view on where AI helped, was wrong, or was overridden | Must come from the developer | Task 7 |

## 6. Task list

Do the tasks in order. Only task 6 is optional.

| Task | Result | Depends on |
| --- | --- | --- |
| [0. Prepare](#task-0-prepare) | Session ready, starting point confirmed | - |
| [1. Split the code](#task-1-split-the-code-and-adapt-the-tests) | Two hosts, tests adapted | 0 |
| [2. Remove comments](#task-2-remove-the-existing-comments) | No comments; explanations in `app/README.md` | 1 |
| [3. Test both systems](#task-3-test-on-linux-and-windows) | Linux and Windows results | 2 |
| [4. Build the container](#task-4-build-and-check-the-container) | Image that passes the checks | 3 |
| [5. Write the documents](#task-5-write-the-documents) | README, runbook, reflection | 4 |
| [6. Bonus](#task-6-bonus-github-actions-optional) | Workflow | 4 and open decision 1 |
| [7. Finish](#task-7-ai-journey-and-final-review) | AI journey and final review | 5, 6 |

Unless stated otherwise, run commands from `senior-devops-engineer/app`.

### Task 0: Prepare

1. Load the `ai-journey` skill. From the repository root, run `python3 .claude/skills/ai-journey/scripts/track.py status`; tracking should be on.
2. Run `git status` and `git branch --show-current`. Expect `feature/linux-container`. Uncommitted files in `ai-journey/`, `solutions/` and this proposal are expected.
3. Run `docker version`. It must show a server section.
4. Confirm that the source is still the original: `git diff --stat 6d860d3 -- src tests/JtlDemo.CompositionTests` prints nothing. If it prints something, compare it with task 1 before continuing.

There is no .NET SDK on the Linux side. Use the SDK container shown in task 3. Windows has SDK 8.0.428 in `C:\Program Files\dotnet`.

### Task 1: Split the code and adapt the tests

These changes belong together; the solution doesn't build halfway through.

**1.1 Move `StatsModule`**

```sh
git mv src/JtlDemo.Modules.Windows/StatsModule.cs src/JtlDemo.Rest.Server/StatsModule.cs
```

Change its namespace to `JtlDemo.Rest.Server`.

**1.2 `src/JtlDemo.Rest.Server/JtlDemo.Rest.Server.csproj`**

- Change `net8.0-windows` to `net8.0`.
- Delete the `ProjectReference` to `JtlDemo.Modules.Windows`.

**1.3 `src/JtlDemo.Rest.Server/ApiModuleCatalog.cs`**, complete file:

```csharp
using JtlDemo.Abstractions;

namespace JtlDemo.Rest.Server;

public static class ApiModuleCatalog
{
    public static IReadOnlyList<IApiModule> BuildApiModules() =>
    [
        new ItemsModule(),
        new CustomersModule(),
        new StatsModule(),
    ];
}
```

**1.4 New `src/JtlDemo.Rest.Server/RestHost.cs`**

```csharp
using JtlDemo.Abstractions;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Http;
using Microsoft.Extensions.Configuration;

namespace JtlDemo.Rest.Server;

public static class RestHost
{
    public static void Run(string[] args, IEnumerable<IApiModule> modules)
    {
        var builder = WebApplication.CreateBuilder(args);
        var connectionString = builder.Configuration.GetConnectionString("Wawi")
            ?? throw new InvalidOperationException("Missing connection string: set ConnectionStrings__Wawi");

        var app = builder.Build();
        app.MapGet("/healthz", () => Results.Ok(new { status = "ok" }));
        app.MapGet("/api/_config", () => Results.Ok(new { configured = connectionString.Length > 0 }));

        foreach (var module in modules)
        {
            module.MapEndpoints(app);
        }

        app.Run();
    }
}
```

**1.5 New `src/JtlDemo.Modules.Windows/WindowsModuleCatalog.cs`**

```csharp
using JtlDemo.Abstractions;

namespace JtlDemo.Modules.Windows;

public static class WindowsModuleCatalog
{
    public static IReadOnlyList<IApiModule> BuildApiModules() =>
    [
        new DocumentExportModule(),
        new PrinterModule(),
    ];
}
```

**1.6 Windows host**

`src/JtlDemo.Rest.Host/Program.cs`, complete file:

```csharp
using JtlDemo.Modules.Windows;
using JtlDemo.Rest.Server;

RestHost.Run(args, [.. ApiModuleCatalog.BuildApiModules(), .. WindowsModuleCatalog.BuildApiModules()]);
```

In `JtlDemo.Rest.Host.csproj`, keep `net8.0-windows`, delete both `PackageReference` lines (`Microsoft.Win32.Registry`, `System.Diagnostics.EventLog`) and their empty `ItemGroup`, and add this next to the existing project reference:

```xml
<ProjectReference Include="../JtlDemo.Modules.Windows/JtlDemo.Modules.Windows.csproj" />
```

**1.7 New Linux host in `src/JtlDemo.Rest.Host.Linux/`**

`Program.cs`:

```csharp
using JtlDemo.Rest.Server;

RestHost.Run(args, ApiModuleCatalog.BuildApiModules());
```

`JtlDemo.Rest.Host.Linux.csproj`:

```xml
<Project Sdk="Microsoft.NET.Sdk.Web">

  <PropertyGroup>
    <TargetFramework>net8.0</TargetFramework>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
  </PropertyGroup>

  <ItemGroup>
    <ProjectReference Include="../JtlDemo.Rest.Server/JtlDemo.Rest.Server.csproj" />
  </ItemGroup>

</Project>
```

Add it to the solution:

```sh
SDK=mcr.microsoft.com/dotnet/sdk:8.0.428-alpine3.24@sha256:4f4992f8f302150e4adb5e78c324731e968493a30c0638985ba29cb42a858cd6
docker run --rm -v "$PWD:/w" -w /w $SDK sh -c "dotnet sln add --solution-folder src src/JtlDemo.Rest.Host.Linux/JtlDemo.Rest.Host.Linux.csproj; chown $(id -u):$(id -g) JtlDemo.sln"
```

The diff of `JtlDemo.sln` should be 7 added lines.

**1.8 Tests**

`tests/JtlDemo.CompositionTests/CompositionTests.cs`: join both catalogs. The assertions stay.

```csharp
        var names = ApiModuleCatalog.BuildApiModules()
            .Concat(WindowsModuleCatalog.BuildApiModules())
            .Select(m => m.Name).ToArray();
```

`tests/JtlDemo.E2ETests/JtlDemo.E2ETests.csproj`: add this property group above the host's `ItemGroup`, and use it in the reference. The other attributes of the reference stay.

```xml
  <PropertyGroup>
    <HostProject>JtlDemo.Rest.Host.Linux</HostProject>
    <HostProject Condition="$([MSBuild]::IsOSPlatform('Windows'))">JtlDemo.Rest.Host</HostProject>
  </PropertyGroup>
```

```xml
    <ProjectReference Include="../../src/$(HostProject)/$(HostProject).csproj"
```

`tests/JtlDemo.E2ETests/ServiceTarget.cs`, directly after the `ASPNETCORE_URLS` line:

```csharp
        start.Environment.TryAdd("ConnectionStrings__Wawi", "Server=e2e");
```

**Done when** this finds nothing:

```sh
grep -rnE 'net8.0-windows|Microsoft.Win32|EventLog|System.Drawing|Modules.Windows' --include='*.cs' --include='*.csproj' \
  src/JtlDemo.Abstractions src/JtlDemo.Rest.Server src/JtlDemo.Rest.Host.Linux
```

### Task 2: Remove the existing comments

The original source and the end-to-end tests contain comments. Delete them all, but first move what is still useful into a new "Design notes" section in `app/README.md`:

| File | Keep in `app/README.md` |
| --- | --- |
| `IApiModule.cs` | A module is one unit of API surface and maps its own routes. |
| `DocumentExportModule.cs` | Draws with GDI+, which only runs on Windows. The real product renders PDFs with combit List & Label. |
| `PrinterModule.cs` | Lists the printers of the machine it runs on, which means nothing inside a container. |
| `JtlDemo.E2ETests.csproj` | The tests only use HTTP and compile against none of the service's code, so one suite judges both hosts and the image. The build compiles the right host first and records the path of its DLL. |
| `EndpointTests.cs` | Previews of documents 1 and 2 must differ; equal images would mean no text was drawn. The PNG check reads the signature, the width and height at bytes 16 and 20, and the `IEND` marker that shows the file is complete. An empty printer list is only right if Windows also reports none, which can only be checked on the same machine. |
| `ServiceTarget.cs` | Any HTTP response ends the startup wait; the tests judge whether it is right. After a crash, the fixture waits for the process again so that all its output is captured. An external target is assumed to be Linux unless `E2E_TARGET` says otherwise. |
| `TargetFacts.cs` | Tests for the other system are reported as skipped. |

The comments in `Program.cs`, `ApiModuleCatalog.cs`, `StatsModule.cs`, `JtlDemo.Rest.Server.csproj` and `CompositionTests.cs` describe the old state. `CURRENT_STATE.md` already covers it, so just delete them. In `ServiceTarget.cs`, one comment is at the end of a code line (`WaitForExitAsync(); // flushes…`): keep the code.

Some notes are already in `app/README.md` under "End-to-end tests". Don't repeat them.

**Done when** both commands find nothing:

```sh
grep -rnE '(^|[[:space:];{}])//|/\*|<!--' --include='*.cs' --include='*.csproj' src tests
grep -nE '^[[:space:]]*#' Dockerfile .dockerignore
```

The second applies from task 4 on. Also check that `git diff` shows only comments removed in this task.

### Task 3: Test on Linux and Windows

**Linux.** This works on a copy inside the container, so no root-owned `bin` or `obj` folders appear in the project:

```sh
SDK=mcr.microsoft.com/dotnet/sdk:8.0.428-alpine3.24@sha256:4f4992f8f302150e4adb5e78c324731e968493a30c0638985ba29cb42a858cd6
docker run --rm -v "$PWD:/src:ro" $SDK sh -c 'cp -r /src /w && cd /w && dotnet build && dotnet test --no-build'
```

Expect 0 errors and 0 warnings, composition tests 2 of 2 passed, end-to-end tests 7 passed and 3 skipped.

Use the container's default user. With `-u` and your own user ID, the SDK fails with a `NuGet-Migrations` error.

**Windows, from WSL.** Run it from a Windows folder; running from the WSL share hung earlier.

```sh
WT="$(wslpath "$(cd /mnt/c && cmd.exe /c 'echo %TEMP%' 2>/dev/null | tr -d '\r')")/jtl-check"
mkdir "$WT" && cp -r JtlDemo.sln src tests "$WT/" && (cd "$WT" && "/mnt/c/Program Files/dotnet/dotnet.exe" test JtlDemo.sln)
```

Expect composition tests 2 of 2 passed, end-to-end tests 8 passed and 1 skipped. Then delete the `jtl-check` folder you created. If `mkdir` fails because the folder exists, look at what is in it first.

**Done when** both systems give these results. If something fails, fix the cause; don't change an assertion.

### Task 4: Build and check the container

**4.1 New `app/Dockerfile`**

```dockerfile
FROM mcr.microsoft.com/dotnet/sdk:8.0.428-alpine3.24@sha256:4f4992f8f302150e4adb5e78c324731e968493a30c0638985ba29cb42a858cd6 AS build
WORKDIR /src
COPY src/ .
RUN dotnet publish JtlDemo.Rest.Host.Linux -c Release -o /out

FROM mcr.microsoft.com/dotnet/aspnet:8.0.34-alpine3.24@sha256:862a092806bace0c5219879fdbc42da770ac4975a35499ecadc9ede79a21d244
WORKDIR /app
COPY --from=build /out .
USER $APP_UID
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 CMD ["wget", "-qO", "/dev/null", "http://127.0.0.1:8080/healthz"]
ENTRYPOINT ["dotnet", "JtlDemo.Rest.Host.Linux.dll"]
```

There is no separate restore step on purpose: the Linux host has no NuGet packages, so there is nothing worth caching.

**4.2 New `app/.dockerignore`**

```text
**/bin
**/obj
```

Without it, build output from another system would be copied into the image build.

**4.3 Build and run**

```sh
TAG=$(git rev-parse --short HEAD)
docker build -t jtl-demo:$TAG .
docker run -d --name jtl-demo --read-only --cap-drop ALL --security-opt no-new-privileges --memory 256m \
  -p 127.0.0.1:8080:8080 -e ConnectionStrings__Wawi='Server=demo' jtl-demo:$TAG
```

**4.4 Checks**

| Check | Expected |
| --- | --- |
| End-to-end tests against the container (command below) | 7 passed, 3 skipped |
| `docker inspect -f '{{.State.Health.Status}}' jtl-demo`, after about 30 s | `healthy` |
| `docker exec jtl-demo id -u` | `1654` |
| `docker exec jtl-demo ls /app` | No Windows, Drawing, Registry or EventLog DLL |
| Run the image without `ConnectionStrings__Wawi` | Exits with an error that names the setting |
| A second container with `-e ASPNETCORE_HTTP_PORTS=9090`, `--health-interval 1s`, `--health-start-period 1s` and `--health-retries 2` | `unhealthy` within 10 s, which proves that the check can fail |
| `docker stop jtl-demo` | Stops within about a second, exit code 0 |

```sh
docker run --rm --network host -e E2E_BASE_URL=http://127.0.0.1:8080 -v "$PWD:/src:ro" $SDK \
  sh -c 'cp -r /src /w && cd /w && dotnet test tests/JtlDemo.E2ETests'
```

**Done when** every row matches. Remove only the containers and images you created.

### Task 5: Write the documents

| File in `senior-devops-engineer/` | Content |
| --- | --- |
| `README.md` (new, about half a page) | How the coupling was found and cut; what stays on Windows and why; configuration and secrets; what changes for production on Azure: self-hosted runners, secret storage, registry, observability. Link to this proposal and both approaches. |
| `RUNBOOK.md` (new) | Build, run, verify `/healthz`, roll back, move an existing Windows install, routing, troubleshooting |
| `REFLECTION.md` (new) | 2 to 3 sentences or bullets each: observability, and the exclusion list with how to serve those features in the cloud |
| `app/README.md` | Update the project table, coupling section, build and test section, and Windows configuration to the new state. Add the design notes from task 2 and the reasons for the container choices from section 4. Fix the name `JTL.Rest.Server`; the project is `JtlDemo.Rest.Server`. |
| `CURRENT_STATE.md` | Keep it as the record of the starting point. Add one line at the top that links to `README.md` for the result. |

**The runbook must include:**

- **Rollback of the image:** run the previous tag again. For the first release there is no previous image, so rollback means routing everything to Windows.
- **Moving a Windows install.** The new version doesn't read the registry. Run as administrator before the update, then restart the app:

  ```powershell
  $v = (Get-ItemProperty HKLM:\SOFTWARE\JTL\Wawi).ConnectionString
  [Environment]::SetEnvironmentVariable('ConnectionStrings__Wawi', $v, 'Machine')
  ```

  Keep the registry value; the old version needs it for rollback. Any local user can read a machine-wide variable, so prefer a setting for only the app's service or IIS pool where possible. These commands have not been run machine-wide.
- **Passing the secret:** `-e ConnectionStrings__Wawi` without a value takes it from the shell, which keeps it out of the command history. Anyone with Docker access can still read it with `docker inspect`.
- **Routing:** the nginx example and the table of failures from [approach 1](./solutions/approach-1-two-hosts.md#routing). Say that it is an example and not part of the delivery.

**Done when** every command in the runbook has been run as written, or is marked as not run.

### Task 6: Bonus, GitHub Actions (optional)

Start only after open decision 1. Pushing and publishing are visible to others, so ask first.

One workflow in `.github/workflows/`, at the repository root:

| Job | Steps |
| --- | --- |
| `linux` | Run both test projects with SDK 8.0.428; build the image; start it; run the end-to-end tests against it |
| `windows` | `dotnet test JtlDemo.sln` on a Windows runner, to prove that the Windows build still works |
| `publish` | Only for a version tag such as `v1.0.0`, and only after both jobs pass: push to `ghcr.io`, tagged with the version and the commit |

- Publish from a tag, not from `main`: `main` stays the original.
- Run only when `senior-devops-engineer/app/**` or the workflow changes.
- Give the workflow read-only permissions, and only `publish` the right to write packages. Use the built-in `GITHUB_TOKEN`; no stored secret is needed.
- Pin each action to a commit. No comments in the YAML; list the matching versions in `README.md`.

**Done when** a run on the feature branch passes both test jobs. None of this has been tried yet.

### Task 7: AI journey and final review

1. Repeat the checks from tasks 1 to 4 on the final code.
2. Compare the result with every point in `instructions.md`.
3. Ask the developer for their view (open decision 3), then draft `ai-journey/README.md` with the four sections the `ai-journey` skill describes. This proposal is the plan. Don't write the developer's opinions for them.
4. Run `track.py sync` and `track.py check`. Tell the developer to read the log before it becomes public.
5. Show `git status` and propose the commits. Commit only when asked. Suggested split: code and tests; comments moved to documents; container; documents; workflow; AI journey.

## 7. Risks

| Risk | What to do |
| --- | --- |
| A Windows install updated without the configuration step won't start | Put the step first in the runbook. The error message names the setting. |
| .NET 8 gets no more security fixes | Say so in the README; move to .NET 10 before production |
| The API has no login | In a real setup, only the router may reach the Windows server |
| The router's list and the Linux catalog can drift apart | Unlisted paths go to Windows, so a missing entry still works |
| Microsoft doesn't support `System.Drawing.Printing` in services or ASP.NET | The original already has this problem. Name it in the reflection. |

## 8. Out of scope

Print jobs, a proxy in C#, a deployed router, HTTPS, login, a real database check, a Windows installer, rendering documents on Linux, and the move to .NET 10.

## 9. Evidence

The code in this document was run on 2026-12-30 in a scratch copy, with comments already removed.

| Check | Result |
| --- | --- |
| Build on Linux | 0 errors, 0 warnings |
| Linux tests | Composition 2 of 2, end-to-end 7 of 7 applicable |
| Windows tests, on the developer's machine | Composition 2 of 2, end-to-end 8 of 8 applicable |
| End-to-end tests against the container | 7 of 7 applicable |
| Container checks in task 4.4 | All as described; healthy after 30 s, about 29 MB of memory after a few requests |
| Image size | 108 MB, almost all of it the Microsoft base image |
| Routing through nginx, and rollback to "everything to Windows" | 8 of 8 applicable each, reported by the subagent that explored approach 1 on an earlier version of the same design |

**Not checked:** the machine-wide registry migration, IIS or Windows service hosting, GitHub Actions, Kubernetes, HTTPS and firewall rules, and two separate machines.
