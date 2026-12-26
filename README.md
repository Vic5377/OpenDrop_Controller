# OpenDrop V4 Controller

This Python controller uses pySerial to communicate with an OpenDrop V4 board over USB. It maps the fluxel labels on a cartridge to the board’s 128 electrode outputs. You can change the layout in JSON without changing the serial protocol.

## Getting started

From the project directory, install the dependencies in your Python environment.

```sh
python -m pip install -r requirements.txt
```

You can check the original 16 × 8 layout without connecting a board. Run this example from the project directory.

```python
from layout import Layout

board = Layout("Layouts/layout_0.json")
print(board.LabelToFrame(17))        # 17
print(board.FrameToCoordinate(17))   # (2, 1)
print(board.ReservoirToFrame(1))     # 113
```

## Custom cartridge layouts

Copy [layout_0.json](Layouts/layout_0.json) to a new file such as `layout_1.json`. Use [Fluxel_Lookup.md](Fluxel_Lookup.md) or the conversion formula: `frame_index = 8 * (X - 1) + (Y - 1)` to find the frame index for each PCB electrode.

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
| [core.py](core.py) | Lists serial ports, manages the connection, sends 32-byte commands and decodes 24-byte replies. |
| [layout.py](layout.py) | Converts between labels, coordinates and frame indices, and looks up each reservoir’s receiving electrode. |
| [functions.py](functions.py) | Provides electrode control, feedback conversion and six-step reservoir dispensing. |

Each `Energize()` call replaces the entire electrode pattern. Pass all desired labels together, as in `Energize(1, 3, 5)`. `Clear()` turns off all electrodes. `Dispense()` leaves the reservoir and receiving electrode active after the last step.

`SetFeedback()` changes the setting sent with the next command. `GetFeedback(reply)` converts the returned frame indices to labels. Magnet and temperature methods in `Operations` are placeholders.
