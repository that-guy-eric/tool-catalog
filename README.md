# Tool Catalog

A bench reference GUI for repair shops: look up the tool on your bench,
pull its schematic and parts list, and generate a repair report for
record keeping.

Built for tool repair benches, but the core is generic - small engine
shops, equipment service centers, and any bench that lives by item
numbers off a diagram can adapt it to their own tools. Sample data
uses fictional brands and parts to demonstrate the core logic.

## Features
- Search by brand, model, or part number
- Parts list per tool: item #, part #, description, qty, cross-reference
- Schematic/diagram link or attached file per tool
- **Item-number auto-fill**: type comma-separated item numbers from the
  diagram and the report fills in part numbers and cross-references
- Repair report generator: customer, serial, observed condition, work
  performed, parts needed - saved as markdown
- Bulk parts import by paste (comma or tab separated)
- Local-first: one JSON data file, no cloud, no account, works offline

## Run it
Needs Python 3 with tkinter (included in standard installs).

- Linux/macOS: `python3 tool_catalog.py`
- Windows: install Python from python.org with default options, then
  double-click `run_catalog.bat`

Copy `catalog.sample.json` to `catalog.json` to start with sample data,
then add your own tools with the Add Tool / Import Parts buttons.
Your catalog data stays yours - back up `catalog.json` and the whole
catalog moves with you.

## License
Copyright (C) 2026 Eric Collyer

This program is free software: you can redistribute it and/or modify it
under the terms of the GNU General Public License as published by the
Free Software Foundation, either version 3 of the License, or (at your
option) any later version.

This program is distributed in the hope that it will be useful, but
WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
General Public License for more details.

Full license text: https://www.gnu.org/licenses/gpl-3.0.txt

Manufacturer schematics, manuals, and part numbers referenced by catalog
data belong to their respective owners. This project licenses the
catalog software, not third-party documents.
