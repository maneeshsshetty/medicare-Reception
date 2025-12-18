import os
import django
import sys

# Setup Django environment
sys.path.append(r'c:\Users\manee\OneDrive\Desktop\project\app')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app.settings')
django.setup()

from reception.models import Doctor, Appointment, Availability, WeeklyAvailability

print("--- DOCTOR AUDIT ---")
try:
    doctors = Doctor.objects.all()
    for d in doctors:
        wa_count = WeeklyAvailability.objects.filter(doctor=d).count()
        av_count = Availability.objects.filter(doctor=d).count()
        ap_count = Appointment.objects.filter(doctor=d).count()
        print(f"Doctor: {d.name} (ID: {d.id}) | WeeklyRules: {wa_count} | AvailableSlots: {av_count} | Appointments: {ap_count}")
except Exception as e:
    print(f"Error: {e}")
