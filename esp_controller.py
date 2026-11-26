"""
ESP32 / ESP8266 Serial Controller for Smart Facial Door Security.

Communicates with ESP over Serial (default 115200 baud) to control
the door lock relay and indicator LEDs.

Supported Commands:
  - "UNLOCK": Turns relay ON (Active LOW), Green LED ON, Red LED OFF.
              ESP auto-locks after UNLOCK_DURATION (5000ms).
  - "LOCK":   Turns relay OFF (Active HIGH), Green LED OFF, Red LED ON.
"""

import os
import sys
import time
import threading
from typing import Optional

try:
    import serial
    import serial.tools.list_ports as list_ports
    SERIAL_AVAILABLE = True
except ImportError:
    serial = None
    list_ports = None
    SERIAL_AVAILABLE = False


class ESPController:
    def __init__(self, port: Optional[str] = None, baudrate: int = 115200, timeout: float = 1.0):
        self.port = port or os.environ.get("ESP_PORT")
        self.baudrate = baudrate
        self.timeout = timeout
        self.serial_conn: Optional[serial.Serial] = None
        self.is_connected = False
        self._lock = threading.Lock()

    def find_esp_port(self) -> Optional[str]:
        """Automatically search for connected ESP serial devices."""
        if not SERIAL_AVAILABLE or list_ports is None:
            return None

        ports = list_ports.comports()
        # Common USB-UART chip identifiers used by ESP32/ESP8266
        esp_keywords = ["cp210", "ch340", "ch9102", "ft232", "usb to uart", "esp", "uart"]

        # 1. First priority: Look for known USB-to-UART bridge descriptions
        for p in ports:
            desc = (p.description or "").lower()
            hwid = (p.hwid or "").lower()
            if any(k in desc or k in hwid for k in esp_keywords):
                return p.device

        # 2. Second priority: Look for any /dev/ttyUSB* or /dev/ttyACM*
        for p in ports:
            if p.device.startswith(("/dev/ttyUSB", "/dev/ttyACM")):
                return p.device

        return None

    def connect(self, port: Optional[str] = None) -> bool:
        """Connect to the ESP device."""
        if not SERIAL_AVAILABLE:
            print("⚠️ [ESP] 'pyserial' is not installed. Running in Mock ESP Mode.")
            self.is_connected = False
            return False

        with self._lock:
            target_port = port or self.port or self.find_esp_port()
            if not target_port:
                print("ℹ️ [ESP] No ESP device found on serial ports. Running in Mock ESP Mode.")
                self.is_connected = False
                return False

            try:
                # Open serial port without resetting DTR/RTS when possible
                self.serial_conn = serial.Serial()
                self.serial_conn.port = target_port
                self.serial_conn.baudrate = self.baudrate
                self.serial_conn.timeout = self.timeout
                self.serial_conn.dtr = False
                self.serial_conn.rts = False
                self.serial_conn.open()

                self.port = target_port
                self.is_connected = True
                print(f"✅ [ESP] Connected to ESP on {self.port} at {self.baudrate} baud.")
                return True
            except Exception as e:
                print(f"⚠️ [ESP] Failed to open {target_port}: {e}. Running in Mock ESP Mode.")
                self.is_connected = False
                self.serial_conn = None
                return False

    def send_command(self, command: str) -> bool:
        """Send a string command terminated by newline to the ESP."""
        cmd_clean = command.strip().upper()
        payload = f"{cmd_clean}\n".encode("utf-8")

        with self._lock:
            # If not connected, attempt auto-connection once
            if not self.is_connected or self.serial_conn is None or not self.serial_conn.is_open:
                if not self.connect():
                    print(f"   [MOCK ESP] Serial command simulated: '{cmd_clean}'")
                    return False

            try:
                self.serial_conn.write(payload)
                self.serial_conn.flush()
                print(f"📡 [ESP SERIAL] Transmitted: '{cmd_clean}' -> {self.port}")
                return True
            except Exception as e:
                print(f"⚠️ [ESP SERIAL ERROR] Error sending '{cmd_clean}': {e}")
                self.is_connected = False
                try:
                    if self.serial_conn:
                        self.serial_conn.close()
                except Exception:
                    pass
                self.serial_conn = None
                return False

    def unlock_door(self) -> bool:
        """Send UNLOCK command to ESP to trigger relay & green LED for 5 seconds."""
        return self.send_command("UNLOCK")

    def lock_door(self) -> bool:
        """Send LOCK command to ESP to deactivate relay & activate red LED."""
        return self.send_command("LOCK")

    def close(self):
        """Close serial connection."""
        with self._lock:
            if self.serial_conn and self.serial_conn.is_open:
                try:
                    self.serial_conn.close()
                except Exception:
                    pass
            self.is_connected = False
            self.serial_conn = None


# Global singleton instance
esp = ESPController()


def init_esp(port: Optional[str] = None, baudrate: int = 115200) -> bool:
    """Initialize connection to ESP."""
    esp.baudrate = baudrate
    return esp.connect(port=port)


def unlock_door() -> bool:
    """Send UNLOCK command to ESP."""
    return esp.unlock_door()


def lock_door() -> bool:
    """Send LOCK command to ESP."""
    return esp.lock_door()


def close_esp():
    """Close ESP serial connection."""
    esp.close()
