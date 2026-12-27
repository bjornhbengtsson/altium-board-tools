"""Where the board project lives: one small config for every Python tool in this repository.

The tools never hold a machine path. They ask this module, which reads, in this order (first hit wins per key):

  1. environment variable  BOARDTOOLS_<KEY>   (e.g. BOARDTOOLS_PCBDOC); a relative value is taken from the
     current directory
  2. the config file: the one named by BOARDTOOLS_CONFIG, else the first `boardtools.toml` found in the current
     directory or any folder above it; a relative value is taken from the folder of that file
     (pcbdoc, drc_report and smart_pdf: from project_dir)
  3. the default in KEYS below, taken from the folder of the config file (the current directory when there is none)

So: put boardtools.toml in the root of your board repository and run the tools from anywhere inside it.
boardtools.example.toml is the template; examples/squid_debugger/boardtools.toml is a filled-in one.

    import boardconfig
    cfg = boardconfig.load()
    cfg.path("pcbdoc")      -> absolute Path (may not exist yet)
    cfg.need("pcb_dump")    -> absolute Path that exists, else ConfigError saying which key to set
    cfg.sheets()            -> schematic sheet names in sheet order

    python boardconfig.py   prints every key as resolved from the current directory

Importing this module also puts the tool folders (altium_io, schematic_gen, pcb, router_copilot) on sys.path,
because the tools import each other by bare module name.  Needs Python 3.11+ (tomllib).
"""
from __future__ import annotations

import os
import sys
import tomllib
from pathlib import Path

HOME = Path(__file__).resolve().parent                    # this repository
TOOL_DIRS = ("altium_io", "schematic_gen", "pcb", "router_copilot")
for _d in TOOL_DIRS:
    if str(HOME / _d) not in sys.path:
        sys.path.insert(0, str(HOME / _d))

FILE_NAME = "boardtools.toml"
ENV_FILE = "BOARDTOOLS_CONFIG"
ENV_PREFIX = "BOARDTOOLS_"

# key: (default or None, what it is). Defaults are relative to the config file's folder.
KEYS = {
    "project_dir": ("hardware", "folder of the Altium project (.PrjPcb, .SchDoc, .PcbDoc)"),
    "pcbdoc": (None, "the board file, relative to project_dir (default: the only *.PcbDoc there)"),
    "sheets": (None, "list of schematic sheet names in sheet order, without .SchDoc (default: all, sorted)"),
    "drc_report": (None, "Altium's DRC text report (default: project_dir/Project Outputs/Design Rule Check - <board>.drc)"),
    "smart_pdf": (None, "the Smart PDF of the project that pcb/sch_images.py cuts into pictures"),
    "board_data_dir": ("boarddata", "per-board files the scripts exchange with Altium: pcb_dump.txt, des_pins.json, probe logs"),
    "pcb_dump": (None, "board dump written by the DumpV1 script (default: board_data_dir/pcb_dump.txt)"),
    "constraints": ("routing_constraints.yaml", "routing constraints of the router copilot"),
    "parts": ("parts.yaml", "parts list with datasheet links, shown in the router copilot HUD"),
    "session_dir": ("route_session", "router copilot session folder (the Altium HUD expects route_session beside boardtools.toml)"),
    "dsn": (None, "Specctra export of the board (default: session_dir/<board>.dsn)"),
    "freerouting": (None, "folder holding freerouting-cli(.exe); env FREEROUTING_CLI also works (default: ../route_tools/freerouting-cli-*)"),
    "design_dir": ("design", "where generated drawings, pages and the BOM csv are written"),
    "screenshots_dir": ("screenshots", "where pictures are written"),
    "docs_img_dir": ("docs/img", "where the doc diagrams are written"),
    "sheet_picture": ("sheet{n}_{name}.png", "file name pattern of a schematic sheet picture inside screenshots_dir"),
}
IN_PROJECT = ("pcbdoc", "drc_report", "smart_pdf")       # relative values of these are taken from project_dir
NOT_PATHS = ("sheets", "sheet_picture")


class ConfigError(RuntimeError):
    """A path the tool needs is not configured, or does not exist."""


def find_file(start: Path | None = None) -> Path | None:
    env = os.environ.get(ENV_FILE)
    if env:
        path = Path(env).expanduser().resolve()
        if not path.is_file():
            raise ConfigError(f"{ENV_FILE} names {path}, which is not a file")
        return path
    here = Path(start or Path.cwd()).resolve()
    for folder in (here, *here.parents):
        if (folder / FILE_NAME).is_file():
            return folder / FILE_NAME
    return None


