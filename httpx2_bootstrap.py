"""Bootstrap the httpx2 alias before any pytest plugin can import real httpx.

Home Assistant 2026.11+ runs its HTTP client stack on httpx2 and installs
``httpx -> httpx2`` (and ``httpcore -> httpcore2``) aliases process-wide via
``httpx2.alias_httpx()``, called from ``homeassistant/__init__.py``. The
contract: the alias must exist before the first ``import httpx`` anywhere in
the process, or ``alias_httpx()`` raises RuntimeError.

The respx pytest plugin (pytest11 entry point ``respx.plugin``) imports the
real ``httpx`` eagerly at module level, and pytest loads pytest11 entry-point
plugins in unspecified order relative to the pytest-homeassistant plugin that
imports ``homeassistant``. If respx loads first, real httpx lands in
sys.modules and the HA-side alias install explodes.

This module is registered as a ``-p`` plugin in setup.cfg addopts. pytest
loads ``-p`` plugins in ``consider_preparse`` before
``load_setuptools_entrypoints("pytest11")`` (see ``_pytest/config``), so the
alias is installed before any entry-point plugin runs, whatever their order.
Import of this module is enabled by the ``pythonpath = .`` setting in
setup.cfg, which pytest applies before plugin loading.

Deliberately no guard: if real httpx is already in sys.modules when this
runs, ``alias_httpx()`` raises loudly — masking it would hide an ordering
regression.
"""

import httpx2

httpx2.alias_httpx()
