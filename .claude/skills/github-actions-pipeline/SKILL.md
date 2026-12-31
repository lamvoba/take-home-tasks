---
name: github-actions-pipeline
description: Create GitHub Actions workflows that check every pull request and build, test, publish and scan a container image. Use only when the developer or the task asks for a pipeline, CI/CD, GitHub Actions, or automatic publishing of an image; don't add it to other work on your own.
argument-hint: "[path to the application]"
---

# On request: a GitHub Actions pipeline

**Needs:** a `Dockerfile` that builds, and tests that pass locally. **Leaves:** two workflows and a "Pipeline"
section in the README.

Nobody asked for a pipeline? Then don't build one; mention at most that it is possible. If the developer or the
task did ask, it is part of the work and has to be finished like the rest.

## Ask first

- **Which branch publishes**, normally `main`, and to which registry
- What must stop a merge, and what only warns
- Whether a Windows runner is needed, when part of the application stays on Windows

## The two workflows

Start from `${CLAUDE_SKILL_DIR}/assets/pull-request.yml` and `build-and-publish.yml`. They are written for .NET.
For another stack, keep the jobs and replace the setup, build and test steps.

| | Pull request | Build and publish |
| --- | --- | --- |
| Trigger | Every pull request | Push to the publishing branch, except for documents |
| Must pass | `build-and-test`, `format-check` | `verify`, `docker-build`, `image-test`, then `docker-push` |
| Only warns | `security-scan`, coverage | `security-scan`, `image-scan` |
| Second run while one is active | Cancels the old run | Waits, so that every commit gets its image |
| Permissions | `contents: read` | The same; only `docker-push` may write packages |

`image-test` starts the built image and runs the end-to-end tests against it, so the image that is pushed is the
one that was tested. The image is built once and passed on as an artifact.

## Adapt the files

1. Replace `path/to/app`, `example-app`, `ExampleApp`, `REQUIRED_SETTING` and the publishing branch. Search for
   `example` and `path/to` afterwards; nothing may be left.
2. The workflows read the SDK version from `global.json`. Create it with the version that the `Dockerfile` uses,
   because runners otherwise take the newest SDK they have.
3. **Look up the current version of every action** and pin it to the full commit, with the version in the README.
   The ones in the files are from 2026-12-30. Tags can be moved; that happened to Trivy's own actions in March 2026.
4. Keep the files short and explain them in the README, not in comments.

## Easy to get wrong

| Point | Why |
| --- | --- |
| `queue: max` | By default a third push cancels the waiting run, and that commit never gets an image |
| `NuGetAudit=false` in the build that treats warnings as errors | Otherwise a new advisory fails builds that nobody changed. `security-scan` reports it. |
| `dotnet list package --vulnerable` exits with 0 even when it finds something | The pull request job searches its output |
| No `latest` tag, only the full commit | A deployment then always names one exact image, and rollback is an earlier commit |
| A Linux runner compiles Windows modules but can't run them | Add a Windows job, or say in the README that these tests are run by hand |

## Check

Run each command from the workflows locally first, then `actionlint`. It may report `queue` as an unexpected key,
because it doesn't know the option yet; nothing else should be left.

The template's other jobs have run on GitHub. **`image-test` was only checked with `actionlint`**, so watch its
first run.

**A push starts the pipeline and publishes an image.** Ask before you push. Afterwards, check the result on GitHub,
and pull and start the published image once. Report what hasn't run yet.
