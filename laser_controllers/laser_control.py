"""Control of the gate laser/barrier module over a serial port.

The microcontroller (e.g. Arduino) listens on the serial port for text commands,
one per line, and answers with a single line:

    ON  -> turns the laser/barrier signal on,  replies "OK ON"
    OFF -> turns the laser/barrier signal off, replies "OK OFF"

Set the port with the SAFEHOUSE_SERIAL_PORT environment variable (e.g. COM3 or
/dev/ttyUSB0). If it is not set, the module runs in simulation mode and only
prints the commands, so the rest of the system can be used without hardware.
"""

import os
import threading
import time

import serial

SERIAL_PORT = os.getenv("SAFEHOUSE_SERIAL_PORT")
BAUD_RATE = int(os.getenv("SAFEHOUSE_BAUD_RATE", "9600"))
TIMEOUT_S = 2

_lock = threading.Lock()


def control_laser(command):
    """Send ON/OFF to the controller and return its reply (or a simulated one)."""
    command = command.strip().upper()
    if command not in ("ON", "OFF"):
        raise ValueError(f"Unknown laser command: {command!r}")

    if not SERIAL_PORT:
        print(f"[laser simulation] {command}")
        return f"SIMULATED {command}"

    with _lock:
        try:
            with serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=TIMEOUT_S) as port:
                time.sleep(2)  # many Arduino boards reset when the port is opened
                port.write(f"{command}\n".encode("ascii"))
                reply = port.readline().decode("ascii", errors="replace").strip()
        except serial.SerialException as exc:
            print(f"[laser] serial error on {SERIAL_PORT}: {exc}")
            return None

    if reply != f"OK {command}":
        print(f"[laser] unexpected reply to {command}: {reply!r}")
    return reply


def turn_on():
    return control_laser("ON")


def turn_off():
    return control_laser("OFF")


def pulse(seconds=5.0):
    """Turn the signal on, then off again after `seconds`, without blocking the caller."""
    turn_on()
    timer = threading.Timer(seconds, turn_off)
    timer.daemon = True
    timer.start()
    return timer
