# -*- coding: utf-8 -*-
"""端到端验证：启动目标窗口 -> 自动点选 -> 置顶 / 取消置顶 / 全部取消，并截图。"""

import ctypes
import os
import subprocess
import sys
import time

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

import window_pinner as wp  # noqa: E402

SHOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'screenshots')
CAPTURE_PS1 = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'capture.ps1')
TARGET_TITLE = '置顶目标测试窗口-%d' % os.getpid()

user32 = wp.user32
wt = wp.wt
user32.SetForegroundWindow.argtypes = [wt.HWND]
user32.SetForegroundWindow.restype = wt.BOOL
user32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int,
                                ctypes.c_int, ctypes.c_int, wt.UINT]
user32.SetWindowPos.restype = wt.BOOL

SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_SHOWWINDOW = 0x0040

state = {'failed': False}


def capture(x, y, w, h, name):
    path = os.path.join(SHOT_DIR, name)
    ret = subprocess.run(
        ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
         CAPTURE_PS1, str(int(x)), str(int(y)), str(int(w)), str(int(h)), path],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ok = ret.returncode == 0 and os.path.exists(path)
    print('capture %-18s rc=%s ok=%s' % (name, ret.returncode, ok))
    return ok


dwmapi = ctypes.WinDLL('dwmapi')
DWMWA_EXTENDED_FRAME_BOUNDS = 9


def visible_rect(hwnd):
    rect = wt.RECT()
    hr = dwmapi.DwmGetWindowAttribute(wt.HWND(hwnd), DWMWA_EXTENDED_FRAME_BOUNDS,
                                      ctypes.byref(rect), ctypes.sizeof(rect))
    if hr != 0:
        return wp.window_rect(hwnd)
    return rect


def capture_window(hwnd, name, pad=0):
    r = visible_rect(hwnd)
    if not r:
        print('capture %s: no rect' % name)
        return False
    return capture(r.left - pad, r.top - pad,
                   r.right - r.left + pad * 2, r.bottom - r.top + pad * 2, name)


def find_window(title):
    for hwnd in wp.enum_top_windows():
        if wp.window_title(hwnd) == title:
            return hwnd
    return None


def window_pid(hwnd):
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def kill_window_process(hwnd):
    pid = window_pid(hwnd)
    if not pid:
        return
    subprocess.call(['taskkill', '/F', '/PID', str(pid)],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    os.makedirs(SHOT_DIR, exist_ok=True)
    pythonw = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe')
    exe = pythonw if os.path.exists(pythonw) else sys.executable
    proc = subprocess.Popen([exe, os.path.join(os.path.dirname(
        os.path.abspath(__file__)), 'target_window.py'), TARGET_TITLE])

    target = None
    deadline = time.time() + 15
    while time.time() < deadline:
        target = find_window(TARGET_TITLE)
        if target:
            break
        time.sleep(0.2)
    if not target:
        print('FAIL: target window not found')
        proc.terminate()
        return 1
    print('target hwnd =', target, '| class =', wp.window_class(target),
          '| pid =', window_pid(target))
    if wp.is_topmost(target):
        print('FAIL: target already topmost before test')
        kill_window_process(target)
        return 1

    rect = wp.window_rect(target)
    cx = (rect.left + rect.right) // 2
    cy = (rect.top + rect.bottom) // 2

    user32.SetWindowPos(target, wt.HWND(0), 0, 0, 0, 0,
                        SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW)
    user32.SetForegroundWindow(target)
    time.sleep(0.4)

    hit = wp.resolve_window_at(cx, cy)
    if hit != target:
        got = wp.window_title(hit) if hit else None
        print('FAIL: resolve_window_at returned %r (%r), expected %r' % (hit, got, target))
        proc.terminate()
        return 1
    print('OK: resolve_window_at hit target window')

    app = wp.App()
    root = app.root

    def fail(msg):
        print('FAIL:', msg)
        state['failed'] = True
        root.quit()

    def do_pick():
        # 先单独展示提示条并截图（此时尚未安装鼠标钩子，避免阻塞消息循环）
        app._show_hint()
        root.update()
        time.sleep(0.35)
        app._hint_hwnd = wp.root_ancestor(app.hint.winfo_id())
        capture_window(app._hint_hwnd, 'hint_bar.png', pad=16)
        app._hide_hint()
        time.sleep(0.2)
        app.start_pick()
        root.after(900, do_click)

    def do_click():
        user32.SetForegroundWindow(target)
        user32.SetCursorPos(cx, cy)
        root.after(120, send_click)

    def send_click():
        user32.mouse_event(wp.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
        user32.mouse_event(wp.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
        root.after(900, step_picked)

    def prep_shot():
        # 把目标窗口移开并让工具窗口跑到最前，得到干净的截图
        user32.SetWindowPos(target, wt.HWND(0), 90, 880, 0, 0,
                            SWP_NOSIZE | SWP_SHOWWINDOW)
        user32.SetForegroundWindow(app._root_hwnd)
        root.lift()
        root.update()
        time.sleep(0.6)

    def step_picked():
        if app.target_hwnd != target:
            return fail('picked hwnd mismatch: %r != %r' % (app.target_hwnd, target))
        print('OK: window picked via synthetic click')
        before = wp.is_topmost(target)
        app.toggle_pin()
        print('pin debug: before=%s after=%s badge=%r' %
              (before, wp.is_topmost(target), app.badge.cget('text')))
        if not wp.is_topmost(target):
            return fail('target is not topmost after pin')
        print('OK: topmost set (WS_EX_TOPMOST on)')
        if '已置顶' not in app.badge.cget('text'):
            return fail('badge text wrong: %r' % app.badge.cget('text'))
        print('OK: UI badge shows', app.badge.cget('text'))
        prep_shot()
        capture_window(app._root_hwnd, 'app_pinned.png')
        root.after(400, step_unpin)

    def step_unpin():
        app.toggle_pin()
        if wp.is_topmost(target):
            return fail('target still topmost after unpin')
        print('OK: topmost cleared')
        app.toggle_pin()
        if not wp.is_topmost(target):
            return fail('re-pin failed')
        app.unpin_all()
        if wp.is_topmost(target):
            return fail('unpin_all failed')
        print('OK: unpin_all cleared topmost')
        if '共 1 个' not in app.lbl_count.cget('text'):
            return fail('list count wrong: %r' % app.lbl_count.cget('text'))
        print('OK: pinned list shows', app.lbl_count.cget('text'))
        app.toggle_pin()
        prep_shot()
        capture_window(app._root_hwnd, 'app_pinned_final.png')
        root.after(400, done)

    def done():
        root.quit()

    root.after(700, do_pick)
    root.mainloop()

    try:
        root.destroy()
    except Exception:
        pass
    kill_window_process(target)
    try:
        proc.wait(timeout=5)
    except Exception:
        proc.terminate()
        proc.wait()
    if state['failed']:
        return 1
    print('ALL_OK')
    return 0


if __name__ == '__main__':
    sys.exit(main())
