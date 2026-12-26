# OpenDrop V4 Controller

Control an OpenDrop V4 board over USB from the terminal or your own Python application. You can select fluxels, dispense from reservoirs and read board feedback. A JSON layout maps each cartridge’s labels and coordinates to the board’s 128 electrode outputs.

## Getting started

Open a terminal in the project directory and install the dependencies in your Python environment.

```sh
python -m pip install -r requirements.txt
```

Connect the board over USB and start the Basic Controller. If you use a custom cartridge, [select its layout](#custom-cartridge-layouts) before launching.

```sh
python basic_controller.py
```

At `OpenDrop serial port:`, enter the board’s port name or full device path. You can enter a known port even if it is missing from the list. The controller clears the electrodes on startup and displays `OpenDrop>`.

At the prompt, enter a fluxel label from your layout. Use `clear` to turn off all electrodes or `q` to disconnect.

## Basic Controller

Enter one command per line. Use the labels, coordinates and reservoir IDs defined in your active layout. The examples below use the default cartridge.

| Command | Example | Action |
| --- | --- | --- |
| `<label>` | `17` | Energize one fluxel by label. |
| `<x>,<y>` | `2,1` | Energize one fluxel by zero-based layout column and row. |
| `r<id>` | `r1` | Run the six-frame dispense sequence for a reservoir. |
| `feedback on` / `feedback off` | `feedback on` | Change the feedback setting for the next transmission and subsequent frames. |
| `clear` | `clear` | Turn off all electrodes and keep the session open. |
| `q` | `q` | Send a clear frame and disconnect. |

Selecting a fluxel replaces the previous electrode pattern in a single frame. Invalid input leaves the current pattern unchanged.

Dispensing pauses the prompt until all six frames have been sent, with a 0.5-second delay between frames. The final frame keeps the reservoir and receiving fluxel active until you select another pattern or clear the electrodes. The completion message confirms the sequence finished, but cannot verify physical droplet movement.

### Reading feedback

Feedback starts off. Enter `feedback on` to enable it on the next transmission. Changing the setting alone sends no frame. Selecting a fluxel or entering `clear` prints the decoded reply, including feedback positions, three temperature readings and the board ID.

`feedback_positions` contains **frame indices** from 0 to 127. On a custom layout, these can differ from the labels you enter. Use `GetFeedback(reply)` in Python to convert them to labels.

## Custom cartridge layouts

The Basic Controller defaults to [layout_0.json](Layouts/layout_0.json). To use another layout, set `LAYOUT_FILE` in [basic_controller.py](basic_controller.py) to the path of your cartridge’s JSON file.

To create a layout, copy the default file and edit the copy. Use [Fluxel_Lookup.md](Fluxel_Lookup.md) or the formula `frame_index = 8 * (X - 1) + (Y - 1)` to find the frame index for each PCB electrode.

A **label** is the integer you pass to `Energize()`. A **frame index** selects the physical output wired to that electrode. Keep the hardware index when you move or relabel a fluxel.

Both matrices use `[column][row]` with zero-based coordinates. List columns from left to right and entries in each column from top to bottom. Each matrix must contain `columns` arrays of `rows` entries.

| Field | What to enter |
| --- | --- |
| `name` | A descriptive cartridge name. |
| `layout_type` | Use `"grid"` for a rectangular layout. |
| `columns`, `rows` | The dimensions of the custom grid. |
| `frame_index_by_column` | The frame index from 0 to 127 for each wired electrode. |
| `mapping` | A unique integer label for each electrode. Use `null` for an unused position and keep its place in both arrays. |
| `reservoirs` | An object keyed by reservoir ID. Use `{}` when there are no reservoirs. |

### Example with six fluxels

This complete layout keeps columns 2 and 3 and rows 2 through 4 of the original PCB. It assigns labels 0 through 5 to the six remaining electrodes.

```json
{
  "name": "Six-fluxel cartridge",
  "layout_type": "grid",
  "columns": 2,
  "rows": 3,
  "frame_index_by_column": [
    [9, 10, 11],
    [17, 18, 19]
  ],
  "mapping": [
    [0, 1, 2],
    [3, 4, 5]
  ],
  "reservoirs": {}
}
```

Label `3` is at `mapping[1][0]`. The matching entry in `frame_index_by_column[1][0]` is `17`, the hardware index for `FLUXL_3_2`.

### Reservoirs

Keep the original IDs of installed reservoirs and omit any that are absent. In [layout_0.json](Layouts/layout_0.json), reservoir `"1"` has position `"top_right"` and receiving fluxel `113`.

**`receiving_fluxel` is a label from `mapping`.** If you change the label of the receiving electrode, update this field too. The four internal electrode indices per reservoir are fixed in `Operations.RESERVOIR_ELECTRODES` in [functions.py](functions.py). Changing the JSON alone assumes those connections stay the same.

## Controller modules

| Module | Responsibility |
| --- | --- |
| [basic_controller.py](basic_controller.py) | Runs the terminal interface, accepts commands and prints decoded replies. |
| [core.py](core.py) | Lists serial ports, manages the connection, sends 32-byte commands and decodes 24-byte replies. |
| [layout.py](layout.py) | Converts between labels, coordinates and frame indices, and looks up each reservoir’s receiving electrode. |
| [functions.py](functions.py) | Provides electrode control, feedback conversion and six-step reservoir dispensing. |

Each `Energize()` call replaces the entire electrode pattern. Pass all desired labels together, as in `Energize(1, 3, 5)`. `Clear()` turns off all electrodes. `Dispense()` leaves the reservoir and receiving electrode active after the last step.

`SetFeedback()` changes the setting sent with the next command. `GetFeedback(reply)` converts the returned frame indices to labels. Magnet and temperature methods in `Operations` are placeholders.
