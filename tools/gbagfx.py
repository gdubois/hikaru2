#!/usr/bin/env python3
"""Shim - the implementation lives in the shared package: tools/shared/tools/gbagfx.py
(kept here so `tools/gbagfx.py` call sites and `import gbagfx` keep working; the submodule
holds the code, its tests and its documentation)."""
import importlib.util as _u
import os

_P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shared", "tools", "gbagfx.py")
_s = _u.spec_from_file_location("shared_gbagfx", _P)
_m = _u.module_from_spec(_s)
_s.loader.exec_module(_m)
globals().update({k: v for k, v in vars(_m).items() if not k.startswith("__")})

if __name__ == "__main__" and hasattr(_m, "main"):
    _m.main()
