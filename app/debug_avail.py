import os
import django
import sys
from datetime import date, time

# Setup Django environment
sys.path.append(r'c:\Users\manee\OneDrive\Desktop\project\app')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app.settings')
django.setup()

from reception.models import Doctor, Availability

def check_availability():
    # Trying to find the doctor from the screenshot
    try:
        doctor = Doctor.objects.get(name__icontains="Dileep")
        print(f"Checking for Doctor: {doctor.name}")
    except Doctor.DoesNotExist:
        print("Doctor not found.")
        return

    check_date = date(2026, 1, 5)
    check_time = time(21, 0) # 9:00 PM

    print(f"Checking Date: {check_date}")
    print(f"Checking Time: {check_time}")

    all_avail = Availability.objects.filter(doctor=doctor)
    print(f"Total Availability Slots for {doctor.name}: {all_avail.count()}")
    
    future_avail = Availability.objects.filter(doctor=doctor, date__gt=date.today())
    print("Dates of Monday Slots:")
    weekdays_dates = []
    for avail in future_avail:
        if avail.date.strftime('%A') == 'Monday':
            weekdays_dates.append(avail.date)
            
    for d in sorted(weekdays_dates):
        print(f" - {d}")

if __name__ == "__main__":
    check_availability()
