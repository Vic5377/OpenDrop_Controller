# OpenDrop V4 Controller

Control an OpenDrop V4 board over USB using a terminal, a keyboard-driven graphical interface or your own Python application. You can select fluxels, dispense from reservoirs and read board feedback. A JSON layout maps each cartridge’s labels and coordinates to the board’s 128 electrode outputs.

## Getting started

Open a terminal in the project directory and install the dependencies in your Python environment.

```sh
python -m pip install -r requirements.txt
```

Connect the board over USB and choose one controller. If you use a custom cartridge, [select its layout](#custom-cartridge-layouts) before launching.

| Controller | Launch command | Use it to |
| --- | --- | --- |
| [Basic Controller](#basic-controller) | `python basic_controller.py` | Enter labels, coordinates and commands in the terminal. |
| [Joystick Controller](#joystick-controller) | `python joystick_controller.py` | Move with the arrow keys and see electrode activity and feedback on the cartridge layout. |

At `OpenDrop serial port:`, enter the board’s port name or full device path in the terminal. You can enter a known port even if it is missing from the list. Both controllers clear the electrodes on startup.

## Basic Controller

At the `OpenDrop>` prompt, enter one command per line. Use the labels, coordinates and reservoir IDs defined in your active layout. The examples below use the default cartridge.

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

`feedback_positions` contains **frame indices** from 0 to 127. On a custom layout, these can differ from the labels you enter. The Basic Controller prints the raw positions. In Python, `Operations.GetFeedback(reply)` returns labels in the same order, skipping frame indices with no label in the active layout. The raw reply stays unchanged.

For example, if a reply contains `[8, 9, 15, 17]` on the [14 × 6 redesign](#example-with-four-reservoirs), the mapped labels are `[9, 17]`. Positions `8` and `15` are unused.

## Joystick Controller

The Joystick Controller requires Python with Tkinter. After you enter the serial port in the terminal, select the controller window to use the keyboard. The title bar shows the current mode and feedback setting.

Start **unlocked**. Move the blue outline to a fluxel, press `Space` to energize it, then use the arrow keys to energize adjacent fluxels one at a time. Press `Space` again to move the outline freely while leaving the last fluxel energized.

| Key | Action |
| --- | --- |
| Arrow keys | Move focus one position. While locked, each valid move replaces the active pattern with the destination fluxel. |
| `Space` | Lock or unlock focus on a grid fluxel. Reservoirs can only be selected while unlocked. |
| `d` | Dispense from the selected reservoir. |
| `f` | Toggle feedback for the next transmission and subsequent frames. |
| `Esc` | Clear all electrodes and unlock focus when idle. |
| `q` or close window | Wait for any current operation to finish, then clear the electrodes and disconnect. |

**While the title shows `Sending` or `Dispensing`, the controller ignores all controls except quit.** Pressing `Esc` during dispensing will neither interrupt the sequence nor queue a clear command.

### Reading the display

- A **blue outline** marks the current keyboard focus.
- A **green fill** shows the commanded electrode pattern. During dispensing, the reservoir stays highlighted while its internal pads switch.
- A **teal circle** marks a grid fluxel where the board reported liquid in the latest feedback reply. The circle can appear inside a focused or energized fluxel.

Feedback starts off. Pressing `f` clears the circles and sends no frame. With feedback enabled, circles update after a completed command. Moving focus while unlocked leaves the last reading visible. Dispensing updates the circles only after the final reply.

### Dispensing from a reservoir

1. Unlock focus and move to the reservoir’s [receiving fluxel](#reservoirs). For R1 on the original cartridge, select label `113`.
2. Press the arrow pointing toward the reservoir (`→` for R1), then press `d`.
3. Wait for the six-frame sequence to finish. Focus returns to the receiving fluxel, still unlocked. Both the reservoir and receiver remain energized.
4. Press `Space` to energize just the receiver and resume locked movement, or press `Esc` to clear both.

## Custom cartridge layouts

Both [basic_controller.py](basic_controller.py) and [joystick_controller.py](joystick_controller.py) default to [Layouts/layout_0.json](Layouts/layout_0.json). Copy that file to `Layouts/layout_1.json` and edit the copy. In each controller you use, set the path before launching it.

```python
LAYOUT_FILE = Path(__file__).resolve().parent / "Layouts" / "layout_1.json"
```

### Choose the grid dimensions

Use the smallest rectangle that covers all positions you want to keep, including reservoir pads. Use `null` in `mapping` to leave a position empty inside that rectangle.

| Cartridge | `columns` × `rows` | How to write the matrices |
| --- | --- | --- |
| Original 14 × 8 array with two reservoir columns | 16 × 8 | Use the original layout unchanged. |
| Smaller rectangular array without reservoirs | Width × height of the new grid | Resize both matrices together and keep the wired frame indices. See the [six-fluxel example](#example-with-six-fluxels). |
| 14 × 6 array with eight pads on each side | 16 × 8 | Keep both outer columns intact. Mark the missing top and bottom positions in the 14 inner columns as `null`. See the [14 × 6 example](#example-with-four-reservoirs). |

Both matrices use zero-based `[column][row]` coordinates. Write one inner array per column, from left to right. Within each column, list positions from top to bottom. Every inner array must have exactly `rows` entries.

**Changing `rows` affects every column.** With `"rows": 6`, `BuildLookup()` reads only entries 0 through 5. It skips entries 6 and 7 even in the reservoir columns. To remove the top and bottom electrodes from selected columns, keep eight entries and mark the two missing positions explicitly.

### Match labels to hardware

| Field | What to enter |
| --- | --- |
| `name`, `layout_type` | Give the cartridge a descriptive name and use `"grid"` for the layout type. |
| `columns`, `rows` | The number of inner arrays and the number of entries in each array. |
| `frame_index_by_column[x][y]` | The hardware frame index from 0 to 127. Preserve the index if the electrode keeps its wiring. |
| `mapping[x][y]` | A unique integer label for `Energize()`, or `null` for an unused position. Label `0` is valid. |
| `reservoirs` | An object keyed by installed reservoir IDs. Use `{}` if there are none. |

For the original V4 wiring, find each frame index in [Fluxel_Lookup.md](Fluxel_Lookup.md) or calculate `8 * (X - 1) + (Y - 1)` from the one-based PCB reference `FLUXL_X_Y`. The factor stays **8** even when the custom grid has six rows. The PCB numbers can differ from the grid coordinates.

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

### Example with four reservoirs

The **14 × 6 redesign** removes PCB rows 1 and 8 from PCB columns 2 through 15. The two outer columns still use all eight positions. Start with [layout_0.json](Layouts/layout_0.json) and keep the existing labels for surviving electrodes.

1. Rename the layout. Keep `"columns": 16`, `"rows": 8` and the entire `frame_index_by_column` matrix unchanged.
2. In `mapping`, leave columns `0` and `15` unchanged. For each column from `1` through `14`, replace the first and last labels with JSON `null`. Keep the six middle labels in place.
3. Update the four receiving labels using the table below. Each receiver must be a mapped grid electrode next to its reservoir.

For example, these two arrays describe grid column `x = 1`, the first column of regular electrodes.

| Matrix | Eight entries from top to bottom |
| --- | --- |
| `frame_index_by_column[1]` | `[8, 9, 10, 11, 12, 13, 14, 15]` |
| `mapping[1]` | `[null, 9, 10, 11, 12, 13, 14, null]` |

The first selectable fluxel in this column is at `(1, 1)` and has label `9`. The Basic Controller rejects `1,0` and `1,7`. The Joystick Controller skips these positions when drawing the grid and linking arrow-key moves.

The result is **84 regular electrodes, 16 reservoir pads and 28 empty positions**. The joystick displays the 16 pads as four reservoir shapes. To check the layout without a board, run this from the project directory after saving the file.

```python
from layout import Layout

board = Layout("Layouts/layout_1.json")
assert (board.columns, board.rows) == (16, 8)
assert sum(label is None for col in board.mapping for label in col) == 28
assert board.CoordinateToFrame(1, 1) == 9
assert [board.ReservoirToFrame(i) for i in range(1, 5)] == [114, 117, 10, 13]
```

### Reservoirs

Keep the original IDs of installed reservoirs and omit any that are absent. Set `receiving_fluxel` to the **label** of the receiving electrode. In the two layouts below, each retained label equals its hardware frame index.

| ID | `position` | Original label | 14 × 6 redesign label | Redesign grid coordinate |
| --- | --- | ---: | ---: | --- |
| `"1"` | `top_right` | 113 | 114 | `(14, 2)` |
| `"2"` | `bottom_right` | 118 | 117 | `(14, 5)` |
| `"3"` | `top_left` | 9 | 10 | `(1, 2)` |
| `"4"` | `bottom_left` | 14 | 13 | `(1, 5)` |

For example, if you relabel the electrode at `(14, 2)` as `300`, set reservoir `"1"` to `"receiving_fluxel": 300`. Keep `frame_index_by_column[14][2]` at `114`. The controller resolves label `300` to frame index `114` when dispensing.

Each reservoir’s four internal frame indices are fixed in `Operations.RESERVOIR_ELECTRODES` in [functions.py](functions.py). If you rewire those pads, update that table as well.

## Controller modules

| Module | Responsibility |
| --- | --- |
| [basic_controller.py](basic_controller.py) | Runs the terminal interface, accepts commands and prints decoded replies. |
| [joystick_controller.py](joystick_controller.py) | Draws selectable fluxels and reservoirs, supports keyboard movement and displays mapped feedback. |
| [core.py](core.py) | Lists serial ports, manages the connection, sends 32-byte commands and decodes 24-byte replies. |
| [layout.py](layout.py) | Converts between labels, coordinates and frame indices, and looks up each reservoir’s receiving electrode. |
| [functions.py](functions.py) | Provides electrode control, feedback conversion and six-step reservoir dispensing. |

Each `Energize()` call replaces the entire electrode pattern. Pass all desired labels together, as in `Energize(1, 3, 5)`. `Clear()` turns off all electrodes. `Dispense()` leaves the reservoir and receiving electrode active after the last step.

`SetFeedback()` changes the setting sent with the next command. `GetFeedback(reply)` converts the returned frame indices to labels. Magnet and temperature methods in `Operations` are placeholders.
