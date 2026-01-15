"""
Test script for cancel functionality.
Run this to test cancelling an appointment in Akamai PM.
"""

import sys
sys.path.insert(0, 'C:/IntelleQSync')

from akamai_sync import cancel_appointment, get_duplicate_dobs, find_akamai_window

# Load duplicate DOBs first
print("Loading duplicate DOBs...")
get_duplicate_dobs()

# Test patient data (appointment was rescheduled to 01/22/2026 9:30 AM)
appointment = {
    "patient_name": "Patient, Test",  # Last, First format
    "patient_dob": "1979-12-11",       # YYYY-MM-DD format
    "appointment_date": "2026-01-22",
    "appointment_time": "09:30"
}

print(f"\n{'='*50}")
print("CANCEL TEST")
print(f"{'='*50}")
print(f"Patient: {appointment['patient_name']}")
print(f"DOB: {appointment['patient_dob']}")
print(f"Appointment: {appointment['appointment_date']} {appointment['appointment_time']}")
print(f"{'='*50}")

input("\nMake sure Akamai PM is open and visible. Press ENTER to start...")

# Run the cancel
success = cancel_appointment(appointment)

if success:
    print("\n✓ Cancel completed successfully!")
else:
    print("\n✗ Cancel failed - check the logs")
