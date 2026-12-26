"""
OpenDropV4 Basic Controller
"""

from pathlib import Path

from core import OpenDrop
from functions import Operations
from layout import Layout


LAYOUT_FILE = Path(__file__).resolve().parent / "Layouts" / "layout_0.json"

def ReadCommand(command: str, layout: Layout) -> tuple[str, int]:
    # Read command related to fluxel or reservoir control
    # Input case 1: use reservoir
    if command.startswith("r"):
        return "dispense", int(command[1:])

    # Input case 2: energize fluxel with coordinate
    if "," in command:
        x, y = map(int, command.split(","))
        frame = layout.CoordinateToFrame(x, y)
        return "node", layout.FrameToLabel(frame)

    # Input case 3: energize fluxel with label
    return "node", int(command)


def Run(operations: Operations) -> None:
    print("OpenDropV4 Basic Controller")
    print("Type 'q' to quit the program.")
    print("Type 'clear' to clear all fluxels.")
    print("Type 'feedback on' or 'feedback off' to enable or disable feedback.")
    print("Type 'r<reservoir_id>' to dispense from a reservoir (e.g., r1, r2, r3, r4).")
    print("Type '<label>' to energize a fluxel by label (e.g., 0, 1, 2, ...).")
    print("Type '<x>,<y>' to energize a fluxel by coordinate (e.g., 0,0; 1,2; ...).")

    while True:
        command = input("OpenDrop> ").strip().lower()

        if not command:
            continue

        if command == "q":
            print("Program terminated.")
            break

        # Clear all
        if command == "clear":
            reply = operations.Clear()
            print(f"Reply: {reply}")
            continue

        # Feedback on/off
        if command in ("feedback on", "feedback off"):
            if command == "feedback on":
                operations.SetFeedback(True)
                print("Feedback mode on since next frame")
            else:
                operations.SetFeedback(False)
                print("Feedback mode off")

            continue
        

        # Parse user input command
        try:
            action, value = ReadCommand(command, operations.layout)
        except (ValueError, IndexError, KeyError) as e:
            print(f"Invalid input: {e}")
            continue

        # Exe operations
        try:
            if action == "dispense":
                operations.Dispense(value)
                print(f"Reservoir {value} dispensed.")

            else:
                reply = operations.Energize(value)
                print(f"Label {value} energized.\nReply: {reply}")

        except KeyError as e:
            print(f"Unknown target: {e} or missing mapping in layout.")


def main() -> None:
    # Load layout
    layout = Layout(str(LAYOUT_FILE))
    print(f"Loaded layout: {layout.name} ({layout.layout_type})")

    # List available serial ports
    for port in OpenDrop.ListPorts():
        print(port.device, port.description)

    # Select serial port
    port_name = input("OpenDrop serial port: ").strip()

    if not port_name:
        print("No serial port specified. Exiting.")
        return

    # Initialize controller and operations
    controller = OpenDrop(port_name)
    operations = Operations(controller, layout)

    # Establish connection
    controller.Connect()

    try:
        operations.Clear()
        Run(operations)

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