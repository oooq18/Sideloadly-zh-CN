# -*- coding: utf-8 -*-
"""
Sideloadly 运行时中文汉化器（不修改原程序文件，只替换运行内存里的 Qt 界面文本）
用法：运行本脚本时会自动启动 Sideloadly（若已启动则直接接管），
      并在 Sideloadly 运行期间持续把界面的英文文字换成中文。
"""
import ctypes
import ctypes.wintypes as wt
import os
import re
import subprocess
import sys
import time

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

# ---------- 翻译表（英文原串 → 中文；保持或缩短长度，安全回写 QString） ----------
EXACT = {
    # 主界面
    'i&Device:': '设备(&D):',
    '&Apple ID:': '苹果账号(&A):',
    '<no devices detected>': '<未检测到设备>',
    '<none>': '<无>',
    'Ad&vanced Options': '高&级选项',
    '&Start': '&开始',

    # 高级选项面板
    'Try to support older iOS versions (&7+)': '尝试支持更旧的 iOS 版本 (&7+)',
    '&Remove limitation on supported devices': '解除设备限制 (&R)',
    'Enable &File Sharing': '启用文件共享 (&F)',
    'Current IPA has no &plugins to drop': '当前 IPA 没有可删除的插件 (&P)',
    'Change app &name:': '修改应用名称 (&N):',
    'Change app vers&ion:': '修改应用版本 (&I):',
    'Use automatic &bundle ID': '自动使用 Bundle ID (&B)',
    'Use custom entit&lements:': '使用自定义 Entitlements(&L):',
    'Bro&wse': '浏览',
    'Tweak Injection': '插件注入',
    'In&ject dylibs/frameworks': '注入 dylib/框架 (&J)',
    'Del': '删除',
    'Sideload Spoofer': '侧载伪装',
    'Add/modify Info.plist fields': '增改 Info.plist 字段',
    '0 field changes': '0 项字段改动',

    # 设置面板
    'A&pple ID Sideload': 'Apple ID 侧载 (&P)',
    'N&ormal Install': '普通安装 (&O)',
    'Ad-&hoc sign': 'Ad-hoc 签名',
    '&Export IPA': '导出IPA(&E)',
    '&Ignore pre-flight binary errors': '忽略预检错误(&I)',
    'Signing Mode (will be reset on restart)': '签名模式（重启后重置）',
    'Anise&tte Authentication': 'Anisette 认证 (&T)',
    'D&ynamic upload (decrease overall signing time)': '动态上传（减少总签名时间） (&Y)',
    'Custom upload &chunk size (MB)': '自定义上传分块大小 (MB) (&C)',
    'Uploading': '上传',
    'Auto': '自动',
    'Local': '本地',
    'Remote': '远程',
    'Download': '下载',
    'OK': '确定',
    'Cancel': '取消',
    'Fake2 Anisette': 'Fake2 Anisette',
    'Fake Anisette': 'Fake Anisette',
    'Cydia Substrate': 'Cydia Substrate',
    'Substitute': 'Substitute',
    '+dylib/deb': '+dylib/deb',
    '+framework/bundle': '+framework/bundle',
}

TITLE_MAP = {
    'Sideloadly Settings': 'Sideloadly 设置',
    'Sideloadly Warning': 'Sideloadly 提示',
    'Sideloadly Error': 'Sideloadly 错误',
}

RUN_RE = re.compile(rb'(?:[\x20-\x7E]\x00){2,160}')


