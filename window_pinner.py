# -*- coding: utf-8 -*-
"""窗口置顶助手：选中任意窗口，一键切换它的“始终置顶”状态。"""

import ctypes
import os
import sys
import time
import tkinter as tk
from ctypes import wintypes as wt

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

user32 = ctypes.WinDLL('user32', use_last_error=True)
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)

# ------------------------------------------------------------------ Win32
GA_ROOT = 2
GWL_EXSTYLE = -20
WS_EX_TOPMOST = 0x00000008
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
WH_MOUSE_LL = 14
WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_RBUTTONDOWN = 0x0204
VK_LBUTTON = 0x01
VK_ESCAPE = 0x1B
IDC_ARROW = 32512
IDC_CROSS = 32515
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004

SKIP_CLASSES = {
    'Progman', 'WorkerW', 'Shell_TrayWnd', 'Shell_SecondaryTrayWnd',
    'Windows.UI.Core.CoreWindow', 'ForegroundStaging',
}

user32.WindowFromPoint.argtypes = [wt.POINT]
user32.WindowFromPoint.restype = wt.HWND
user32.GetAncestor.argtypes = [wt.HWND, wt.UINT]
user32.GetAncestor.restype = wt.HWND
user32.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.GetWindowTextW.restype = ctypes.c_int
user32.GetWindowTextLengthW.argtypes = [wt.HWND]
user32.GetWindowTextLengthW.restype = ctypes.c_int
user32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.GetClassNameW.restype = ctypes.c_int
user32.IsWindow.argtypes = [wt.HWND]
user32.IsWindow.restype = wt.BOOL
user32.IsWindowVisible.argtypes = [wt.HWND]
user32.IsWindowVisible.restype = wt.BOOL
user32.GetWindowLongW.argtypes = [wt.HWND, ctypes.c_int]
user32.GetWindowLongW.restype = ctypes.c_long
user32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int,
                                ctypes.c_int, ctypes.c_int, wt.UINT]
user32.SetWindowPos.restype = wt.BOOL
user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
user32.GetWindowRect.restype = wt.BOOL
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
user32.GetWindowThreadProcessId.restype = wt.DWORD
user32.GetCursorPos.argtypes = [ctypes.POINTER(wt.POINT)]
user32.GetCursorPos.restype = wt.BOOL
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_short
user32.SetCursor.argtypes = [ctypes.c_void_p]
user32.SetCursor.restype = ctypes.c_void_p
user32.LoadCursorW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
user32.LoadCursorW.restype = ctypes.c_void_p
user32.SetWindowsHookExW.argtypes = [ctypes.c_int, ctypes.c_void_p,
                                     wt.HINSTANCE, wt.DWORD]
user32.SetWindowsHookExW.restype = wt.HHOOK
user32.UnhookWindowsHookEx.argtypes = [wt.HHOOK]
user32.UnhookWindowsHookEx.restype = wt.BOOL
user32.CallNextHookEx.argtypes = [wt.HHOOK, ctypes.c_int, wt.WPARAM, wt.LPARAM]
user32.CallNextHookEx.restype = ctypes.c_ssize_t
user32.EnumWindows.argtypes = [ctypes.c_void_p, wt.LPARAM]
user32.EnumWindows.restype = wt.BOOL
user32.mouse_event.argtypes = [wt.DWORD, wt.DWORD, wt.DWORD, wt.DWORD, ctypes.c_size_t]
user32.mouse_event.restype = None

kernel32.GetModuleHandleW.argtypes = [wt.LPCWSTR]
kernel32.GetModuleHandleW.restype = wt.HMODULE
kernel32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
kernel32.OpenProcess.restype = wt.HANDLE
kernel32.CloseHandle.argtypes = [wt.HANDLE]
kernel32.CloseHandle.restype = wt.BOOL
kernel32.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD,
                                               wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
kernel32.QueryFullProcessImageNameW.restype = wt.BOOL

HWND_TOPMOST = wt.HWND(-1)
HWND_NOTOPMOST = wt.HWND(-2)

HOOKPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, wt.WPARAM, wt.LPARAM)


class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ('pt', wt.POINT),
        ('mouseData', wt.DWORD),
        ('flags', wt.DWORD),
        ('time', wt.DWORD),
        ('dwExtraInfo', ctypes.c_void_p),
    ]


