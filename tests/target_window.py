# -*- coding: utf-8 -*-
"""测试用的普通目标窗口（独立进程）。"""

import sys
import tkinter as tk

title = sys.argv[1] if len(sys.argv) > 1 else '置顶目标测试窗口'

root = tk.Tk()
root.title(title)
root.geometry('520x320+300+200')
root.configure(bg='#ffffff')
tk.Label(root, text='这是一个用来验证置顶功能的普通窗口',
         font=('Microsoft YaHei UI', 15), bg='#ffffff', fg='#1f2430').pack(expand=True)
tk.Label(root, text='被本工具置顶时会压在其他窗口上面',
         font=('Microsoft YaHei UI', 10), bg='#ffffff', fg='#69707d').pack()
root.mainloop()
