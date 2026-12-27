# altium-board-tools

Python and DelphiScript tools written while designing one Altium Designer 26 board, the
[Squid Debugger V1](https://github.com/bjornhbengtsson/squid-debugger), and moved here so they can be used on other
boards. They read Altium's binary schematic and PCB files without Altium, generate schematic sheets, check a placed and
routed board, and run a "router copilot": a panel inside Altium that proposes routes, shows them as a ghost, and turns
them into copper only when you press Accept.

Part of this is generic code. The rest is the Squid Debugger's own data (placement tables, circuit definitions,
routing specs), kept under `examples/squid_debugger/` as a worked example and not generalised.

## Layout

| Folder | What is in it |
|---|---|
| `boardconfig.py` | Finds your board project (`boardtools.toml`). Every Python tool gets its paths from here. |
| `altium_io/` | Readers for Altium files. Standard library only. |
| `schematic_gen/` | Library for writing `.SchDoc` sheets from Python. |
| `pcb/` | Board checks and pictures that work on any project. |
| `router_copilot/` | Router copilot: Python side, tests, and its Altium scripts in `router_copilot/altium/`. |
| `examples/squid_debugger/` | Everything specific to the Squid Debugger V1, with a `boardtools.toml` that runs it in place. |

## Tools

| Tool | What it does |
|---|---|
| `altium_io/cfb.py` | Reads the OLE compound file container that `.SchDoc`, `.PcbDoc`, `.IntLib` use. |
| `altium_io/schnet.py` | Prints components and nets of a `.SchDoc` (geometric netlist extraction). |
| `altium_io/compare_nets.py` | Compares the connectivity of two `.SchDoc` files. |
| `altium_io/libpins.py` | Lists symbol pins and footprint names of a `.SchLib` / `.IntLib`. |
| `altium_io/intlib_extract.py` | Extracts the source libraries from an `.IntLib`. |
| `schematic_gen/schgen.py` | Record-level reading, editing and writing of schematic sheets (includes the container writer). |
| `schematic_gen/wired.py` | Places parts and draws wires, labels and ports as one block. |
| `pcb/drc_summary.py` | Summarises Altium's DRC text report: count per rule, then each violation. |
| `pcb/sch_images.py` | Cuts Altium's Smart PDF into one picture per schematic sheet. |
| `pcb/pcb_shots.py` | Takes PCB pictures from the running Altium window (sends keys and mouse drags to Altium). |
| `pcb/step_info.py` | Prints the real bounding box and lead positions of a STEP model. |
| `router_copilot/copilot.py` | Orchestrator: reads the board dump and HUD commands, writes state for the HUD. |
| `router_copilot/bridge.py` | Reads the HUD's board dump; finds hand edits; width, zone and clearance checks. |
| `router_copilot/proposal.py`, `propose.py`, `flow.py` | Proposals, their review, batch accept, manual / assist / auto modes. |
| `router_copilot/ses.py` | Runs the Freerouting CLI on a Specctra export and turns its result into proposals. |
| `router_copilot/pathfind.py`, `plan.py`, `waypoints.py`, `render.py` | Grid router and waypoint routes for scripted routing, with a picture of the result. |
| `router_copilot/gndvias.py`, `remove.py`, `guide.py` | Ground via planning, track removal lists, per-part routing guidance. |
| `router_copilot/altium/copilot_hud.pas` | The HUD panel in Altium (`RouterCopilot.PrjScr` > `RunCopilotHud`). |
| `router_copilot/altium/board_setup.pas` | One-off rule and clean-up scripts used on the Squid Debugger. Read a procedure before running it. |
| `router_copilot/altium/hud_dfm.py` | Generates `copilot_hud.dfm`, the HUD layout. |

In `examples/squid_debugger/`:

