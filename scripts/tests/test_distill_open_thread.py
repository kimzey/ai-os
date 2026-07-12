import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import distill_session as ds


class CleanPromptInterruptTests(unittest.TestCase):
    def test_interrupt_marker_dropped(self):
        self.assertEqual(ds._clean_prompt("[Request interrupted by user]"), "")

    def test_interrupt_for_tool_use_dropped(self):
        self.assertEqual(ds._clean_prompt("[Request interrupted by user for tool use]"), "")

    def test_prompt_mentioning_interrupt_kept(self):
        p = "ทำไม log มี [Request interrupted by user] เต็มไปหมด"
        self.assertEqual(ds._clean_prompt(p), p)


class PickOpenThreadTests(unittest.TestCase):
    def test_skips_bare_acks_and_continue_verbs(self):
        prompts = ["แก้ resume brief ให้โชว์ paused ด้วย", "ทำต่อเลย", "โอเค", "y"]
        self.assertEqual(ds._pick_open_thread(prompts),
                         "แก้ resume brief ให้โชว์ paused ด้วย")

    def test_skips_handoff_and_review_bot_templates(self):
        prompts = ["ปรับ health report ให้ rolling", "create handoff for next chat",
                   "Review this merge request: !123"]
        self.assertEqual(ds._pick_open_thread(prompts),
                         "ปรับ health report ให้ rolling")

    def test_all_junk_returns_empty(self):
        self.assertEqual(ds._pick_open_thread(
            ["continue", "ok", "Re-review this merge request after fixes: !12"]), "")

    def test_empty_prompts(self):
        self.assertEqual(ds._pick_open_thread([]), "")

    def test_real_prompt_containing_junk_word_kept(self):
        prompts = ["continue ทำ feature X โดยเริ่มจาก schema"]
        self.assertEqual(ds._pick_open_thread(prompts),
                         "continue ทำ feature X โดยเริ่มจาก schema")

    def test_thai_ack_with_politeness_tails_skipped(self):
        prompts = ["วาง schema ตาราง orders ให้หน่อย",
                   "ทำต่อเลยครับ", "แก้เลยครับ", "จัดไปเลย", "โอเคครับ"]
        self.assertEqual(ds._pick_open_thread(prompts),
                         "วาง schema ตาราง orders ให้หน่อย")

    def test_multiline_ack_then_instruction_resumes_from_instruction(self):
        prompts = ["ok\nแก้ pagination ใน order list ต่อ"]
        self.assertEqual(ds._pick_open_thread(prompts),
                         "แก้ pagination ใน order list ต่อ")

    def test_hand_typed_re_review_is_a_real_thread(self):
        prompts = ["Re-review my plan for the cache layer"]
        self.assertEqual(ds._pick_open_thread(prompts),
                         "Re-review my plan for the cache layer")


if __name__ == "__main__":
    unittest.main()
