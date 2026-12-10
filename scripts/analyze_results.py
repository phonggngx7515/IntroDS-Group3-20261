"""Run after installing the project with pip install -e ."""
import sys
from hanoi_pm25.cli import main

if __name__ == '__main__':
    main(['analyze', *sys.argv[1:]])
