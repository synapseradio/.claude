"""Runs a script whose sleeps move its clock on at once, in place of waiting.

Takes a file to write the seconds slept to, then the script's path and arguments.
"""

import runpy
import sys
import time
from pathlib import Path

elapsed = 0.0
started = time.monotonic()


def sleep(seconds: float) -> None:
    global elapsed
    elapsed += seconds


time.sleep = sleep
time.monotonic = lambda: started + elapsed
record, *sys.argv = sys.argv[1:]
try:
    runpy.run_path(sys.argv[0], run_name="__main__")
finally:
    Path(record).write_text(str(elapsed))
