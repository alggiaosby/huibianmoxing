# 8086 汇编语言机房 DOSBox 0.74 环境配置与编译运行指令速查手册

> 适用课程：《IBM PC 汇编语言程序设计》（16 位实模式 8086，实验 2.1 ~ 2.4 及通用课堂实验）
> 适用场景：学校机房 Windows 电脑（兼容**无管理员权限、有还原卡、完全断网**环境），使用体验与个人电脑上的 DOSBox 0.74 完全一致。

---

## 第一部分：学校机房 DOSBox 0.74 环境配置指南

### 方案一：U 盘绿色便携版（最推荐，免安装、不怕还原卡、无需管理员权限）

DOSBox 0.74 为纯绿色软件，不依赖 Windows 注册表，将以下约 **4.5 MB** 的文件放进 U 盘即可在任意机房电脑即插即用（可与离线助手 `Asm8086Assistant` 放在同一个 U 盘中）。

#### 1. 准备 U 盘目录（路径严禁包含中文或空格）

在 U 盘根目录新建 `ASM_LAB\` 文件夹，按如下结构拷贝文件：

```text
U:\ASM_LAB\
├── 打开DOSBox.bat              # 双击启动 DOSBox，自动挂载 work\ 为 C:
├── 一键编译并运行.bat          # 把 .ASM 拖到该脚本上，自动用 JWasm 编译并打开 DOSBox 运行
├── dosbox\
│   ├── DOSBox.exe              # 来自本机 C:\Program Files (x86)\DOSBox-0.74\
│   ├── SDL.dll                 # 同上
│   ├── SDL_net.dll             # 同上
│   └── lab.conf                # 便携配置文件（下方提供）
├── tools\
│   └── JWASM.EXE               # 来自本仓库 tools\JWASM.EXE（314 KB，免 LINK 一步出 EXE/COM）
└── work\                       # 存放你的 .ASM 源码、生成的 .EXE/.COM 与 DOS 工具
    └── debug.exe               # 来自课程资料 汇编DOSBOX\debug.exe
    （若老师另发了 MASM.EXE、LINK.EXE、EXE2BIN.EXE、EDIT.COM，也一并放入 work\）
```

#### 2. 创建配置文件 `U:\ASM_LAB\dosbox\lab.conf`

使用记事本保存（编码选 ANSI 或 UTF-8 无 BOM）：

```ini
[sdl]
windowresolution=1024x768
output=opengl

[cpu]
cycles=auto

[autoexec]
mount c ..\work
c:
cls
```

#### 3. 创建快捷启动脚本 `U:\ASM_LAB\打开DOSBox.bat`

```bat
@echo off
cd /d "%~dp0dosbox"
start "" DOSBox.exe -conf lab.conf
```

#### 4. （可选）创建拖拽编译脚本 `U:\ASM_LAB\一键编译并运行.bat`

将任意 `.ASM` 文件（位于 `work\` 目录内）直接拖到这个 `.bat` 上，即可自动判断 EXE/COM、用 `JWASM.EXE` 汇编并弹窗运行：

```bat
@echo off
chcp 65001 >nul
if "%~1"=="" (
    echo 请将一个 .ASM 源文件拖拽到本脚本图标上！
    pause
    exit /b 1
)
set "BASE=%~dp0"
set "WORK=%BASE%work"
set "NAME=%~n1"
copy /y "%~1" "%WORK%\%NAME%.ASM" >nul 2>nul

pushd "%WORK%"
findstr /i /r "^[^;]*org[ ][ ]*100h ^[^;]*\.model[ ][ ]*tiny" "%NAME%.ASM" >nul
if errorlevel 1 (
    "%BASE%tools\JWASM.EXE" -mz "%NAME%.ASM"
    set "OUT=%NAME%.EXE"
) else (
    "%BASE%tools\JWASM.EXE" -bin -Fo="%NAME%.COM" "%NAME%.ASM"
    set "OUT=%NAME%.COM"
)
if errorlevel 1 (
    echo.
    echo [汇编失败] 请根据上方报错信息修改源码！
    popd
    pause
    exit /b 1
)
popd

