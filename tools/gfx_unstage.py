#!/usr/bin/env python3
"""Shim - the implementation lives in the shared package: tools/shared/tools/gfx_unstage.py
(kept here so `tools/gfx_unstage.py` call sites and `import gfx_unstage` keep working; the
submodule holds the code, its tests and its documentation)."""
import importlib.util as _u
import os

_P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools", "gfx_unstage.py")
_s = _u.spec_from_file_location("shared_gfx_unstage", _P)
_m = _u.module_from_spec(_s)
_s.loader.exec_module(_m)
globals().update({k: v for k, v in vars(_m).items() if not k.startswith("__")})

if __name__ == "__main__" and hasattr(_m, "main"):
    _m.main()