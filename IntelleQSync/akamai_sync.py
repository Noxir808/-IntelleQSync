"""
IntelleQ to Akamai PM Real-Time Sync Script
Automatically enters appointments from IntelleQ into Akamai PM desktop application.

Requirements:
- Python 3.10+
- pip install pyautogui pywinauto requests python-dotenv
- Akamai PM must be running and logged in
- This script must run on the same computer as Akamai PM
"""

import os
import sys
import time
import json
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional

import requests
import pyautogui
from pywinauto import Application, Desktop
from pywinauto.keyboard import send_keys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Load calibration data if available
CALIBRATION_FILE = "C:/IntelleQSync/calibration.json"
CALIBRATION = {}
if os.path.exists(CALIBRATION_FILE):
    with open(CALIBRATION_FILE, 'r') as f:
        CALIBRATION = json.load(f)

# Configuration
API_URL = os.getenv("INTELLEQ_API_URL", "http://3.142.245.101:8000")
API_KEY = os.getenv("INTELLEQ_API_KEY", "AkamaiSync2026SecureKey")
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "30"))
LOG_FILE = os.getenv("LOG_FILE", "C:/IntelleQSync/logs/sync.log")

# Appointment type mapping: IntelleQ -> Akamai
APPOINTMENT_TYPE_MAP = {
    "Follow-up": "FUP",
    "Office Visit": "OV",
    "New Patient": "NP",
    "Video Visit": "VV",
    "Complete Physical Exam": "CPX",
    "Sick Visit": "SD",
    "Medicare Wellness Visit": "MWV",
    "Well Child Check": "WCC",
}

# Provider mapping: IntelleQ -> Akamai display name
PROVIDER_MAP = {
    "anna_lia": "Quinio, Anna-Lia",
    "cherie": "Ng, Cherie",
}

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Disable pyautogui fail-safe for automation (move mouse to corner to stop)
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.3  # Small delay between actions


