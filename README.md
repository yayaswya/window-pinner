# 窗口置顶助手 (Window Pinner)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011-0078d4.svg)]()
[![Python](https://img.shields.io/badge/Python-3.7%2B-3776ab.svg)]()

A tiny Windows utility that keeps any window always-on-top. Open the tool, click **选择窗口 (Pick window)**, click the window you want to pin, then press **置顶此窗口 (Pin this window)**. The window stays above everything else until you unpin it — even after the tool is closed.

一个让任意窗口“始终置顶”的 Windows 小工具：先打开本工具，点「选择窗口」，再点你想置顶的窗口，最后点「置顶此窗口」即可。再次点击同一按钮即取消置顶。

![界面](docs/images/app.png)

## 功能

- 鼠标点选任意窗口，一键置顶 / 取消置顶（通过 `WS_EX_TOPMOST` 实现）
- 选窗口时工具自动隐藏并显示屏幕顶部提示条；点击由低级鼠标钩子拦截，不会误触目标窗口
- 实时状态徽标（已置顶 / 未置顶 / 已关闭）与目标进程信息
- 「本次置顶记录」列表：单条取消、全部取消、双击某条切换置顶
- 右键或 `Esc` 取消选择，25 秒未选择自动放弃
- 纯 Python 标准库实现（tkinter + ctypes 调用 Win32 API），无需任何第三方依赖
- 单文件 exe 免安装（约 8 MB）

![选窗口提示条](docs/images/picker-hint.png)

## 下载使用

到 [Releases](../../releases/latest) 下载 `窗口置顶助手.exe`，双击运行即可。

> 置顶效果由目标窗口自身保持，关闭本工具后依然生效，直到你手动取消或目标窗口被关闭。
>
> 置顶会写入目标窗口的扩展样式，如果目标程序以管理员权限运行（如任务管理器），本工具也需要以管理员身份启动才能修改它。

## 从源码运行

仅需 Windows 10/11 + Python 3.7 及以上（自带 tkinter，无第三方依赖）：

```bat
python window_pinner.py
```

## 构建 exe

```bat
pip install pyinstaller==5.13.2
python -m PyInstaller --noconfirm --onefile --windowed --name 窗口置顶助手 ^
  --icon app.ico --add-data "app.ico;." window_pinner.py
```

构建产物在 `dist\窗口置顶助手.exe`。

## 项目结构

```
window_pinner.py        主程序（tkinter 界面 + ctypes 调用 Win32 API）
app.ico                 应用图标
tools/make_icon.py      纯 Python 生成 app.ico
tests/e2e_test.py       端到端测试：真实点选窗口 / 置顶 / 取消置顶
tests/exe_smoke.py      对打包后 exe 的鼠标点击冒烟测试
tests/target_window.py  测试用目标窗口
tests/capture.ps1       测试截图辅助脚本
docs/images/            README 截图
```

## 开发与验证

```bat
python tests/e2e_test.py   # 源码版端到端测试（会自动启停目标窗口并截图）
python tests/exe_smoke.py  # 打包版冒烟测试（需先在项目根目录生成 exe）
```

两个测试都会真实操作鼠标并短暂占用屏幕，运行前请避免同时进行其他鼠标操作。

## 已知限制

- 仅支持 Windows 10 / 11
- 无法修改以管理员权限运行的目标窗口（Windows 权限限制，需以管理员身份运行本工具）
- 部分游戏 / 全屏独占窗口可能忽略系统置顶样式

## License

[MIT](LICENSE)
