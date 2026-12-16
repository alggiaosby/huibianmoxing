import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from range_count import preset, bounds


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

    def test_different_outputs(self):
        from range_count import plan
        self.assertEqual([x[0] for x in plan("输入一串字符，分别统计大写和小写")], ["大写","小写"])
        self.assertEqual(len(plan("读入一行，分别统计大写字母、小写字母、数字和空格")),4)
        self.assertEqual(len(plan("键入一串字符，求字母和数字的总数")),1)
        for q in ("输入一行统计每个字母的次数", "输入字符串，统计数字和字母",
                  "输入一行，统计元音字母的数量", "输入一行统计大写字母，按十六进制输出"):
            self.assertFalse(preset(q))
