# -*- coding: utf-8 -*-
"""Тонкий лаунчер: python3 kivy_app/main.py"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

if __name__ == "__main__":
    runpy.run_path(os.path.join(HERE, "isipi", "main.py"), run_name="__main__")
