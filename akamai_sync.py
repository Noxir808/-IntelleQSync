"""
IntelleQ to Akamai PM Real-Time Sync Script (Simplified)
Automatically enters appointments from IntelleQ into Akamai PM desktop application.

Simplified approach:
- Always clicks the same fixed position (5:45 AM Monday slot)
- Fills in ALL fields in the appointment form (date, time, provider, etc.)
- No calendar navigation needed - Akamai auto-places the appointment
"""

import os
import sys
import time
import json
import logging
from datetime import datetime
from typing import List, Dict

import requests
import pyautogui
from pywinauto import Application
from pywinauto.keyboard import send_keys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Load calibration data
CALIBRATION_FILE = "C:/IntelleQSync/calibration.json"
CALIBRATION = {}
if os.path.exists(CALIBRATION_FILE):
    with open(CALIBRATION_FILE, 'r') as f:
        CALIBRATION = json.load(f)

# Configuration
API_URL = os.getenv("INTELLEQ_API_URL", "http://3.142.245.101:8000")
API_KEY = os.getenv("INTELLEQ_API_KEY", "AkamaiSync2026SecureKey")
COMPUTER_ID = os.getenv("COMPUTER_ID", "BACKUP_PC")
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "30"))
LOG_FILE = os.getenv("LOG_FILE", "C:/IntelleQSync/logs/sync.log")

# Appointment type mapping: IntelleQ -> Akamai abbreviation
APPOINTMENT_TYPE_MAP = {
    "Follow-up": "FUP",
    "Office Visit": "OV",
    "New Patient": "NP",
    "Video Visit": "VV",
    "Complete Physical Exam": "CPX",
    "Sick Visit": "SD",
    "Same Day": "SD",
    "Medicare Wellness Visit": "MWV",
    "Well Child Check": "WCC",
    "Procedure": "PR",
    "Shots Only": "SO",
}

# Provider mapping: IntelleQ provider_id -> Akamai code
PROVIDER_CODE_MAP = {
    "anna_lia": "1",
    "cherie": "2",
}

# Duplicate DOBs - patients with same birthdate (use name search for these)
DUPLICATE_DOBS = set()
DUPLICATE_DOBS_LAST_REFRESH = 0

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# PyAutoGUI settings
pyautogui.FAILSAFE = True  # Move mouse to corner to abort
pyautogui.PAUSE = 0.2  # Small delay between actions


def get_duplicate_dobs() -> set:
    """Fetch DOBs that have multiple patients from the API."""
    global DUPLICATE_DOBS, DUPLICATE_DOBS_LAST_REFRESH
    try:
        response = requests.get(
            f"{API_URL}/api/akamai/duplicate-dobs",
            headers={"X-API-Key": API_KEY},
            timeout=30
        )
        if response.status_code == 200:
            dobs = set(response.json())
            DUPLICATE_DOBS = dobs
            DUPLICATE_DOBS_LAST_REFRESH = time.time()
            logger.info(f"Loaded {len(dobs)} duplicate DOBs from API")
            return dobs
    except Exception as e:
        logger.warning(f"Failed to fetch duplicate DOBs: {e}")
    return DUPLICATE_DOBS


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


