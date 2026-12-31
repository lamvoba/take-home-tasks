# Decisions

Entries were written from the session record on 2026-12-30, after the turns they describe.

## D1: Review the source before changing anything, and write down the current state

- **Date and turn:** 2026-12-30, [turn 3](log/sessions/2026-12-30-a497bec3.md#turn-3)
- **Type:** decision
- **Decided by:** developer
- **Developer's words:** "i want to review the true source code again the instructions.md file and README.md then write document in md about the current stage."
- **Why:** not stated
- **Result:** [`CURRENT_STATE.md`](../CURRENT_STATE.md)
- **Checked by:** the agent built and ran copies of the app on Linux. The build succeeds and 2 of 2 tests pass, but the host crashes on the registry read, then on the Event Log call. With both removed it starts, and the endpoints the Linux image needs return 200. Not checked on Windows or in a container.

## D2: Approach proposed in the review

- **Date and turn:** 2026-12-30, [turn 3](log/sessions/2026-12-30-a497bec3.md#turn-3)
- **Type:** decision
- **Decided by:** agent, not confirmed
- **Options:** the "Decisions to make" table in [`CURRENT_STATE.md`](../CURRENT_STATE.md) suggests staying on .NET 8 although its support has ended, two thin hosts (Linux and Windows), standard .NET configuration instead of the registry, and GitHub Actions as the bonus
- **Why:** the task specifies .NET 8 and discourages `#if` guards, and a Windows CI job can cover the build that can't be run on Linux
- **Checked by:** not checked; no code has been changed

## D3: Track prompts, decisions, agent actions and changes with a skill

- **Date and turn:** 2026-12-30, [turn 5](log/sessions/2026-12-30-a497bec3.md#turn-5)
- **Type:** decision
- **Decided by:** developer
- **Developer's words:** "create skill that tracking every change, action of agent, prompt and decision of developer while working with senior-devops-engineer"
- **Why:** not stated
- **Result:** the `ai-journey` skill in `.claude/skills/ai-journey/`
- **Checked by:** 7 automated tests and short live sessions in scratch copies. Rejections, plan approvals and question answers were tested with simulated data only. The with/without-skill comparison was not run.

## D4: Build the log from saved transcripts and file snapshots

- **Date and turn:** 2026-12-30, [turn 5](log/sessions/2026-12-30-a497bec3.md#turn-5)
- **Type:** decision
- **Decided by:** agent, not confirmed
- **Options:** a script that reads Claude Code's transcripts, with hooks for file snapshots; asking the agent to write everything down itself
- **Why:** the record then doesn't depend on the agent remembering, and it covers earlier prompts too
- **Status:** the hooks were not installed at this point; see D7.

## D5: Agent edits were credited to the developer

- **Date and turn:** 2026-12-30, [turn 5](log/sessions/2026-12-30-a497bec3.md#turn-5)
- **Type:** agent mistake
- **Decided by:** agent, found in its own live test
- **What was wrong:** when a message was sent while the agent was working, files the agent had already changed were listed as changed before the prompt
- **Checked by:** fixed, repeated in a live session, and covered by a regression test

## D6: The skill was easy to overlook

- **Date and turn:** 2026-12-30, [turn 5](log/sessions/2026-12-30-a497bec3.md#turn-5)
- **Type:** agent mistake
- **Decided by:** agent, found in its own live test
- **What was wrong:** given a realistic prompt, `claude-haiku-5-5` never loaded the skill, so no decision was recorded
- **Checked by:** after a session-start reminder was added, the same prompt was recorded correctly by both models tried. The reminder is one of the hooks in D4, so it only works once they are installed.

## D7: Turn on automatic tracking

- **Date and turn:** 2026-12-30, [turn 7](log/sessions/2026-12-30-a497bec3.md#turn-7)
- **Type:** decision
- **Decided by:** agent's proposal, accepted by the developer
- **Developer's words:** "yes, turn on tracking"
- **Why:** not stated
- **Result:** three hooks in `.claude/settings.local.json`, which is not committed. File snapshots start here; earlier turns have none.
- **Checked by:** `track.py status` reports tracking on, and the installed session-start command runs

## D8: Write end-to-end tests from the original behaviour, and check the data

- **Date and turn:** 2026-12-30, [turn 2](log/sessions/2026-12-30-58cc801e.md#turn-2)
- **Type:** decision
- **Decided by:** developer
- **Developer's words:** "write the e2e base on the original source code, feature and api endpoint. note that it also need to include the expectation we should receive the data not just 200 with error data"
- **Why:** a 200 can carry error data
- **Result:** `app/tests/JtlDemo.E2ETests`, covering all seven endpoints
- **Checked by:** run on Linux and natively on Windows. The registry key does not exist on this machine, so the passing runs used scratch copies with the registry read replaced (and the Event Log call skipped on Linux). Copies changed to return 200 with an error, missing records, an empty body, an exposed connection string, a blank document image or an empty printer list all failed the matching test. Not run against a container. The unmodified host was run later, with the registry value set: see D12.

## D9: Keep the tests outside the code, and let them fail until the host starts on Linux

- **Date and turn:** 2026-12-30, [turn 2](log/sessions/2026-12-30-58cc801e.md#turn-2)
- **Type:** decision
- **Decided by:** agent, not confirmed
- **Options:** HTTP only against a separate process, or in-process with `WebApplicationFactory`; in the solution and failing on Linux for now, or left out of it or skipped until the refactoring is done
- **Why:** the same suite can then check the original host, the refactored one and the container. A skipped test would hide that the service does not start.
- **Consequence:** `dotnet test` on the whole solution now fails on Linux until the registry and Event Log calls are removed. The two provided tests still pass.
- **Checked by:** the unmodified host fails all 7 applicable tests on Linux, with its crash output shown

## D10: Expect 404 for Documents and Printers on Linux

- **Date and turn:** 2026-12-30, [turn 2](log/sessions/2026-12-30-58cc801e.md#turn-2)
- **Type:** decision
- **Decided by:** agent, not confirmed
- **Why:** `instructions.md` leaves both modules out of the Linux build. This is the one expectation that does not come from the original code, which returns 500 there.
- **Checked by:** passes on a scratch copy without the two modules, fails on one that still has them

## D11: Wrong assumption about xunit cleanup

- **Date and turn:** 2026-12-30, [turn 2](log/sessions/2026-12-30-58cc801e.md#turn-2)
- **Type:** agent mistake
- **Decided by:** agent, found in its own test run
- **What was wrong:** the agent assumed xunit does not dispose a fixture that failed to start, and cleaned up itself. The cleanup ran twice, so a crash was reported as 17 failures instead of 7.
- **Checked by:** removed and rerun; 7 failures, each showing the crash

## D12: Prove the baseline on Windows, with the tests left as they are

- **Date and turn:** 2026-12-30, [turn 3](log/sessions/2026-12-30-58cc801e.md#turn-3)
- **Type:** decision
- **Decided by:** developer set the constraint; the agent proposed Windows with the registry value set, accepted by the developer, who ran it
- **Developer's words:** "how to make sure the code able to run and the test pass with current stage without changing the test"
- **Why:** the original host reads its configuration from the Windows registry, so without code changes it can only start there
- **Checked by:** unmodified code and tests run with the developer's installed .NET 8 SDK on Windows. It builds and 2 of 2 composition tests pass; all 8 applicable end-to-end tests fail for one reason, the missing `HKLM\SOFTWARE\JTL\Wawi\ConnectionString`. The value needs an administrator, so the agent could not set it.
- **Result:** with the value set, the developer ran the suite and reported in [turn 4](log/sessions/2026-12-30-58cc801e.md#turn-4): "i ran it on windows, all tests pass". The agent then reran it on the same machine: 2 of 2 composition tests and 8 of 8 applicable end-to-end tests pass, with the Linux-only check skipped. The source and the provided tests were identical to commit `6d860d3`, and the end-to-end tests were unchanged. This is the baseline to compare the refactoring with.

## D13: Work on a feature branch and keep `main` as the original

- **Date and turn:** 2026-12-30, [turn 2](log/sessions/2026-12-30-d59eafad.md#turn-2)
- **Type:** decision
- **Decided by:** developer; the agent chose the branch name, `feature/linux-container`, and the split into three commits
- **Developer's words:** "review and commit on a feature branch, we will work there and keep main as the original without any work even the document and skill"
- **Why:** not stated
- **Consequence:** the skill's script does not exist on `main`, but the hooks in `.claude/settings.local.json` call it on every branch. Python then exits with code 2, which Claude Code treats as "block". Found in the review, not fixed yet.
- **Checked by:** `main` and `origin/main` are both still at `6d860d3`. Before committing, the solution was built and tested on Windows from a copy: 2 of 2 composition tests and 8 of 8 applicable end-to-end tests pass. The skill's 7 tests pass. The exit code was reproduced with a missing script path; the blocking itself was not tried in a live session.

## D14: Tracking hooks do nothing on branches without the skill

- **Date and turn:** 2026-12-30, [turn 3](log/sessions/2026-12-30-d59eafad.md#turn-3)
- **Type:** agent mistake
- **Decided by:** agent's proposal, accepted by the developer
- **Developer's words:** "yes, fix the hooks"
- **What was wrong:** the hooks called a script that does not exist on `main` and exited with code 2 there; see D13
- **Result:** each hook now checks that the script exists first. Nothing is tracked while `main` is checked out, apart from what the transcripts hold.
- **Checked by:** a new regression test fails on the old script and passes on the new one; all 8 tests pass. The installed command was also run with a missing script path and exits with 0. Not tried in a live session on `main`.

## D15: Explore two architectures before refactoring

- **Date and turn:** 2026-12-30, [turn 4](log/sessions/2026-12-30-fc5e73b1.md#turn-4)
- **Type:** decision
- **Decided by:** developer named both approaches, asked for one subagent and one solution file each, and required a second review of each against a "write the least code" guide; the agent chose the file names and the `solutions/` folder
- **Developer's words:** "create 2 subagent to explore 2 below approach and write to md solution file"
- **Options:** (1) two hosts, "routing the traffic to container or windows server base on api"; (2) "all the api traffic to one linux container", with a Windows server that supports what the application needs, such as the print spooler
- **Why:** not stated
- **Result:** both work as scratch prototypes, written up in [approach 1](../solutions/approach-1-two-hosts.md) and [approach 2](../solutions/approach-2-linux-app-windows-worker.md). Neither has been chosen yet.
- **Checked by:** the subagents report that all applicable composition and end-to-end tests pass for both, on Linux, on Windows, and with one part on each. The main agent read both files and patches and confirmed that each patch applies to the current `app/`; it did not rerun the tests. No container image was built.

## D16: Build two hosts (approach 1)

- **Date and turn:** 2026-12-30, [turn 5](log/sessions/2026-12-30-fc5e73b1.md#turn-5)
- **Type:** decision
- **Decided by:** agent's proposal, accepted by the developer
- **Developer's words:** "i agree with the approach 1 but document both, decision and write proposal document, including the list of task for agent to do."
- **Options:** the two approaches from D15
- **Why:** the developer gave no reasons of their own. The agent's: the Windows build stays one complete program, the router can wait, and approach 2 stays possible later.
- **Result:** [`PROPOSAL.md`](../PROPOSAL.md) holds the comparison, the exact code and the task list; `app/` is unchanged
- **Checked by:** the code in the proposal was run in a scratch copy: all applicable tests pass on Linux (2 and 7), on Windows (2 and 8) and against the container (7)

## D17: No comments in source code or configuration

- **Date and turn:** 2026-12-30, [turn 5](log/sessions/2026-12-30-fc5e73b1.md#turn-5)
- **Type:** decision
- **Decided by:** developer; the agent read it as also covering the comments already in `app/`, including the original ones, not confirmed
- **Developer's words:** "beside make note that no comment in the source code or configuration everything goes out to the document"
- **Why:** not stated
- **Consequence:** this overrides the `shortcut:` comments that the "lazy senior developer" guide asks for. The proposal moves useful comments to `app/README.md`.
- **Checked by:** a search for comments finds none in the scratch copy, which still builds and passes its tests

## D18: Container base and health check

- **Date and turn:** 2026-12-30, [turn 5](log/sessions/2026-12-30-fc5e73b1.md#turn-5)
- **Type:** decision
- **Decided by:** agent, not confirmed
- **Options:** Alpine with its own `wget`; Debian, which would need an extra tool for the health check; a "chiseled" image without a shell
- **Why:** small, runs as non-root, and needs nothing extra for the health check. The check sends `GET`, because `/healthz` answers `HEAD` with 405.
- **Checked by:** the image runs read-only as user 1654, becomes healthy, and is reported unhealthy when the app listens on the wrong port

## D19: Carry out tasks 0 to 4 of the proposal

- **Date and turn:** 2026-12-30, [turn 2](log/sessions/2026-12-30-b88ffb9e.md#turn-2)
- **Type:** decision
- **Decided by:** developer, who asked for the tasks as the proposal describes them. Task 2 includes removing the comments that were already in `app/`, the reading D17 marked as not confirmed.
- **Developer's words:** "read senior-devops-engineer/PROPOSAL.md and do tasks 0 to 4"
- **Why:** not stated
- **Result:** two hosts, no comments in code or configuration, and a Linux image. The code is the code in the proposal, unchanged. Tasks 5 to 7 are open, so `app/README.md` still describes the old state apart from its new design notes.
- **Checked by:** Linux: composition tests 2 of 2, end-to-end 7 passed and 3 skipped. Windows: 2 of 2, and 8 passed and 1 skipped. Against the container: 7 passed and 3 skipped. The other container checks in task 4.4 also match: user 1654, no Windows DLLs, healthy after 31 s, unhealthy after 3 s when the app listens on the wrong port, an error that names the missing setting, and a stop in 0.4 s with exit code 0.

## D20: Stay on .NET 8

- **Date and turn:** 2026-12-30, [turn 3](log/sessions/2026-12-30-b88ffb9e.md#turn-3)
- **Type:** decision
- **Decided by:** agent's proposal, accepted by the developer
- **Developer's words:** "stay on .NET 8 and do task 5"
- **Options:** stay on .NET 8, whose support ended on 2026-11-10; move to .NET 10 now
- **Why:** the developer gave no reason. The agent's: the task names .NET 8.
- **Consequence:** the pinned base image gets no more security fixes. `README.md` says so and names .NET 10 as the first production step.
- **Checked by:** not applicable

## D21: "Restart the app" may not be enough on Windows

- **Date and turn:** 2026-12-30, [turn 3](log/sessions/2026-12-30-b88ffb9e.md#turn-3)
- **Type:** agent mistake
- **Decided by:** agent, not confirmed
- **What was wrong:** the agent's proposal said to set the machine-wide variable and then restart the app. Microsoft describes Windows services that keep the old environment until the server restarts, so the updated service might not have started.
- **Result:** the runbook tells the reader to plan a server restart for a service or IIS, and prefers a setting for only the app pool on IIS
- **Checked by:** a web search that found Microsoft's article [KB 887693](https://mskb.pkisolutions.com/kb/887693), written for Windows Server 2003. Not tested on current Windows.

## D22: Test everything before committing, and before the bonus

- **Date and turn:** 2026-12-30, [turn 4](log/sessions/2026-12-30-b88ffb9e.md#turn-4)
- **Type:** decision
- **Decided by:** developer, instead of starting the GitHub Actions workflow the agent had offered. The agent chose the tests.
- **Developer's words:** "i want to start with testing carefully everything first and then commit"
- **Why:** not stated
- **Result:** no code had to change
- **Checked by:** a clean export of the files to commit, on 2026-12-30:
  - Linux, Debug and Release with warnings as errors: 2 of 2 composition tests, 7 of 7 applicable end-to-end tests
  - Windows, Release: 2 of 2 and 8 of 8 applicable
  - the original and the new Windows host, compared over 48 requests: same status, content type and body every time
  - an image built without cache: every check in task 4.4, and 2,000 requests, 20 at a time, without an error
  - nginx in front of the container and the Windows host: 8 of 8 applicable, also with all traffic sent to Windows, and the expected errors with either host stopped

## D23: GitHub Actions as the bonus, with the developer's own pipeline design

- **Date and turn:** 2026-12-30, [turn 2](log/sessions/2026-12-30-7b12c786.md#turn-2)
- **Type:** override
- **Decided by:** developer, replacing the agent's draft of task 6. The detailed job lists were pasted into the prompt.
- **Developer's words:** "i want that github action pipeline will follow below"; "Keep the workflow minimal, no comment(document in md only), and use latest, compatible and stable action versions"; "note it that we apply this since we want to test, the real approach should track the main branch"; "Add concurrency control so rapid merges queue cleanly without cancelling an in-progress publish."
- **Options:** the agent's draft: a Linux and a Windows job, only for changes in `app/`, publishing from a version tag; the developer's design: one workflow for every pull request, and one that builds and publishes on each push to the branch
- **Why:** publishing from the feature branch is for testing. No other reasons stated.
- **Consequence:** without the Windows job, CI compiles the Windows modules but doesn't run them. The container itself isn't started in CI either. Both are listed as limits in the proposal.
- **Checked by:** the workflow commands were run in a scratch copy; see section 9 of the [proposal](../PROPOSAL.md#9-evidence). Not yet run on GitHub.

## D24: Details the agent added to the pipeline

- **Date and turn:** 2026-12-30, [turn 2](log/sessions/2026-12-30-7b12c786.md#turn-2)
- **Type:** decision
- **Decided by:** agent's proposal, accepted by the developer in [turn 3](log/sessions/2026-12-30-7b12c786.md#turn-3)
- **Developer's words:** "i agree and update decision"
- **Choices and why:**
  - `queue: max`: by default a third push cancels the waiting run, so that commit would get no image
  - `NuGetAudit=false` in the pull request build: otherwise a new advisory fails the required build, although findings should only warn
  - a `global.json` with SDK 8.0.428: the runners would otherwise use .NET SDK 11; the `Dockerfile` uses 8.0.428
  - actions pinned to commits, and Trivy run as a container image pinned by digest, after the attack on Trivy's own actions in March 2026
- **Checked by:** a package with a known vulnerability failed the build without `NuGetAudit=false` and passed with it. `queue: max` was only checked in GitHub's documentation. SDK 11 also builds the solution, so `global.json` is for consistency and doesn't fix an error.
- **Result:** the two workflows, `global.json`, and the pipeline parts of `README.md`, `app/README.md` and `RUNBOOK.md` were written after this approval. The developer then asked for two commits and the push that starts the pipeline ([turn 4](log/sessions/2026-12-30-7b12c786.md#turn-4)).

## D25: The published package is public, not private

- **Date and turn:** 2026-12-30, [turn 5](log/sessions/2026-12-30-7b12c786.md#turn-5)
- **Type:** agent mistake
- **Decided by:** agent, not confirmed
- **What was wrong:** the agent wrote in the runbook that a new package is private at first and needs a sign-in
- **Result:** the runbook now pulls without signing in, and says what to do if the package is made private
- **Checked by:** the first published image was pulled without credentials, became healthy, and passed the 7 end-to-end tests that apply to Linux

## D26: Bring follow-up changes in through a pull request

- **Date and turn:** 2026-12-30, [turn 6](log/sessions/2026-12-30-7b12c786.md#turn-6)
- **Type:** override
- **Decided by:** developer, instead of the agent's proposal to push straight to `feature/linux-container`
- **Developer's words:** "commit and push it to another branch. then i will create pull request to feature/linux-container"
- **Why:** not stated
- **Consequence:** the pull request starts the `pull-request` workflow for the first time, and only merging it publishes a new image
- **Checked by:** pull request 1; all three jobs passed

## D27: The coverage does include the host process

- **Date and turn:** 2026-12-30, [turn 7](log/sessions/2026-12-30-7b12c786.md#turn-7)
- **Type:** agent mistake
- **Decided by:** agent, not confirmed
- **What was wrong:** the agent documented about 24% coverage for the shared library as a limit of the collector, after measuring only in a local container. The summary from GitHub, which the developer shared, shows 97.3%.
- **Why:** the collector needs the system library `libxml2` to record other processes. The local container doesn't have it, and the collector gives no error.
- **Result:** the limit in `app/README.md` and the proposal is corrected
- **Checked by:** the same tests in the same container, without and with `libxml2`: the Linux host only appears in the report with it

## D28: Add a Helm chart as well as the pipeline

- **Date and turn:** 2026-12-30, [turn 3](log/sessions/2026-12-30-84b4be62.md#turn-3)
- **Type:** decision
- **Decided by:** developer
- **Developer's words:** "create a simple helm chart including deployment with 2 replica, a service, a api gateway HTTPRoute (which should include route for linux container only) and secret which will be used to ingest to deployment. we don't have any cluster for now so just create it follow what application need."
- **Why:** "is quite easy and not too much time to do" (developer, asked afterwards, in [turn 5](log/sessions/2026-12-30-84b4be62.md#turn-5))
- **Consequence:** the brief says to pick one bonus, "not both", and the pipeline was already chosen in [D23](#d23-github-actions-as-the-bonus-with-the-developers-own-pipeline-design). The agent pointed this out before building the chart. The README names the pipeline as the bonus and the chart as an addition.
- **Checked by:** `helm lint`; the rendered manifests against the Kubernetes and Gateway API schemas, 4 of 4 valid; the container in Docker with the chart's settings, 7 of 7 applicable end-to-end tests. Not installed on a cluster.

## D29: Details the agent chose for the chart

- **Date and turn:** 2026-12-30, [turn 3](log/sessions/2026-12-30-84b4be62.md#turn-3)
- **Type:** decision
- **Decided by:** agent, not confirmed
- **Choices and why:**
  - no Gateway in the chart, only a reference to one: it is normally shared between applications
  - image tag, connection string and Gateway name are required and have no default, so a forgotten value stops the installation
  - the five Linux paths are fixed in the template: they follow from the code
  - a checksum of the Secret on the pods, so that a changed connection string restarts them
  - no volume and no Redis: the service keeps no state
  - limits of 256 MiB and 0.5 CPU, after measuring at most 49 MiB under load
- **Checked by:** rendering with missing values, with two different connection strings, and with one that contains commas, quotes, `\` and `$`
- **Open:** two early load tests through a published Docker port had connection resets. A 28-second repeat had none after startup, and the container never reported an error. The cause was not found.

## D30: Don't publish an image for changes outside the application

- **Date and turn:** 2026-12-30, [turn 7](log/sessions/2026-12-30-84b4be62.md#turn-7)
- **Type:** decision
- **Decided by:** developer
- **Developer's words:** "create the exclude for build and publish pipeline to exclude change in ai-journey, helm and solutions folder"
- **Why:** not stated
- **Consequence:** not every commit on the branch has an image any more, so the runbook says where to find the newest tag. Changes to the runbook, the READMEs and the proposal still publish an image.
- **Checked by:** `actionlint` 1.7.7 has no complaint about the new lines; it only rejects `queue: max`, which it doesn't know and GitHub already accepted. The filter applied by hand to earlier commits: the two that only change `ai-journey/` are skipped. Not yet run on GitHub.

## D31: Turn the finished work into a reusable skill and agent

- **Date and turn:** 2026-12-31, [turn 1](log/sessions/2026-12-31-3ee9ef75.md#turn-1)
- **Type:** decision
- **Decided by:** developer
- **Developer's words:** "after explore our goal is create skill and agent so that ai can explore a new code, then find the solution and convert it to linux container"
- **Why:** not stated here; in the next turn: "so we can have more advance in reuse"
- **Result:** the agent built one large skill and one agent. Replaced in the next turn, see D32.
- **Checked by:** one run on FreightDesk, a small Windows service the agent made up for testing. It was converted, but the structure wasn't what the developer wanted.

## D32: One skill per step instead of one large skill

- **Date and turn:** 2026-12-31, [turn 2](log/sessions/2026-12-31-3ee9ef75.md#turn-2)
- **Type:** override
- **Decided by:** developer, who set the steps and their order; the agent chose the names and files
- **Developer's words:** "you actually create the skill and agent while i actually need you explore first. adjust the agent and skill follow below, so we can have more advance in reuse"
- **Options:** one skill for the whole migration, as the agent had built; one skill for each step
- **Why:** reuse
- **Result:** `explore-windows-coupling`, `e2e-baseline`, `linux-container-solutions`, `record-adr` and `linux-container-implement`, plus `github-actions-pipeline` and `helm-chart`, which are only used when somebody asks for them ("if user mention it's require"). The agent `linux-container-migrator` follows the same steps.
- **Checked by:** see D33

## D33: Always compare three approaches, and let the developer choose

- **Date and turn:** 2026-12-31, [turn 2](log/sessions/2026-12-31-3ee9ef75.md#turn-2)
- **Type:** decision
- **Decided by:** developer
- **Developer's words:** "Ask Developer to pick the solution then track and document it as ADR" and "keep human in touch for big decision and especially step 3"
- **Options:** the three to compare every time: split the app and leave the rest on Windows; run the app fully on Linux with a Windows server behind it; convert everything and replace the Windows parts, such as CUPS instead of the spooler
- **Why:** not stated
- **Consequence:** the agent stops after the comparison, even if one approach looks obvious. The end-to-end tests are written before the change and prove the result after it.
- **Checked by:** one run on FreightDesk. The agent stopped with its questions and had changed no application code. The main agent, not the developer, then played the developer and chose CUPS and .NET 8 against the agent's advice, and asked for a Helm chart. The decision record quotes that answer and marks missing reasons as "not stated". The test agent reports 20 of 20 end-to-end tests passing. The main agent rebuilt the image and checked it separately: all endpoints answer correctly, the label reaches a stand-in printer unchanged, only printing fails without CUPS, and 10 of 10 container checks pass.
- **Not checked:** anything on Windows, a real printer, a cluster, an application that isn't .NET, and the first two approaches carried out with the new skills

## D34: Explore solutions with the "least new code" guide, in short form

- **Date and turn:** 2026-12-31, [turn 3](log/sessions/2026-12-31-3ee9ef75.md#turn-3)
- **Type:** decision
- **Decided by:** developer; the agent chose what to keep
- **Developer's words:** "Modify it to keep the high level rule. don't need too many detail like above"
- **Why:** not stated
- **Result:** five rules in `linux-container-solutions`. The coding details were left out, because this step only explores. The guide's `shortcut:` code comments were left out because of [D17](#d17-no-comments-in-source-code-or-configuration); known limits go into the document. The agent made both of these choices; the developer reviewed them in [turn 5](log/sessions/2026-12-31-3ee9ef75.md#turn-5): "i checked the D34 and also agree with D36 D37".
- **Checked by:** not checked; the test run in D33 was already past this step

## D35: The agent's question used other letters than its own comparison

- **Date and turn:** 2026-12-31, [turn 2](log/sessions/2026-12-31-3ee9ef75.md#turn-2)
- **Type:** agent mistake
- **Decided by:** agent, found in its own live test
- **What was wrong:** the comparison called the fully Linux approach C, but the question listed it as A, because the skill said to put the recommendation first. An answer of "A" could have been recorded as the wrong decision. The test agent also wrote comments into the test code, which [D17](#d17-no-comments-in-source-code-or-configuration) rules out.
- **Result:** the skills and the agent now keep the letters of the comparison and put explanations into documents
- **Checked by:** not checked again with a new run

## D36: Details the agent chose for the pipeline and chart skills

- **Date and turn:** 2026-12-31, [turn 2](log/sessions/2026-12-31-3ee9ef75.md#turn-2)
- **Type:** decision
- **Decided by:** agent's proposal, accepted by the developer in [turn 5](log/sessions/2026-12-31-3ee9ef75.md#turn-5)
- **Developer's words:** "i checked the D34 and also agree with D36 D37"
- **Choices and why:**
  - the templates are generalised from this repository's own workflows and chart, because those were already reviewed
  - the pipeline template publishes from `main`, not from a feature branch
  - it has an extra job that runs the container checks against the built image
- **Checked by:** `actionlint` 1.7.12 only rejects `queue`, as in [D30](#d30-dont-publish-an-image-for-changes-outside-the-application). `helm lint` passes, and 4 of 4 manifests match the Kubernetes and Gateway API schemas. The extra job never ran on GitHub, and the chart was never installed.

## D37: The tracker deletes logs that were recorded on another computer

- **Date and turn:** 2026-12-31, [turn 4](log/sessions/2026-12-31-3ee9ef75.md#turn-4)
- **Type:** agent mistake
- **Decided by:** agent, which found it; the developer agreed in [turn 5](log/sessions/2026-12-31-3ee9ef75.md#turn-5)
- **What was wrong:** `track.py sync` rebuilds the log only from the transcripts on the current computer and deletes every other generated session log. The eight earlier sessions were recorded on another computer, so running it here would have removed them.
- **Result:** this session was rendered with the tracker's own code into a temporary folder, then added to the existing log. Tracking was off, so there are no file snapshots for it.
- **Status:** the tracker was not fixed at this point; see D38
- **Checked by:** the eight earlier session files are unchanged in git

## D38: Keep the logs of other computers when the tracker runs

- **Date and turn:** 2026-12-31, [turn 5](log/sessions/2026-12-31-3ee9ef75.md#turn-5)
- **Type:** decision
- **Decided by:** agent's proposal, accepted by the developer; the agent chose how
- **Developer's words:** "yes, fixed it"
- **Why:** otherwise the next sync on the other computer would have removed the log of this session, see D37
- **Result:** a session without a transcript or a saved copy on the current computer is kept as it is. Every session log now carries its own tool counts, so that `toolchain.md` can be added up without the transcripts. `track.py exclude` still removes a session.
- **Consequence:** the eight older logs got their counts once, by a script, from their own text. The tracker had not recorded there which models the subagents used, so the agent assigned those four counts by the type of subagent in each session.
- **Checked by:** a new test fails on the old script and passes on the new one; all 9 tests pass. The recovered counts add up to exactly the totals that were committed before. After a real sync on this computer, all nine sessions are still there. Not tried on the other computer.

## D39: Work only on documents from now on

- **Date and turn:** 2026-12-31, [turn 5](log/sessions/2026-12-31-3ee9ef75.md#turn-5)
- **Type:** decision
- **Decided by:** developer
- **Developer's words:** "we will work with document only from now"
- **Why:** not stated
- **Consequence:** the tracker fix in D38 is the last code change. The agent reads this as: application, tests, pipeline, chart, skills and scripts stay as they are, not confirmed.
- **Checked by:** not applicable
