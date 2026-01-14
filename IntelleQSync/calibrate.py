"""
Akamai PM Screen Coordinate Calibration Tool
Run this on the 24/7 computer to capture correct click positions.

Instructions:
1. Open Akamai PM and log in
2. Navigate to the Appointments view
3. Run this script: python calibrate.py
4. Follow the prompts to click on UI elements
5. Coordinates will be saved to calibration.json
"""

import pyautogui
import json
import time
import os

CALIBRATION_FILE = "C:/IntelleQSync/calibration.json"

def countdown(seconds, message):
    """Countdown before capturing."""
    for i in range(seconds, 0, -1):
        print(f"\r{message} in {i}...", end="", flush=True)
        time.sleep(1)
    print()

def capture_position(element_name, instructions):
    """Capture mouse position for an element."""
    print(f"\n{'='*50}")
    print(f"CALIBRATING: {element_name}")
    print(f"{'='*50}")
    print(instructions)
    print()

    input("Press ENTER when ready, then move your mouse to the target...")
    countdown(3, "Capturing position")

    pos = pyautogui.position()
    print(f"Captured: ({pos.x}, {pos.y})")
    return {"x": pos.x, "y": pos.y}

def main():
    print("""
    ╔══════════════════════════════════════════════════════════╗
    ║       AKAMAI PM COORDINATE CALIBRATION TOOL              ║
    ╠══════════════════════════════════════════════════════════╣
    ║  This tool will capture screen coordinates for the       ║
    ║  IntelleQ-to-Akamai sync automation.                     ║
    ║                                                          ║
    ║  BEFORE STARTING:                                        ║
    ║  1. Open Akamai PM and log in                            ║
    ║  2. Go to the Appointments view                          ║
    ║  3. Make sure the window is maximized                    ║
    ╚══════════════════════════════════════════════════════════╝
    """)

    input("Press ENTER when Akamai PM is ready...")

    calibration = {}

    # 1. Appointments button
    calibration["appointments_button"] = capture_position(
        "Appointments Button",
        "Move your mouse over the 'Appointments' button in the top toolbar.\n"
        "This is the button you click to go to the scheduling view."
    )

    # 2. Provider columns
    print("\n" + "="*50)
    print("PROVIDER COLUMN POSITIONS")
    print("="*50)
    print("Now we'll capture the X position for each provider's column.")

    calibration["providers"] = {}

    calibration["providers"]["cherie"] = capture_position(
        "Dr. Cherie Ng Column",
        "Move your mouse to the CENTER of Dr. Cherie Ng's column header\n"
        "(the column labeled 'Ng, Cherie' or similar)."
    )

    calibration["providers"]["anna_lia"] = capture_position(
        "Dr. Anna-Lia Quinio Column",
        "Move your mouse to the CENTER of Dr. Anna-Lia Quinio's column header\n"
        "(the column labeled 'Quinio, Anna-Lia' or similar)."
    )

    # 3. Time slot baseline
    print("\n" + "="*50)
    print("TIME SLOT CALIBRATION")
    print("="*50)

    calibration["time_7am"] = capture_position(
        "7:00 AM Time Slot",
        "Move your mouse to the 7:00 AM row on the schedule grid.\n"
        "Click in the middle of the row, at any provider column."
    )

    calibration["time_8am"] = capture_position(
        "8:00 AM Time Slot",
        "Move your mouse to the 8:00 AM row on the schedule grid.\n"
        "This helps calculate pixels-per-hour for time slots."
    )

    # Calculate pixels per hour
    pixels_per_hour = calibration["time_8am"]["y"] - calibration["time_7am"]["y"]
    calibration["pixels_per_hour"] = pixels_per_hour
    calibration["base_hour"] = 7
    calibration["base_y"] = calibration["time_7am"]["y"]

    print(f"\nCalculated: {pixels_per_hour} pixels per hour")

    # 4. Context menu offset
    calibration["context_menu_offset"] = capture_position(
        "Create Appointment Menu Item",
        "RIGHT-CLICK on any time slot to open the context menu.\n"
        "Then move your mouse over 'Create Appointment...' option\n"
        "(but don't click it yet)."
    )

    # 5. Save button position
    print("\n" + "="*50)
    print("APPOINTMENT FORM CALIBRATION")
    print("="*50)
    print("We need to capture the Save button position.")
    print("Please open an appointment form (right-click > Create Appointment).")

    input("Press ENTER when the appointment form is open...")

    calibration["save_button"] = capture_position(
        "Save Button",
        "Move your mouse over the 'Save' button at the bottom of the form."
    )

    # Save calibration
    with open(CALIBRATION_FILE, 'w') as f:
        json.dump(calibration, f, indent=2)

    print(f"\n{'='*50}")
    print("CALIBRATION COMPLETE!")
    print(f"{'='*50}")
    print(f"Saved to: {CALIBRATION_FILE}")
    print()
    print("Captured positions:")
    print(json.dumps(calibration, indent=2))
    print()
    print("You can now close the appointment form (Cancel).")
    print("Run 'python akamai_sync.py' to start the sync service.")

if __name__ == "__main__":
    main()
