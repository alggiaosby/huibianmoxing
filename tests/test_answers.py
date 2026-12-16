import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
from answering import classify, prepare, repair, extract_asm_code
from asm_checker import detect_target_mode


class AnswerTests(unittest.TestCase):
    def test_questions(self):
        self.assertEqual(classify("计算物理地址"), "计算")
        self.assertEqual(classify("分析这段代码的执行结果"), "读程序")
        self.assertNotIn("EXE", prepare("什么是物理地址？", fmt="EXE")[0][2])

    def test_course_tasks(self):
        for line in (ROOT / "data/sft/test_eval.jsonl").read_text("utf8").splitlines():
            row = json.loads(line)
            expected = "纠错" if row["topic"] == "jwasm_bugfix" else "编程"
            self.assertEqual(classify(row["instruction"]), expected, row["id"])

    def test_repair(self):
        code = ".8086\n" + "    NOP\n"*1700 + "END START"
        self.assertEqual(extract_asm_code(repair("题目", code, "error")[2]), code)
        self.assertEqual(extract_asm_code("```asm\n.8086\n"), "")
        self.assertEqual(detect_target_mode("; org 100h\n.model small"), "EXE")
