"""Точка входа: python main.py [--seed N]

--seed фиксирует генерацию секторов, чтобы показать один и тот же город.
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from uprising.app import App


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Восстание Машин")
    parser.add_argument("--seed", type=int, default=None,
                        help="фиксированный seed генерации секторов")
    return parser.parse_args(argv)


def main():
    args = parse_args()
    App(seed=args.seed).run()


if __name__ == "__main__":
    main()
