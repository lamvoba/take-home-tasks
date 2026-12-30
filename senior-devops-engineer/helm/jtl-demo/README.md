# Helm chart for the Linux service

Deploys the Linux container with a Secret, a Deployment, a Service and an HTTPRoute. The commands are in the [runbook](../../RUNBOOK.md#deploy-to-kubernetes).

**The chart has not been installed on a cluster yet.** See [what was checked](#what-was-checked).

## Before installing

The cluster needs the Gateway API with `HTTPRoute` v1, and a Gateway that accepts routes from the namespace of the release. By default, a Gateway only accepts routes from its own namespace. The chart doesn't create a Gateway, because it is normally shared between applications.

## Values

| Value | Default | Meaning |
| --- | --- | --- |
| `image.tag` | none, required | Full commit SHA of a [published image](../../app/README.md#pipeline). There is no `latest`. |
| `connectionString` | none, required | Stored in the Secret and passed to the container as `ConnectionStrings__Wawi` |
| `gateway.name` | none, required | The Gateway the route attaches to |
| `gateway.namespace` | the release's namespace | Namespace of that Gateway |
| `hostnames` | all hosts | Host names the route answers to |
| `replicaCount` | `2` | Number of pods |
| `image.repository` | `ghcr.io/lamvoba/jtl-demo` | |
| `service.port` | `80` | Port of the Service; the container always listens on 8080 |
| `resources` | see `values.yaml` | CPU and memory |

If a required value is missing, Helm stops and names it.

## Routes

Only what the Linux host serves: `/healthz`, `/api/_config`, `/api/items`, `/api/customers` and `/api/stats`. The list is in the template and not in the values, because it follows from the code.

- **Documents and Printers have no route here.** The Gateway answers 404, unless another route sends them to the Windows host.
- **Paths are case-sensitive.** `/api/Items` works on the container itself but doesn't match the route. The nginx example in the runbook ignores case.

## Why it is written this way

| Choice | Reason |
| --- | --- |
| Two replicas without shared storage | The service keeps no state and writes no files, so it needs no volume, Redis or session affinity. |
| Both probes use `/healthz` | It is the only health endpoint, and it doesn't check the database. A readiness check that does is described in the [reflection](../../REFLECTION.md). |
| Checksum of the Secret on the pods | Pods read environment variables only at startup. A changed connection string therefore starts new pods. |
| Memory limit 256 MiB | The same as in the runbook. The container used about 20 MiB idle and at most 49 MiB under load. |
| CPU limit 0.5 | With it, the container started in about 0.3 s and used less memory under load (33 instead of 49 MiB). |
| Non-root, read-only file system, no capabilities | The same restrictions as the `docker run` command in the runbook |
| No service account token | The service doesn't call the Kubernetes API. |

**The connection string is not encrypted by the chart.** A Kubernetes Secret is only base64-encoded, and Helm keeps a copy in its release history. Anyone who can read Secrets in the namespace can read both. In production, the value would come from Azure Key Vault.

## What was checked

On 2026-12-30, with Helm 4.3.1 and image `3fa5918`:

| Check | Result |
| --- | --- |
| `helm lint` | No failures |
| Rendered manifests against the Kubernetes and Gateway API schemas (`kubeconform -strict`) | 4 of 4 valid |
| Connection string with commas, quotes, `\` and `$` | Unchanged in the Secret |
| Changed connection string | Changes the checksum on the pods |
| Container in Docker with the chart's user, limits and restrictions | All 7 end-to-end tests that apply to Linux pass |
| Installing, probes, routing through a Gateway, rolling update and rollback | **Not run**, because there is no cluster |
