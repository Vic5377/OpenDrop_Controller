"""
OpenDrop V4 Joystick Controller
"""

import tkinter as tk
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

from layout import Layout
from functions import Operations
from core import OpenDrop


LAYOUT_FILE = Path(__file__).resolve().parent / "Layouts" / "layout_0.json"

NODE_SIZE = 45
NODE_GAP = 4
PADDING = 30
DIRECTIONS = {
    "Left":  (-1, 0),
    "Right": (1, 0),
    "Up":    (0, -1),
    "Down":  (0, 1)
}

class JoystickController:
    def __init__(self, root: tk.Tk, ops: Operations, worker: ThreadPoolExecutor):
        self.root = root
        self.ops = ops
        self.layout = ops.layout
        self.worker = worker

        # Window config
        self.root.resizable(False, False)

        # Controller states
        self.focus = None
        self.locked = False
        self.feedback = False
        self.active = set()
        self.busy = None
        self.closing = False

        # Canvas object lookup dictionaries
        self.nodes = {}
        self.grid = {}
        self.circles = {}
        self.moves = {}

        # Collect reservoir electrode frame indices
        self.reservoir_frames = set()

        for reservoir_id in self.layout.reservoirs:
            frames = Operations.RESERVOIR_ELECTRODES[int(reservoir_id)]
            self.reservoir_frames.update(frames)

        # Initialization
        self.CreateCanvas()
        self.DrawGrid()
        self.DrawReservoirs()
        self.BuildMoves()
        self.UpdateTitle()
        self.root.bind("<q>", self.Close)
        self.root.protocol("WM_DELETE_WINDOW", self.Close)

        # Initialize focus
        if not self.grid:
            raise ValueError("No selectable electrodes")

        initial = self.grid.get((7, 4), next(iter(self.grid.values())))
        self.SetFocus(initial)

        # Keyboard bindings
        for key in DIRECTIONS:
            self.root.bind(f"<{key}>", self.MoveFocus)

        self.root.bind("<f>", self.ToggleFeedback)
        self.root.bind("<space>", self.ToggleLock)
        self.root.bind("<Escape>", self.Clear)
        self.root.bind("<d>", self.Dispense)


    # GUI functions

    def CreateCanvas(self):
        pitch = NODE_SIZE + NODE_GAP

        width = self.layout.columns * pitch - NODE_GAP + 2 * PADDING
        height = self.layout.rows * pitch - NODE_GAP + 2 * PADDING

        self.canvas = tk.Canvas(
            self.root,
            width=width,
            height=height,
            bg="#F5F5F5",
            highlightthickness=0
        )

        self.canvas.pack()

    def DrawGrid(self):
        pitch = NODE_SIZE + NODE_GAP

        for x in range(self.layout.columns):
            for y in range(self.layout.rows):
                label = self.layout.mapping[x][y]

                if label is None:
                    continue
                # Skip reservoir components
                if self.layout.LabelToFrame(label) in self.reservoir_frames:
                    continue

                self.grid[(x, y)] = label

                # Calculate pixel coordinates
                x1 = PADDING + x * pitch
                y1 = PADDING + y * pitch
                x2 = x1 + NODE_SIZE
                y2 = y1 + NODE_SIZE

                # Draw electrode
                node = self.canvas.create_rectangle(
                    x1, y1, x2, y2,
                    fill="#D9DDE3",
                    outline="#A0A5AD",
                    width=1
                )

                # Create hidden feedback circle
                cx = (x1 + x2) / 2
                cy = (y1 + y2) / 2
                radius = NODE_SIZE * 0.36

                circle = self.canvas.create_oval(
                    cx - radius,
                    cy - radius,
                    cx + radius,
                    cy + radius,
                    fill="",
                    outline="#008C95",
                    width=3,
                    state="hidden",
                    tags="liquid"
                )

                self.circles[label] = circle

                # Display electrode label
                self.canvas.create_text(
                    (x1 + x2) / 2,
                    (y1 + y2) / 2,
                    text=str(label),
                    fill="#333333",
                    font=("Arial", 11)
                )

                # Store canvas object ID
                self.nodes[label] = node

    def DrawReservoirs(self):
        for reservoir_id, info in self.layout.reservoirs.items():
            # Get receiving fluxel
            receiver = self.layout.ReservoirToLabel(int(reservoir_id))

            # Get receiving fluxel pixel coordinates
            x1, y1, x2, y2 = self.canvas.coords(self.nodes[receiver])

            # Vertical center
            cy = (y1 + y2) / 2

            # Determine reservoir direction
            if info["position"].endswith("_left"):
                d = -1
                cx = x1 - NODE_GAP
            else:
                d = 1
                cx = x2 + NODE_GAP

            # Reservoir dimensions
            w = NODE_SIZE
            h = NODE_SIZE
            neck = NODE_SIZE / 4

            # Draw reservoir
            node = self.canvas.create_polygon(
                cx, cy - neck,
                cx + d * w * 0.25, cy - neck,
                cx + d * w * 0.45, cy - h,
                cx + d * w, cy - h,
                cx + d * w, cy + h,
                cx + d * w * 0.45, cy + h,
                cx + d * w * 0.25, cy + neck,
                cx, cy + neck,
                fill="#B8D8F0",
                outline="#719BB8",
                width=1
            )

            # Display reservoir ID
            name = f"R{reservoir_id}"

            self.canvas.create_text(
                cx + d * w * 0.65,
                cy,
                text=name,
                fill="#333333",
                font=("Arial", 11, "bold")
            )

            # Store canvas object ID
            self.nodes[name] = node

    def BuildMoves(self):
        # Regular electrode navigation
        for (x, y), label in self.grid.items():
            for key, (dx, dy) in DIRECTIONS.items():

                target = self.grid.get((x + dx, y + dy))
                if target is not None:
                    self.moves[label, key] = target

        # Reservoir navigation
        for reservoir_id, info in self.layout.reservoirs.items():

            receiver = self.layout.ReservoirToLabel(int(reservoir_id))
            name = f"R{reservoir_id}"

            if info["position"].endswith("_left"):
                outward, inward = "Left", "Right"
            else:
                outward, inward = "Right", "Left"

            self.moves[receiver, outward] = name
            self.moves[name, inward] = receiver

    def SetFocus(self, target):
        # Restore previous focus outline
        if self.focus is not None:
            if isinstance(self.focus, str):
                color = "#719BB8"
            else:
                color = "#A0A5AD"

            self.canvas.itemconfig(
                self.nodes[self.focus],
                outline=color,
                width=1
            )

        # Update focus
        self.focus = target

        # Highlight new focus
        self.canvas.itemconfig(
            self.nodes[self.focus],
            outline="#1565C0",
            width=3
        )
    
    def MoveFocus(self, event):
        if self.busy:
            return

        target = self.moves.get((self.focus, event.keysym))

        if target is None:
            return

        # Unlocked movement
        if not self.locked:
            self.SetFocus(target)

        # Locked movement
        elif isinstance(target, int):
            self.Energize(target)

    def SetActive(self, *targets):
        new = set(targets)

        # Restore de-energized nodes
        for label in self.active - new:

            if isinstance(label, str):
                color = "#B8D8F0"
            else:
                color = "#D9DDE3"

            self.canvas.itemconfig(
                self.nodes[label],
                fill=color
            )

        # Highlight newly energized nodes
        for label in new - self.active:

            self.canvas.itemconfig(
                self.nodes[label],
                fill="#A8E6B0"
            )

        # Update active nodes
        self.active = new

    def ToggleLock(self, event=None):
        if self.busy or isinstance(self.focus, str):
            return

        if self.locked:
            self.locked = False
            self.UpdateTitle()

        else:
            self.Energize(self.focus)

    def Dispense(self, event=None):
        if self.busy or not isinstance(self.focus, str):
            return

        reservoir = self.focus
        rid = int(reservoir[1:])
        receiver = self.layout.ReservoirToLabel(rid)

        def done():
            self.SetActive(reservoir, receiver)
            self.SetFocus(receiver)

        # Highlight reservoir during dispensing
        self.SetActive(reservoir)

        self.Send(
            lambda: self.ops.Dispense(rid),
            done,
            "Dispensing"
        )

    def Clear(self, event=None):
        if self.busy:
            return

        def done():
            self.locked = False
            self.SetActive()

        self.Send(self.ops.Clear, done)

    def UpdateTitle(self):
        mode = self.busy or ("Locked" if self.locked else "Unlocked")

        if self.closing:
            mode = "Closing"

        feedback = "ON" if self.feedback else "OFF"

        self.root.title(
            f"OpenDrop V4 | {mode} | Feedback {feedback}"
        )

    def ShowFeedback(self, labels):
        # Hide previous feedback circles
        self.canvas.itemconfig("liquid", state="hidden")

        if not self.feedback:
            return

        # Display detected liquid positions
        for label in labels:

            if label in self.circles:
                self.canvas.itemconfig(
                    self.circles[label],
                    state="normal"
                )

    def ToggleFeedback(self, event=None):
        if self.busy:
            return

        self.feedback = not self.feedback

        self.ops.SetFeedback(self.feedback)

        self.ShowFeedback([])
        self.UpdateTitle()

    def Close(self, event=None):

        if self.busy:
            self.closing = True
            self.UpdateTitle()

        else:
            self.root.destroy()

    # Communication and execution functions

    def Send(self, work, done, status="Sending"):
        self.busy = status
        self.UpdateTitle()

        job = self.worker.submit(work)

        self.root.after(10, self.Poll, job, done)

    def Poll(self, job, done):
        # Wait for serial operation to complete
        if not job.done():
            self.root.after(10, self.Poll, job, done)
            return

        try:
            reply = job.result()

            # Update GUI
            done()

            # Display feedback
            if self.feedback:
                self.ShowFeedback(self.ops.GetFeedback(reply))

        except Exception as exc:
            print("Controller error:", exc)
            self.root.destroy()
            return

        self.busy = None

        if self.closing:
            self.root.destroy()
        else:
            self.UpdateTitle()

    def Energize(self, target):
        def done():
            self.locked = True
            self.SetActive(target)
            self.SetFocus(target)

        self.Send(
            lambda: self.ops.Energize(target),
            done
        )



def main():
    # Load cartridge layout
    layout = Layout(str(LAYOUT_FILE))

    # List available ports
    for port in OpenDrop.ListPorts():
        print(port.device, port.description)

    port_name = input("OpenDrop serial port: ").strip()

    if not port_name:
        return

    # Initialize controller
    controller = OpenDrop(port_name)
    operations = Operations(controller, layout)

    controller.Connect()

    try:
        operations.Clear()

        # Initialize single background worker
        with ThreadPoolExecutor(max_workers=1) as worker:

            root = tk.Tk()

            app = JoystickController(root, operations, worker)

            root.mainloop()

    finally:
        try:
            operations.Clear()
        finally:
            controller.Disconnect()


if __name__ == "__main__":
    try:
        main()

    except KeyboardInterrupt:
        print("\nExiting")

    except (OSError, ValueError) as e:
        print(f"Controller error: {e}")


