"""Conservative source annotations. Never infer runtime values from the assignment."""
import re

BRANCH = {
    'JE JZ':'ZF=1', 'JNE JNZ':'ZF=0', 'JA JNBE':'CF=0 且 ZF=0',
    'JB JC JNAE':'CF=1', 'JAE JNC JNB':'CF=0', 'JBE JNA':'CF=1 或 ZF=1',
    'JL JNGE':'SF≠OF', 'JGE JNL':'SF=OF', 'JG JNLE':'ZF=0 且 SF=OF',
    'JLE JNG':'ZF=1 或 SF≠OF', 'JS':'SF=1', 'JNS':'SF=0',
    'JO':'OF=1', 'JNO':'OF=0', 'JCXZ':'CX=0', 'JP JPE':'PF=1', 'JNP JPO':'PF=0'
}
DOS = {1:'读一个字符到 AL 并回显', 2:'输出 DL 中的字符，不解引用 DX',
       7:'读一个字符到 AL，不回显且不检 Ctrl+C',
       8:'读一个字符到 AL，不回显',
       9:'从 DS:DX 输出到第一个 $，缺少结束符时可能越界',
       10:'按 DS:DX 缓冲区容量输入，长度写到 +1，字符从 +2 开始',
       0x25:'设置 AL 号中断向量为 DS:DX', 0x2A:'获取系统日期到 CX/DX',
       0x2C:'获取系统时间到 CX/DX', 0x35:'读取 AL 号中断向量到 ES:BX',
       0x3C:'按 DS:DX 文件名创建文件，返回句柄到 AX',
       0x3D:'按 DS:DX 文件名打开文件，返回句柄到 AX',
       0x3E:'关闭 BX 对应的文件句柄',
       0x3F:'从句柄 BX 读 CX 字节到 DS:DX',
       0x40:'将 DS:DX 处 CX 字节写入句柄 BX',
       76:'结束程序，AL 为退出码'}
SIMPLE = {'CLD':'清 DF，串操作后索引递增','STD':'置 DF，串操作后索引递减',
          'CBW':'将 AL 符号扩展到 AX','CWD':'将 AX 符号扩展到 DX:AX',
          'CLC':'清除 CF','STC':'置 CF 为 1','CMC':'将 CF 取反',
          'CLI':'关可屏蔽中断（清 IF）','STI':'开可屏蔽中断（置 IF）',
          'NOP':'空操作','HLT':'处理器暂停，等待中断','IRET':'从中断返回，恢复 IP、CS 和标志',
          'LAHF':'将标志低字节送入 AH','SAHF':'用 AH 恢复标志低字节',
          'DAA':'对加法后的 AL 做压缩 BCD 调整','DAS':'对减法后的 AL 做压缩 BCD 调整',
          'AAA':'对加法后的 AL 做非压缩 BCD 调整','AAS':'对减法后的 AL 做非压缩 BCD 调整',
          'AAM':'将 AL 转为非压缩 BCD（商入 AH、余数入 AL）','AAD':'将 AX 非压缩 BCD 转为二进制送入 AL',
          'PUSHF':'将标志字压栈','POPF':'从栈顶恢复标志字',
          'LODSB':'按默认段从 DS:SI 读一字节到 AL，按 DF 调整 SI',
          'LODSW':'按默认段从 DS:SI 读一字到 AX，按 DF 调整 SI',
          'STOSB':'将 AL 写入 ES:DI，按 DF 调整 DI',
          'STOSW':'将 AX 写入 ES:DI，按 DF 调整 DI',
          'MOVSB':'按默认段从 DS:SI 复制字节到 ES:DI，按 DF 调整 SI、DI',
          'MOVSW':'按默认段从 DS:SI 复制字到 ES:DI，按 DF 调整 SI、DI',
          'CMPSB':'按 DS:[SI] 减 ES:[DI] 设置标志，按 DF 调整 SI、DI',
          'CMPSW':'按 DS:[SI] 减 ES:[DI] 字比较设置标志，按 DF 调整 SI、DI',
          'SCASB':'按 AL 减 ES:[DI] 设置标志，按 DF 调整 DI',
          'SCASW':'按 AX 减 ES:[DI] 设置标志，按 DF 调整 DI',
          'XLAT':'按默认段用 DS:[BX+AL] 的字节替换 AL',
          'XLATB':'按默认段用 DS:[BX+AL] 的字节替换 AL'}