echo [汇编成功] 正在启动 DOSBox 运行 %OUT% ...
pushd "%BASE%dosbox"
"%BASE%dosbox\DOSBox.exe" -conf lab.conf -c "cls" -c "%OUT%"
popd
```

---

### 方案二：使用机房已安装的 DOSBox（或现场安装）

1. **安装（仅当机房未预装且允许安装时）**：运行课程包中的 `DOSBox0.74-win32-installer.exe`，默认路径一路下一步即可。
2. **手动挂载自己的代码文件夹**：
   假设你的源码在 `E:\ASM_LAB\work`（或机房 `D:\asm`），打开 DOSBox 后在 `Z:\>` 提示符下输入：
   ```text
   mount c E:\ASM_LAB\work
   c:
   dir
   ```
3. **如果 `C:` 已被机房占用（重新挂载）**：
   ```text
   z:
   mount -u c
   mount c E:\ASM_LAB\work
   c:
   ```
4. **设置每次启动自动挂载（仅无还原卡电脑有效）**：
   运行开始菜单中的 `DOSBox 0.74 Options`（配置文件路径 `%LOCALAPPDATA%\DOSBox\dosbox-0.74.conf`），拉到文件最末尾的 `[autoexec]` 节，添加：
   ```ini
   [autoexec]
   mount c E:\ASM_LAB\work
   c:
   cls
   ```

---

## 第二部分：编译 → 链接 → 运行 → 调试完整指令资料

> 文件命名铁律：DOS 严格遵守 **8.3 短文件名规则**（主文件名 ≤ 8 个英文字母/数字，如 `SMASCII.ASM`、`SEARCH.ASM`、`COUNT.ASM`、`PHONE.ASM`），**不能带中文或空格**；文件编码保存为 **ANSI（GBK）** 或 **UTF-8 无 BOM**。

### 一、工具链 A：使用 U 盘自带 `JWASM.EXE`（推荐，一步出可执行文件）

> **注意**：`JWASM.EXE` 是 32 位 Windows 程序，在 **Windows CMD / PowerShell** 中执行编译；生成的 `.EXE` / `.COM` 再切到 **DOSBox** 中运行。

#### 1. 标准 16 位 EXE 程序（`.MODEL SMALL` 或 `DATA/STACK/CODE SEGMENT`）

```bat
:: 1) 在 Windows CMD 进入 work 目录，一步汇编生成 SMASCII.EXE（无需 LINK）
..\tools\JWASM.EXE -mz SMASCII.ASM

:: 可选：同时生成带偏移地址和机器码的列表文件 .LST（写实验报告用）
..\tools\JWASM.EXE -mz -Fl=SMASCII.LST SMASCII.ASM
```

#### 2. 16 位 COM 程序（含 `.MODEL TINY` + `ORG 100H`）

```bat
:: 注意：-bin 默认扩展名是 .BIN，必须通过 -Fo= 指定为 .COM
..\tools\JWASM.EXE -bin -Fo=COUNT.COM COUNT.ASM
```

#### 3. 切到 DOSBox 窗口运行

```text
c:
cls
SMASCII.EXE
```

（若为 COM 程序则输入 `COUNT.COM` 回车；若想把屏幕输出保存为文本以便检查或交作业，输入 `SMASCII.EXE > OUT.TXT`。）

---

### 二、工具链 B：使用机房教材工具链 `MASM + LINK`（全程在 DOSBox 内部运行）

前提：`MASM.EXE`、`LINK.EXE`（COM 另需 `EXE2BIN.EXE`）已放在挂载的 `C:\` 目录或 DOS 的 `PATH` 路径中。

#### 1. 标准 `.EXE` 完整流程（最常用）

```text
masm SMASCII.ASM;
link SMASCII.OBJ;
SMASCII.EXE
```

- 末尾分号 `;` 表示全部使用默认文件名，跳过交互式回车询问；
- 如需生成 `.LST` 列表文件：去掉分号运行 `masm SMASCII.ASM`，依次回车，在 `Source listing [NUL.LST]:` 时输入 `SMASCII.LST` 回车；
- 若 `LINK` 提示 `warning L4021: no stack segment`，可在源码中补充 `.STACK 100h` 或 `STACK SEGMENT STACK` 消除。

#### 2. `.COM` 完整流程（含 `ORG 100H` 且无独立堆栈段）

```text
masm COUNT.ASM;
link COUNT.OBJ;
exe2bin COUNT.EXE COUNT.COM
COUNT.COM
```

#### 3. 若机房安装的是 `TASM + TLINK`

```text
:: EXE 程序
tasm SMASCII.ASM
tlink SMASCII.OBJ
SMASCII.EXE

