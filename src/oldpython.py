"""Words for a Python that is too old to run Offerowl from its source.

macOS's own `python3` (the command line developer tools) is 3.9, and Offerowl is written for 3.10: its first module stopped with
a TypeError and a traceback. This file reads on any Python 3, so whoever starts Offerowl asks it before importing anything else.
"""
import os  # the person's language
import sys  # this Python

OLDEST = (3, 10)  # as docs/INSTALL.md and the doctor say


def check() -> None:
    """Stop with what to do when this Python is older than OLDEST."""
    if sys.version_info >= OLDEST:
        return
    have = ".".join(str(x) for x in sys.version_info[:3])
    lang = next((v for v in (os.environ.get(k) for k in ("OFFEROWL_LANG", "LC_ALL", "LC_MESSAGES", "LANG")) if v), "")  # src/llm.py picks by the same names, and cannot be read here
    if lang.lower().startswith("ko"):
        sys.exit("offerowl: Python 3.10 이상이 필요합니다. 지금 Python은 {} ({})입니다. https://www.python.org/downloads/ 에서 새 Python을 설치하고 "
                 "새 터미널에서 다시 실행하거나, Python이 필요 없는 데스크톱 앱을 쓰세요.".format(have, sys.executable))
    sys.exit("offerowl: Python 3.10 or newer is needed, and this is Python {} ({}). Install a newer one from https://www.python.org/downloads/ "
             "and run this again in a new terminal, or use the desktop app, which needs no Python.".format(have, sys.executable))