DIRECTIVES = {'SEGMENT':'开始定义段','ENDS':'结束段定义','DB':'按字节定义数据',
              'DW':'按字定义数据','DD':'按双字定义数据','EQU':'定义汇编符号',
              'PROC':'开始定义过程','ENDP':'结束过程定义','MACRO':'开始宏定义',
              'LABEL':'定义当前位置的类型标号','STRUC':'开始定义结构体'}
META = {'.8086':'选择 8086 指令集','.MODEL':'指定内存模型','.CODE':'进入代码段',
        '.DATA':'进入数据段','.DATA?':'进入未初始化数据段','.STACK':'定义栈段',
        'ASSUME':'向汇编器声明段关联，不加载段寄存器',
        'END':'结束源文件，可指定入口','ORG':'设置汇编位置计数器','ENDM':'结束宏或重复块',
        'LOCAL':'声明宏内局部标号','EVEN':'按偶地址对齐','ALIGN':'按指定边界对齐',
        'REPT':'开始固定次数重复汇编块','IRP':'按参数表重复展开汇编块',
        'IRPC':'按字符序列重复展开汇编块','EXITM':'提前结束当前宏展开',
        'IF':'条件汇编起始判断','IFB':'参数为空时汇编','IFNB':'参数非空时汇编',
        'IFDEF':'符号已定义时汇编','IFNDEF':'符号未定义时汇编','ELSE':'条件汇编否则分支',
        'ENDIF':'结束条件汇编块','TITLE':'设置列表标题','NAME':'指定模块名',
        'PUBLIC':'声明公开符号','EXTRN':'声明外部符号','INCLUDE':'引入源文件'}

def number(s):
    try:
        return int(s[:-1],16) if s.endswith('H') else int(s)
    except ValueError:
        return None


def explain(op, args, ah):
    a, _, b = args.partition(',')
    a,b = a.strip(),b.strip()
    if op in META:
        return META[op]
    if op in DIRECTIVES:
        return DIRECTIVES[op]
    if op in SIMPLE:
        return SIMPLE[op]
    if op == 'MOV' and b:
        return f'{a} ← {b} 的值' if '[' not in b else f'读取 {b} 的内容送入 {a}'
    if op == 'LEA':
        return f'把 {b} 的有效偏移地址送入 {a}，不读取该处数据'
    if op in ('LDS', 'LES'):
        seg = op[1:]
        return f'从 {b} 加载偏移地址到 {a}，并加载段地址到 {seg}'
    if op == 'INT':
        num = number(a.upper())
        if num == 33:
            return 'DOS '+(f'AH={ah:02X}H，{DOS[ah]}' if ah in DOS else '调用，具体功能取决于运行时 AH，请核对')
        if num == 16:
            return 'BIOS 显示服务中断（INT 10H），功能取决于运行时 AH'
        if num == 22:
            return 'BIOS 键盘服务中断（INT 16H），功能取决于运行时 AH'
        return f'调用 {a} 号中断，服务由中断处理程序决定'
    if op == 'CMP':
        return f'按 {a} − {b} 设置标志，不保存差值'
    if op == 'TEST':
        return f'按 {a} 与 {b} 的按位与结果设置标志，不写回'
    if op == 'XCHG':
        return f'交换 {a} 与 {b} 的值'
    if op in ('INC','DEC','NEG','NOT'):
        return {'INC':'加 1，CF 保持','DEC':'减 1，CF 保持','NEG':'取相反数','NOT':'逐位取反'}[op].join([a+' ',''])
    ops = {'ADD':'+','SUB':'−','ADC':'+','SBB':'−','XOR':'异或','OR':'按位或','AND':'按位与'}
    if op in ops:
        carry = {'ADC':' + CF','SBB':' − CF'}.get(op,'')
        return f'{a} ← {a} {ops[op]} {b}{carry}，更新标志'
    if op in ('DIV','IDIV','MUL','IMUL'):
        sign = '有符号' if op.startswith('I') else '无符号'
        if op.endswith('DIV'):
            return sign+f'除以 {a}，字节除数用 AX 得 AL 商、AH 余数，字除数用 DX:AX 得 AX 商、DX 余数'
        return sign+f'乘 {a}，字节乘法用 AL 得 AX，字乘法用 AX 得 DX:AX'
    if op in ('PUSH','POP'):
        return f'将 {a} 压栈' if op=='PUSH' else f'弹出栈顶字到 {a}'
    if op in ('RET','RETN','RETF'):
        return '从栈恢复返回地址'+('，另清理 '+a+' 字节' if a else '')
    if op == 'CALL':
        return '压入返回地址，转到 '+a
    if op == 'JMP':
        return '无条件转到 '+a
    for names, condition in BRANCH.items():
        if op in names.split():
            return f'{condition} 时转到 {a}，否则顺序执行'
    if op in ('LOOP','LOOPE','LOOPNE','LOOPZ','LOOPNZ'):
        extra = '' if op=='LOOP' else (' 且 ZF=0' if 'N' in op else ' 且 ZF=1')
        return f'CX 减 1 后若非零{extra}则转到 {a}'
    if op in ('REP','REPE','REPZ','REPNE','REPNZ'):
        cond = '' if op=='REP' else ('，比较后 ZF=1 时停止' if 'N' in op else '，比较后 ZF=0 时停止')
        return 'CX 非零时重复，每次 CX 减 1'+cond+'。'+SIMPLE.get(a.upper(),a)
    shifts = dict(SHL='逻辑左移',SAL='左移',SHR='逻辑右移',SAR='算术右移',ROL='循环左移',ROR='循环右移',RCL='带 CF 循环左移',RCR='带 CF 循环右移')
    if op in shifts:
        return f'{a} {shifts[op]} {b} 位'
    if op in ('IN','OUT'):
        return f'从端口 {b} 读入 {a}' if op=='IN' else f'将 {b} 写到端口 {a}'
    return f'{op} 的含义需核对指令或宏定义'


