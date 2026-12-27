"""The tests run against the bundled Squid Debugger example (examples/squid_debugger): its board dump, routing
constraints and parts list. Point the config there before any tool module is imported, whatever the caller has set."""
import os
from pathlib import Path

for _name in [n for n in os.environ if n.startswith("BOARDTOOLS_")]:
    del os.environ[_name]
os.environ["BOARDTOOLS_CONFIG"] = str(Path(__file__).resolve().parents[1] / "examples" / "squid_debugger" / "boardtools.toml")