class Config:
    def __init__(self, source: Path | None, values: dict, cwd: Path | None = None):
        self.source = source                              # the boardtools.toml in use, None when none was found
        self.cwd = Path(cwd or Path.cwd()).resolve()
        self.base = source.parent if source else self.cwd
        self.values = values
        unknown = sorted(set(values) - set(KEYS))
        if unknown:
            raise ConfigError(f"{source}: unknown key(s) {', '.join(unknown)}; known keys: {', '.join(KEYS)}")

    # ---- raw values
    def where(self) -> str:
        return str(self.source) if self.source else f"no {FILE_NAME} found in {self.cwd} or above"

    def hint(self, key: str) -> str:
        return f"set `{key}` in {FILE_NAME} or the environment variable {ENV_PREFIX}{key.upper()} ({self.where()})"

    def raw(self, key: str):
        """(value, folder a relative value is taken from), or (None, None) when the key is not set anywhere."""
        if key not in KEYS:
            raise KeyError(key)
        env = os.environ.get(ENV_PREFIX + key.upper())
        if env:
            return env, self.cwd
        if self.values.get(key) not in (None, ""):
            return self.values[key], self.path("project_dir") if key in IN_PROJECT else self.base
        if KEYS[key][0] is not None:
            return KEYS[key][0], self.base
        return None, None

    def text(self, key: str) -> str:
        value, _ = self.raw(key)
        return "" if value is None else str(value)

    # ---- paths
    def path(self, key: str) -> Path:
        """Absolute path for `key`. The file need not exist. ConfigError when the key has no value and no default."""
        value, folder = self.raw(key)
        if value is not None:
            return (folder / Path(str(value)).expanduser()).resolve()
        if key == "pcbdoc":
            found = sorted(self.path("project_dir").glob("*.PcbDoc"))
            if len(found) == 1:
                return found[0].resolve()
            raise ConfigError(f"{len(found)} *.PcbDoc files in {self.path('project_dir')}: {self.hint(key)}")
        if key == "drc_report":
            return self.path("project_dir") / "Project Outputs" / f"Design Rule Check - {self.board_name()}.drc"
        if key == "pcb_dump":
            return self.path("board_data_dir") / "pcb_dump.txt"
        if key == "dsn":
            return self.path("session_dir") / f"{self.board_name()}.dsn"
        raise ConfigError(f"`{key}` ({KEYS[key][1]}) is not configured: {self.hint(key)}")

    def need(self, key: str) -> Path:
        """Like path(), but the file or folder must exist."""
        path = self.path(key)
        if not path.exists():
            raise ConfigError(f"{path} does not exist ({KEYS[key][1]}): {self.hint(key)}")
        return path

    def board_name(self) -> str:
        """File name of the board without .PcbDoc; 'board' when it cannot be told (never raises)."""
        try:
            return self.path("pcbdoc").stem
        except ConfigError:
            return "board"

    def sheets(self) -> list[str]:
        """Schematic sheet names in sheet order (sheet 1 first)."""
        env = os.environ.get(ENV_PREFIX + "SHEETS")
        if env:
            return [s.strip() for s in env.split(",") if s.strip()]
        if self.values.get("sheets"):
            return [str(s) for s in self.values["sheets"]]
        return sorted(p.stem for p in self.path("project_dir").glob("*.SchDoc"))

    def sheet_picture(self, number: int, name: str) -> Path:
        return self.path("screenshots_dir") / self.text("sheet_picture").format(n=number, name=name)

    def describe(self) -> str:
        lines = [f"config file: {self.where()}"]
        for key in KEYS:
            try:
                value = ", ".join(self.sheets()) if key == "sheets" else self.text(key) if key in NOT_PATHS else self.path(key)
                mark = "" if key in NOT_PATHS or Path(value).exists() else "   (does not exist)"
            except ConfigError:
                value, mark = "-", "   (not set)"
            lines.append(f"  {key:16s} {value}{mark}")
        return "\n".join(lines)


_cache: dict = {}


def load(start: Path | None = None, reload: bool = False) -> Config:
    """The config for the current directory (or `start`). Cached per process; never fails because no file exists."""
    key = (str(start or Path.cwd()), os.environ.get(ENV_FILE))
    if reload or key not in _cache:
        source = find_file(start)
        values = {}
        if source:
            try:
                values = tomllib.loads(source.read_text(encoding="utf-8"))
            except tomllib.TOMLDecodeError as exc:
                raise ConfigError(f"{source}: {exc} (write Windows paths with / or in 'single quotes')") from None
        _cache[key] = Config(source, values, start)
    return _cache[key]


if __name__ == "__main__":
    try:
        print(load().describe())
    except ConfigError as exc:
        sys.exit(f"boardconfig: {exc}")
