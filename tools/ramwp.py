#!/usr/bin/env python3
"""Shim - the implementation lives in the shared package: tools/shared/tools/ramwp.py
(kept here so `tools/ramwp.py` call sites and `import ramwp` keep working; the submodule
holds the code, its tests and its documentation)."""
import importlib.util as _u
import os
import sys

_P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools", "ramwp.py")
sys.path.insert(0, os.path.dirname(_P))  # the shared module imports mgba_env from its own dir
_s = _u.spec_from_file_location("shared_ramwp", _P)
_m = _u.module_from_spec(_s)
_s.loader.exec_module(_m)
globals().update({k: v for k, v in vars(_m).items() if not k.startswith("__")})

if __name__ == "__main__" and hasattr(_m, "main"):
    _m.main()
