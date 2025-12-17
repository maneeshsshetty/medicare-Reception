from django.db import models

# Specialization Model
# Represents a medical specialization (e.g., Cardiology, Pediatrics).
# Used to categorize doctors.
class Specialization(models.Model):
    # The name of the specialization.
    # max_length=100: Sufficient for most specialization names.
    name = models.CharField(max_length=100)
    
    # Optional description of the specialization.
    # blank=True, null=True: Allows this field to be empty in forms and database.
    description = models.TextField(blank=True, null=True)

    # String representation of the object.
    # Returns the name when the object is printed or displayed in the admin.
    def __str__(self):
        return self.name

# Doctor Model
# Represents a doctor in the system.
class Doctor(models.Model):
    # Doctor's full name.
    name = models.CharField(max_length=100)
    
    # Foreign Key to Specialization.
    # on_delete=models.SET_NULL: If a specialization is deleted, the doctor remains but with no specialization.
    # null=True: Allows a doctor to temporarily have no specialization.
    # related_name='doctors': Allows fetching all doctors for a specialization (specialization.doctors.all()).
    specialization = models.ForeignKey(Specialization, on_delete=models.SET_NULL, null=True, related_name='doctors')
    
    # Contact number.
    # max_length=15: Standard length for international numbers.
    contact_number = models.CharField(max_length=15)
    
    # Email address.
    # EmailField provides validation for email format.
    email = models.EmailField()
    
    # Doctor's profile photo.
    # upload_to='doctor_photos/': Files are saved in 'media/doctor_photos/'.
    # blank=True, null=True: Photo is optional.
    # max_length=255: Increased to support long filenames (fixes previous bug).
    photo = models.ImageField(upload_to='doctor_photos/', blank=True, null=True, max_length=255)

    def __str__(self):
        return self.name

# WeeklyAvailability Model
# Represents the recurring weekly schedule for a doctor.
# Used to generate actual dates in the Availability model.
class WeeklyAvailability(models.Model):
    # Link to the Doctor.
    # related_name='weekly_availabilities': Access via doctor.weekly_availabilities.all().
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='weekly_availabilities')
    
    # Day of the week (0=Monday, 6=Sunday).
    # choices: Restricts the value to valid days and provides human-readable labels.
    day_of_week = models.IntegerField(choices=[
        (0, 'Monday'),
        (1, 'Tuesday'),
        (2, 'Wednesday'),
        (3, 'Thursday'),
        (4, 'Friday'),
        (5, 'Saturday'),
        (6, 'Sunday'),
    ])
    
    # Start and End time of the shift.
    start_time = models.TimeField()
    end_time = models.TimeField()
    
    # Use this to temporarily disable a rule without deleting it.
    is_active = models.BooleanField(default=True)
    
    # Status of the slot.
    # Can be 'available' or 'unavailable' (e.g., for known off-duty days).
    status = models.CharField(max_length=20, choices=[('available', 'Available'), ('unavailable', 'Not Available')], default='available')

    def __str__(self):
        return f"{self.doctor.name} - {self.get_day_of_week_display()} ({self.get_status_display()})"

# Availability Model
# Represents a specific date on which a doctor is available.
# This is what appointments are checked against.
class Availability(models.Model):
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='availabilities')
    
    # Specific date of availability.
    date = models.DateField()
    
    # Time range for this specific date.
    start_time = models.TimeField()
    end_time = models.TimeField()
    
    # Flag to indicate if this slot is fully booked (though logic often checks appointment counts).
    is_booked = models.BooleanField(default=False)
    
    # Status for this specific date (e.g., doctor took leave on a specific Monday).
    status = models.CharField(max_length=20, choices=[('available', 'Available'), ('unavailable', 'Not Available')], default='available')

    def __str__(self):
        return f"{self.doctor.name} - {self.date} ({self.start_time} - {self.end_time}) - {self.get_status_display()}"

# Patient Model
# Represents a patient visiting the clinic.
class Patient(models.Model):
    name = models.CharField(max_length=100)
    age = models.IntegerField()
    
    # Gender with choices for consistency.
    gender = models.CharField(max_length=10, choices=[('Male', 'Male'), ('Female', 'Female'), ('Other', 'Other')])
    
    # Contact info.
    contact_number = models.CharField(max_length=15)
    email = models.EmailField(blank=True, null=True)
    address = models.TextField()

    def __str__(self):
        return self.name

# Appointment Model
# Represents a scheduled meeting between a Patient and a Doctor.
class Appointment(models.Model):
    # Link to Patient and Doctor.
    # on_delete=models.CASCADE: If patient/doctor is deleted, delete their appointments.
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, related_name='appointments')
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='appointments')
    
    # When the appointment is.
    date = models.DateField()
    time = models.TimeField()
    
    # Current status of the appointment.
    # choices: Restricts to valid states.
    # default='Scheduled': New appointments start here.
    status = models.CharField(max_length=20, choices=[
        ('Scheduled', 'Scheduled'),
        ('Arrived', 'Arrived'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled')
    ], default='Scheduled')
    
    # Reason for the visit.
    reason = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.patient.name} with {self.doctor.name} on {self.date} at {self.time}"