def get_pending_appointments() -> List[Dict]:
    """Fetch pending appointments from IntelleQ API."""
    try:
        response = requests.get(
            f"{API_URL}/api/akamai/pending-sync",
            headers={"X-API-Key": API_KEY},
            timeout=30
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        logger.error(f"Failed to fetch pending appointments: {e}")
        return []


def mark_synced(appointment_id: str) -> bool:
    """Mark an appointment as synced in IntelleQ."""
    try:
        response = requests.post(
            f"{API_URL}/api/akamai/mark-synced",
            headers={"X-API-Key": API_KEY},
            json={"appointment_id": appointment_id},
            timeout=30
        )
        response.raise_for_status()
        logger.info(f"Marked appointment {appointment_id} as synced")
        return True
    except requests.RequestException as e:
        logger.error(f"Failed to mark appointment {appointment_id} as synced: {e}")
        return False


def find_akamai_window():
    """Find and focus the Akamai PM window."""
    try:
        app = Application(backend="uia").connect(title_re=".*Akamai PM.*", timeout=5)
        window = app.window(title_re=".*Akamai PM.*")
        window.set_focus()
        time.sleep(0.5)
        return window
    except Exception as e:
        logger.error(f"Could not find Akamai PM window: {e}")
        return None


def click_appointments_button():
    """Click the Appointments button in the toolbar."""
    try:
        # Use calibrated position if available
        if CALIBRATION and "appointments_button" in CALIBRATION:
            btn_pos = CALIBRATION["appointments_button"]
            pyautogui.click(btn_pos["x"], btn_pos["y"])
        else:
            # Try image recognition
            appointments_btn = pyautogui.locateOnScreen('appointments_btn.png', confidence=0.8)
            if appointments_btn:
                pyautogui.click(appointments_btn)
            else:
                # Fallback: hardcoded coordinates
                pyautogui.click(70, 43)
        time.sleep(1)
        return True
    except Exception as e:
        logger.error(f"Failed to click Appointments button: {e}")
        return False


def navigate_to_date(target_date: str):
    """Navigate the Akamai calendar to the target date."""
    # Parse the target date
    try:
        dt = datetime.strptime(target_date.split()[0], "%Y-%m-%d")
    except ValueError:
        logger.error(f"Invalid date format: {target_date}")
        return False

    # For now, we'll use the Go To date feature
    # Press Ctrl+G or use the Go To button
    try:
        # Click on the date field in the calendar area and type the date
        # This is a simplified approach - may need adjustment
        pyautogui.hotkey('ctrl', 'g')  # Go To dialog
        time.sleep(0.5)

        # Type the date in MM/DD/YYYY format
        date_str = dt.strftime("%m/%d/%Y")
        pyautogui.typewrite(date_str, interval=0.05)
        pyautogui.press('enter')
        time.sleep(1)
        return True
    except Exception as e:
        logger.error(f"Failed to navigate to date {target_date}: {e}")
        return False


def get_time_slot_position(time_str: str, provider: str) -> tuple:
    """
    Calculate the approximate screen position for a time slot.
    Uses calibration data if available, otherwise falls back to defaults.
    """
    # Parse time
    try:
        dt = datetime.strptime(time_str, "%Y-%m-%d %H:%M:%S")
        hour = dt.hour
        minute = dt.minute
    except ValueError:
        logger.error(f"Invalid time format: {time_str}")
        return None

    # Use calibration data if available
    if CALIBRATION:
        # Get provider X position from calibration
        providers = CALIBRATION.get("providers", {})
        if provider in providers:
            x = providers[provider]["x"]
        else:
            x = providers.get("anna_lia", {}).get("x", 400)

        # Calculate Y position using calibrated values
        base_y = CALIBRATION.get("base_y", 165)
        base_hour = CALIBRATION.get("base_hour", 7)
        pixels_per_hour = CALIBRATION.get("pixels_per_hour", 60)

        hours_from_base = hour - base_hour
        minutes_fraction = minute / 60
        y = int(base_y + (hours_from_base + minutes_fraction) * pixels_per_hour)

        logger.debug(f"Using calibrated position: ({x}, {y}) for {provider} at {hour}:{minute:02d}")
    else:
        # Fallback to hardcoded defaults (for initial testing)
        logger.warning("No calibration file found - using default coordinates")
        provider_x = {
            "cherie": 280,
            "anna_lia": 400,
        }
        base_y = 165
        base_hour = 7
        hours_from_base = hour - base_hour
        minutes_offset = minute // 15
        y = base_y + (hours_from_base * 60) + (minutes_offset * 15)
        x = provider_x.get(provider, 400)

    return (x, y)


def right_click_create_appointment(x: int, y: int):
    """Right-click on a time slot and select Create Appointment."""
    try:
        pyautogui.rightClick(x, y)
        time.sleep(0.5)

        # Click "Create Appointment..." from context menu
        if CALIBRATION and "context_menu_offset" in CALIBRATION:
            # Use calibrated position directly
            menu_pos = CALIBRATION["context_menu_offset"]
            pyautogui.click(menu_pos["x"], menu_pos["y"])
        else:
            # Fallback: approximate position of menu item
            pyautogui.click(x + 50, y + 20)
        time.sleep(1)
        return True
    except Exception as e:
        logger.error(f"Failed to right-click create appointment: {e}")
        return False


def fill_appointment_form(appointment: Dict):
    """Fill in the Akamai appointment form."""
    try:
        time.sleep(0.5)

        # The form has these fields in order:
        # Patient*, Reason for Visit, Daytime Ph Num, Appointment Type*, Duration, etc.

        # 1. Patient field (should be focused by default)
        patient_name = appointment.get("patient_name", "")
        # Akamai expects "LastName, FirstName" format which IntelleQ already uses
        pyautogui.typewrite(patient_name.replace(" ", ""), interval=0.02)
        time.sleep(0.3)
        pyautogui.press('tab')
        time.sleep(0.3)

        # Select patient from dropdown if it appears
        pyautogui.press('enter')
        time.sleep(0.5)

        # 2. Skip Coverage/Case
        pyautogui.press('tab')
        time.sleep(0.2)

        # 3. Reason for Visit/Chief Complaint
        reason = appointment.get("reason", "") or ""
        if reason:
            # Use send_keys for special characters
            send_keys(reason, with_spaces=True)
        pyautogui.press('tab')
        time.sleep(0.2)

        # 4. Daytime Ph Num
        phone = appointment.get("phone", "") or ""
        if phone:
            # Remove non-numeric characters
            phone_clean = ''.join(c for c in phone if c.isdigit() or c == '-')
            pyautogui.typewrite(phone_clean, interval=0.02)
        pyautogui.press('tab')
        time.sleep(0.2)

        # Skip Ext field
        pyautogui.press('tab')
        time.sleep(0.2)

        # 5. Appointment Type (dropdown)
        appt_type = appointment.get("appointment_type", "Office Visit")
        akamai_type = APPOINTMENT_TYPE_MAP.get(appt_type, "OV")
        pyautogui.typewrite(akamai_type, interval=0.02)
        pyautogui.press('tab')
        time.sleep(0.2)

        # 6. Duration
        duration = str(appointment.get("duration_minutes", 15))
        pyautogui.hotkey('ctrl', 'a')  # Select all
        pyautogui.typewrite(duration, interval=0.02)
        pyautogui.press('tab')
        time.sleep(0.2)

        # The Date and Time fields should be pre-filled from the right-click
        # Skip to Provider if needed

        logger.info(f"Filled form for {patient_name}")
        return True

    except Exception as e:
        logger.error(f"Failed to fill appointment form: {e}")
        return False


def click_save():
    """Click the Save button."""
    try:
        # Try calibrated save button position first
        if CALIBRATION and "save_button" in CALIBRATION:
            save_pos = CALIBRATION["save_button"]
            pyautogui.click(save_pos["x"], save_pos["y"])
        else:
            # Fallback: use keyboard shortcut
            pyautogui.hotkey('alt', 's')
        time.sleep(0.5)

        # Handle confirmation dialog if it appears
        try:
            pyautogui.press('enter')
            time.sleep(0.5)
        except:
            pass

        return True
    except Exception as e:
        logger.error(f"Failed to click Save: {e}")
        return False


def process_appointment(appointment: Dict) -> bool:
    """Process a single appointment - enter it into Akamai."""
    logger.info(f"Processing appointment: {appointment.get('patient_name')} at {appointment.get('start_time')}")

    try:
        # 1. Find and focus Akamai window
        window = find_akamai_window()
        if not window:
            logger.error("Akamai PM not found")
            return False

        # 2. Navigate to the appointment date
        if not navigate_to_date(appointment.get('start_time', '')):
            return False

        # 3. Get time slot position and right-click
        pos = get_time_slot_position(
            appointment.get('start_time', ''),
            appointment.get('provider', 'anna_lia')
        )
        if not pos:
            return False

        if not right_click_create_appointment(pos[0], pos[1]):
            return False

        # 4. Fill the form
        if not fill_appointment_form(appointment):
            return False

        # 5. Save
        if not click_save():
            return False

        logger.info(f"Successfully entered appointment for {appointment.get('patient_name')}")
        return True

    except Exception as e:
        logger.error(f"Error processing appointment: {e}")
        return False


def main():
    """Main loop - poll for appointments and sync them."""
    # Ensure logs directory exists
    log_dir = os.path.dirname(LOG_FILE)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir)

    logger.info("=" * 50)
    logger.info("IntelleQ to Akamai Sync Starting")
    logger.info(f"API URL: {API_URL}")
    logger.info(f"Poll Interval: {POLL_INTERVAL} seconds")
    if CALIBRATION:
        logger.info("Calibration data loaded successfully")
    else:
        logger.warning("No calibration file found - run calibrate.py first!")
    logger.info("=" * 50)

    while True:
        try:
            # Get pending appointments
            appointments = get_pending_appointments()

            if appointments:
                logger.info(f"Found {len(appointments)} pending appointments")

                for appt in appointments:
                    # Process each appointment
                    success = process_appointment(appt)

                    if success:
                        # Mark as synced
                        mark_synced(appt['id'])
                    else:
                        logger.warning(f"Failed to process appointment {appt['id']}, will retry")

                    # Small delay between appointments
                    time.sleep(2)
            else:
                logger.debug("No pending appointments")

        except KeyboardInterrupt:
            logger.info("Shutting down...")
            break
        except Exception as e:
            logger.error(f"Error in main loop: {e}")

        # Wait before next poll
        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    main()
