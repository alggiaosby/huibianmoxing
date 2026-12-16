# 实验 2.1：用表格形式显示字符 SMASCII

已经为本机的 `C:\Program Files (x86)\DOSBox-0.74` 准备好程序，可直接运行。

## 1. 直接查看运行结果

1. 打开本文件所在的 `outputs` 文件夹。
2. 双击 `RUN.CMD`。它会自动打开 DOSBox、挂载当前文件夹并运行 `SMASCII.COM`。
3. 窗口显示 15 行 × 16 列的字符表。程序结束后返回 `C:\>`，结果保留在窗口中，可截图交作业。
4. 在 DOSBox 输入 `SMASCII.COM` 并回车可以再次运行；输入 `EXIT` 并回车可以关闭窗口。

无需把实验文件复制到 Program Files，也无需修改 DOSBox 的全局配置。

## 2. 在现有 DOSBox 窗口中手动操作

如果已经打开 DOSBox，在 `Z:\>` 提示符后逐行输入（每行按回车）：

```text
mount c "%USERPROFILE%\Documents\Codex\2026-10-23\c-program-files-x86-dosbox-0\outputs"
c:
cls
smascii.com
```

若现有的 C 盘已挂载到其他文件夹，可先输入 `Z:`，再输入 `MOUNT -U C`，然后执行以上命令；也可以直接双击 `RUN.CMD`，使用新窗口。

## 3. 修改源码后重新编译

提供了两份语法不同、输出算法相同的源码：

| 文件 | 用途 |
| --- | --- |
| `SMASCII.NSM` | NASM 源码；本次实际编译并运行的是这一版 |
| `SMASCII.ASM` | MASM/TASM 源码；便于按教材工具链编译或阅读、提交 |
| `SMASCII.COM` | 已编译的 DOS 程序，可直接在 DOSBox 中执行 |
| `SMASCII.LST` | NASM 汇编清单，包含机器码和指令偏移 |
| `BUILD.CMD` | 在 Windows 中重新编译 NASM 版本 |
| `RUN.CMD` | 在 Windows 中一键打开 DOSBox 并运行 |
| `LAB.CONF` | 此实验使用的 DOSBox 窗口配置 |
| `TOOLS` | Windows 版 NASM 2.16.03 及其许可证 |
| `ACTUAL.BIN` | DOSBox 实际输出的 495 个原始字节，供核对；不是图片 |
| `DOSBox-result.png` | 本机 DOSBox 实际运行结果的窗口截图 |

本机没有找到 MASM/TASM。现在使用随附的 Windows 版 NASM 编译，生成的 16 位程序在 DOSBox 中执行。

修改并保存 `SMASCII.NSM` 后，在 Windows 双击 `BUILD.CMD`。显示编译成功后，双击 `RUN.CMD` 查看新结果。**BUILD.CMD 需要在 Windows 中运行。**

也可以在 Windows 命令提示符进入此文件夹后执行：

```bat
TOOLS\nasm.exe -f bin SMASCII.NSM -o SMASCII.COM -l SMASCII.LST
```

若课程指定使用 MASM/LINK，需要另外准备能在 DOS 中运行的 MASM 和 LINK。将它们放到挂载文件夹或 DOS 的 PATH 中，在 DOSBox 中执行：

```text
masm SMASCII.ASM;
link SMASCII.OBJ;
SMASCII.EXE
```

若使用 TASM/TLINK，则执行：

```text
tasm SMASCII.ASM
tlink SMASCII.OBJ
SMASCII.EXE
```

这两种教材工具链在本机尚未安装，未进行实际编译验证；已验证的是随附的 NASM/COM 版本。修改 ASM 文件不会自动改变 NASM 版本，两份源码要分别使用对应的编译工具。

## 4. 程序思路与关键指令

1. 将 `DL` 初始化为 `10H`，保存当前要显示的字符码。
2. `CX = 15` 控制行数；每行设置 `SI = 16` 控制字符数。
3. 每个字符用 `MOV AH,02H`、`INT 21H` 输出，输出字符由 `DL` 指定。
4. 两个字符之间输出 `20H` 空格。先用 `PUSH DX` 保存当前字符码，输出空格后用 `POP DX` 恢复，再 `INC DL` 取得下一个字符码。
5. 每行第 16 个字符之后输出 `0DH` 回车和 `0AH` 换行。同样用 `PUSH DX` / `POP DX` 保护当前字符码。
6. 一行结束后 `INC DL`，通过 `LOOP next_row` 开始下一行。最后输出 `FFH` 后 `DL` 会回绕为 `00H`，此时 15 行循环已经结束，不再输出字符。
7. 用 `MOV AX,4C00H`、`INT 21H` 返回 DOS。

对应输出范围：第 1 行 `10H～1FH`，第 2 行 `20H～2FH`，依次递增，第 15 行 `F0H～FFH`。行末没有多余空格。

## 5. 截图中范围的说明

截图写的是“10H—100H”，同时要求 15 行 × 16 列。15 × 16 = 240，而 `FFH - 10H + 1 = 240`，所以本程序使用 **10H～FFH**。

`100H` 等于十进制 256，超出 8 位 `DL` 的范围，不能作为单字节字符码。若将两端都计入，10H～100H 有 241 个数，也无法填入 15 × 16 的表格。

严格说，标准 ASCII 为 00H～7FH；80H～FFH 在本实验中按 DOS 默认的 OEM 扩展字符表显示。部分字符本身为空白（例如 20H 和默认 CP437 中的 FFH），显示为空白是正常现象。

## 6. 已完成的验证

实际启动本机 DOSBox 0.74，在 DOSBox 中执行：

```text
SMASCII.COM > ACTUAL.BIN
```

将结果与预期逐字节比较，全部一致：

- 字符码：10H～FFH，共 240 个，按行递增。
- 分隔空格：每行 15 个，共 225 个。
- 行结束符：15 组 CR/LF，共 30 字节。
- 总计：240 + 225 + 30 = **495 字节**。

NASM 官方来源：[NASM 2.16.03 Windows x64](https://www.nasm.us/pub/nasm/releasebuilds/2.16.03/win64/nasm-2.16.03-win64.zip)。