def annotate(source):
    result = []
    ah = None
    for raw in source.splitlines(keepends=True):
        line = raw.rstrip('\r\n')
        end = raw[len(line):]
        # Ignore semicolons inside quoted constants.
        code = re.match(r"""(?:'[^']*'|"[^"]*"|[^;'"])*""",line)[0].rstrip()
        if not code or (len(code)<len(line.rstrip()) and line[len(code):].lstrip()[:1] != ';') or code.endswith('\\'):
            result.append(raw)
            if code:
                ah = None
            continue
        label = re.match(r'^\s*([\w@?$]+):\s*',code)
        body = code.strip()
        if label:
            ah = None
            body = code[label.end():].strip()
        parts = body.split(None,1)
        op = parts[0].upper() if parts else ''
        args = parts[1] if len(parts)>1 else ''
        second = args.split(None,1)[0].upper() if args else ''
        if second in DIRECTIVES:
            note = DIRECTIVES[second]+' '+parts[0]
        elif not op:
            note = '定义标号 '+label[1]
        else:
            note = explain(op,args,ah)
        dest,_,src = args.upper().partition(',')
        dest = dest.strip()
        if op=='MOV' and dest in ('AH','AX'):
            value = number(src.strip())
            ah = value >> 8 if dest=='AX' and value is not None else value
        elif op!='LEA' and op!='MOV' or not re.fullmatch(r'(?:[BCD][LH]|[BCD]X|SI|DI|DS|ES|AL)',dest):
            ah = None
        result.append(code+'  ; '+note+end)
    return ''.join(result)


def annotated_reply(reply):
    pattern = re.compile(
        r'(?im)(^```([a-zA-Z0-9_+-]*)[ \t]*\r?\n)(.*?)(^```[ \t]*(?:\r?\n|$)|\Z)',
        flags=re.S,
    )
    asm_langs = {'asm', 'assembly', 'masm', 'x86asm', 'nasm'}
    def block(m):
        open_fence, lang, code, close_fence = m[1], m[2].lower(), m[3], m[4]
        if lang and lang not in asm_langs:
            return m[0]
        if not lang and not re.search(
            r'(?im)^\s*(?:\.8086|\.model|org\s+100h|mov|lea|int|cmp|\w+\s+segment)\b', code
        ):
            return m[0]
        return open_fence + annotate(code) + close_fence
    if '```' not in reply and re.match(r'(?i)^\s*(?:\.8086|\.model|org\s+100h|\w+\s+segment)\b', reply):
        return annotate(reply)
    return pattern.sub(block, reply)
