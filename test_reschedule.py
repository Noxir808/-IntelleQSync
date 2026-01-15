"""
Test script for reschedule functionality.
Run this to test rescheduling an appointment in Akamai PM.
"""

import sys
sys.path.insert(0, 'C:/IntelleQSync')

from akamai_sync import reschedule_appointment, get_duplicate_dobs, find_akamai_window

# Load duplicate DOBs first
print("Loading duplicate DOBs...")
get_duplicate_dobs()

# Test patient data
appointment = {
    "patient_name": "Patient, Test",  # Last, First format
    "patient_dob": "1979-12-11",       # YYYY-MM-DD format
    "appointment_date": "2026-01-16",
    "appointment_time": "10:00"
}

# New date/time
new_date = "2026-01-22"  # January 22nd
new_time = "09:30"       # 9:30 AM

print(f"\n{'='*50}")
print("RESCHEDULE TEST")
print(f"{'='*50}")
print(f"Patient: {appointment['patient_name']}")
print(f"DOB: {appointment['patient_dob']}")
print(f"Current: {appointment['appointment_date']} {appointment['appointment_time']}")
print(f"New: {new_date} {new_time}")
print(f"{'='*50}")

input("\nMake sure Akamai PM is open and visible. Press ENTER to start...")

# Run the reschedule
success = reschedule_appointment(appointment, new_date, new_time)

if success:
    print("\n✓ Reschedule completed successfully!")
else:
    print("\n✗ Reschedule failed - check the logs")
