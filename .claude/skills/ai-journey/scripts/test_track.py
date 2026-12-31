"""Run: python3 .claude/skills/ai-journey/scripts/test_track.py

Each test builds a throwaway repository and Claude config folder, so nothing real is touched."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SID = "11111111-2222-3333-4444-555555555555"
# Built from pieces so that secret scanners do not flag this file.
TOKEN = "github" + "_pat_" + "A1b2C3d4E5f6G7h8"


class TrackTest(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.repo = os.path.join(self.tmp, "repo")
        self.script = os.path.join(self.repo, ".claude/skills/ai-journey/scripts/track.py")
        os.makedirs(os.path.dirname(self.script))
        os.makedirs(self.repo + "/senior-devops-engineer")
        shutil.copy(os.path.join(HERE, "track.py"), self.script)
        self.env = dict(os.environ, CLAUDE_CONFIG_DIR=self.tmp + "/cfg", GIT_CONFIG_GLOBAL="/dev/null")
        self.git("init", "-q")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--allow-empty", "-m", "initial")
        slug = "".join(c if c.isalnum() else "-" for c in self.repo)
        self.transcript = f"{self.tmp}/cfg/projects/{slug}/{SID}.jsonl"
        os.makedirs(os.path.dirname(self.transcript))
        self.clock = 0

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.repo, check=True, env=self.env)

    def run_track(self, *args, stdin="", ok=True):
        p = subprocess.run([sys.executable, "-B", self.script, *args], cwd=self.repo, env=self.env, input=stdin, capture_output=True, text=True)
        if ok:
            self.assertEqual(p.returncode, 0, p.stderr)
        return p

    def hook(self, event, prompt_id):
        return self.run_track("hook", stdin=json.dumps({"hook_event_name": event, "session_id": SID, "prompt_id": prompt_id, "transcript_path": self.transcript}))

    def write(self, name, text):
        with open(f"{self.repo}/senior-devops-engineer/{name}", "w") as f:
            f.write(text)

    def add(self, **record):
        self.clock += 1
        record = {"uuid": f"u{self.clock}", "cwd": self.repo, "timestamp": f"2026-01-01T10:00:{self.clock:02d}.000Z", **record}
        with open(self.transcript, "a") as f:
            f.write(json.dumps(record) + "\n")

    def prompt(self, text, pid="p1", **extra):
        self.add(type="user", promptId=pid, message={"role": "user", "content": text}, **extra)

    def call(self, tool, inp, output="ok", error=False, **extra):
        self.add(type="assistant", message={"model": "m", "content": [{"type": "tool_use", "id": f"t{self.clock}", "name": tool, "input": inp}]})
        self.add(type="user", message={"role": "user", "content": [{"type": "tool_result", "tool_use_id": f"t{self.clock - 1}", "is_error": error, "content": output}]}, **extra)

    def log(self, name=f"sessions/2026-01-01-{SID[:8]}.md"):
        with open(f"{self.repo}/senior-devops-engineer/ai-journey/log/{name}") as f:
            return f.read()

    def test_developer_choices_are_recorded(self):
        self.prompt("containerise it")
        self.call("AskUserQuestion", {"questions": [{"question": "Base image?", "options": [{"label": "chiseled"}, {"label": "alpine"}]}]},
                  toolUseResult={"answers": {"Base image?": "chiseled"}, "annotations": {"Base image?": {"notes": "smaller"}}})
        self.call("AskUserQuestion", {"questions": [{"question": "Bonus?"}]}, output="They picked Helm")
        self.call("Bash", {"command": "rm x", "description": "Remove x"}, error=True,
                  output="The user doesn't want to proceed with this tool use. To tell you how to proceed, the user said:\nkeep that file")
        self.call("ExitPlanMode", {"plan": "1. split hosts"}, toolUseResult={"plan": "1. split hosts"})
        self.add(type="attachment", attachment={"type": "queued_command", "commandMode": "prompt", "prompt": "use net8"})
        self.add(type="user", message={"role": "user", "content": [{"type": "text", "text": "[Request interrupted by user]"}]})
        self.run_track("sync")
        for text in (self.log(), self.log("developer.md")):
            for want in ("Base image? → **chiseled** (note: smaller) · offered: chiseled, alpine", "They picked Helm", "Rejected Bash (Remove x)",
                         "> keep that file", "Approved the proposed plan", "> use net8", "Interrupted the agent"):
                self.assertIn(want, text)
        self.assertIn("1. split hosts", self.log())
        self.assertIn("**denied**", self.log())

    def test_harness_messages_are_not_developer_prompts(self):
        self.prompt("real prompt")
        self.prompt("skill body", isMeta=True)
        self.prompt("summary", isCompactSummary=True)
        self.prompt("<task-notification>done</task-notification>")
        self.prompt("background", origin={"kind": "task-notification"})
        self.prompt("<bash-input>ls</bash-input>")
        self.run_track("sync")
        text = self.log("developer.md")
        self.assertEqual(text.count("### [Turn"), 2)
        self.assertIn("> ! ls", text)

    def test_edits_are_attributed_by_when_they_happened(self):
        self.run_track("install")
        self.write("dev.txt", "1\n")
        self.prompt("go")
        self.hook("UserPromptSubmit", "p1")
        self.write("agent.txt", "1\n")
        self.hook("UserPromptSubmit", "p1")  # a message sent mid-turn fires the hook again
        self.write("agent2.txt", "1\n")
        self.hook("Stop", "p1")
        before, during = self.log().split("**Files changed during the turn**")
        self.assertIn("dev.txt", before)
        self.assertNotIn("agent", before)
        self.assertIn("agent.txt", during)
        self.assertIn("agent2.txt", during)
        self.assertNotIn("dev.txt", during)
        self.assertIn("+++ b/senior-devops-engineer/agent.txt", self.run_track("diff", f"2026-01-01-{SID[:8]}#turn-1").stdout)

    def test_interrupted_turn_is_not_credited_to_the_developer(self):
        self.run_track("install")
        self.prompt("one", "p1")
        self.hook("UserPromptSubmit", "p1")
        self.write("half.txt", "1\n")
        self.prompt("two", "p2")
        self.hook("UserPromptSubmit", "p2")
        self.hook("Stop", "p2")
        self.assertIn("the previous turn did not finish", self.log())

    def test_secrets_are_removed_and_code_is_kept(self):
        self.prompt(f"push to https://me:{TOKEN}@github.com/a/b as jo@corp.io with password=Hunter2xx")
        self.call("Bash", {"command": f"curl -H 'Authorization: Bearer abcdef0123456789' --token {TOKEN[:20]}\n"
                                      f"ls skills/synced/{SID}_{SID}/x\n"
                                      "TOKEN=$(get)\npassword: ${{ secrets.DB }}\nuses: actions/checkout@v4\nx@sha256:abc"})
        self.run_track("sync")
        text = self.log()
        for bad in (TOKEN, SID + "_" + SID, TOKEN[:20], "jo@corp.io", "Hunter2xx", "abcdef0123456789"):
            self.assertNotIn(bad, text)
        for good in ("TOKEN=$(get)", "${{ secrets.DB }}", "actions/checkout@v4", "x@sha256:abc", "github.com/a/b"):
            self.assertIn(good, text)
        self.run_track("check")
        self.write("ai-journey/decisions.md", f"line\nuse {TOKEN}\n")
        p = self.run_track("check", ok=False)
        self.assertEqual(p.returncode, 1)
        self.assertIn("decisions.md:2: GitHub token", p.stdout)
        self.assertNotIn(TOKEN, p.stdout + p.stderr)

    def test_exclude_forks_and_deleted_transcripts(self):
        self.prompt("one")
        shutil.copy(self.transcript, self.transcript.replace("1111", "9999", 1))
        self.run_track("sync")
        self.assertEqual(self.log("developer.md").count("> one"), 1)
        os.remove(self.transcript)
        self.run_track("sync")
        self.assertEqual(self.log("developer.md").count("> one"), 1)
        self.run_track("exclude", SID[:8])
        self.run_track("exclude", "99991111")
        self.assertNotIn("> one", self.log("developer.md"))

    def test_sessions_from_another_computer_are_kept(self):
        other = "77777777-2222-3333-4444-555555555555"
        self.prompt("first computer")
        self.call("Bash", {"command": "ls", "description": "List"})
        self.run_track("sync")
        shutil.rmtree(self.repo + "/.git/ai-journey")
        os.remove(self.transcript)
        self.transcript = self.transcript.replace(SID, other)
        self.prompt("second computer")
        self.call("Bash", {"command": "ls", "description": "List"})
        before = self.log()
        for _ in range(2):
            self.run_track("sync")
            self.assertEqual(self.log(), before)
            developer = self.log("developer.md")
            self.assertEqual(developer.count("## Session "), 2)
            self.assertLess(developer.index("> first computer"), developer.index("> second computer"))
            self.assertIn("- `Bash`: 2\n", self.log("toolchain.md"))
        self.run_track("exclude", SID[:8])
        self.assertNotIn("> first computer", self.log("developer.md"))
        self.assertIn("- `Bash`: 1\n", self.log("toolchain.md"))
        self.assertFalse(os.path.exists(f"{self.repo}/senior-devops-engineer/ai-journey/log/sessions/2026-01-01-{SID[:8]}.md"))
        self.assertIn("> second computer", self.log("developer.md"))

    def test_hooks_do_nothing_on_a_branch_without_the_script(self):
        self.run_track("install")
        with open(self.repo + "/.claude/settings.local.json") as f:
            hooks = json.load(f)["hooks"]
        commands = {e: hooks[e][0]["hooks"][0]["command"] for e in ("SessionStart", "UserPromptSubmit", "Stop")}

        def run(event):
            return subprocess.run(["sh", "-c", commands[event]], cwd=self.repo, env=self.env, capture_output=True, text=True,
                                  input=json.dumps({"hook_event_name": event, "session_id": SID, "prompt_id": "p1"}))

        self.assertIn("ai-journey", run("SessionStart").stdout)
        os.remove(self.script)
        for event in commands:
            p = run(event)
            self.assertEqual((p.returncode, p.stdout, p.stderr), (0, "", ""), event)

    def test_install_keeps_other_settings_and_failures_do_not_block(self):
        path = self.repo + "/.claude/settings.local.json"
        mine = {"model": "x", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "mine"}]}]}}
        with open(path, "w") as f:
            json.dump(mine, f)
        self.run_track("install")
        self.assertIn("Automatic tracking: on", self.run_track("status").stdout)
        p = self.run_track("hook", stdin="not json")
        self.assertIn("systemMessage", p.stdout)
        self.assertIn("LAST HOOK FAILED", self.run_track("status").stdout)
        self.assertIn("ai-journey skill", self.hook("SessionStart", None).stdout)
        self.assertEqual(self.hook("UserPromptSubmit", "p1").stdout, "")  # stdout would reach the model
        self.assertNotIn("FAILED", self.run_track("status").stdout)
        self.run_track("uninstall")
        with open(path) as f:
            self.assertEqual(json.load(f), mine)


if __name__ == "__main__":
    unittest.main()
