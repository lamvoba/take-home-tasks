---
name: helm-chart
description: Create a small Helm chart that deploys a containerized service to Kubernetes with probes, limits, a Secret, a Service and a Gateway API HTTPRoute. Use only when the developer or the task asks for Helm, a chart, or a Kubernetes deployment; don't add it to other work on your own.
argument-hint: "[path to the application]"
---

# On request: a Helm chart

**Needs:** an image that passed its checks. **Leaves:** a chart in `helm/<name>/` with a README, and a deployment
section in the runbook.

Nobody asked for Kubernetes? Then don't build a chart; mention at most that it is possible. If the developer or the
task did ask, it is part of the work and has to be finished like the rest.

## Ask first

- Is there a cluster to test on, and does it have the Gateway API, or is an Ingress needed?
- Where do secrets come from in production?
- For an application that is split between Linux and Windows: what sends the other paths to Windows?

## Look at what the application needs

Read it from the code and the runbook, not from the template: port, health endpoint, required settings, folders it
writes to, state, and shutdown time. **Several replicas are only safe if it keeps no state in memory or on disk**,
and if nothing breaks when two run at once, such as a scheduled job or a print queue.

## Adapt the chart

Copy `${CLAUDE_SKILL_DIR}/assets/chart` and replace `example-app` everywhere.

| Where | Change |
| --- | --- |
| `templates/secret.yaml` | Replace `REQUIRED_SETTING` with the names of all settings the application can't start without |
| `templates/httproute.yaml` | List exactly the paths this container serves. They follow from the code, so they aren't a value. |
| `templates/deployment.yaml` | Port, probe path, and an `emptyDir` for each folder it writes to |
| `values.yaml` | Repository, and limits based on a measurement |

- **Required values stay empty in `values.yaml`**, so that Helm stops and names the missing one. A default such as
  `connectionString: "test"` would be deployed without anybody noticing.
- **The probes don't check other systems.** Otherwise an outage there restarts healthy pods.
- **The checksum annotation stays.** Pods read environment variables only when they start, so a changed Secret has to
  start new ones.
- **`runAsNonRoot` needs a numeric user in the image**, such as `USER 1654`.

The chart's README lists the values, what the cluster needs, and the reasons for the choices. Explain there, not in
comments. Say that a Kubernetes Secret is only encoded, not encrypted, and that Helm keeps a copy in its history.

## Check

```sh
helm lint CHART --set …
helm template test CHART --set … | kubeconform -strict -summary
```

`kubeconform` needs an extra schema location for `HTTPRoute`. Then:

- Render once without each required value; each time Helm must name it.
- Render with a setting that contains a comma, quotes, `\` and `$`, and decode the Secret.
- Start the container in Docker with the chart's user, limits and read-only file system, and run the end-to-end tests.
- With a cluster such as `kind`: install, call every route through the gateway, upgrade, roll back.

Without a cluster, write clearly that the chart was rendered but never installed. Install on a real cluster only when
asked.
