from django import forms
from .models import Doctor, Availability, Patient, Appointment

# Form for adding or editing a Doctor.
# Uses ModelForm to automatically generate fields from the Doctor model.
class DoctorForm(forms.ModelForm):
    class Meta:
        model = Doctor
        fields = ['name', 'specialization', 'contact_number', 'email', 'photo']
        # Custom widgets for styling with Bootstrap classes.
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter doctor name'}),
            'specialization': forms.Select(attrs={'class': 'form-select'}),
            'contact_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter contact number'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Enter email'}),
            # ClearableFileInput allows removing the current file.
            'photo': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }

# Form for adding or editing a Patient.
class PatientForm(forms.ModelForm):
    class Meta:
        model = Patient
        fields = ['name', 'age', 'gender', 'contact_number', 'email', 'address']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter name'}),
            'age': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Age'}),
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'contact_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Contact Number'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email (Optional)'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Address'}),
        }

# Form for scheduling or updating an Appointment.
# Includes fields for Date and Time with specific formatting.
class AppointmentForm(forms.ModelForm):
    # DateField with a custom class 'datepicker' to initialize Flatpickr or similar libraries.
    date = forms.DateField(widget=forms.DateInput(attrs={'class': 'form-control datepicker', 'placeholder': 'Select Date'}))
    # TimeField ensuring input format is 12-hour (e.g., 02:30 PM).
    time = forms.TimeField(input_formats=['%I:%M %p'], widget=forms.TimeInput(attrs={'class': 'form-control timepicker', 'placeholder': 'Select Time'}))

    class Meta:
        model = Appointment
        fields = ['patient', 'doctor', 'date', 'time', 'reason']
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select'}),
            'doctor': forms.Select(attrs={'class': 'form-select'}),
            'reason': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Reason for visit'}),
        }

# Form for defining recurring weekly availability (e.g., Every Monday).
# This is a regular Form, not a ModelForm, because it handles logic for generating multiple Availability records.
class WeeklyAvailabilityForm(forms.Form):
    # CheckboxMultiple to allow selecting multiple days at once.
    days = forms.MultipleChoiceField(
        choices=[
            (0, 'Monday'),
            (1, 'Tuesday'),
            (2, 'Wednesday'),
            (3, 'Thursday'),
            (4, 'Friday'),
            (5, 'Saturday'),
            (6, 'Sunday'),
        ],
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'list-unstyled d-flex gap-3 flex-wrap'}),
        label="Select Days"
    )
    start_time = forms.TimeField(input_formats=['%I:%M %p'], widget=forms.TimeInput(attrs={'class': 'form-control timepicker', 'placeholder': 'Select Start Time'}))
    end_time = forms.TimeField(input_formats=['%I:%M %p'], widget=forms.TimeInput(attrs={'class': 'form-control timepicker', 'placeholder': 'Select End Time'}))
    status = forms.ChoiceField(choices=[('available', 'Available'), ('unavailable', 'Not Available')], widget=forms.Select(attrs={'class': 'form-select'}))

# Form for a single specific availability slot.
class AvailabilityForm(forms.ModelForm):
    start_time = forms.TimeField(input_formats=['%I:%M %p'], widget=forms.TimeInput(attrs={'class': 'form-control timepicker', 'placeholder': 'Select Start Time'}))
    end_time = forms.TimeField(input_formats=['%I:%M %p'], widget=forms.TimeInput(attrs={'class': 'form-control timepicker', 'placeholder': 'Select End Time'}))
    date = forms.DateField(widget=forms.DateInput(attrs={'class': 'form-control datepicker', 'placeholder': 'Select Date'}))

    class Meta:
        model = Availability
        fields = ['date', 'start_time', 'end_time', 'status']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select'})
        }

# Combined form for booking an appointment for a NEW patient.
# Handles both patient creation and appointment scheduling in one go.
class CombinedAppointmentForm(forms.Form):
    # Patient Fields
    patient_name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Patient Name'}))
    patient_age = forms.IntegerField(widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Age'}))
    patient_gender = forms.ChoiceField(choices=[('Male', 'Male'), ('Female', 'Female'), ('Other', 'Other')], widget=forms.Select(attrs={'class': 'form-select'}))
    patient_contact = forms.CharField(max_length=15, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Contact Number'}))
    patient_email = forms.EmailField(required=False, widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email (Optional)'}))
    patient_address = forms.CharField(widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Address'}), required=False)

    # Appointment Fields
    doctor = forms.ModelChoiceField(queryset=Doctor.objects.all(), widget=forms.Select(attrs={'class': 'form-select'}))
    date = forms.DateField(widget=forms.DateInput(attrs={'class': 'form-control datepicker', 'placeholder': 'Select Date'}))
    time = forms.TimeField(input_formats=['%I:%M %p'], widget=forms.TimeInput(attrs={'class': 'form-control timepicker', 'placeholder': 'Select Time'}))
    reason = forms.CharField(widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Reason for visit'}), required=False)
