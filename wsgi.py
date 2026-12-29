#!/usr/bin/env python3
"""
PEP 3333 WSGI Entrypoint for PythonAnywhere, Gunicorn, Render, Railway, etc.

Usage on PythonAnywhere:
  In the WSGI configuration file, set:
    import sys
    sys.path.insert(0, '/home/<username>/ScratchChromeBrowser')
    from wsgi import application

Uses the same-origin HTTP Cloud Bridge (/api/cloud/tx and /api/cloud/poll),
so NO WebSocket or second port is required!
"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "src"))

from chromium_server import make_wsgi_app

application = make_wsgi_app()
