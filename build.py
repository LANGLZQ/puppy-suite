#!/usr/bin/env python3
"""PyInstaller 打包小狗工作台。"""
import subprocess, sys
cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile",
       "--windowed", "--name", "puppy-suite", "--collect-all", "suitecore",
       "puppy_suite.py"]
print("Running:", " ".join(cmd))
raise SystemExit(subprocess.call(cmd))
