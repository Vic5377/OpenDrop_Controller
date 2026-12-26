""" 
OpenDropV4 Controller Core Module
"""
import time
import serial
from serial.tools import list_ports

class OpenDrop:

    # Communication configuration
    BAUD_RATE = 115200
    TIMEOUT = 0.5
    STARTUP_DELAY = 3.0

    # Frame configuration
    TX_FRAME_SIZE = 32
    RX_FRAME_SIZE = 24
    ELECTRODE_BITS = 128

    # TX control byte indices
    MAGNET_INDEX = 16
    FEEDBACK_INDEX = 24
    TEMP1_INDEX = 26
    TEMP2_INDEX = 27
    TEMP3_INDEX = 28

    # RX status byte indices
    BOARD_ID_INDEX = 23

    def __init__(self, port: str):

        # Serial Communication
        self.port = port
        self.connection = None

        # Device Indormation
        self.board_id = None

        #Control Settings
        self.feedback_enabled = False
        self.magnet1 = False
        self.magnet2 = False
        self.temperatures = (25, 25, 25)

        # Received Data
        self.last_reply = None


    def EncodeFrame(self, frame_positions: list[int]) -> bytes:
        frame = bytearray(self.TX_FRAME_SIZE)

        for frame_position in frame_positions:

            # Error checking for frame position
            if type(frame_position) is not int:
                raise TypeError("Frame position must be an integer")
            
            if not 0 <= frame_position < self.ELECTRODE_BITS:
                raise ValueError("Frame position must be between 0 and 127")
            
            # Encode electrode positions one bit at a time
            byte_index = frame_position // 8
            bit_index = frame_position % 8
            frame[byte_index] |= 1 << bit_index

        # Encode magnet settings
        frame[self.MAGNET_INDEX] = ((int(self.magnet1) << 1) | int(self.magnet2))

        # Encode feedback setting
        frame[self.FEEDBACK_INDEX] = int(self.feedback_enabled)

        # Encode temperature settings
        frame[self.TEMP1_INDEX] = self.temperatures[0]
        frame[self.TEMP2_INDEX] = self.temperatures[1]
        frame[self.TEMP3_INDEX] = self.temperatures[2]

        return bytes(frame)


    def DecodeFrame(self, reply: bytes) -> dict:
        # Validate received frame length
        if len(reply) != self.RX_FRAME_SIZE:
            raise ValueError(
                f"Expected {self.RX_FRAME_SIZE} bytes, "
                f"received {len(reply)} bytes"
            )

        # Decode electrode feedback
        feedback_positions = []
        for frame_position in range(self.ELECTRODE_BITS):
            byte_index = frame_position // 8
            bit_index = 7 - (frame_position % 8)

            state = (reply[byte_index] >> bit_index) & 1
            if state:
                feedback_positions.append(frame_position)

        # Decode temperature (following the original mechanism of the OpenDropV4 Controller)
        temp1 = reply[18] + reply[17] / 100
        temp2 = reply[20] + reply[19] / 100
        temp3 = reply[22] + reply[21] / 100

        # Update device information
        self.board_id = reply[self.BOARD_ID_INDEX]
        self.last_reply = bytes(reply)

        return {
            "feedback_positions": feedback_positions,
            "temperatures": (temp1, temp2, temp3),
            "board_id": self.board_id
        }

    @staticmethod
    def ListPorts() -> list:
        # List available serial ports
        ports = sorted(list_ports.comports())
        return ports

    def Connect(self) -> None:
        #Prevent multiple connections
        if self.connection is not None and self.connection.is_open:
            return

        # Establish serial connection
        port = serial.Serial(port=self.port, baudrate=self.BAUD_RATE, timeout=self.TIMEOUT, write_timeout=self.TIMEOUT)

        try:
            time.sleep(self.STARTUP_DELAY) # Wait for the device to initialize
            port.reset_input_buffer()

        except BaseException:
            port.close()
            raise

        # Store the new connection and reset old device information
        self.connection = port
        self.board_id = None
        self.last_reply = None

    def Disconnect(self) -> None:
        # Close the serial connection if it exists
        if self.connection is not None and self.connection.is_open:
            self.connection.close()
            self.connection = None

    def Transmit(self, frame_positions: list[int]) -> dict:
        # Check connection
        if self.connection is None or not self.connection.is_open:
            raise ConnectionError("Device is not connected")

        # Encode and send the frame
        frame = self.EncodeFrame(frame_positions)
        written = self.connection.write(frame)
        if written != self.TX_FRAME_SIZE:
            raise serial.SerialException(f"Failed to write {self.TX_FRAME_SIZE} bytes, only wrote {written} bytes")

        # Read the reply
        reply = self.connection.read(self.RX_FRAME_SIZE)
        return self.DecodeFrame(reply)


