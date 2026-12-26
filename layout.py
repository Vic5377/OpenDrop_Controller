"""
OpenDropV4 Controller Auxiliary Functions for Various Cartridge Layout designs
"""

import json

class Layout:
    def __init__(self, file_path: str):
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # Important layout
        self.name = data['name']
        self.layout_type = data['layout_type']
        self.columns = data['columns']
        self.rows = data['rows']
        self.frame_index_by_column = data['frame_index_by_column']
        self.mapping = data['mapping']
        self.reservoirs = data['reservoirs']

        # Lookup dictionaries
        self._label_to_frame = {}
        self._frame_to_label = {}
        self._frame_to_coordinate = {}
        self.BuildLookup()


    def BuildLookup(self) -> None:
        self._label_to_frame.clear()
        self._frame_to_label.clear()
        self._frame_to_coordinate.clear()

        for x in range(self.columns):
            for y in range(self.rows):
                label = self.mapping[x][y]
                frame = self.frame_index_by_column[x][y]

                if label is not None:
                    self._label_to_frame[label] = frame
                    self._frame_to_label[frame] = label
                    self._frame_to_coordinate[frame] = (x, y)


    def LabelToFrame(self, label: int) -> int:
        return self._label_to_frame[label]

    def FrameToLabel(self, frame: int) -> int:
        return self._frame_to_label[frame]

    def CoordinateToFrame(self, x: int, y: int) -> int:
        if not (0 <= x < self.columns and 0 <= y < self.rows):
            raise IndexError(f"Coordinate ({x}, {y}) is outside the layout")

        if self.mapping[x][y] is None:
            raise KeyError(f"No fluxel at ({x}, {y})")
        
        return self.frame_index_by_column[x][y]

    def FrameToCoordinate(self, frame: int) -> tuple[int, int]:
        return self._frame_to_coordinate[frame]


    def ReservoirToLabel(self, reservoir_id: int) -> int:
        return self.reservoirs[str(reservoir_id)]["receiving_fluxel"]

    def ReservoirToFrame(self, reservoir_id: int) -> int:
        label = self.ReservoirToLabel(reservoir_id)
        return self.LabelToFrame(label)
    