# ------------------------------------------------------------------ helpers
def window_title(hwnd):
    n = user32.GetWindowTextLengthW(hwnd)
    if n <= 0:
        return ''
    buf = ctypes.create_unicode_buffer(n + 2)
    user32.GetWindowTextW(hwnd, buf, n + 2)
    return buf.value


def window_class(hwnd):
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    return buf.value


def process_name(hwnd):
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if not pid.value:
        return ''
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
    if not handle:
        return ''
    try:
        size = wt.DWORD(1024)
        buf = ctypes.create_unicode_buffer(1024)
        if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            return os.path.basename(buf.value)
    finally:
        kernel32.CloseHandle(handle)
    return ''


def is_topmost(hwnd):
    exstyle = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    return bool(exstyle & WS_EX_TOPMOST)


def set_topmost(hwnd, top):
    insert_after = HWND_TOPMOST if top else HWND_NOTOPMOST
    ok = user32.SetWindowPos(hwnd, insert_after, 0, 0, 0, 0,
                             SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
    if not ok:
        return False
    return is_topmost(hwnd) == top


def window_rect(hwnd):
    rect = wt.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        return None
    return rect


def window_from_point(x, y):
    return user32.WindowFromPoint(wt.POINT(x, y))


def root_ancestor(hwnd):
    root = user32.GetAncestor(hwnd, GA_ROOT)
    return root or hwnd


def resolve_window_at(x, y, ignore=None):
    hwnd = window_from_point(x, y)
    if not hwnd:
        return None
    root = root_ancestor(hwnd)
    if ignore and root in ignore:
        return None
    if not user32.IsWindowVisible(root):
        return None
    if window_class(root) in SKIP_CLASSES:
        return None
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(root, ctypes.byref(pid))
    if pid.value == os.getpid():
        return None
    return root


def get_cursor_pos():
    pt = wt.POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y


def resource_path(name):
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def enum_top_windows():
    result = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def _cb(hwnd, _):
        if user32.IsWindowVisible(hwnd) and window_title(hwnd):
            result.append(hwnd)
        return True

    user32.EnumWindows(_cb, 0)
    return result


# ------------------------------------------------------------------ UI
BG = '#0e1116'
CARD = '#151a22'
BORDER = '#252c39'
FG = '#e9edf3'
MUTED = '#8d97a7'
FAINT = '#5a6474'
ACCENT = '#4c8dff'
ACCENT_HOVER = '#3d7cf0'
SUCCESS = '#34c27a'
LIST_SEL = '#26313f'
FAMILY = 'Microsoft YaHei UI'

HINT_TEXT = '点击要置顶的窗口，左键选中 · 右键或 Esc 取消'


class App(object):
    def __init__(self):
        self.root = tk.Tk()
        self.root.title('窗口置顶助手')
        self.root.configure(bg=BG)
        self.root.resizable(False, False)
        self.root.attributes('-topmost', True)
        ico = resource_path('app.ico')
        if os.path.exists(ico):
            try:
                self.root.iconbitmap(default=ico)
            except Exception:
                pass

        try:
            dpi = user32.GetDpiForSystem()
            self.root.tk.call('tk', 'scaling', dpi / 72.0)
        except Exception:
            pass

        self.target_hwnd = None
        self.pinned = []
        self._list_sig = None
        self._picking = False
        self._pick_started = 0.0
        self._pending = None
        self._cancel_requested = False
        self._swallow = False
        self._armed = False
        self._flash = None
        self._hook = None
        self._hook_proc = None
        self._hook_ok = False
        self._ignore = set()
        self._root_hwnd = None
        self._hint_hwnd = None

        self._build_ui()
        self._build_hint()

        self.root.protocol('WM_DELETE_WINDOW', self.on_close)
        self.root.update_idletasks()
        w = 480
        h = max(520, self.outer.winfo_reqheight() + 34)
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = max(30, (sh - h) // 3)
        self.root.geometry('%dx%d+%d+%d' % (w, h, x, y))

        self._root_hwnd = root_ancestor(self.root.winfo_id())
        self._tick()

    # ------------------------------------------------ build
    def _build_ui(self):
        self.outer = tk.Frame(self.root, bg=BG)
        self.outer.pack(fill='both', expand=True, padx=20, pady=16)

        header = tk.Frame(self.outer, bg=BG)
        header.pack(fill='x')
        icon = tk.Canvas(header, width=28, height=28, bg=BG, highlightthickness=0)
        icon.pack(side='left')
        icon.create_rectangle(3, 11, 16, 24, outline=ACCENT, width=2)
        icon.create_rectangle(10, 4, 25, 17, fill=ACCENT, outline='')
        icon.create_line(13, 9, 22, 9, fill=BG, width=2)
        tk.Label(header, text='窗口置顶助手', bg=BG, fg=FG,
                 font=(FAMILY, 14, 'bold')).pack(side='left', padx=(8, 0))
        tk.Label(header, text='让任意窗口始终停留最前', bg=BG, fg=MUTED,
                 font=(FAMILY, 9)).pack(side='left', padx=(10, 0), pady=(4, 0))

        card = tk.Frame(self.outer, bg=CARD, highlightbackground=BORDER,
                        highlightthickness=1)
        card.pack(fill='x', pady=(16, 0))
        inner = tk.Frame(card, bg=CARD)
        inner.pack(fill='x', padx=14, pady=12)

        top_row = tk.Frame(inner, bg=CARD)
        top_row.pack(fill='x')
        tk.Label(top_row, text='当前目标窗口', bg=CARD, fg=MUTED,
                 font=(FAMILY, 9)).pack(side='left')
        self.badge = tk.Label(top_row, text='● 未选择', bg=CARD, fg=FAINT,
                              font=(FAMILY, 9, 'bold'))
        self.badge.pack(side='right')

        self.lbl_target = tk.Label(inner, text='尚未选择窗口', bg=CARD, fg=FG,
                                   font=(FAMILY, 11, 'bold'), anchor='w',
                                   justify='left', wraplength=400)
        self.lbl_target.pack(fill='x', pady=(9, 2))
        self.lbl_meta = tk.Label(inner, text='点击下方“选择窗口”，然后在目标窗口上单击',
                                 bg=CARD, fg=MUTED, font=(FAMILY, 9), anchor='w',
                                 justify='left', wraplength=400)
        self.lbl_meta.pack(fill='x')

        row = tk.Frame(self.outer, bg=BG)
        row.pack(fill='x', pady=(14, 0))
        self.btn_pick = self._button(row, '选择窗口', self.start_pick,
                                     kind='primary', width=13)
        self.btn_pick.pack(side='left')
        self.btn_toggle = self._button(row, '置顶此窗口', self.toggle_pin,
                                       kind='secondary', width=13)
        self.btn_toggle.pack(side='left', padx=(10, 0))
        self.btn_toggle.configure(state='disabled')

        self.keep_var = tk.BooleanVar(value=True)
        chk = tk.Checkbutton(self.outer, text='本工具窗口也保持置顶（方便连续操作）',
                             variable=self.keep_var, command=self._apply_keep,
                             bg=BG, fg=MUTED, activebackground=BG,
                             activeforeground=FG, selectcolor=CARD,
                             font=(FAMILY, 9), bd=0, highlightthickness=0,
                             cursor='hand2', anchor='w')
        chk.pack(anchor='w', pady=(10, 0))

        list_head = tk.Frame(self.outer, bg=BG)
        list_head.pack(fill='x', pady=(16, 6))
        tk.Label(list_head, text='本次置顶记录', bg=BG, fg=FG,
                 font=(FAMILY, 10, 'bold')).pack(side='left')
        self.lbl_count = tk.Label(list_head, text='', bg=BG, fg=MUTED,
                                  font=(FAMILY, 9))
        self.lbl_count.pack(side='right')

        list_wrap = tk.Frame(self.outer, bg=BG)
        list_wrap.pack(fill='x')
        self.lb = tk.Listbox(list_wrap, bg=CARD, fg=FG, font=(FAMILY, 9),
                             bd=0, relief='flat', highlightthickness=1,
                             highlightbackground=BORDER, highlightcolor=BORDER,
                             selectbackground=LIST_SEL, selectforeground=FG,
                             activestyle='none', height=4, exportselection=False)
        self.lb.pack(side='left', fill='both', expand=True)
        sb = tk.Scrollbar(list_wrap, command=self.lb.yview, width=10, bd=0,
                          relief='flat', troughcolor=BG, bg=BORDER,
                          activebackground='#39445a', highlightthickness=0,
                          elementborderwidth=0)
        sb.pack(side='right', fill='y')
        self.lb_sb = sb
        self.lb.configure(yscrollcommand=sb.set)
        self.lb.bind('<Double-Button-1>', self._toggle_row)

        self.empty_lbl = tk.Label(list_wrap, text='暂无记录，选中窗口并置顶后会出现在这里',
                                  bg=CARD, fg=FAINT, font=(FAMILY, 9))
        self.empty_lbl.place(x=12, y=8)

        list_btns = tk.Frame(self.outer, bg=BG)
        list_btns.pack(fill='x', pady=(8, 0))
        self.btn_unpin = self._button(list_btns, '取消选中置顶',
                                      self.unpin_selected, kind='ghost')
        self.btn_unpin.pack(side='left')
        self.btn_unpin_all = self._button(list_btns, '全部取消',
                                          self.unpin_all, kind='ghost')
        self.btn_unpin_all.pack(side='left', padx=(8, 0))

        self.lbl_status = tk.Label(self.outer, text='就绪', bg=BG, fg=FAINT,
                                   font=(FAMILY, 9), anchor='w')
        self.lbl_status.pack(side='bottom', fill='x', pady=(10, 0))

        tip = tk.Label(self.outer,
                       text='提示：置顶效果会一直保留，直到在这里取消，或窗口关闭。'
                            '若目标以管理员权限运行，需以管理员身份启动本工具。',
                       bg=BG, fg=FAINT, font=(FAMILY, 8), anchor='w',
                       justify='left', wraplength=430)
        tip.pack(side='bottom', fill='x', pady=(6, 0))

    def _button(self, parent, text, command, kind='ghost', width=None):
        if kind == 'primary':
            bg, fg, hover, font_size, pady = ACCENT, '#ffffff', ACCENT_HOVER, 10, 8
        elif kind == 'secondary':
            bg, fg, hover, font_size, pady = '#222a37', FG, '#2b3547', 10, 8
        else:
            bg, fg, hover, font_size, pady = BG, MUTED, '#1a202b', 9, 4
        btn = tk.Button(parent, text=text, command=command, bg=bg, fg=fg,
                        activebackground=hover, activeforeground=fg,
                        disabledforeground='#4a5364', relief='flat', bd=0,
                        highlightthickness=0, cursor='hand2',
                        font=(FAMILY, font_size), padx=14 if kind != 'ghost' else 8,
                        pady=pady)
        if width:
            btn.configure(width=width)
        return btn

    def _build_hint(self):
        self.hint = tk.Toplevel(self.root)
        self.hint.withdraw()
        self.hint.overrideredirect(True)
        self.hint.attributes('-topmost', True)
        frame = tk.Frame(self.hint, bg=ACCENT_HOVER, highlightbackground='#2f6fe0',
                         highlightthickness=1)
        frame.pack()
        self._hint_lbl = tk.Label(frame, text=HINT_TEXT, bg=ACCENT_HOVER,
                                  fg='#ffffff', font=(FAMILY, 10),
                                  padx=18, pady=9)
        self._hint_lbl.pack()

    # ------------------------------------------------ simple state helpers
    def _set_status(self, text):
        self.lbl_status.configure(text=text)

    def _apply_keep(self):
        self.root.attributes('-topmost', bool(self.keep_var.get()))

    def _show_hint(self):
        self._hint_lbl.configure(text=HINT_TEXT)
        self.hint.deiconify()
        self.hint.update_idletasks()
        w = self.hint.winfo_reqwidth()
        sw = self.root.winfo_screenwidth()
        x = max(0, (sw - w) // 2)
        self.hint.geometry('+%d+%d' % (x, 80))
        self.hint.lift()

    def _hide_hint(self):
        self.hint.withdraw()

    # ------------------------------------------------ picking
    def start_pick(self):
        if self._picking:
            return
        self._picking = True
        self._pick_started = time.time()
        self._pending = None
        self._cancel_requested = False
        self._swallow = False
        self._armed = False
        self._flash = None
        self._set_status('请点击目标窗口…')

        self.root.withdraw()
        self._show_hint()
        self._hint_hwnd = root_ancestor(self.hint.winfo_id())
        self._ignore = {self._root_hwnd, self._hint_hwnd}

        self._hook_ok = self._install_hook()
        if not self._hook_ok:
            self._set_status('已进入选择模式（兼容模式）：在目标窗口上单击')
            self._hint_lbl.configure(text='点击要置顶的窗口（兼容模式）· Esc 取消')
        self.root.after(30, self._poll_pick)

    def _install_hook(self):
        try:
            self._hook_proc = HOOKPROC(self._hook_cb)
            hmod = kernel32.GetModuleHandleW(None)
            self._hook = user32.SetWindowsHookExW(WH_MOUSE_LL, self._hook_proc,
                                                  hmod, 0)
            return bool(self._hook)
        except Exception:
            self._hook = None
            self._hook_proc = None
            return False

    def _remove_hook(self):
        if self._hook:
            user32.UnhookWindowsHookEx(self._hook)
        self._hook = None
        self._hook_proc = None

    def _hook_cb(self, nCode, wParam, lParam):
        try:
            if nCode == 0 and self._picking:
                if wParam == WM_MOUSEMOVE:
                    user32.SetCursor(user32.LoadCursorW(None, IDC_CROSS))
                elif wParam == WM_RBUTTONDOWN:
                    self._swallow = True
                    self._cancel_requested = True
                    return 1
                elif wParam == WM_LBUTTONDOWN:
                    info = ctypes.cast(lParam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
                    hwnd = resolve_window_at(info.pt.x, info.pt.y, self._ignore)
                    self._swallow = True
                    if hwnd:
                        self._pending = hwnd
                    else:
                        self._flash = ('请点击一个应用窗口，而不是桌面或本工具',
                                       time.time() + 1.4)
                    return 1
                elif wParam == WM_LBUTTONUP and self._swallow:
                    return 1
        except Exception:
            pass
        return user32.CallNextHookEx(None, nCode, wParam, lParam)

    def _poll_pick(self):
        if not self._picking:
            return
        if self._pending is not None:
            hwnd = self._pending
            self._pending = None
            self._finish_pick()
            self._set_target(hwnd)
            return
        if self._cancel_requested:
            self._finish_pick()
            self._set_status('已取消选择')
            return

        if not self._hook_ok:
            pressed = bool(user32.GetAsyncKeyState(VK_LBUTTON) & 0x8000)
            if not pressed:
                self._armed = True
            elif self._armed:
                x, y = get_cursor_pos()
                hwnd = resolve_window_at(x, y, self._ignore)
                if hwnd:
                    self._finish_pick()
                    self._set_target(hwnd)
                    return
                self._flash = ('请点击一个应用窗口，而不是桌面或本工具',
                               time.time() + 1.4)

        if self._flash:
            if time.time() < self._flash[1]:
                self._hint_lbl.configure(text=self._flash[0])
            else:
                self._flash = None
                self._hint_lbl.configure(text=HINT_TEXT)

        if user32.GetAsyncKeyState(VK_ESCAPE) & 0x8000:
            self._finish_pick()
            self._set_status('已取消选择')
            return

        if time.time() - self._pick_started > 25:
            self._finish_pick()
            self._set_status('选择超时，已自动取消')
            return

        self.root.after(25, self._poll_pick)

    def _finish_pick(self):
        self._picking = False
        self._pending = None
        self._cancel_requested = False
        self._remove_hook()
        user32.SetCursor(user32.LoadCursorW(None, IDC_ARROW))
        self._hide_hint()
        self.root.deiconify()
        self.root.lift()
        try:
            self.root.focus_force()
        except Exception:
            pass
        self.btn_pick.configure(state='normal')

    # ------------------------------------------------ actions
    def _set_target(self, hwnd):
        self.target_hwnd = hwnd
        self._refresh_target()
        self._set_status('已选中：%s' % (window_title(hwnd) or '(无标题窗口)'))
        try:
            self.btn_toggle.focus_set()
        except Exception:
            pass

    def toggle_pin(self):
        hwnd = self.target_hwnd
        if not hwnd or not user32.IsWindow(hwnd):
            self._set_status('目标窗口已不存在，请重新选择')
            self._refresh_target()
            return
        want = not is_topmost(hwnd)
        ok = set_topmost(hwnd, want)
        title = window_title(hwnd) or '(无标题窗口)'
        if not ok:
            self._set_status('操作失败：目标可能以管理员权限运行，请尝试以管理员身份启动本工具')
        else:
            if want:
                if hwnd not in self.pinned:
                    self.pinned.append(hwnd)
                self._set_status('已置顶：%s' % title)
            else:
                self._set_status('已取消置顶：%s' % title)
        self._refresh_target()
        self._refresh_list()

    def unpin_selected(self):
        sel = self.lb.curselection()
        if not sel:
            self._set_status('请先在列表中选中一条记录')
            return
        hwnd = self.pinned[sel[0]]
        if not user32.IsWindow(hwnd):
            self._set_status('该窗口已关闭')
            return
        if set_topmost(hwnd, False):
            self._set_status('已取消置顶：%s' % (window_title(hwnd) or '(无标题窗口)'))
        else:
            self._set_status('操作失败：无权限修改该窗口')
        self._refresh_target()
        self._refresh_list()

    def unpin_all(self):
        if not self.pinned:
            self._set_status('列表为空')
            return
        count = 0
        for hwnd in self.pinned:
            if user32.IsWindow(hwnd) and is_topmost(hwnd):
                if set_topmost(hwnd, False):
                    count += 1
        self._set_status('已取消 %d 个窗口的置顶' % count)
        self._refresh_target()
        self._refresh_list()

    def _toggle_row(self, _event=None):
        sel = self.lb.curselection()
        if not sel:
            return
        hwnd = self.pinned[sel[0]]
        if not user32.IsWindow(hwnd):
            self._set_status('该窗口已关闭')
            return
        top = not is_topmost(hwnd)
        if set_topmost(hwnd, top):
            self._set_status(('已置顶：' if top else '已取消置顶：') +
                             (window_title(hwnd) or '(无标题窗口)'))
        else:
            self._set_status('操作失败：无权限修改该窗口')
        self._refresh_target()
        self._refresh_list()

    # ------------------------------------------------ refresh
    def _refresh_target(self):
        hwnd = self.target_hwnd
        if not hwnd:
            self.lbl_target.configure(text='尚未选择窗口', fg=FG)
            self.lbl_meta.configure(text='点击下方“选择窗口”，然后在目标窗口上单击')
            self.badge.configure(text='● 未选择', fg=FAINT)
            self.btn_toggle.configure(text='置顶此窗口', state='disabled')
            return
        title = window_title(hwnd) or '(无标题窗口)'
        if not user32.IsWindow(hwnd):
            self.lbl_target.configure(text=title, fg=FAINT)
            self.lbl_meta.configure(text='窗口已关闭')
            self.badge.configure(text='● 已关闭', fg=FAINT)
            self.btn_toggle.configure(text='置顶此窗口', state='disabled')
            return
        pname = process_name(hwnd)
        cls = window_class(hwnd)
        meta = '  ·  '.join([x for x in (pname, cls) if x])
        self.lbl_target.configure(text=title, fg=FG)
        self.lbl_meta.configure(text=meta or '窗口句柄 %d' % hwnd)
        if is_topmost(hwnd):
            self.badge.configure(text='● 已置顶', fg=SUCCESS)
            self.btn_toggle.configure(text='取消置顶', state='normal')
        else:
            self.badge.configure(text='● 未置顶', fg=MUTED)
            self.btn_toggle.configure(text='置顶此窗口', state='normal')

    def _refresh_list(self):
        rows = []
        for hwnd in self.pinned:
            if not user32.IsWindow(hwnd):
                rows.append((hwnd, '(已关闭)', '已关闭'))
                continue
            state = '已置顶' if is_topmost(hwnd) else '未置顶'
            rows.append((hwnd, window_title(hwnd) or '(无标题窗口)', state))
        sig = tuple(rows)
        if sig == self._list_sig:
            return
        self._list_sig = sig
        sel = self.lb.curselection()
        self.lb.delete(0, 'end')
        for hwnd, title, state in rows:
            pname = process_name(hwnd) if user32.IsWindow(hwnd) else ''
            text = title[:36]
            if pname:
                text += '  ·  ' + pname
            text += '  ·  ' + state
            self.lb.insert('end', text)
        if sel and sel[0] < len(rows):
            self.lb.selection_set(sel[0])
        if rows:
            self.empty_lbl.place_forget()
        else:
            self.empty_lbl.place(x=12, y=8)
        if len(rows) > 4:
            if not self.lb_sb.winfo_ismapped():
                self.lb_sb.pack(side='right', fill='y')
        elif self.lb_sb.winfo_ismapped():
            self.lb_sb.pack_forget()
        self.lbl_count.configure(text=('共 %d 个' % len(rows)) if rows else '')

    def _tick(self):
        try:
            self._refresh_target()
            self._refresh_list()
        except Exception:
            pass
        self.root.after(1000, self._tick)

    # ------------------------------------------------ lifecycle
    def on_close(self):
        if self._picking:
            self._picking = False
            self._remove_hook()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


def main():
    App().run()


if __name__ == '__main__':
    main()
