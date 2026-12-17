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

    def test_annotated_reply_fences_and_extra_ops(self):
        reply = (
            "```asm\n.8086\nMOV AX, 1\n```\n\n"
            "### 说明\nMOV AX, 1 把立即数 1 送入 AX。\nINT 21H 调用 DOS。\n"
        )
        out = annotated_reply(reply)
        tail = out.split("```")[-1]
        self.assertNotIn("含义需核对", tail)
        self.assertIn("MOV AX, 1 把立即数 1 送入 AX。", tail)

        multi = "```python\nprint(1)\n```\n中间说明\n```asm\nREP MOVSW\nDAA\nCLI\nIRET\n```\n末尾说明\n"
        out_m = annotated_reply(multi)
        self.assertIn("print(1)", out_m)
        self.assertNotIn("print(1)  ;", out_m)
        self.assertIn("中间说明\n```asm\n", out_m)
        self.assertNotIn("含义需核对", out_m)

    def test_diagnostics_precision_and_recall(self):
        # 1. Semicolon inside string literal & multi-line DB ending with '$' must NOT false-warn.
        valid_code = """.8086
DATA SEGMENT
    MSG DB 'Hello;world$'
    HDR DB 'Line1', 0DH, 0AH
        DB 'Line2$'
DATA ENDS
CODE SEGMENT
START:
    LEA DX, MSG
    MOV AH, 09H
    INT 21H
    MOV AH, 09H
    LEA DX, HDR
    INT 21H
CODE ENDS
END START"""
        self.assertEqual(diagnostics(valid_code, "", "无法直接用 REPZ CMPSB，改为逐字符比较。"), [])

        # 2. Reordered MOV AH before LEA DX, MOV DX OFFSET with 02H, labeled line, and undefined CALL MUST warn.
        buggy_code = """.8086
DATA SEGMENT
    CRLF DB 0DH, 0AH
DATA ENDS
CODE SEGMENT
START:
    SHOW: MOV AH, 09H
    LEA DX, CRLF
    INT 21H
    MOV DX, OFFSET CRLF
    MOV AH, 02H
    INT 21H
    CALL PRINT_U16
CODE ENDS
END START"""
        warns = " ".join(diagnostics(buggy_code, "", "【程序检查】\n说明提到程序中未出现的 CMPSB"))
        self.assertIn("CRLF", warns)
        self.assertIn("DL", warns)
        self.assertIn("PRINT_U16", warns)
        self.assertNotIn("CMPSB", warns)
