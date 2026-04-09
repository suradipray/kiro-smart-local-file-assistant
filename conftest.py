"""
Root conftest.py — fixes the stdlib 'logging' shadowing issue caused by the
local 'logging/' package. Must run before any pytest plugin imports logging.
"""
import sys
import importlib.util
import os
import types

_project_root = os.path.dirname(os.path.abspath(__file__))

# Only patch if the real stdlib logging hasn't been loaded yet
if "logging" not in sys.modules or not hasattr(sys.modules["logging"], "LogRecord"):
    # Find the real stdlib logging __init__.py by searching sys.path entries
    # that are NOT the current project root
    _stdlib_init = None
    for _p in sys.path:
        _abs = os.path.abspath(_p)
        if _abs == _project_root:
            continue
        _candidate = os.path.join(_abs, "logging", "__init__.py")
        if os.path.exists(_candidate):
            _stdlib_init = _candidate
            break

    if _stdlib_init:
        _spec = importlib.util.spec_from_file_location("logging", _stdlib_init)
        _real = importlib.util.module_from_spec(_spec)
        # Temporarily remove local logging from sys.modules so stdlib loads cleanly
        _local = sys.modules.pop("logging", None)
        sys.modules["logging"] = _real
        _spec.loader.exec_module(_real)
        # Now restore local logging package under a different key if needed
        # but keep stdlib logging as 'logging' in sys.modules

# Always register local logging submodules so they remain importable
# regardless of whether the stdlib patch ran above.
# This ensures `from logging.action_log import ActionLog` works even after
# pytest has already loaded stdlib logging before conftest executes.
_local_logging_dir = os.path.join(_project_root, "logging")
if os.path.isdir(_local_logging_dir):
    for _submod_file in os.listdir(_local_logging_dir):
        if _submod_file.endswith(".py") and _submod_file != "__init__.py":
            _submod_name = _submod_file[:-3]
            _full_name = f"logging.{_submod_name}"
            if _full_name not in sys.modules:
                _sub_spec = importlib.util.spec_from_file_location(
                    _full_name,
                    os.path.join(_local_logging_dir, _submod_file),
                )
                _sub_mod = importlib.util.module_from_spec(_sub_spec)
                sys.modules[_full_name] = _sub_mod
                _sub_spec.loader.exec_module(_sub_mod)
