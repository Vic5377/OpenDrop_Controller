"""
OpenDropV4 Controller Control Functions
"""

from core import OpenDrop
from layout import Layout

import time

class Operations:
    # One reservoir component has reservoir, long pads, side pads, and entrance.
    RESERVOIR_ELECTRODES = {
        1: (123, 122, 121, 120),
        2: (124, 125, 126, 127),
        3: (3, 2, 1, 0),
        4: (4, 5, 6, 7)
    }

    def __init__(self, controller: OpenDrop, layout: Layout):
        self.controller = controller
        self.layout = layout

    def Energize(self, *labels: int) -> dict:
        frame_positions = [self.layout.LabelToFrame(label) for label in labels]
        return self.controller.Transmit(frame_positions)

    def Clear(self) -> dict:
        return self.controller.Transmit([])


    def SetFeedback(self, enable: bool) -> None:
        self.controller.feedback_enabled = enable

    def GetFeedback(self, reply: dict) -> list[int]:
        feedback_labels = []

        for frame in reply["feedback_positions"]:
            try:
                feedback_labels.append(self.layout.FrameToLabel(frame))
            except KeyError:
                continue

        return feedback_labels

    def SetMagnet(self, magnet_id: int, enable: bool) -> None:
        pass

    def SetTemperatures(self, temp1: int, temp2: int, temp3: int) -> None:
        pass

    def GetTemperatures(self, reply: dict) -> tuple[float, float, float]:
        pass


    def Dispense(self, reservoir_id: int, interval: float = 0.5) -> dict:
        # Retrieve the electrode positions for the specified reservoir
        reservoir, long_pads, side_pads, entrance = self.RESERVOIR_ELECTRODES[reservoir_id]

        receiver = self.layout.ReservoirToFrame(reservoir_id)

        sequence = [
            [reservoir],
            [reservoir, long_pads],
            [long_pads, side_pads, entrance],
            [entrance, receiver],
            [reservoir, long_pads, receiver],
            [reservoir, receiver]
        ]

        for i, frame_positions in enumerate(sequence):
            reply = self.controller.Transmit(frame_positions)

            if i < len(sequence) - 1:
                time.sleep(interval)

        return reply