:: COM 程序
tasm COUNT.ASM
tlink /t COUNT.OBJ
COUNT.COM
```

---

### 三、DOSBox 常用内部命令速查

| 命令 | 说明 | 示例 |
| :--- | :--- | :--- |
| `dir` / `dir /p` | 列出当前目录文件（`/p` 分页显示） | `dir *.asm` |
| `cls` | 清屏 | `cls` |
| `type` | 查看文本/源码内容 | `type out.txt` |
| `del` | 删除旧的 `.OBJ`/`.EXE` 文件 | `del smascii.obj` |
| `cd` | 切换子目录 | `cd exp2` / `cd ..` |
| `mount` / `mount -u` | 挂载或卸载虚拟盘符 | `mount c e:\asm_lab\work` |
| `exit` | 退出 DOSBox | `exit` |

---

### 四、`DEBUG.EXE` 调试命令速查表

在 DOSBox 中输入 `debug SMASCII.EXE`（或 `debug COUNT.COM`）进入 `-` 提示符后操作：

| 命令 | 功能 | 常用示例 |
| :--- | :--- | :--- |
| `r` | 查看所有寄存器、标志位与当前 `CS:IP` 指令；修改寄存器 | `r` / `r ax` |
| `u` | 反汇编查看偏移地址、机器码与汇编指令 | `u` / `u 0 30` / `u cs:0` |
| `d` | 按字节查看内存数据段内容（十六进制 + ASCII） | `d ds:0` / `d 0100:0000` |
| `e` | 手动修改指定内存单元字节 | `e ds:0 41 42 43` |
| `t` | 单步跟踪（**会钻进 `CALL` / `INT` 内部**） | `t` / `t 5` |
| `p` | **步过执行（推荐！一步执行完 `INT 21H` / `CALL` / `LOOP`）** | `p` |
| `g` | 全速运行至指定偏移断点或程序正常结束 | `g` / `g 001A` |
| `a` | 在指定地址直接输入汇编指令 | `a 100` |
| `q` | 退出 DEBUG 返回 `C:\>` | `q` |

#### DEBUG 两条实战必知要点
1. **遇到 `INT 21H` 一律用 `p`（Proceed），不要用 `t`（Trace）**：用 `t` 会单步进入 DOS 中断内核，难以单步返回；
2. **查看 `.DATA` 数据段前先执行 `DS` 初始化**：刚 `debug xxx.exe` 启动时，`DS` 仍指向 PSP（程序段前缀），先连续输入两次 `p` 执行完 `MOV AX, @DATA` 与 `MOV DS, AX` 后，再输入 `d ds:0` 才能看到自己定义的变量数据。

---

## 第三部分：机房快捷键与常见坑点排查清单

### 1. DOSBox 常用快捷键

| 快捷键 | 作用 |
| :--- | :--- |
| `Alt + Enter` | 切换全屏 / 窗口模式 |
| `Ctrl + F10` | 鼠标被锁定在 DOSBox 窗口内时解锁鼠标 |
| `Ctrl + F9` | 程序陷入死循环卡死时立即强制退出 DOSBox |
| `Ctrl + F11` / `Ctrl + F12` | 降低 / 提高模拟 CPU 速度 |

### 2. 机房 5 大高频踩坑排查

1. **报错 `File not found` / 找不到文件**：检查文件名是否超过 8 个字符、路径或文件名是否含中文/空格，并用 `dir` 确认当前已在 `C:\>` 下。
2. **第 1 行报莫名语法错误（如非法字符）**：源码被记事本存成了 **UTF-8 with BOM**，请改存为 **ANSI（GBK）** 或 **UTF-8 无 BOM**。
3. **在 DOSBox 里输入 `JWASM.EXE` 报错 `This program cannot be run in DOS mode`**：`JWASM.EXE` 必须在 **Windows CMD** 中运行编译；只有生成的 `.EXE`/`.COM` 才进 DOSBox 运行（`MASM.EXE`/`LINK.EXE`/`DEBUG.EXE` 则直接在 DOSBox 里运行）。
4. **输出结果一闪而过或滚屏看不全**：不要在 Windows 资源管理器里直接双击 `.EXE`，务必在 DOSBox 里敲命令运行；输出超过一屏可用 `SMASCII.EXE | more` 或重定向 `SMASCII.EXE > OUT.TXT` 后在 Windows 记事本打开查看。
5. **机房还原卡清盘风险**：实验期间把源码和结果全部保存在 U 盘的 `ASM_LAB\work\` 目录，下课前输入 `exit` 关闭 DOSBox 并安全弹出 U 盘。
