import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
from rag_engine import LocalRAGEngine

DB_PATH = ROOT / "rag_data" / "rag_index.db"


@unittest.skipUnless(DB_PATH.exists(), "rag_index.db not built locally")
class RagTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rag = LocalRAGEngine(DB_PATH)

    def test_chinese_coding_queries_match_indexed_refs(self):
        _, codes_sort = self.rag.retrieve_hybrid("编写8086程序实现冒泡排序", code_k=1)
        self.assertEqual(len(codes_sort), 1)
        self.assertIn("bubble_sort", codes_sort[0]["source_file"])

        _, codes_leap = self.rag.retrieve_hybrid("判断输入的年份是否为闰年", code_k=1)
        self.assertEqual(len(codes_leap), 1)
        self.assertIn("leap_year", codes_leap[0]["source_file"])

    def test_lab_lookup_respects_format_and_no_tf_leak(self):
        specs_exe, codes_exe = self.rag.retrieve_hybrid(
            "实验2.2 查找字符串", code_k=1, prefer_fmt="标准16位 EXE (MASM/JWasm -mz)"
        )
        self.assertEqual(len(specs_exe), 1)
        self.assertEqual(len(codes_exe), 1)
        self.assertIn("_exe", codes_exe[0]["source_file"])
        self.assertNotIn("tf", specs_exe[0])
        self.assertNotIn("tf", codes_exe[0])

        _, codes_com = self.rag.retrieve_hybrid(
            "实验2.2 查找字符串", code_k=1, prefer_fmt="COM 程序 (.model tiny / org 100h)"
        )
        self.assertIn("_com", codes_com[0]["source_file"])

        specs24, codes24 = self.rag.retrieve_hybrid("实验2.4 电话号码表", code_k=1)
        self.assertEqual(len(specs24), 1)
        self.assertEqual(len(codes24), 1)

    def test_non_search_tasks_do_not_pull_lab22_search(self):
        common = (
            "请用 8086 汇编语言编写完整的 16 位 DOS 程序，包含完整的数据段、代码段和堆栈段，"
            "关键指令添加注释，从键盘输入以回车结束的字符串，结果以十进制显示在屏幕上，最后返回 DOS。"
            "与母题一样，输入缓冲区使用 INT 21H / AH=0AH。\n"
        )
        for q in (
            "把连续出现的一段大写字母看作一个大写字母块，统计共有多少个大写字母块。",
            "忽略其中所有非数字字符，把每个数字字符对应的数值累加起来并输出。",
            "从键盘输入一行英文句子，统计句子中的单词个数。",
        ):
            specs, _ = self.rag.retrieve_hybrid(common + q, code_k=1)
            for s in specs:
                self.assertNotIn("实验 2.2", s["location"], f"Unexpected SEARCH spec for: {q}")
