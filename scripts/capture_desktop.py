"""Capture the Power BI window at a readable size on a small hosted Windows display."""
import ctypes
from ctypes import wintypes
from pathlib import Path
import sys
import time

import win32gui
import win32ui
from PIL import Image, ImageGrab

user = ctypes.windll.user32
user.SetProcessDPIAware()
window = int(sys.argv[1])
target = Path('captures') / (sys.argv[2] + '.png')
user.ShowWindow(window, 3)
time.sleep(2)
ImageGrab.grab().save(target)
user.ShowWindow(window, 9)
user.SetWindowPos(window, 0, 0, 0, 2560, 1440, 0x0040)
time.sleep(8)
left, top, right, bottom = win32gui.GetWindowRect(window)
w, h = right - left, bottom - top
print('Desktop window', w, h)
dc = win32gui.GetWindowDC(window)
source = win32ui.CreateDCFromHandle(dc)
dest = source.CreateCompatibleDC()
bitmap = win32ui.CreateBitmap()
bitmap.CreateCompatibleBitmap(source, w, h)
dest.SelectObject(bitmap)
if user.PrintWindow(wintypes.HWND(window), dest.GetSafeHdc(), 2):
    img = Image.frombuffer('RGB', (w, h), bitmap.GetBitmapBits(True), 'raw', 'BGRX', 0, 1)
    img.save(target.with_stem(target.stem + '-large'))
win32gui.DeleteObject(bitmap.GetHandle())
dest.DeleteDC()
source.DeleteDC()
win32gui.ReleaseDC(window, dc)
user.ShowWindow(window, 3)
