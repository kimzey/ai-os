import datetime as dt
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HOOK = REPO / ".claude" / "hooks" / "log-prompt.sh"


def run_hook(root: Path, prompt: str, extra_env=None):
    env = dict(os.environ, KB_ROOT=str(root))
    if extra_env:
        env.update(extra_env)
    subprocess.run(["bash", str(HOOK)], input=json.dumps({"prompt": prompt}),
                   text=True, env=env, capture_output=True, timeout=30)


class LogPromptFilterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def logfile(self):
        now = dt.datetime.now()
        return self.root / "kb" / "sessions" / f"{now:%Y-%m}" / f"{now:%Y-%m-%d}.md"

    def test_real_prompt_logged(self):
        run_hook(self.root, "แก้ bug ต่อจากเมื่อวาน")
        self.assertIn("แก้ bug ต่อจากเมื่อวาน", self.logfile().read_text(encoding="utf-8"))

    def test_agent_message_not_logged_and_no_file_created(self):
        run_hook(self.root, '<agent-message from="verify-x">huge report</agent-message>')
        self.assertFalse(self.logfile().exists())

    def test_skill_loader_not_logged(self):
        run_hook(self.root, "Base directory for this skill: /Users/you/.claude/skills/handoff")
        self.assertFalse(self.logfile().exists())

    def test_autonomous_loop_sentinel_still_filtered(self):
        run_hook(self.root, "<<autonomous-loop>> tick")
        self.assertFalse(self.logfile().exists())

    def test_pan_cron_guard_skips_real_prompt(self):
        run_hook(self.root, "แก้ bug ต่อจากเมื่อวาน", extra_env={"KB_CRON": "1"})
        self.assertFalse(self.logfile().exists())

    def test_task_notification_not_logged(self):
        run_hook(self.root, "<task-notification>\n<task-id>abc</task-id>\n</task-notification>")
        self.assertFalse(self.logfile().exists())

    def test_system_notification_not_logged(self):
        run_hook(self.root, "[SYSTEM NOTIFICATION - NOT USER INPUT]\nbackground task done")
        self.assertFalse(self.logfile().exists())

    def test_interrupt_marker_not_logged(self):
        run_hook(self.root, "[Request interrupted by user]")
        self.assertFalse(self.logfile().exists())

    def test_review_bot_templates_not_logged(self):
        run_hook(self.root, "Review this merge request: https://gitlab/x/-/merge_requests/1")
        run_hook(self.root, "Re-review this merge request after the developer pushed fixes: !12")
        self.assertFalse(self.logfile().exists())

    def test_hand_typed_re_review_still_logged(self):
        run_hook(self.root, "Re-review my auth design please")
        self.assertIn("Re-review my auth design please",
                      self.logfile().read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