| Folder | What it does |
|---|---|
| `pcb/pcb_place.py` | Placement and designator tables for the board; writes `altium/place_v1.pas` and a preview. |
| `pcb/pcb_check.py` | Checks the real board against those tables: position, spacing, designators, layer stack, 3D models. |
| `pcb/bom.py` | Draft BOM from the board dump and a part-number table. |
| `pcb/pcb_options.py`, `pcb/make_efuse_step.py` | Layout option sketches; a simple STEP model of one package. |
| `altium/place_v1.pas` | Generated script: PlaceV1, DumpV1 (writes `pcb_dump.txt`), and helpers. |
| `schematic/` | `gen_sheet1.py`, `gen_sheet2.py` generate the six sheets; `verify_*.py` check them; `templates/`, `oneoff/`. |
| `route_specs/` | The staged routing run of the board, one script per stage. |
| `pages/` | Design page, block diagrams and the power-path calculations (`calc.py`, `calc_v1.py`). |
| `data/` | `pcb_dump.txt`, `des_pins.json`, `routing_constraints.yaml`, `parts.yaml`. |

## Requirements

- Python 3.11 or newer. `pip install -r requirements.txt` (PyYAML, numpy, Pillow, PyMuPDF, pytest).
  `altium_io/` and `schematic_gen/` need only the standard library.
