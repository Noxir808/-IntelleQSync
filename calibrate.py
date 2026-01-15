"""
Akamai PM Screen Coordinate Calibration Tool
Run this on the 24/7 computer to capture correct click positions.

Captures positions for:
- Creating new appointments (4 positions)
- Rescheduling appointments (4 additional positions)
- Cancelling appointments (2 additional positions)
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
    countdown(10, "Capturing position")

    pos = pyautogui.position()
    print(f"Captured: ({pos.x}, {pos.y})")
    return {"x": pos.x, "y": pos.y}

def calibrate_create_appointment(calibration):
    """Calibrate positions for creating new appointments."""
    print("\n" + "="*60)
    print("SECTION 1: CREATE APPOINTMENT POSITIONS")
    print("="*60)
    print("Make sure you're in the Appointments view (weekly calendar).")
    input("Press ENTER to continue...")

    # 1. Fixed click position (5:45 AM Monday - typically empty)
    calibration["fixed_click_position"] = capture_position(
        "Fixed Click Position (5:45 AM Monday)",
        "Move your mouse to the 5:45 AM time slot on any Monday.\n"
        "This should be an empty/unused slot that we'll always click\n"
        "to open the appointment creation form."
    )

    # 2. Context menu - Create Appointment option
    print("\n" + "="*50)
    print("CONTEXT MENU CALIBRATION")
    print("="*50)
    print("Now RIGHT-CLICK on that 5:45 AM slot to open the context menu.")
    print("DO NOT click anything yet - just leave the menu open.")

    input("Press ENTER when the context menu is visible...")

    calibration["create_appointment_menu"] = capture_position(
        "Create Appointment Menu Item",
        "Move your mouse over 'Create Appointment...' in the menu\n"
        "(but don't click it yet - just hover over it)."
    )

    # 3. Save button and Reason field in appointment form
    print("\n" + "="*50)
    print("APPOINTMENT FORM CALIBRATION")
    print("="*50)
    print("Now click 'Create Appointment...' to open the form.")

    input("Press ENTER when the appointment form is open...")

    calibration["reason_field_position"] = capture_position(
        "Reason for Visit / Chief Complaint Field",
        "Move your mouse over the 'Reason for Visit / Chief Complaint' text field.\n"
        "(This is where we type the appointment reason - usually below Coverage)"
    )

    calibration["save_button"] = capture_position(
        "Save Button",
        "Move your mouse over the 'Save' button at the bottom of the form."
    )

    # 4. Confirmation dialog button (for time conflicts / insurance issues)
    print("\n" + "="*50)
    print("CONFIRMATION DIALOG CALIBRATION")
    print("="*50)
    print("If there's a time conflict or insurance issue, a confirmation")
    print("dialog appears. We need to capture the 'OK' or 'Yes' button position.")
    print()
    print("You can either:")
    print("  - Trigger the dialog by saving a conflicting appointment, OR")
    print("  - Estimate where the confirm button would appear (usually center-ish)")

    input("Press ENTER when ready to capture the confirm button position...")

    calibration["confirm_button"] = capture_position(
        "Confirmation Dialog Button",
        "Move your mouse to where the 'OK' / 'Yes' / 'Confirm' button\n"
        "appears (or would appear) in the confirmation dialog."
    )

    print("\nYou can now close/cancel the appointment form.")
    input("Press ENTER when back at the main Appointments view...")

def calibrate_reschedule_cancel(calibration):
    """Calibrate positions for rescheduling and cancelling appointments."""
    print("\n" + "="*60)
    print("SECTION 2: RESCHEDULE & CANCEL POSITIONS")
    print("="*60)
    print("These positions are used to look up existing appointments")
    print("for rescheduling or cancelling.")
    print()
    print("Make sure you're at the main Appointments view.")
    input("Press ENTER to continue...")

    # 1. Registration button (to the right of Appointments button)
    calibration["registration_button"] = capture_position(
        "Registration Button",
        "Move your mouse over the 'Registration' button.\n"
        "This is to the right of the 'Appointments' button in the toolbar."
    )

    # 2. Look up button
    print("\n" + "="*50)
    print("Click the Registration button to open Registration view.")
    input("Press ENTER when the Registration view is open...")

    calibration["lookup_button"] = capture_position(
        "Look Up Button",
        "Move your mouse over the 'Look up' button.\n"
        "This button is used to search for patients."
    )

    # 3. Search and navigate to patient appointments
    print("\n" + "="*50)
    print("PATIENT LOOKUP TEST")
    print("="*50)
    print("Click 'Look up', then search for any patient:")
    print("  - Type last name, Tab, first name, Tab x3, DOB")
    print("  - Press Enter to search")
    print("  - Select the patient from results")
    print()
    print("Once the patient is loaded, look for 'Appts/Eligibility' button.")

    input("Press ENTER when patient is loaded and you see Appts/Eligibility...")

    calibration["appts_eligibility_button"] = capture_position(
        "Appts/Eligibility Button",
        "Move your mouse over the 'Appts/Eligibility' button.\n"
        "This shows the patient's appointments list."
    )

    # 4. First appointment position
    print("\n" + "="*50)
    print("FIRST APPOINTMENT IN LIST")
    print("="*50)
    print("Click 'Appts/Eligibility' to see the appointments list.")
    print("Look at the FIRST appointment row in the list.")

    input("Press ENTER when the appointments list is visible...")

    calibration["first_appointment_position"] = capture_position(
        "First Appointment in List",
        "Move your mouse over the FIRST appointment row in the list.\n"
        "This is where we'll click before right-clicking to open the menu."
    )

    # 5. Right-click menu for appointments
    print("\n" + "="*50)
    print("Now RIGHT-CLICK on that first appointment to open the context menu.")
    print("DO NOT click anything yet - just leave the menu open.")

    input("Press ENTER when the appointment context menu is visible...")

    calibration["open_appointment_menu"] = capture_position(
        "Open Appointment Menu Item",
        "Move your mouse over 'Open Appointment' in the menu.\n"
        "(This is used for rescheduling - opens the appointment form)"
    )

    # 6. Change Status submenu
    print("\n" + "="*50)
    print("Now hover over 'Change Status' to open its submenu.")
    print("DO NOT click - just hover to show the submenu.")

    input("Press ENTER when the Change Status submenu is visible...")

    calibration["change_status_menu"] = capture_position(
        "Change Status Menu Item",
        "Move your mouse over 'Change Status' in the menu.\n"
        "(Just hover position, before the submenu opens)"
    )

    calibration["cancel_status_menu"] = capture_position(
        "Cancel Status Option",
        "Now move your mouse over 'Cancel' in the submenu.\n"
        "(This is inside the Change Status submenu)"
    )

    # 7. X close button
    print("\n" + "="*50)
    print("X CLOSE BUTTON")
    print("="*50)
    print("Click somewhere to close the menu.")
    print("Look for the X button that returns you to the main screen.")
    print("(Usually in the top-right area of the patient view)")

    input("Press ENTER when ready to capture the X close button...")

    calibration["close_x_button"] = capture_position(
        "X Close Button",
        "Move your mouse over the 'X' button that closes the patient view\n"
        "and returns to the main Appointments screen."
    )

def main():
    print("""
    +----------------------------------------------------------+
    |       AKAMAI PM FULL CALIBRATION                         |
    +----------------------------------------------------------+
    |  This tool captures screen positions for:                 |
    |  - Creating new appointments                              |
    |  - Rescheduling existing appointments                     |
    |  - Cancelling appointments                                |
    |                                                           |
    |  BEFORE STARTING:                                         |
    |  1. Open Akamai PM and log in                             |
    |  2. Go to the Appointments view (weekly calendar)         |
    |  3. Make sure the window is maximized/visible             |
    +----------------------------------------------------------+
    """)

    input("Press ENTER when Akamai PM is ready...")

    # Load existing calibration if present
    calibration = {}
    if os.path.exists(CALIBRATION_FILE):
        try:
            with open(CALIBRATION_FILE, 'r') as f:
                calibration = json.load(f)
            print(f"Loaded existing calibration with {len(calibration)} positions.")
        except:
            pass

    print("\nWhat would you like to calibrate?")
    print("1. Full calibration (all positions)")
    print("2. Create appointment positions only")
    print("3. Reschedule/Cancel positions only")
    choice = input("\nEnter choice (1/2/3): ").strip()

    if choice == "1":
        calibrate_create_appointment(calibration)
        calibrate_reschedule_cancel(calibration)
    elif choice == "2":
        calibrate_create_appointment(calibration)
    elif choice == "3":
        calibrate_reschedule_cancel(calibration)
    else:
        print("Invalid choice. Running full calibration...")
        calibrate_create_appointment(calibration)
        calibrate_reschedule_cancel(calibration)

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
    print("You can now run 'python akamai_sync.py' to start the sync service.")

if __name__ == "__main__":
    main()
