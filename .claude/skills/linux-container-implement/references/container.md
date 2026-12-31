# The Linux image

1. [What the image must do](#what-the-image-must-do)
2. [Choosing the base image](#choosing-the-base-image)
3. [Example for .NET](#example-for-net)
4. [Health check](#health-check)
5. [Checking the image](#checking-the-image)

## What the image must do

| Requirement | Why |
| --- | --- |
| Build in stages; the final stage holds only the application and its runtime | Smaller, and no compiler or source for an attacker to use |
| Pin base images by version **and** digest | A tag can be moved. The version keeps it readable. |
| Run as a non-root user | A flaw in the application doesn't give root in the container |
| Work with a read-only file system | Shows every place it writes to. Give those a volume or `--tmpfs`. |
| Start the program directly, with `ENTRYPOINT ["…"]` | In the shell form, the shell receives `SIGTERM` and the program is killed after the grace period |
| Copy only what the build needs, and exclude build output in `.dockerignore` | Output from another system would end up in the build |
| No secrets in `ARG`, `ENV` or copied files | They stay readable in the image history |

Look up current tags and digests instead of using remembered ones:

```sh
docker buildx imagetools inspect mcr.microsoft.com/dotnet/aspnet:8.0-alpine
```

Use the digest of the index, not of one platform, or the image only builds on that processor type.

Restore dependencies in a separate step only if there are packages worth caching.

## Choosing the base image

Start from the smallest image that has what the **silent** findings need.

Measured for .NET 8 on 2026-12-31, by running the same program in each image:

| `mcr.microsoft.com/dotnet/aspnet` | `de-DE` formatting | Time zones | Shell | Tool for a health check |
| --- | --- | --- | --- | --- |
| `8.0-alpine` | **throws** | **throws** | yes | `wget` |
| `8.0-alpine` with the packages below | works | works | yes | `wget` |
| `8.0` (Debian) | works | works | yes, with `bash` | neither `wget` nor `curl` |
| `8.0-noble-chiseled` | **throws** | **throws** | no | none |
| `8.0-noble-chiseled-extra` | works | works | no | none |

To add culture and time zone data to Alpine:

```dockerfile
RUN apk add --no-cache icu-libs icu-data-full tzdata
ENV DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=false
```

Plain Alpine is fine only if the code uses neither cultures nor time zones. Alpine uses musl instead of
glibc, so native libraries and Python wheels built for glibc may not load there. In other stacks,
"slim" images can lack time zones, locales, fonts and CA certificates too: test it, don't assume it.

If the runtime is out of support, the pinned image gets no more security fixes. Tell the developer, and
don't change the major version on your own.

## Example for .NET

From a service that needed neither cultures nor time zones and had no packages to restore:

```dockerfile
FROM mcr.microsoft.com/dotnet/sdk:8.0.428-alpine3.24@sha256:<digest> AS build
WORKDIR /src
COPY src/ .
RUN dotnet publish Example.Host.Linux -c Release -o /out

FROM mcr.microsoft.com/dotnet/aspnet:8.0.34-alpine3.24@sha256:<digest>
WORKDIR /app
COPY --from=build /out .
USER $APP_UID
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 CMD ["wget", "-qO", "/dev/null", "http://127.0.0.1:8080/healthz"]
ENTRYPOINT ["dotnet", "Example.Host.Linux.dll"]
```

`$APP_UID` (1654) comes with Microsoft's images since .NET 8. They listen on port 8080 by default, but
`UseUrls` or a `Urls` setting in the code overrides that.

## Health check

- **It describes this container only.** If it depended on the Windows host or the database, an outage
  there would restart healthy containers.
- **Send `GET`.** Many frameworks answer `HEAD` with 405, so `wget --spider` or `curl -I` would always
  fail.
- **Use what the image has** before installing a tool. On Debian without `wget` or `curl`, `bash` can open
  `/dev/tcp`. In an image without a shell, let the application check itself with an argument, or leave
  the check to the orchestrator and say so.
- **See it fail once.** A check that can't become unhealthy is decoration.

## Checking the image

`check_container.py --help` explains the options. Choose them like this:

- `--required`: every setting the application can't run without
- `--break-env`: a setting that moves the application to another port. For ASP.NET Core this is
  `ASPNETCORE_HTTP_PORTS=9090`, unless the code sets the address itself.
- `--forbid`: names of the Windows assemblies and packages listed in `CURRENT_STATE.md`
- `--tmpfs`: folders the application writes to; mention them in the runbook

Then run the end-to-end tests against the running container.

On Docker Desktop and other machines with a different processor type than production, the image is built
for the local one. Use `--platform` for the target, and test that image too.