class MBI(ctypes.Structure):
    _fields_ = [
        ('BaseAddress', ctypes.c_void_p),
        ('AllocationBase', ctypes.c_void_p),
        ('AllocationProtect', wt.DWORD),
        ('PartitionId', wt.WORD),
        ('RegionSize', ctypes.c_size_t),
        ('State', wt.DWORD),
        ('Protect', wt.DWORD),
        ('Type', wt.DWORD),
    ]


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ('dwSize', wt.DWORD),
        ('cntUsage', wt.DWORD),
        ('th32ProcessID', wt.DWORD),
        ('th32DefaultHeapID', ctypes.POINTER(ctypes.c_ulong)),
        ('th32ModuleID', wt.DWORD),
        ('cntThreads', wt.DWORD),
        ('th32ParentProcessID', wt.DWORD),
        ('pcPriClassBase', ctypes.c_long),
        ('dwFlags', wt.DWORD),
        ('szExeFile', wt.WCHAR * 260),
    ]


def find_pids(name='sideloadly.exe'):
    """用 Toolhelp 快照查找指定名字的进程。"""
    pids = []
    TH32CS_SNAPPROCESS = 0x00000002
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snap in (0, -1, ctypes.c_void_p(-1).value):
        return pids
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ok = kernel32.Process32FirstW(snap, ctypes.byref(entry))
        while ok:
            if entry.szExeFile.lower() == name.lower():
                pids.append(int(entry.th32ProcessID))
            ok = kernel32.Process32NextW(snap, ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(snap)
    return pids


def same_len_or_shorter(old, new):
    return len(new) <= len(old)


def translate_run(s):
    """返回 (译文, 是否保持原字符长度填充空格)；不需要翻译返回 None。"""
    if s in EXACT:
        new = EXACT[s]
        if new != s and same_len_or_shorter(s, new):
            return new, False
        return None
    # Info.plist 字段改动计数：0 field changes
    m = re.match(r'^(\d+) field changes$', s)
    if m:
        return '%s 项字段改动' % m.group(1), False
    return None


def patch_qstring(hproc, addr, old, new, keep_len=False):
    """校验 addr 处确实是 Qt 的 QString 数据区，然后回写新文本并更新长度。"""
    hdr = ctypes.create_string_buffer(24)
    n = ctypes.c_size_t()
    if not kernel32.ReadProcessMemory(hproc, ctypes.c_void_p(addr - 24), hdr, 24, ctypes.byref(n)):
        return False
    if n.value != 24:
        return False
    b = hdr.raw
    ref = int.from_bytes(b[0:4], 'little', signed=True)
    size = int.from_bytes(b[4:8], 'little', signed=True)
    alloc = int.from_bytes(b[8:12], 'little', signed=False) & 0x7FFFFFFF
    offset = int.from_bytes(b[16:24], 'little', signed=False)
    if offset != 24 or not (0 < ref < 1000000):
        return False
    if size != len(old) or alloc < len(old) + 1 or alloc > size + 8192:
        return False
    if keep_len:
        if len(new) > len(old):
            return False
        text = new + ' ' * (len(old) - len(new))
        payload = text.encode('utf-16le') + b'\x00\x00'
        if not kernel32.WriteProcessMemory(hproc, ctypes.c_void_p(addr), payload, len(payload), ctypes.byref(n)):
            return False
        return True
    if alloc < len(new) + 1:
        return False
    payload = new.encode('utf-16le') + b'\x00\x00'
    if not kernel32.WriteProcessMemory(hproc, ctypes.c_void_p(addr), payload, len(payload), ctypes.byref(n)):
        return False
    new_len = len(new).to_bytes(4, 'little', signed=True)
    kernel32.WriteProcessMemory(hproc, ctypes.c_void_p(addr - 20), new_len, 4, ctypes.byref(n))
    return True


# 预筛用的 UTF-16 关键字节串；短词带 NUL 结尾精确匹配，避免命中系统路径（如 AppData\Local）
_NEEDLES = []
for _k in EXACT:
    _b = _k.encode('utf-16le')
    if '&' in _k or len(_k) >= 10:
        _NEEDLES.append(_b)
    else:
        _NEEDLES.append(_b + b'\x00\x00')
_NEEDLES.append(' field changes'.encode('utf-16le'))
FAST_RE = re.compile(b'|'.join(re.escape(n) for n in _NEEDLES))

# 命中过文本的堆区地址；快速扫描只读这些区，大幅降低常驻 CPU
KNOWN_BASES = set()


def scan_and_patch(hproc, full=True):
    changed = 0
    mbi = MBI()
    addr = 0
    while addr < 0x7FFFFFFF0000:
        ok = kernel32.VirtualQueryEx(hproc, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi))
        if not ok:
            break
        base = mbi.BaseAddress or 0
        size = mbi.RegionSize or 0
        if size == 0:
            break
        next_addr = base + size
        if next_addr <= addr:
            break
        # 只扫描私有可写内存（Qt/QString 的堆），跳过可执行模块和只读映射
        if (mbi.State == 0x1000 and mbi.Type == 0x20000
                and (mbi.Protect & 0xFF) in (0x04, 0x08, 0x40)
                and 0 < size <= 0x04000000
                and (full or base in KNOWN_BASES)):
            buf = ctypes.create_string_buffer(size)
            rd = ctypes.c_size_t()
            if kernel32.ReadProcessMemory(hproc, ctypes.c_void_p(base), buf, size, ctypes.byref(rd)):
                data = buf.raw[:rd.value]
                if not FAST_RE.search(data):
                    addr = next_addr
                    continue
                KNOWN_BASES.add(base)
                for m in RUN_RE.finditer(data):
                    try:
                        s = m.group().decode('utf-16le')
                    except UnicodeDecodeError:
                        continue
                    tr = translate_run(s)
                    if not tr:
                        continue
                    new, keep_len = tr
                    if patch_qstring(hproc, base + m.start(), s, new, keep_len):
                        changed += 1
        addr = next_addr
    return changed


EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)

try:
    user32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int,
                                    ctypes.c_int, ctypes.c_int, wt.UINT]
except Exception:
    pass


def list_windows(pid, visible_only=True):
    out = []

    def cb(hwnd, lparam):
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid:
            vis = bool(user32.IsWindowVisible(hwnd))
            if visible_only and not vis:
                return True
            tb = ctypes.create_unicode_buffer(512)
            user32.GetWindowTextW(hwnd, tb, 512)
            r = wt.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(r))
            out.append((int(hwnd), tb.value, r.left, r.top, r.right - r.left,
                        r.bottom - r.top, vis))
        return True

    user32.EnumWindows(EnumWindowsProc(cb), 0)
    return out


def window_signature(pid):
    return tuple((h, l, t, w, hh) for h, title, l, t, w, hh, _ in list_windows(pid))


def patch_windows(pid):
    """改标题栏。"""
    changed = 0
    for hwnd, t, *_ in list_windows(pid):
        new_title = TITLE_MAP.get(t)
        if t.startswith('Sideloadly! v') and '（中文）' not in t:
            new_title = t + '（中文）'
        if new_title and new_title != t:
            user32.SetWindowTextW(hwnd, ctypes.c_wchar_p(new_title))
            changed += 1
    return changed


def repaint(pid):
    """Qt 的 backing store 不会因外部 Invalidate 而重画控件文字；
    用 NOSENDCHANGING 绕过窗口的固定尺寸限制，微调几像素再复原，触发 Qt 重新布局绘制。"""
    for hwnd, title, l, t, w, hh, vis in list_windows(pid):
        if not vis or w < 100 or hh < 50:
            continue
        user32.SetWindowPos(hwnd, None, l, t, w + 6, hh + 2, 0x0400)
        time.sleep(0.03)
        user32.SetWindowPos(hwnd, None, l, t, w, hh, 0x0400)
        time.sleep(0.06)


def find_main_window(pid):
    best = None
    for hwnd, title, l, t, w, hh, vis in list_windows(pid, visible_only=False):
        if (title.startswith('Sideloadly!') or title == 'Sideloadly') and w >= 400 and hh >= 200:
            if best is None or (vis and not best[6]):
                best = (hwnd, title, l, t, w, hh, vis)
    return best


