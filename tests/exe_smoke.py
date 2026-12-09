# -*- coding: utf-8 -*-
"""对打包后的 exe 做真实鼠标点击冒烟测试。"""

import ctypes
import os
import subprocess
import sys
import time
from ctypes import wintypes as wt

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

import window_pinner as wp  # noqa: E402

EXE = os.path.join(ROOT_DIR, '窗口置顶助手.exe')
TARGET = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'target_window.py')
TARGET_TITLE = 'exe冒烟目标-%d' % os.getpid()
SHOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'screenshots',
                    'exe_app.png')
CAPTURE_PS1 = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'capture.ps1')

user32 = wp.user32
user32.SetForegroundWindow.argtypes = [wt.HWND]
user32.SetForegroundWindow.restype = wt.BOOL
user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.PostMessageW.restype = wt.BOOL

dwmapi = ctypes.WinDLL('dwmapi')

# 相对窗口可见边框的按钮中心（由源码版实测）
PICK_OFF = (115, 295)
TOGGLE_OFF = (311, 295)


def visible_rect(hwnd):
    rect = wt.RECT()
    hr = dwmapi.DwmGetWindowAttribute(wt.HWND(hwnd), 9, ctypes.byref(rect),
                                      ctypes.sizeof(rect))
    if hr != 0:
        return wp.window_rect(hwnd)
    return rect


def find_window(title):
    for hwnd in wp.enum_top_windows():
        if wp.window_title(hwnd) == title:
            return hwnd
    return None


def click(x, y):
    user32.SetCursorPos(x, y)
    time.sleep(0.05)
    user32.mouse_event(wp.MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    user32.mouse_event(wp.MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)


def click_until(rect, off, predicate, label, timeout=4.0):
    x0 = rect.left + off[0]
    y0 = rect.top + off[1]
    deadline = time.time() + timeout
    for dy in (0, -6, 6):
        click(x0, y0 + dy)
        end = time.time() + 0.6
        while time.time() < end:
            if predicate():
                print('OK: %s (click offset dy=%d)' % (label, dy))
                return True
            time.sleep(0.1)
        if time.time() > deadline:
            break
    print('FAIL:', label)
    return False


def main():
    if not os.path.exists(EXE):
        print('FAIL: exe not found:', EXE)
        return 1
    pythonw = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe')
    target_proc = subprocess.Popen([pythonw, TARGET, TARGET_TITLE])
    target = None
    deadline = time.time() + 15
    while time.time() < deadline:
        target = find_window(TARGET_TITLE)
        if target:
            break
        time.sleep(0.2)
    if not target:
        print('FAIL: target window not found')
        target_proc.terminate()
        return 1
    user32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int,
                                    ctypes.c_int, ctypes.c_int, wt.UINT]
    user32.SetWindowPos(target, wt.HWND(0), 150, 520, 0, 0, 0x0001 | 0x0040)
    user32.SetForegroundWindow(target)

    app_proc = subprocess.Popen([EXE])
    app = None
    deadline = time.time() + 40
    while time.time() < deadline:
        app = find_window('窗口置顶助手')
        if app:
            break
        time.sleep(0.3)
    if not app:
        print('FAIL: exe window did not appear')
        app_proc.terminate()
        target_proc.terminate()
        return 1
    print('OK: exe window appeared, topmost =', wp.is_topmost(app))
    time.sleep(0.6)

    rect = visible_rect(app)
    print('app visible rect', rect.left, rect.top, rect.right, rect.bottom)

    # 1) 点击“选择窗口”，主窗口应隐藏（进入选择模式）
    ok = click_until(rect, PICK_OFF,
                     lambda: not user32.IsWindowVisible(app),
                     'picking mode entered')
    if not ok:
        user32.PostMessageW(app, 0x0010, 0, 0)
        target_proc.terminate()
        return 1
    time.sleep(0.4)

    # 2) 点击目标窗口中心
    tr = wp.window_rect(target)
    click((tr.left + tr.right) // 2, (tr.top + tr.bottom) // 2)
    end = time.time() + 4
    while time.time() < end:
        if user32.IsWindowVisible(app):
            break
        time.sleep(0.1)
    if not user32.IsWindowVisible(app):
        print('FAIL: picker did not finish')
        user32.PostMessageW(app, 0x0010, 0, 0)
        target_proc.terminate()
        return 1
    print('OK: window picked, picker closed')
    time.sleep(0.5)

    # 3) 点击“置顶此窗口”，目标应变为 topmost
    rect = visible_rect(app)
    ok = click_until(rect, TOGGLE_OFF, lambda: wp.is_topmost(target),
                     'target pinned topmost')
    if not ok:
        user32.PostMessageW(app, 0x0010, 0, 0)
        target_proc.terminate()
        return 1

    subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass',
                    '-File', CAPTURE_PS1, str(rect.left), str(rect.top),
                    str(rect.right - rect.left), str(rect.bottom - rect.top),
                    SHOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print('capture exe_app.png exists =', os.path.exists(SHOT))

    # 4) 再次点击，取消置顶
    ok = click_until(rect, TOGGLE_OFF, lambda: not wp.is_topmost(target),
                     'target unpinned')
    if not ok:
        user32.PostMessageW(app, 0x0010, 0, 0)
        target_proc.terminate()
        return 1

    # 5) 关闭 exe
    user32.PostMessageW(app, 0x0010, 0, 0)
    try:
        app_proc.wait(timeout=8)
    except Exception:
        app_proc.terminate()
        app_proc.wait()
    subprocess.call(['taskkill', '/F', '/PID', str(target_proc.pid)],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print('OK: exe exited with code', app_proc.returncode)
    print('EXE_SMOKE_OK')
    return 0


if __name__ == '__main__':
    sys.exit(main())