- Altium Designer 26 for the `.pas` scripts (File > Run Script). Tested on 26.10.1 and 26.11.1, Windows.
- [Freerouting](https://github.com/freerouting/freerouting) CLI for `ses.py run`. It is GPL-3 and is not bundled:
  unpack it anywhere and name the folder in `boardtools.toml` (`freerouting`) or in `FREEROUTING_CLI`.
- Node with `playwright`, only for the PNG step of `examples/squid_debugger/pages/build.py`.

## Quick start

The readers take file names and need no setup:

```
python altium_io/schnet.py path/to/Sheet.SchDoc
python altium_io/compare_nets.py a.SchDoc b.SchDoc
python pcb/drc_summary.py "path/to/Project Outputs/Design Rule Check - Board.drc"
```

Everything else finds the board through one file:

1. Copy `boardtools.example.toml` to the root of your board repository as `boardtools.toml` and edit it.
2. Run the tools from anywhere inside that repository.

```
cd my-board
python ../altium-board-tools/boardconfig.py        # prints every path as resolved
python ../altium-board-tools/pcb/drc_summary.py
```

Tests (router copilot, 142 tests, no Altium needed; they run on the bundled example data):

```
python -m pytest
```

## Configuration

`boardconfig.py` resolves each key in this order:

1. environment variable `BOARDTOOLS_<KEY>` (for example `BOARDTOOLS_PCBDOC`); relative values from the current directory
2. `boardtools.toml`: the file named by `BOARDTOOLS_CONFIG`, else the first one found in the current directory or above;
   relative values from the folder of that file
3. the default

| Key | Default | Meaning |
|---|---|---|
| `project_dir` | `hardware` | Folder of the Altium project. |
| `pcbdoc` | the only `*.PcbDoc` in `project_dir` | The board file. |
| `sheets` | every `*.SchDoc`, sorted | Schematic sheet names in sheet order. |
| `drc_report` | `Project Outputs/Design Rule Check - <board>.drc` | Altium's DRC report. |
| `smart_pdf` | none | Smart PDF read by `pcb/sch_images.py`. |
| `board_data_dir` | `boarddata` | `pcb_dump.txt`, `des_pins.json`, probe logs. |
| `pcb_dump` | `board_data_dir/pcb_dump.txt` | Board dump written by DumpV1. |
| `constraints` | `routing_constraints.yaml` | Net classes, widths, zones for the router copilot. |
| `parts` | `parts.yaml` | Parts with datasheet links, shown in the HUD. |
| `session_dir` | `route_session` | Router copilot session folder. |
| `dsn` | `session_dir/<board>.dsn` | Specctra export of the board. |
| `freerouting` | newest `../route_tools/freerouting-cli-*` | Folder of the Freerouting CLI. |
| `design_dir`, `screenshots_dir`, `docs_img_dir` | `design`, `screenshots`, `docs/img` | Where generated files go. |
| `sheet_picture` | `sheet{n}_{name}.png` | File name of a sheet picture in `screenshots_dir`. |

A path that is missing gives one line naming the key to set. Scripts that already took file arguments still do, and
an argument wins over the config.

### Altium scripts

DelphiScript cannot read the TOML file, so the scripts carry their few paths as constants in a block marked
`EDIT THESE FOR YOUR PROJECT` at the top of each file:

| File | What to edit |
|---|---|
| `router_copilot/altium/copilot_hud.pas` | Nothing if `boardtools.toml` is in the folder above the PcbDoc's folder: the HUD then works in that folder (`route_session\`, `start_copilot.bat`). Otherwise `HudFallbackRoot`. `BrX0` / `BrY0` are the board origin in mils. |
| `router_copilot/altium/copilot_spike.pas` | Same rule, `FallbackRoot`. |
| `router_copilot/altium/board_setup.pas` | `SetupRoot`: the folder holding `route_session\`. |
| `examples/squid_debugger/altium/place_v1.pas` | Do not edit: it is generated. `pcb_place.py` writes the absolute paths from `boardtools.toml` into it, so run `pcb_place.py` once on your machine. |

For the HUD's "Start copilot" button, copy `router_copilot/start_copilot.bat` next to your `boardtools.toml` and set
`BOARDTOOLS_HOME` in it (or as an environment variable) to your clone of this repository.

## Worked example: Squid Debugger V1

`examples/squid_debugger/boardtools.toml` points at a clone of
[squid-debugger](https://github.com/bjornhbengtsson/squid-debugger) next to this repository and at the board data in
`examples/squid_debugger/data/`. What the example scripts write goes to `examples/squid_debugger/out/` (git-ignored).

```
git clone https://github.com/bjornhbengtsson/squid-debugger ../squid-debugger
cd examples/squid_debugger
python pcb/pcb_check.py                 # board against the placement tables
python schematic/verify_gen.py          # sheets 2-6 against their circuit definition
python schematic/verify_sheet1.py
python ../../pcb/drc_summary.py         # needs a DRC run in Altium first
python pcb/bom.py
```

`schematic/gen_sheet1.py` and `gen_sheet2.py` without arguments write into `project_dir`, that is into the
squid-debugger clone. Pass output file names to write somewhere else.

Comments in the code that cite `design/ROUTING_HITL.md`, `ROUTING_RESEARCH.md`, `V1_PLAN.md` or a changelog number
refer to documents in the squid-debugger repository.

## Known limits

- `schnet.py` is a geometric, approximate netlist extractor: it joins wires, pins, labels, ports and power ports by
  position, one sheet at a time, and joins same-named labels. It is a check, not a replacement for Altium's compiler.
- The Altium scripts were run on Altium Designer 26.10.1 / 26.11.1 only. In this Altium an identifier the script
  engine does not know is not caught by Try/Except and blocks every script until Run > Stop; try new calls in
  `copilot_spike.pas` first.
- Not run in Altium since the move to this repository: the HUD finding its folder by `boardtools.toml`, the
  "Start copilot" button with the copied `start_copilot.bat`, and the edited constants. The script logic is unchanged.
  `pcb_shots.py` was not run either.
- `pcb_shots.py` drives the Altium window with keys and mouse drags and saves fixed file names (`V1_pcb_*`).
- The router copilot code is generic in its file formats but was only used on one board. `guide.py` holds routing
  advice worded for that board, `board_setup.pas` holds its rule names, and the tests need its example data.
- The HUD and `board_setup.pas` always use `route_session\` beside `boardtools.toml`; a different `session_dir`
  works for the Python side only.
- Windows only for anything that touches Altium. The readers and the tests are plain Python.

## License

MIT, see [`LICENSE`](LICENSE). Freerouting is a separate GPL-3 program: it is run as an external tool and is not included here.