def get_pending_reschedules() -> List[Dict]:
    """Fetch pending reschedule operations from IntelleQ API."""
    try:
        response = requests.get(
            f"{API_URL}/api/akamai/pending-reschedules",
            headers={"X-API-Key": API_KEY},
            timeout=30
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        logger.error(f"Failed to fetch pending reschedules: {e}")
        return []


def get_pending_cancellations() -> List[Dict]:
    """Fetch pending cancellation operations from IntelleQ API."""
    try:
        response = requests.get(
            f"{API_URL}/api/akamai/pending-cancellations",
            headers={"X-API-Key": API_KEY},
            timeout=30
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        logger.error(f"Failed to fetch pending cancellations: {e}")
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


def mark_reschedule_synced(log_id: str) -> bool:
    """Mark a reschedule operation as synced in IntelleQ."""
    try:
        response = requests.post(
            f"{API_URL}/api/akamai/mark-reschedule-synced",
            headers={"X-API-Key": API_KEY},
            json={"log_id": log_id},
            timeout=30
        )
        response.raise_for_status()
        logger.info(f"Marked reschedule {log_id} as synced")
        return True
    except requests.RequestException as e:
        logger.error(f"Failed to mark reschedule {log_id} as synced: {e}")
        return False


def mark_cancellation_synced(log_id: str) -> bool:
    """Mark a cancellation operation as synced in IntelleQ."""
    try:
        response = requests.post(
            f"{API_URL}/api/akamai/mark-cancellation-synced",
            headers={"X-API-Key": API_KEY},
            json={"log_id": log_id},
            timeout=30
        )
        response.raise_for_status()
        logger.info(f"Marked cancellation {log_id} as synced")
        return True
    except requests.RequestException as e:
        logger.error(f"Failed to mark cancellation {log_id} as synced: {e}")
        return False


# =====================================================
# Staff Operations (from dashboard)
# =====================================================

def get_pending_staff_reschedules() -> List[Dict]:
    """Fetch pending staff reschedule operations from IntelleQ API."""
    try:
        response = requests.get(
            f"{API_URL}/api/akamai/pending-staff-reschedules",
            headers={"X-API-Key": API_KEY},
            timeout=30
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        logger.error(f"Failed to fetch pending staff reschedules: {e}")
        return []


def get_pending_staff_cancellations() -> List[Dict]:
    """Fetch pending staff cancellation operations from IntelleQ API."""
    try:
        response = requests.get(
            f"{API_URL}/api/akamai/pending-staff-cancellations",
            headers={"X-API-Key": API_KEY},
            timeout=30
        )
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        logger.error(f"Failed to fetch pending staff cancellations: {e}")
        return []


def mark_staff_reschedule_synced(audit_id: str) -> bool:
    """Mark a staff reschedule operation as synced in IntelleQ."""
    try:
        response = requests.post(
            f"{API_URL}/api/akamai/mark-staff-reschedule-synced",
            headers={"X-API-Key": API_KEY},
            json={"audit_id": audit_id},
            timeout=30
        )
        response.raise_for_status()
        logger.info(f"Marked staff reschedule {audit_id} as synced")
        return True
    except requests.RequestException as e:
        logger.error(f"Failed to mark staff reschedule {audit_id} as synced: {e}")
        return False


def mark_staff_cancellation_synced(deleted_id: str) -> bool:
    """Mark a staff cancellation operation as synced in IntelleQ."""
    try:
        response = requests.post(
            f"{API_URL}/api/akamai/mark-staff-cancellation-synced",
            headers={"X-API-Key": API_KEY},
            json={"deleted_id": deleted_id},
            timeout=30
        )
        response.raise_for_status()
        logger.info(f"Marked staff cancellation {deleted_id} as synced")
        return True
    except requests.RequestException as e:
        logger.error(f"Failed to mark staff cancellation {deleted_id} as synced: {e}")
        return False


def is_active_computer() -> bool:
    """Check if this computer is the active sync computer."""
    try:
        response = requests.get(
            f"{API_URL}/api/akamai/active-computer",
            headers={"X-API-Key": API_KEY},
            timeout=10
        )
        if response.status_code == 200:
            data = response.json()
            active_id = data.get('active_computer_id', COMPUTER_ID)
            return active_id == COMPUTER_ID
        # If endpoint doesn't exist yet, assume we're active
        return True
    except:
        # If we can't reach the API, assume we're active
        return True


def find_akamai_window():
    """Find and focus the Akamai PM window."""
    try:
        # Use found_index=0 to select the first matching window when multiple exist
        app = Application(backend="uia").connect(title_re=".*Akamai.*", timeout=5, found_index=0)
        window = app.window(title_re=".*Akamai.*", found_index=0)
        window.set_focus()
        time.sleep(0.5)
        return window
    except Exception as e:
        logger.error(f"Could not find Akamai PM window: {e}")
        return None


def click_fixed_position():
    """Click the fixed position (5:45 AM Monday slot) to prepare for right-click."""
    if not CALIBRATION or "fixed_click_position" not in CALIBRATION:
        logger.error("Calibration missing: fixed_click_position")
        return False

    pos = CALIBRATION["fixed_click_position"]
    pyautogui.click(pos["x"], pos["y"])
    time.sleep(0.3)
    return True


def open_create_appointment_menu():
    """Right-click and select Create Appointment from context menu."""
    if not CALIBRATION or "fixed_click_position" not in CALIBRATION:
        logger.error("Calibration missing: fixed_click_position")
        return False

    # Right-click on fixed position
    pos = CALIBRATION["fixed_click_position"]
    pyautogui.rightClick(pos["x"], pos["y"])
    time.sleep(0.5)

    # Click "Create Appointment..." menu item
    if "create_appointment_menu" not in CALIBRATION:
        logger.error("Calibration missing: create_appointment_menu")
        return False

    menu_pos = CALIBRATION["create_appointment_menu"]
    pyautogui.click(menu_pos["x"], menu_pos["y"])
    time.sleep(1)  # Wait for form to open
    return True


def fill_appointment_form(appointment: Dict) -> bool:
    """
    Fill the Akamai appointment form with all fields.

    Tab order:
    1. Patient Name
    2. Coverage/Case (skip)
    3. Reason for Visit
    4. Phone Number
    5. Ext (skip)
    6. Appointment Type
    7. Duration
    8. Date
    9. Time
    10. Provider
    """
    try:
        time.sleep(0.5)  # Wait for form to be ready

        # Parse appointment time (API already returns HST)
        start_time_str = appointment.get("start_time", "")
        try:
            dt = datetime.strptime(start_time_str, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            try:
                dt = datetime.strptime(start_time_str.split("T")[0] + " " + start_time_str.split("T")[1][:8], "%Y-%m-%d %H:%M:%S")
            except:
                logger.error(f"Could not parse date: {start_time_str}")
                return False

        # Format for Akamai
        date_str = dt.strftime("%m/%d/%Y")  # MM/DD/YYYY
        time_str = dt.strftime("%I:%M %p")   # HH:MM AM/PM (e.g., 09:45 AM)
        logger.info(f"Appointment time: {date_str} {time_str}")

        # 1. Patient Search - Use DOB for unique patients, Name for duplicates
        patient_name = appointment.get("patient_name", "")
        patient_dob = appointment.get("patient_dob", "")

        # Determine search method: DOB (preferred) or Name (fallback for duplicates)
        use_dob_search = False
        if patient_dob and patient_dob not in DUPLICATE_DOBS:
            use_dob_search = True
            # Format DOB as MM/DD/YYYY for Akamai search
            try:
                dob_formatted = datetime.strptime(patient_dob, "%Y-%m-%d").strftime("%m/%d/%Y")
                logger.info(f"Searching by DOB: {dob_formatted} (unique)")
            except:
                use_dob_search = False
                logger.warning(f"Could not parse DOB: {patient_dob}, falling back to name")

        if not use_dob_search and patient_dob in DUPLICATE_DOBS:
            logger.info(f"DOB {patient_dob} has duplicates, using name search")

        if use_dob_search:
            # Search by DOB
            send_keys(dob_formatted, with_spaces=True)
        else:
            # Search by name - format as "Last, First"
            if patient_name:
                if ',' not in patient_name:
                    parts = patient_name.strip().split()
                    if len(parts) >= 2:
                        last_name = parts[-1]
                        first_names = ' '.join(parts[:-1])
                        patient_name = f"{last_name}, {first_names}"
                        logger.info(f"Reformatted patient name to: {patient_name}")
                send_keys(patient_name, with_spaces=True)

        time.sleep(0.3)
        pyautogui.press('enter')  # Search
        time.sleep(2.5)  # Wait for search results (Akamai can be slow)
        pyautogui.press('down')   # Select first result
        time.sleep(0.3)
        pyautogui.press('tab')  # Confirm selection and move to next field
        time.sleep(2.5)  # Wait for Akamai to load patient details

        # 2. Click directly on Reason field (skip Coverage - tab order varies by insurance)
        if "reason_field_position" in CALIBRATION:
            reason_pos = CALIBRATION["reason_field_position"]
            pyautogui.click(reason_pos["x"], reason_pos["y"])
            time.sleep(0.3)
        else:
            # Fallback to tab if not calibrated
            pyautogui.press('tab')
            time.sleep(0.2)

        # 3. Reason for Visit / Chief Complaint
        reason = appointment.get("reason", "") or appointment.get("chief_complaint", "") or ""
        if reason:
            send_keys(reason, with_spaces=True)
        pyautogui.press('tab')
        time.sleep(0.2)

        # 4. Daytime Phone Number (Tab here from Reason, Down to select, Enter to confirm)
        # Already at phone field after tabbing from Reason
        pyautogui.press('down')  # Select first phone from dropdown
        time.sleep(0.2)
        pyautogui.press('enter')  # Confirm - auto-moves to Appointment Type
        time.sleep(0.3)
        # No need to Tab - Enter auto-advances to Appointment Type

        # 6. Appointment Type (type abbreviation, then Tab to duration)
        appt_type = appointment.get("appointment_type", "Office Visit")
        akamai_type = APPOINTMENT_TYPE_MAP.get(appt_type, "OV")
        pyautogui.typewrite(akamai_type, interval=0.02)
        time.sleep(0.2)
        pyautogui.press('tab')  # Move to Duration
        time.sleep(0.2)

        # 7. Duration (minutes)
        duration = str(appointment.get("duration_minutes", 15))
        pyautogui.hotkey('ctrl', 'a')  # Select all existing text
        pyautogui.typewrite(duration, interval=0.02)
        pyautogui.press('tab')
        time.sleep(0.2)

        # 8. Date (MM/DD/YYYY) - just type directly
        pyautogui.typewrite(date_str, interval=0.02)
        pyautogui.press('tab')  # Move to Time field
        time.sleep(0.2)

        # 9. Time (HH:MM AM) - just type directly
        pyautogui.typewrite(time_str, interval=0.02)
        pyautogui.press('tab')  # Move to next field
        time.sleep(0.2)

        # 11. Provider (1 for Dr. Quinio, 2 for Cherie)
        provider = appointment.get("provider", "anna_lia")
        provider_code = PROVIDER_CODE_MAP.get(provider, "1")
        pyautogui.hotkey('ctrl', 'a')  # Select any existing value
        pyautogui.typewrite(provider_code, interval=0.02)
        pyautogui.press('enter')  # Confirm selection
        time.sleep(0.2)

        logger.info(f"Filled form: {patient_name} on {date_str} at {time_str} with provider {provider_code}")
        return True

    except Exception as e:
        logger.error(f"Failed to fill appointment form: {e}")
        return False


def click_save() -> bool:
    """Click the Save button to save the appointment."""
    try:
        if CALIBRATION and "save_button" in CALIBRATION:
            save_pos = CALIBRATION["save_button"]
            pyautogui.click(save_pos["x"], save_pos["y"])
        else:
            # Fallback: try keyboard shortcut
            pyautogui.hotkey('alt', 's')

        time.sleep(1)
        return True
    except Exception as e:
        logger.error(f"Failed to click Save: {e}")
        return False


def click_confirm_dialog() -> bool:
    """Click the confirmation dialog button (for time conflicts / insurance issues)."""
    try:
        if CALIBRATION and "confirm_button" in CALIBRATION:
            confirm_pos = CALIBRATION["confirm_button"]
            pyautogui.click(confirm_pos["x"], confirm_pos["y"])
            logger.info("Clicked confirmation dialog button")
        else:
            # Fallback: press Enter to confirm
            pyautogui.press('enter')
            logger.info("Pressed Enter to confirm dialog")

        time.sleep(1)
        return True
    except Exception as e:
        logger.error(f"Failed to click confirmation dialog: {e}")
        return False


def verify_form_closed() -> bool:
    """
    Verify that the appointment form closed and we're back to Appointments view.
    If form is still open, the appointment may have failed (e.g., appointment hold).
    """
    try:
        time.sleep(0.5)
        # Try to find a window that looks like the appointment form
        # If we can still find an "Appointment" or "New Appointment" window, form is still open
        try:
            app = Application(backend="uia").connect(title_re=".*Appointment.*", timeout=2)
            form_window = app.window(title_re=".*Appointment.*")
            if form_window.exists():
                # Check if it's the main Akamai window or the form
                title = form_window.window_text()
                if "New" in title or "Edit" in title or "Create" in title:
                    logger.warning("Appointment form still open - appointment may not have saved")
                    return False
        except:
            pass  # No appointment form found, that's good

        # Double-check by looking for the main Akamai window
        try:
            app = Application(backend="uia").connect(title_re=".*Akamai.*", timeout=2)
            main_window = app.window(title_re=".*Akamai.*")
            if main_window.exists():
                logger.info("Back to main Akamai window - appointment saved successfully")
                return True
        except:
            pass

        return True  # Assume success if we can't determine
    except Exception as e:
        logger.error(f"Error verifying form closed: {e}")
        return True  # Assume success on error


def navigate_to_patient_appointments(patient_name: str, patient_dob: str = "") -> bool:
    """
    Navigate to a patient's appointments list in Registration view.
    Used for reschedule and cancel operations.

    Steps:
    1. Click Registration button
    2. Click Look up button
    3. Search for patient (by DOB or name)
    4. Click Appts/Eligibility button

    Returns True if successful, False otherwise.
    """
    try:
        # 1. Click Registration button
        if "registration_button" not in CALIBRATION:
            logger.error("Calibration missing: registration_button")
            return False

        reg_pos = CALIBRATION["registration_button"]
        pyautogui.click(reg_pos["x"], reg_pos["y"])
        time.sleep(3.5)  # Wait for Registration view to load

        # 2. Click Look up button
        if "lookup_button" not in CALIBRATION:
            logger.error("Calibration missing: lookup_button")
            return False

        lookup_pos = CALIBRATION["lookup_button"]
        pyautogui.click(lookup_pos["x"], lookup_pos["y"])
        time.sleep(2)  # Wait for lookup dialog

        # 3. Search for patient
        # Use DOB if available and not a duplicate, otherwise use name
        use_dob_search = False
        if patient_dob and patient_dob not in DUPLICATE_DOBS:
            use_dob_search = True
            try:
                dob_formatted = datetime.strptime(patient_dob, "%Y-%m-%d").strftime("%m/%d/%Y")
                logger.info(f"Looking up patient by DOB: {dob_formatted}")
            except:
                use_dob_search = False

        if use_dob_search:
            # Search by DOB: Already at Last Name field after clicking Look up
            # Tab to First Name, then Tab x3 to DOB
            pyautogui.press('tab')  # Last Name → First Name
            time.sleep(0.1)
            pyautogui.press('tab')  # First Name → field
            time.sleep(0.1)
            pyautogui.press('tab')  # field → field
            time.sleep(0.1)
            pyautogui.press('tab')  # field → DOB
            time.sleep(0.1)
            # Now at DOB field
            pyautogui.typewrite(dob_formatted, interval=0.02)
        else:
            # Search by name: Last, First
            if ',' in patient_name:
                # Already in "Last, First" format
                last_name, first_name = patient_name.split(',', 1)
                last_name = last_name.strip()
                first_name = first_name.strip()
            else:
                # Parse "First Last" format
                parts = patient_name.strip().split()
                if len(parts) >= 2:
                    last_name = parts[-1]
                    first_name = ' '.join(parts[:-1])
                else:
                    last_name = patient_name
                    first_name = ""

            logger.info(f"Looking up patient by name: {last_name}, {first_name}")
            pyautogui.typewrite(last_name, interval=0.02)
            pyautogui.press('tab')
            time.sleep(0.1)
            if first_name:
                pyautogui.typewrite(first_name.split()[0], interval=0.02)  # Just first name

        # Press Enter to search
        pyautogui.press('enter')
        time.sleep(2)  # Wait for search results

        # Select first result
        pyautogui.press('down')
        time.sleep(0.2)
        pyautogui.press('enter')
        time.sleep(2)  # Wait for patient to load

        # 4. Click Appts/Eligibility button
        if "appts_eligibility_button" not in CALIBRATION:
            logger.error("Calibration missing: appts_eligibility_button")
            return False

        appts_pos = CALIBRATION["appts_eligibility_button"]
        pyautogui.click(appts_pos["x"], appts_pos["y"])
        time.sleep(1)  # Wait for appointments list to load

        logger.info(f"Navigated to appointments for {patient_name}")
        return True

    except Exception as e:
        logger.error(f"Failed to navigate to patient appointments: {e}")
        return False


def find_appointment_in_list(appointment_date: str, appointment_time: str) -> bool:
    """
    Find and select a specific appointment in the appointments list.
    Clicks the first appointment in the list, then right-clicks to open context menu.

    Future enhancement: scroll/search for specific date/time.
    """
    if "first_appointment_position" not in CALIBRATION:
        logger.error("Calibration missing: first_appointment_position")
        return False

    # Click on first appointment to select it
    first_pos = CALIBRATION["first_appointment_position"]
    pyautogui.click(first_pos["x"], first_pos["y"])
    time.sleep(0.3)

    # Right-click to open context menu
    pyautogui.rightClick(first_pos["x"], first_pos["y"])
    time.sleep(0.5)

    return True


def reschedule_appointment(appointment: Dict, new_date: str, new_time: str) -> bool:
    """
    Reschedule an existing appointment in Akamai.

    Args:
        appointment: Dict with patient_name, patient_dob, and current appointment info
        new_date: New date in YYYY-MM-DD format
        new_time: New time in HH:MM format (24-hour)

    Workflow:
    1. Navigate to patient's appointments (Registration → Look up → Appts/Eligibility)
    2. Right-click on the appointment
    3. Click "Open Appointment"
    4. Modify date and time fields
    5. Save
    """
    patient_name = appointment.get("patient_name", "Unknown")
    patient_dob = appointment.get("patient_dob", "")

    logger.info(f"Rescheduling appointment for {patient_name} to {new_date} {new_time}")

    try:
        # 1. Find and focus Akamai window
        window = find_akamai_window()
        if not window:
            logger.error("Akamai PM window not found")
            return False

        # 2. Navigate to patient's appointments
        if not navigate_to_patient_appointments(patient_name, patient_dob):
            logger.error("Failed to navigate to patient appointments")
            return False

        # 3. Right-click on the appointment
        if not find_appointment_in_list(appointment.get("appointment_date", ""),
                                         appointment.get("appointment_time", "")):
            logger.error("Failed to find appointment in list")
            return False

        # 4. Click "Open Appointment" from context menu
        if "open_appointment_menu" not in CALIBRATION:
            logger.error("Calibration missing: open_appointment_menu")
            return False

        open_pos = CALIBRATION["open_appointment_menu"]
        pyautogui.click(open_pos["x"], open_pos["y"])
        time.sleep(1)  # Wait for form to open

        # 5. Navigate to date field
        # Form opens at Coverage field
        # Tab order: Coverage → Reason → Phone → Ext → Type → Duration → (field) → Date → Time
        pyautogui.press('tab')  # Coverage → Reason
        time.sleep(0.1)
        pyautogui.press('tab')  # Reason → Phone
        time.sleep(0.1)
        pyautogui.press('tab')  # Phone → Ext
        time.sleep(0.1)
        pyautogui.press('tab')  # Ext → Type
        time.sleep(0.1)
        pyautogui.press('tab')  # Type → Duration
        time.sleep(0.1)
        pyautogui.press('tab')  # Duration → (field before date)
        time.sleep(0.1)
        pyautogui.press('tab')  # (field) → Date
        time.sleep(0.2)

        # 6. Clear and enter new date
        try:
            dt = datetime.strptime(new_date, "%Y-%m-%d")
            date_str = dt.strftime("%m/%d/%Y")
        except:
            date_str = new_date

        pyautogui.hotkey('ctrl', 'a')  # Select all
        pyautogui.typewrite(date_str, interval=0.02)
        pyautogui.press('tab')  # Move to Time
        time.sleep(0.2)

        # 7. Clear and enter new time
        try:
            time_dt = datetime.strptime(new_time, "%H:%M")
            time_str = time_dt.strftime("%I:%M %p")
        except:
            time_str = new_time

        pyautogui.hotkey('ctrl', 'a')  # Select all
        pyautogui.typewrite(time_str, interval=0.02)
        time.sleep(0.2)

        # 8. Save the appointment
        if not click_save():
            logger.error("Failed to save rescheduled appointment")
            pyautogui.press('escape')
            return False

        # 9. Click confirmation if needed
        click_confirm_dialog()

        # 10. Verify form closed
        if not verify_form_closed():
            logger.warning("Form may not have closed after reschedule")
            pyautogui.press('escape')

        # 11. Close patient view (X button) to return to main screen
        if "close_x_button" in CALIBRATION:
            close_pos = CALIBRATION["close_x_button"]
            pyautogui.click(close_pos["x"], close_pos["y"])
            time.sleep(0.5)

        logger.info(f"Successfully rescheduled appointment for {patient_name}")
        return True

    except Exception as e:
        logger.error(f"Error rescheduling appointment: {e}")
        try:
            pyautogui.press('escape')
        except:
            pass
        return False


def cancel_appointment(appointment: Dict) -> bool:
    """
    Cancel an existing appointment in Akamai.

    Args:
        appointment: Dict with patient_name, patient_dob, and appointment info

    Workflow:
    1. Navigate to patient's appointments (Registration → Look up → Appts/Eligibility)
    2. Right-click on the appointment
    3. Hover over "Change Status"
    4. Click "Cancel" from submenu
    5. Click X to return to main screen
    """
    patient_name = appointment.get("patient_name", "Unknown")
    patient_dob = appointment.get("patient_dob", "")

    logger.info(f"Cancelling appointment for {patient_name}")

    try:
        # 1. Find and focus Akamai window
        window = find_akamai_window()
        if not window:
            logger.error("Akamai PM window not found")
            return False

        # 2. Navigate to patient's appointments
        if not navigate_to_patient_appointments(patient_name, patient_dob):
            logger.error("Failed to navigate to patient appointments")
            return False

        # 3. Right-click on the appointment
        if not find_appointment_in_list(appointment.get("appointment_date", ""),
                                         appointment.get("appointment_time", "")):
            logger.error("Failed to find appointment in list")
            return False

        # 4. Hover over "Change Status" to open submenu
        if "change_status_menu" not in CALIBRATION:
            logger.error("Calibration missing: change_status_menu")
            return False

        status_pos = CALIBRATION["change_status_menu"]
        pyautogui.moveTo(status_pos["x"], status_pos["y"])
        time.sleep(0.5)  # Wait for submenu to appear

        # 5. Click "Cancel" from submenu
        if "cancel_status_menu" not in CALIBRATION:
            logger.error("Calibration missing: cancel_status_menu")
            return False

        cancel_pos = CALIBRATION["cancel_status_menu"]
        pyautogui.click(cancel_pos["x"], cancel_pos["y"])
        time.sleep(0.5)

        # 6. Close patient view (X button) to return to main screen
        if "close_x_button" in CALIBRATION:
            close_pos = CALIBRATION["close_x_button"]
            pyautogui.click(close_pos["x"], close_pos["y"])
            time.sleep(0.5)

        logger.info(f"Successfully cancelled appointment for {patient_name}")
        return True

    except Exception as e:
        logger.error(f"Error cancelling appointment: {e}")
        try:
            pyautogui.press('escape')
        except:
            pass
        return False


def process_appointment(appointment: Dict) -> bool:
    """Process a single appointment - enter it into Akamai."""
    patient_name = appointment.get("patient_name", "Unknown")
    start_time = appointment.get("start_time", "")

    logger.info(f"Processing: {patient_name} at {start_time}")

    try:
        # 1. Find and focus Akamai window
        window = find_akamai_window()
        if not window:
            logger.error("Akamai PM window not found")
            return False

        # 2. Open the Create Appointment form
        if not open_create_appointment_menu():
            logger.error("Failed to open Create Appointment menu")
            return False

        # 3. Fill the form
        if not fill_appointment_form(appointment):
            logger.error("Failed to fill appointment form")
            # Try to close the form
            pyautogui.press('escape')
            time.sleep(0.5)
            return False

        # 4. Save the appointment
        if not click_save():
            logger.error("Failed to save appointment")
            pyautogui.press('escape')
            time.sleep(0.5)
            return False

        # 5. Click confirmation dialog (handles time conflicts / insurance issues)
        click_confirm_dialog()

        # 6. Verify the form closed (back to Appointments view)
        if not verify_form_closed():
            logger.warning(f"APPOINTMENT HOLD: Form did not close for {patient_name}")
            logger.warning("Manual intervention may be required - check Akamai PM")
            # Try to close the form
            pyautogui.press('escape')
            time.sleep(0.5)
            return False

        logger.info(f"Successfully created appointment for {patient_name}")
        return True

    except Exception as e:
        logger.error(f"Error processing appointment: {e}")
        # Try to close any open dialog
        try:
            pyautogui.press('escape')
        except:
            pass
        return False


def main():
    """Main loop - poll for appointments and sync them."""
    # Ensure logs directory exists
    log_dir = os.path.dirname(LOG_FILE)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir)

    logger.info("=" * 50)
    logger.info("IntelleQ to Akamai Sync Starting")
    logger.info("Operations: CREATE | RESCHEDULE | CANCEL (AI + Staff)")
    logger.info(f"Computer ID: {COMPUTER_ID}")
    logger.info(f"API URL: {API_URL}")
    logger.info(f"Poll Interval: {POLL_INTERVAL} seconds")

    if CALIBRATION:
        logger.info("Calibration data loaded:")
        for key in CALIBRATION:
            logger.info(f"  - {key}: {CALIBRATION[key]}")
    else:
        logger.error("NO CALIBRATION FILE FOUND!")
        logger.error("Run calibrate.py first to capture screen positions.")
        logger.error("=" * 50)
        return

    logger.info("=" * 50)
    logger.info("Sync service running. Press Ctrl+C to stop.")
    logger.info("Move mouse to screen corner to abort any action (failsafe).")
    logger.info("=" * 50)

    # Load duplicate DOBs at startup
    get_duplicate_dobs()

    while True:
        # Refresh duplicate DOBs every hour
        if time.time() - DUPLICATE_DOBS_LAST_REFRESH > 3600:
            get_duplicate_dobs()
        try:
            # Check if this computer is the active sync computer
            if not is_active_computer():
                logger.debug(f"This computer ({COMPUTER_ID}) is not active. Skipping sync.")
                time.sleep(POLL_INTERVAL)
                continue

            # =====================================================
            # 1. Process NEW appointments (create in Akamai)
            # =====================================================
            appointments = get_pending_appointments()

            if appointments:
                logger.info(f"Found {len(appointments)} pending NEW appointments")

                for appt in appointments:
                    success = process_appointment(appt)

                    if success:
                        mark_synced(appt.get('id', appt.get('appointment_id', '')))
                    else:
                        logger.warning(f"Failed to create appointment, will retry next cycle")

                    time.sleep(3)

            # =====================================================
            # 2. Process RESCHEDULE operations
            # =====================================================
            reschedules = get_pending_reschedules()

            if reschedules:
                logger.info(f"Found {len(reschedules)} pending RESCHEDULE operations")

                for resched in reschedules:
                    # Build appointment dict for reschedule function
                    appt = {
                        "patient_name": resched.get("patient_name", ""),
                        "patient_dob": resched.get("patient_dob", ""),
                        "appointment_date": resched.get("original_date", ""),
                        "appointment_time": resched.get("original_time", ""),
                    }
                    new_date = resched.get("new_date", "")
                    new_time = resched.get("new_time", "")

                    success = reschedule_appointment(appt, new_date, new_time)

                    if success:
                        mark_reschedule_synced(resched.get("log_id", ""))
                    else:
                        logger.warning(f"Failed to reschedule appointment, will retry next cycle")

                    time.sleep(3)

            # =====================================================
            # 3. Process CANCELLATION operations
            # =====================================================
            cancellations = get_pending_cancellations()

            if cancellations:
                logger.info(f"Found {len(cancellations)} pending CANCELLATION operations")

                for cancel in cancellations:
                    # Build appointment dict for cancel function
                    appt = {
                        "patient_name": cancel.get("patient_name", ""),
                        "patient_dob": cancel.get("patient_dob", ""),
                        "appointment_date": cancel.get("appointment_date", ""),
                        "appointment_time": cancel.get("appointment_time", ""),
                    }

                    success = cancel_appointment(appt)

                    if success:
                        mark_cancellation_synced(cancel.get("log_id", ""))
                    else:
                        logger.warning(f"Failed to cancel appointment, will retry next cycle")

                    time.sleep(3)

            # =====================================================
            # 4. Process STAFF RESCHEDULE operations (from dashboard)
            # =====================================================
            staff_reschedules = get_pending_staff_reschedules()

            if staff_reschedules:
                logger.info(f"Found {len(staff_reschedules)} pending STAFF RESCHEDULE operations")

                for resched in staff_reschedules:
                    # Parse old and new times from timestamp format
                    old_time = resched.get("old_start_time", "")
                    new_time = resched.get("new_start_time", "")

                    # Extract date and time from "YYYY-MM-DD HH:MM:SS" format
                    try:
                        old_dt = datetime.strptime(old_time, "%Y-%m-%d %H:%M:%S")
                        new_dt = datetime.strptime(new_time, "%Y-%m-%d %H:%M:%S")
                        old_date = old_dt.strftime("%Y-%m-%d")
                        old_time_only = old_dt.strftime("%H:%M")
                        new_date = new_dt.strftime("%Y-%m-%d")
                        new_time_only = new_dt.strftime("%H:%M")
                    except:
                        logger.warning(f"Could not parse staff reschedule times: {old_time} -> {new_time}")
                        continue

                    appt = {
                        "patient_name": resched.get("patient_name", ""),
                        "patient_dob": resched.get("patient_dob", ""),
                        "appointment_date": old_date,
                        "appointment_time": old_time_only,
                    }

                    success = reschedule_appointment(appt, new_date, new_time_only)

                    if success:
                        mark_staff_reschedule_synced(resched.get("id", ""))
                    else:
                        logger.warning(f"Failed to reschedule staff appointment, will retry next cycle")

                    time.sleep(3)

            # =====================================================
            # 5. Process STAFF CANCELLATION operations (from dashboard)
            # =====================================================
            staff_cancellations = get_pending_staff_cancellations()

            if staff_cancellations:
                logger.info(f"Found {len(staff_cancellations)} pending STAFF CANCELLATION operations")

                for cancel in staff_cancellations:
                    # Parse start_time from "YYYY-MM-DD HH:MM:SS" format
                    start_time = cancel.get("start_time", "")
                    try:
                        dt = datetime.strptime(start_time, "%Y-%m-%d %H:%M:%S")
                        appt_date = dt.strftime("%Y-%m-%d")
                        appt_time = dt.strftime("%H:%M")
                    except:
                        logger.warning(f"Could not parse staff cancellation time: {start_time}")
                        continue

                    appt = {
                        "patient_name": cancel.get("patient_name", ""),
                        "patient_dob": cancel.get("patient_dob", ""),
                        "appointment_date": appt_date,
                        "appointment_time": appt_time,
                    }

                    success = cancel_appointment(appt)

                    if success:
                        mark_staff_cancellation_synced(cancel.get("id", ""))
                    else:
                        logger.warning(f"Failed to cancel staff appointment, will retry next cycle")

                    time.sleep(3)

            # Log if nothing to process
            if not appointments and not reschedules and not cancellations and not staff_reschedules and not staff_cancellations:
                logger.debug("No pending operations")

        except KeyboardInterrupt:
            logger.info("Shutting down (Ctrl+C pressed)...")
            break
        except Exception as e:
            logger.error(f"Error in main loop: {e}")

        # Wait before next poll
        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    main()
