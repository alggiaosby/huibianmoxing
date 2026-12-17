import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from answering import extract_asm_code
from asm_checker import check_asm_with_jwasm
from dos_io import diagnostics
from range_count import preset, bounds, plan

ROOT = Path(__file__).resolve().parents[1]
JWASM = ROOT / "tools" / "JWASM.EXE"


class RangeTests(unittest.TestCase):
    def test_intervals(self):
        for phrase, expected in [("大写字母 A～Z","AZ"),("从 a 到 x","ax"),("小写字母","az"),("数字2-8","28"),("'B' 至 'P'","BP")]:
            q = "从键盘输入一行字符，统计"+phrase+"的个数并输出"
            self.assertEqual(bounds(q),tuple(expected))
            self.assertIn("CMP AL, '"+expected[1]+"'",preset(q))

    def test_other_tasks(self):
        for phrase in ("大写字母 a-x","A-z","z-a","A-X和0-9","分别统计大写和标点","大写字母的个数，用十六进制输出","A-Z各自出现次数"):
            self.assertFalse(preset("输入一串字符，统计"+phrase))
        self.assertFalse(preset("输入一行字符，统计A-Z的个数", "COM"))
        # Explicit COM in Chinese prompt must NOT be hijacked into an EXE template.
        self.assertFalse(preset("写一个COM程序，输入一行字符串统计大写字母个数"))
        self.assertFalse(preset("写一个 .COM 格式程序，输入一行字符串统计大写字母个数"))
        # Course labs and single-char tasks must fall back to LLM.
        self.assertFalse(preset("请完成实验 2.3 分类统计字符个数（COUNT_CHAR）：输入一行按字母数字其他统计"))
        self.assertFalse(preset("从键盘输入一个小写字母，将其转换为大写字母并显示在屏幕上"))

    def test_different_outputs(self):
        self.assertEqual([x[0] for x in plan("输入一串字符，分别统计大写和小写")], ["大写","小写"])
        self.assertEqual(len(plan("读入一行，分别统计大写字母、小写字母、数字和空格")),4)
        self.assertEqual(len(plan("键入一串字符，求字母和数字的总数")),1)
        self.assertTrue(preset("输入一行，统计元音字母的数量"))
        for q in ("输入一行统计每个字母的次数", "输入字符串，统计数字和字母",
                  "输入一行统计大写字母，按十六进制输出"):
            self.assertFalse(preset(q))

    def test_four_axes_full_prompts_assemble(self):
        common = (
            "请用 8086 汇编语言编写完整的 16 位 DOS 程序，包含完整的数据段、代码段和堆栈段，"
            "关键指令添加注释，从键盘输入以回车结束的字符串，结果以十进制显示在屏幕上，最后返回 DOS。"
            "与母题一样，输入缓冲区使用 INT 21H / AH=0AH。\n"
        )
        prompts = [
            "从键盘输入一串以回车结束的字符，统计其中小写字母 a～z 的个数，并把结果显示在屏幕上。",
            "从键盘输入一串以回车结束的字符，统计其中数字字符 0～9 的个数，并把结果显示在屏幕上。",
            "从键盘输入一串以回车结束的字符，分别统计其中大写字母、小写字母、数字字符 0～9 的个数，按顺序分三行显示这三个十进制结果。",
            "从键盘输入一串以回车结束的英文字符，统计其中元音字母 A、E、I、O、U 的出现次数，不区分大小写，并把结果显示在屏幕上。",
            "从键盘输入一串以回车结束的字符。把连续出现的一段大写字母看作一个“大写字母块”，统计共有多少个大写字母块。例如 ABcDE F 中共有 3 个大写字母块：AB、DE、F。",
            "从键盘输入一串以回车结束的字符，把其中所有小写字母 a～z 转换为大写字母，其他字符保持不变。然后分两行输出：第一行输出转换后的整个字符串，第二行输出被转换的字符个数。",
            "从键盘输入一串以回车结束的字符，忽略其中所有非数字字符，把每个数字字符 '0'～'9' 对应的数值累加起来，并将累加结果以十进制形式显示在屏幕上。",
            "从键盘输入一行以回车结束的英文句子，单词之间用一个或多个空格分隔。统计句子中的单词个数，并以十进制形式显示。",
        ]
        for idx, q in enumerate(prompts, start=1):
            ans = preset(common + q)
            self.assertTrue(ans, f"Q{idx} should match composable template")
            code = extract_asm_code(ans)
            chk = check_asm_with_jwasm(code, JWASM)
            self.assertTrue(chk["ok"], f"Q{idx} failed JWasm: {chk['message']}")
            self.assertEqual(diagnostics(code, common + q, ans.replace(code, "")), [], f"Q{idx} had diagnostics")
