import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from answering import extract_asm_code
from dos_io import diagnostics
from annotations import annotate, annotated_reply


class DosTests(unittest.TestCase):
    def test_annotations(self):
        raw = "MSG DB ';','$'\nLEA DX, MSG ; 输出正确值\nMOV AH,02H\nINT 21H\n"
        final = extract_asm_code(annotated_reply("```asm\n"+raw+"```\n"))
        self.assertIn("';','$'", final)
        self.assertNotIn("输出正确值", final)
        self.assertIn("偏移地址", final)
        self.assertIn("输出 DL", final)
        self.assertIn("DL", " ".join(diagnostics(final)))
        self.assertIn("取决于", annotate("MOV AH,9\nJMP X\nX: INT 21H"))
        self.assertEqual(annotate(final),final)

    def test_dos_errors(self):
        code = """INBUF DB 1,0,1 DUP(0)
CRLF DB 0DH,0AH
LEA DX, INBUF
MOV AH,0AH
INT 21H
LEA DX, INBUF+2
MOV AH,02H
INT 21H
LEA DX, CRLF
MOV AH,09H
INT 21H"""
        errors = diagnostics(code, "添加注释", "使用 REPZ CMPSB")
        for key in ("DL", "CRLF", "容量", "注释", "CMPSB"):
            self.assertIn(key, " ".join(errors))
