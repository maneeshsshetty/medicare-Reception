import os
import django
import sys
from datetime import date, timedelta, time

# Setup Django environment
sys.path.append(r'c:\Users\manee\OneDrive\Desktop\project\app')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app.settings')
django.setup()

from reception.models import Doctor, Appointment, Availability, Patient

def inject_test_data():
    try:
        doctor = Doctor.objects.get(pk=14)
        print(f"Target Doctor: {doctor.name}")
    except Doctor.DoesNotExist:
        print("Doctor ID 14 not found.")
        return

    # 1. Create Availability for Tomorrow
    tomorrow = date.today() + timedelta(days=1)
    avail, created = Availability.objects.get_or_create(
        doctor=doctor,
        date=tomorrow,
        defaults={
            'start_time': time(9, 0),
            'end_time': time(17, 0),
            'status': 'available'
        }
    )
    if created:
        print(f"Created Availability for {tomorrow}")
    else:
        print(f"Availability already exists for {tomorrow}")

    # 2. Create Appointment
    # Ensure a patient exists
    patient = Patient.objects.first()
    if not patient:
        patient = Patient.objects.create(
            name="Test Patient",
            age=30,
            gender="Male",
            contact_number="1234567890",
            address="Test Address",
            email="test@example.com"
        )
        print("Created Test Patient")

    appt, created = Appointment.objects.get_or_create(
        doctor=doctor,
        patient=patient,
        date=tomorrow,
        time=time(10, 0),
        defaults={
            'status': 'Scheduled',
            'reason': 'Debug Injection Test'
        }
    )
    
    if created:
        print(f"Success! Created Appointment for {patient.name} on {tomorrow} at 10:00 AM")
    else:
        print("Appointment already exists.")

if __name__ == "__main__":
    inject_test_data()
