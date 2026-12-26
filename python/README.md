# VFD Explorer

| Folder | What belongs there |
| --- | --- |
| `vfd_app.py` | Starts the app |
| `app/` | The window. One folder per page, and `shared/` for the theme, icons and widgets |
| `app/schematic/` | Draws the circuits: `reader.py` reads the LTspice file, `layout.py` places everything, `symbols.py` has one function per symbol and `view.py` shows it |
| `app/motor/` | Draws the Simulink model, the turning motor and the live curves |
| `models/` | The calculations. They know nothing about the window |
| `tests/` | Checks the models against the LTspice and Simulink results |
| `analysis/` | The scripts that make the figures for the report, one folder per phase |

Install once: `python -m pip install -r requirements.txt`

Start the app: `python vfd_app.py`

Run the tests: `python tests/test_rectifier.py`, `python tests/test_inverter.py`, `python tests/test_motor.py` and `python tests/test_schematic.py`

To add a phase, create `models/<phase>.py` and `app/<phase>/page.py` (a `SimulationPage`, like the rectifier and the inverter), then add one `_add_page` line in `app/main_window.py`.

The circuits are drawn from the LTspice files in `1-rectifier/ltspice` and `2-inverter/ltspice`, and the motor page from the Simulink file in `3-motor`. The comparison values come from the `data` folders.

All colours and sizes are in `app/shared/theme.py`.