def bring_main_to_front(pid):
    """把 Sideloadly 主窗口拉回屏幕内并激活，确保 Qt 真正重绘中文。"""
    main = find_main_window(pid)
    if not main:
        return False
    hwnd, title, l, t, w, hh, vis = main
    sw = user32.GetSystemMetrics(0)
    sh = user32.GetSystemMetrics(1)
    if l < -40 or t < -40 or l + w > sw + 40 or t + hh > sh + 40 or not vis:
        l, t = 60, 60
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)
    user32.SetWindowPos(hwnd, ctypes.c_void_p(-2), l, t, w, hh, 0x0040)
    user32.SetWindowPos(hwnd, ctypes.c_void_p(-1), l, t, w, hh, 0x0040)
    user32.SetWindowPos(hwnd, ctypes.c_void_p(-2), l, t, w, hh, 0x0040)
    user32.SetForegroundWindow(hwnd)
    user32.BringWindowToTop(hwnd)
    return True


def foreground_pid():
    p = wt.DWORD()
    user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), ctypes.byref(p))
    return int(p.value)


def log(msg):
    try:
        with open(os.path.join(os.environ.get('TEMP', '.'), 'sideloadly_zh.log'), 'a', encoding='utf-8') as f:
            f.write('[%s] %s\n' % (time.strftime('%H:%M:%S'), msg))
    except Exception:
        pass


def main():
    # 让本进程 DPI 感知，避免高缩放的坐标/句柄问题（主要影响窗口 API，无害）
    try:
        user32.SetProcessDPIAware()
    except Exception:
        pass

    exe = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Sideloadly', 'sideloadly.exe')
    pids = find_pids('sideloadly.exe')
    proc = None
    pid = None
    if pids:
        pid = pids[0]
    else:
        if not os.path.exists(exe):
            log('找不到 Sideloadly: %s' % exe)
            return
        proc = subprocess.Popen([exe] + sys.argv[1:])
        pid = proc.pid
        log('started sid=%d' % pid)

    PROCESS_ALL = 0x10 | 0x20 | 0x08 | 0x400 | 0x100000
    hproc = kernel32.OpenProcess(PROCESS_ALL, False, pid)
    if not hproc:
        log('OpenProcess 失败: %s' % ctypes.GetLastError())
        return
    log('attached pid=%d' % pid)

    started = time.time()
    last_full = 0.0
    last_quick = 0.0
    prev_sig = None
    activated = False
    any_string_patched = False
    log('launching script')
    while True:
        # 进程退出检查
        if kernel32.WaitForSingleObject(hproc, 0) == 0:
            log('process exited')
            break
        now = time.time()
        sig = window_signature(pid)
        win_changed = (sig != prev_sig)
        if win_changed:
            prev_sig = sig
            last_full = 0.0

        main = find_main_window(pid)
        if not activated and main and main[6]:
            bring_main_to_front(pid)
            repaint(pid)
            activated = True

        # 首次汉化前每 0.25s 全量找一次；之后只在窗口变化时全量扫描，另外低频兜底
        do_full = (win_changed
                   or ((not any_string_patched) and now - last_full >= 0.25)
                   or (now - last_full >= 20.0))
        do_quick = any_string_patched and (now - last_quick >= 4.0)
        if do_full or do_quick:
            n = scan_and_patch(hproc, full=do_full)
            if do_full:
                last_full = now
            if do_quick:
                last_quick = now
            nt = patch_windows(pid)
            if n or nt:
                if n:
                    any_string_patched = True
                    last_quick = now
                if not activated:
                    bring_main_to_front(pid)
                    activated = True
                repaint(pid)
                log('patched strings=%d titles=%d' % (n, nt))
        if proc is not None and proc.poll() is not None:
            break
        time.sleep(0.07)

    kernel32.CloseHandle(hproc)


if __name__ == '__main__':
    try:
        main()
    except Exception:
        import traceback
        log('FATAL ' + traceback.format_exc())
        raise