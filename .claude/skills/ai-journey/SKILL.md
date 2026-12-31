---
name: ai-journey
description: Track the developer's prompts and decisions, the agent's actions, and every file change while working on the senior-devops-engineer take-home task, and turn them into its required ai-journey/ folder. Use this skill at the start of any work in senior-devops-engineer (refactoring, Dockerfile, pipeline or Helm chart, runbook, README), whenever the developer chooses between options, corrects or overrides the agent, or rejects a suggestion there, and before committing or submitting. Also use it when the user mentions the AI journey, the prompt log, the decision log, tracking, or asks what was changed, by whom, or why.
---

# AI journey tracker

The take-home task requires an `ai-journey/` folder and weighs it on par with the code. The
reviewers want to see how the developer directed the AI and checked its output, so the record has to
be complete and true. A script does the complete part. You do the part that needs judgment.

| File in `senior-devops-engineer/ai-journey/` | Written by | Holds |
| --- | --- | --- |
| `log/developer.md` | script | every prompt, answer, approval, rejection and interruption |
| `log/sessions/*.md` | script | per turn: prompt, agent actions, files changed, commits |
| `log/toolchain.md` | script | models, skills, MCP servers, subagents and tools used |
| `decisions.md` | you, as you work | what was decided, by whom, and why |
| `README.md` | you and the developer, at the end | the write-up for reviewers |

Never edit `log/` by hand: it is rebuilt from Claude Code's transcripts and the edits would be lost.
Sessions recorded on another computer have no transcript here, so they are kept as they are. After a merge
conflict in `developer.md` or `toolchain.md`, keep every session section and run `track.py sync`.

The script is `.claude/skills/ai-journey/scripts/track.py`, run with `python3` from the repository
root. Run it without arguments for the full command list.

## When you start work

Run `track.py status`.

- **On:** carry on. The log updates itself when each turn ends.
- **Off:** tell the developer, and offer `track.py install`. It adds three hooks to
  `.claude/settings.local.json`: a reminder to Claude at session start, and a file snapshot at every
  prompt and at the end of every turn in this repository. Install only with their agreement, because it changes how their Claude Code behaves.
  Without it, `track.py sync` still recovers prompts and actions from the transcripts, but not who
  changed which file outside the Write and Edit tools.
- **Last hook failed:** fix that first. A gap in the snapshots can't be filled in later.

## While you work: record decisions

Add an entry to `decisions.md` in the same turn when:

- the developer picks an approach, sets a constraint, or accepts or rejects a proposal;
- the developer corrects or overrides you (`override`);
- you find that you, or another AI tool, were wrong (`agent mistake`), even if nobody else noticed;
- you make a choice yourself that a reviewer could question, such as a base image or a project split.

Skip routine steps; the log already has them. Ten entries that matter are worth more to a reviewer
than sixty that don't.

Run `track.py sync` first. It prints the link of the current turn. Then append:

```markdown
## D4: Give the Windows modules their own host project

- **Date and turn:** 2026-12-30, [turn 7](log/sessions/2026-12-30-a497bec3.md#turn-7)
- **Type:** decision | override | agent mistake
- **Decided by:** developer | agent's proposal, accepted by the developer | agent, not confirmed
- **Developer's words:** "keep the windows stuff working, just don't ship it in the linux image"
- **Options:** separate host project; `#if` guards (the task discourages them)
- **Why:** the Linux host no longer references a Windows-only project
- **Checked by:** `dotnet build` of the Linux host on Linux, 0 errors
```

These entries stand as evidence of the developer's judgment, so accuracy matters more than polish:

- Quote the developer exactly. Leave the line out if they said nothing on the point.
- Give only reasons that were stated or that you acted on. If the developer gave none, write "not
  stated" and ask when it is natural to. An invented reason will come apart in the follow-up interview.
- Don't credit the developer with a choice you made. Silence is not acceptance: use "agent, not
  confirmed".
- Write "not checked" when nothing was checked.
- When a decision is reversed, add a new entry that points to the old one. Changing course is part of
  the journey.

## When the developer asks what changed

`log/sessions/` lists the files changed in each turn, split into changes before the prompt (made
outside a Claude turn, normally by the developer) and during the turn. For the full patch, run
`track.py diff 2026-12-30-a497bec3#turn-2`. Edits the developer makes while the agent is working count
as "during the turn", as do edits from a second session running at the same time. Say so if it matters.

## Before committing or submitting

1. Run `track.py sync`, then `track.py check`. The log quotes real commands and prompts, and the
   repository may be public. Known secret formats, email addresses and the home folder path are removed
   automatically, but this is pattern matching, so also tell the developer to read the log themselves.
2. If a session has nothing to do with the task or is private, offer `track.py exclude SESSION`.
3. Commit only if the developer asks.

For the write-up, draft `ai-journey/README.md` with these four sections, which the top-level README
asks for:

- **The plan:** the plan worked from, linked or copied as it was, and what changed along the way.
- **The prompts:** the 5 to 10 that steered the work, quoted exactly, with a line on what each led to
  and a link to its turn.
- **The toolchain:** from `log/toolchain.md`, with what each was for. Leave out what wasn't used.
- **Judgment:** where AI helped, where it was wrong, and where the developer overrode it.

The judgment section is the developer's own assessment. List the relevant `decisions.md` entries as
evidence, ask for their view, and write it from their answer. Don't write opinions on their behalf.
