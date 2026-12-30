# Reflection

## Observability

- **Telemetry:** today there are only console logs. I would add OpenTelemetry for structured logs, traces and the request metrics ASP.NET Core already produces, tagged with host and version. With two hosts behind one URL, the first question in any incident is which one answered.
- **Alerts:** on what clients notice: the share of 5xx responses and slow responses per route, with Windows routes separate from Linux routes. I would also alert on container restarts and on failed probes of each host.
- **Health:** `/healthz` only shows that the process answers. I would add a separate readiness check that includes the database, and keep it out of the liveness check so that a database outage doesn't restart healthy containers.

## The exclusion list

`Documents` and `Printers` are not in the Linux image; there they return 404.

- **At first:** keep both on a small Windows server behind the same gateway, which is what the Windows host is for. Clients keep their URLs, and only these two features depend on Windows.
- **Documents, later:** render on Linux with a cross-platform library, after comparing its output with today's documents. Then this module can move into the container.
- **Printers, later:** a cloud server has no useful printers of its own; the ones that matter are at the customer's site. I would use a small agent there, or a service such as Universal Print. The current code also needs replacing because Microsoft doesn't support [`System.Drawing.Printing`](https://learn.microsoft.com/dotnet/api/system.drawing.printing) in services or ASP.NET.
