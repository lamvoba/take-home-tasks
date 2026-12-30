# Runbook

How to build, run, check and roll back the service. Run the commands from `senior-devops-engineer/app`. The Linux commands are for Bash and need only Docker. What was tested is listed [at the end](#what-was-tested).

| Setting | Required | Meaning |
| --- | --- | --- |
| `ConnectionStrings__Wawi` | Yes | Connection string. The service stops at startup if it is missing. |
| `ASPNETCORE_HTTP_PORTS` | No | Port inside the container, 8080 by default. The health check always uses 8080, so change the published port instead. |

## Build the image

Commit first: the tag is the commit, so it should match the code.

```sh
TAG=$(git rev-parse --short HEAD)
docker build -t jtl-demo:$TAG .
```

## Run it

Enter the connection string. It isn't shown and doesn't end up in the command history. For a local test, `Server=demo` is enough.

```sh
read -rsp 'Connection string: ' ConnectionStrings__Wawi && export ConnectionStrings__Wawi
```

Start the container:

```sh
docker run -d --name jtl-demo --read-only --cap-drop ALL --security-opt no-new-privileges --memory 256m \
  -p 127.0.0.1:8080:8080 -e ConnectionStrings__Wawi jtl-demo:$TAG
```

`-e` without a value takes it from the shell. Anyone with access to Docker can still read it with `docker inspect`.

The port is only open on this machine. If a router on another machine needs it, publish it on a private address; the API has no login.

## Run a published image

The pipeline publishes one image per push to `feature/linux-container`, tagged with the full SHA of the newest commit. There is no `latest`. A push that only changes `ai-journey/`, `helm/` or `solutions/` publishes nothing. If the current commit has no image, use the newest tag from the [package page](https://github.com/lamvoba/take-home-tasks/pkgs/container/jtl-demo) instead of `git rev-parse HEAD`. The package is public, so no sign-in is needed:

```sh
IMAGE=ghcr.io/lamvoba/jtl-demo:$(git rev-parse HEAD)
docker pull $IMAGE
```

If the package is made private, first run `docker login ghcr.io` with a GitHub token that has the `read:packages` scope.

Then use the `docker run` command from [Run it](#run-it) with `$IMAGE` instead of `jtl-demo:$TAG`.

## Verify

```sh
curl -fsS http://127.0.0.1:8080/healthz
curl -fsS http://127.0.0.1:8080/api/_config
curl -fsS http://127.0.0.1:8080/api/items
docker inspect -f '{{.State.Health.Status}}' jtl-demo
```

| Check | Expected |
| --- | --- |
| `/healthz` | `{"status":"ok"}` |
| `/api/_config` | `{"configured":true}` |
| `/api/items` | Three items |
| Docker health | `healthy`; it shows `starting` for about the first 30 seconds |

`/healthz` only shows that this host answers. It checks neither the database nor the Windows host.

## Roll back

**To the previous image.** List the available tags, then stop the current container:

```sh
docker images jtl-demo
docker stop jtl-demo
docker rm jtl-demo
```

Set `TAG` to the previous tag, for example `TAG=1a2b3c4`. Then repeat the `docker run` command from [Run it](#run-it) and [verify](#verify). The service is down between the stop and the new start.

**With a published image,** set `IMAGE` to the full SHA of an earlier commit instead, pull it, and start it the same way. The tags are on the package page on GitHub.

**On the first release** there is no previous image. Send all traffic to the Windows host instead, which serves every endpoint; see [Routing](#routing).

## Deploy to Kubernetes

**Not run on a cluster yet.** You need Helm and a cluster with a Gateway; see the [chart](./helm/jtl-demo/README.md#before-installing) for the requirements and all values.

Set the connection string as in [Run it](#run-it). Then set the image and the Gateway. The commit must have a [published image](#run-a-published-image):

```sh
TAG=$(git rev-parse HEAD)
GATEWAY=my-gateway
GATEWAY_NAMESPACE=my-gateway-namespace
```

Install or update:

```sh
helm upgrade --install jtl-demo ../helm/jtl-demo -n jtl-demo --create-namespace \
  --set image.tag=$TAG --set gateway.name=$GATEWAY --set gateway.namespace=$GATEWAY_NAMESPACE \
  --set-file connectionString=<(printf %s "$ConnectionStrings__Wawi")
```

`--set-file` keeps the connection string out of the command history and accepts commas, which `--set` doesn't.

Verify:

```sh
kubectl -n jtl-demo rollout status deployment/jtl-demo
kubectl -n jtl-demo describe httproute jtl-demo
kubectl -n jtl-demo port-forward service/jtl-demo 8080:80
```

The route should show `Accepted` and `ResolvedRefs` as `True`. While the port forward runs, use the `curl` commands from [Verify](#verify) in a second shell. Then call `/healthz` through the address of the Gateway.

Roll back to the previous release, or to a revision from the list:

```sh
helm -n jtl-demo history jtl-demo
helm -n jtl-demo rollback jtl-demo
```

This also brings back the previous connection string.

## Windows host

It serves all five modules. It needs the .NET SDK 8.0.428 or a later 8.0.4xx patch to build. In PowerShell:

```powershell
dotnet publish src\JtlDemo.Rest.Host -c Release
$env:ConnectionStrings__Wawi = 'Server=demo'
$env:ASPNETCORE_URLS = 'http://127.0.0.1:8081'
dotnet src\JtlDemo.Rest.Host\bin\Release\net8.0-windows\publish\JtlDemo.Rest.Host.dll
```

In a second window:

```powershell
Invoke-RestMethod http://127.0.0.1:8081/healthz
Invoke-RestMethod http://127.0.0.1:8081/api/printers
```

### Move an existing Windows install

**Do this before the update.** The new version doesn't read the registry and won't start without the new setting.

1. As administrator, copy the value. If the first line reports an error, stop: there is no value to copy.

   ```powershell
   $v = (Get-ItemProperty HKLM:\SOFTWARE\JTL\Wawi -ErrorAction Stop).ConnectionString
   [Environment]::SetEnvironmentVariable('ConnectionStrings__Wawi', $v, 'Machine')
   ```

2. Install the new version.
3. Restart whatever runs the app. **For a Windows service or IIS, plan a server restart:** Microsoft describes services that [keep the old environment until then](https://mskb.pkisolutions.com/kb/887693). That article (an archived copy) covers Windows Server 2003, and this was not tested here.
4. Check `/healthz`, `/api/_config` and `/api/printers`.

Any local user can read a machine-wide variable. On IIS 10 or later, a [setting for only the app pool](https://learn.microsoft.com/en-us/iis/configuration/system.applicationHost/applicationPools/add/environmentVariables) is the better choice.

**To roll back,** reinstall the old version. Keep the registry value, because the old version needs it.

## Routing

**This is an example and not part of the delivery.** Clients that should keep one URL need a router in front of both hosts. For nginx:

```nginx
location ~* ^/(healthz|api/(_config|items|customers|stats))/?$ {
    proxy_pass http://linux-host:8080;
}
location / {
    proxy_pass http://windows-host:8080;
    proxy_connect_timeout 3s;
}
```

Paths that aren't listed go to Windows, which serves everything. **To send all traffic to Windows,** remove the first `location` block and reload nginx.

| Situation | What clients see |
| --- | --- |
| Windows down | Items, Customers and Stats work. Everything else gives 504 after 3 s, or 502 if the connection is refused. |
| Linux down | Items, Customers and Stats give 502. Documents and Printers work. |

Through the router, `/healthz` describes only the Linux host. Monitor the Windows host directly as well. Allow only the router through the Windows firewall.

## Troubleshooting

Start with `docker logs jtl-demo` and `docker ps -a`.

| Symptom | Cause and fix |
| --- | --- |
| Container exits at once; the log says `Missing connection string` | The variable wasn't set or exported in this shell. Enter it again, remove the container and start it again. |
| `/api/_config` shows `{"configured":false}` | The variable is set but empty. Same fix. |
| `docker run` says the name is already in use | An old container still exists: `docker rm jtl-demo`, after `docker stop jtl-demo` if it is running. |
| `docker run` says the port is already allocated or in use | Another program uses 8080. Publish another port, such as `-p 127.0.0.1:8090:8080`. |
| `unhealthy` | The app doesn't answer on port 8080 inside the container. Check the log and `ASPNETCORE_HTTP_PORTS`. Docker only reports this; it doesn't restart the container. |
| 405 from `/healthz` | The check sends `HEAD`, as `curl -I` does. Use `GET`. |
| 404 for `/api/documents/...` or `/api/printers` | Expected on Linux. Only the Windows host serves them. |

## What was tested

On 2026-12-30, on one machine with Docker in WSL and Windows 11:

| Part | Status |
| --- | --- |
| Build, run, verify | Run as written |
| Roll back to a previous image | Run as written, with a second tag of the same image as the "previous" one |
| Windows host | Run as written; the calls to it came from a script. It starts, answers, and stops with a clear error if the setting is missing. |
| Moving a Windows install | **Not run machine-wide.** The registry value was read and set for one test process only, and the new host started with it. The restart of a service or IIS was not tested. |
| Routing | The nginx example was run in front of the real container and the real Windows host, on one machine, so the Windows port was changed to 8081. The end-to-end tests pass through it, also with all traffic sent to Windows. With either host stopped, clients see what the table says; the 502 for a refused Windows connection was only seen on the [prototype](./solutions/approach-1-two-hosts.md#evidence). |
| Run a published image | Image `758dc0b` pulled without signing in and started with the documented options, on port 8097. It became healthy, and the 7 end-to-end tests that apply to Linux pass. |
| Roll back to an earlier published image | **Not run.** Only one image has been published so far. |
| Deploy to Kubernetes | **Not run.** There was no cluster; the chart was only [rendered and validated](./helm/jtl-demo/README.md#what-was-checked). |
| Firewall, HTTPS, separate machines | Not tested |
