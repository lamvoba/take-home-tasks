# JtlDemo on Linux: solution

The service now runs in a Linux container with `Items`, `Customers` and `Stats`. The Windows host still serves all five modules. To run it, see the [runbook](./RUNBOOK.md).

**How the coupling was found and cut.** The search was for actual Windows API calls, not project references. Two of the four places were only configuration and logging: the registry read became standard .NET configuration, and the Event Log call became standard logging. `Stats` never used Windows, so it moved to the shared library. That library no longer creates the Windows modules and is plain `net8.0`; each host picks its own modules.

**What stays on Windows.** `Documents` draws with GDI+ and `Printers` lists installed printers. Both really need Windows, so they stay in `JtlDemo.Modules.Windows`, without `#if` guards or stubs. The compiler rejects a reference to it from the Linux host.

**Main trade-off.** There are two hosts to deploy, and a router is needed if clients should keep one URL. In return, the Windows build stays complete, so "send everything to Windows" is a valid rollback. The [proposal](./PROPOSAL.md) compares this [approach](./solutions/approach-1-two-hosts.md) with [the alternative](./solutions/approach-2-linux-app-windows-worker.md), a Linux app that forwards to a Windows worker.

**Configuration and secrets.** Both hosts read `ConnectionStrings__Wawi` and stop at startup if it is missing. It is never in the image or the repository. Existing Windows installs must [move their registry value](./RUNBOOK.md#move-an-existing-windows-install) before the update.

**What would change for production on Azure**

- **.NET 10 first.** This stays on .NET 8 because the task names it, but support ended on 2026-11-10, so the pinned image gets no more security fixes.
- **Runners:** self-hosted Linux and Windows runners in the private network, signing in with short-lived tokens (OIDC).
- **Secrets:** Azure Key Vault, read with a managed identity.
- **Registry:** Azure Container Registry with image scanning; deploy by digest.
- **Hosting:** AKS or Container Apps for Linux, a Windows VM for the rest, and one gateway in front with HTTPS and login.
- **Observability:** OpenTelemetry to Azure Monitor; see the [reflection](./REFLECTION.md).

**Pipeline.** As the bonus, GitHub Actions checks every pull request and publishes an image to `ghcr.io` for every push to this feature branch, tagged with the commit. Pushes that only change `ai-journey/`, `helm/` or `solutions/` are skipped. Publishing from the branch is only for testing; the real setup would track `main`. The [reasons and limits](./app/README.md#pipeline) are listed with the code.

**Helm chart.** Added after the pipeline, which is the chosen bonus. The [chart](./helm/jtl-demo/README.md) runs two replicas behind an existing Gateway and routes only the Linux endpoints. It has been validated but not installed, because there was no cluster.

**Not done:** a deployed router, a test of the chart on a cluster, and a CI job on Windows.
