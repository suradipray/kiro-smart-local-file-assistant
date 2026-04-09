"""
Local logging package.

Re-exports all stdlib logging symbols so that pytest and other tools that do
`from logging import LogRecord` (etc.) continue to work even though this
package shadows the stdlib logging module name.
"""
import sys as _sys
import importlib.util as _util
import os as _os

_this_dir = _os.path.dirname(_os.path.abspath(__file__))
_project_root = _os.path.dirname(_this_dir)

_stdlib_init = None
for _entry in _sys.path:
    _abs = _os.path.abspath(_entry) if _entry else _os.getcwd()
    if _abs == _project_root:
        continue
    _candidate = _os.path.join(_abs, "logging", "__init__.py")
    if _os.path.exists(_candidate) and _os.path.abspath(_candidate) != _os.path.abspath(__file__):
        _stdlib_init = _candidate
        break

if _stdlib_init:
    _spec = _util.spec_from_file_location("_real_logging", _stdlib_init)
    _real = _util.module_from_spec(_spec)
    _spec.loader.exec_module(_real)
    for _attr in dir(_real):
        if not _attr.startswith("__"):
            globals()[_attr] = getattr(_real, _attr)
