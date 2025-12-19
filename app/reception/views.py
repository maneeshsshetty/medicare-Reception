
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings
from django.db.models import Q, Count, F # Q objects allowed for complex queries (OR, AND)
from datetime import timedelta, date, datetime
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from .models import Doctor, Availability, Patient, Appointment
from .forms import DoctorForm, AvailabilityForm, PatientForm, AppointmentForm, CombinedAppointmentForm, WeeklyAvailabilityForm
from django.contrib.auth.decorators import login_required, user_passes_test

# Helper for pagination
def get_page_obj(request, queryset, page_param, per_page=5):
    paginator = Paginator(queryset, per_page)
    page_number = request.GET.get(page_param)
    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)
    return page_obj

# Dashboard View
# Displays the main overview: appointments, stats, and search.
@login_required # Ensures only logged-in users can access this page.
@user_passes_test(lambda u: u.is_staff) # Ensures only staff members (receptionists) can access.
def dashboard(request):

    # Get the search query from the URL parameters (e.g., ?search=John).
    search_query = request.GET.get('search', '')
    
    # Base QuerySet: Fetch all appointments initially.
    # .all() gets everything.
    # .order_by('date', 'time') sorts them so they appear chronologically (earliest first).
    appointments_qs = Appointment.objects.all().order_by('date', 'time')
    
    # Search Filter Implementation
    if search_query:
        # filter() narrows down the list.
        # Q objects allow usage of OR logic ('|') instead of the default AND logic.
        # icontains makes it case-insensitive matching.
        # We search across patient name, doctor name, email, and contact.
        appointments_qs = appointments_qs.filter(
            Q(patient__name__icontains=search_query) | # e.g. "John" in Patient Name
            Q(doctor__name__icontains=search_query) |  # OR "John" in Doctor Name
            Q(patient__email__icontains=search_query) | # OR "John" in Email
            Q(patient__contact_number__icontains=search_query) # OR "John" in Contact
        )

    # Today's Appointments
    today = date.today()
    # Filter base list to keep ONLY appointments where date equals today.
    today_appointments_qs = appointments_qs.filter(date=today)

    # Past Appointments: Useful for history.
    # filter(date__lt=today): 'lt' means Less Than. Keeps appointments before today.
    # order_by('-date'): '-' means Descending. Newest past dates show at the top.
    past_appointments_qs = appointments_qs.filter(date__lt=today).order_by('-date', '-time')
    
    # Statistics for the dashboard cards.
    # .count() executes a fast SQL COUNT(*) query to get the number of records.
    total_patients = Patient.objects.count()
    today_appointments_count = today_appointments_qs.count()
    
    # Get Doctors available today
    # We query the Doctor model, but filter based on the related 'availabilities' table.
    # availabilities__date=today checks if the doctor has any slot on this date.
    # distinct() is CRITICAL: A doctor might have 5 slots today. Without distinct(), 
    # the doctor would appear 5 times in the result. distinct() ensures unique doctors.
    available_doctors_qs = Doctor.objects.filter(
        availabilities__date=today, 
        availabilities__status='available'
    ).distinct()
    
    available_doctors_count = available_doctors_qs.count()

    # Counts for other cards
    all_appointments_count = appointments_qs.count()
    past_appointments_count = past_appointments_qs.count()

    # Apply Pagination
    appointments = get_page_obj(request, appointments_qs, 'page_all', 10)
    today_appointments = get_page_obj(request, today_appointments_qs, 'page_today', 5)
    past_appointments = get_page_obj(request, past_appointments_qs, 'page_past', 5)
    available_doctors = get_page_obj(request, available_doctors_qs, 'page_docs', 5)
    
    # Render the dashboard template with the context data.
    # ----------------------------------------------------
    # request: This is the HTTP Request object passed by Django when a user visits the URL. 
    #          It contains metadata about the request (User user, GET/POST data, headers, etc.).
    # 'reception/dashboard.html': This is the relative path to the HTML template file.
    #                             Django looks for this inside the 'templates' folder of the app.
    # { ... }: This dictionary is the 'Context'. It passes Python variables to the HTML template.
    #          The keys (e.g., 'appointments') are the variable names used in the HTML ({{ appointments }}).
    return render(request, 'reception/dashboard.html', {
        'appointments': appointments,
        'today_appointments': today_appointments,
        'past_appointments': past_appointments,
        'search_query': search_query,
        'today_appointments_count': today_appointments_count,
        'available_doctors_count': available_doctors_count,
        'available_doctors': available_doctors,
        'all_appointments_count': all_appointments_count,
        'past_appointments_count': past_appointments_count
    })

# Doctor List View
# Displays a list of all doctors, with search functionality.
def doctor_list(request):
    search_query = request.GET.get('search', '')
    doctors = Doctor.objects.all()
    
    # Filter doctors by name or specialization if search is provided.
    if search_query:
        doctors = doctors.filter(
            Q(name__icontains=search_query) | 
            Q(specialization__name__icontains=search_query)
        )
        
    doctors = get_page_obj(request, doctors, 'page', 10)
        
    return render(request, 'reception/doctor_list.html', {
        'doctors': doctors,
        'search_query': search_query
    })

# Update Appointment Status View
# Handles state transitions for appointments (e.g., Scheduled -> Arrived).
def update_appointment_status(request, appointment_id, status):
    # Retrieve the appointment or 404 if not found.
    appointment = get_object_or_404(Appointment, pk=appointment_id)
    
    # Security check: Ensure the status is a valid allowed value.
    if status in ['Scheduled', 'Arrived', 'Completed', 'Cancelled']:
        appointment.status = status
        appointment.save()
        messages.success(request, f'Appointment marked as {status}.') # Feedback to user.
    else:
        messages.error(request, 'Invalid status.')
        
    return redirect('dashboard')

# Analytics View
# Displays a table of appointment counts per doctor.
def count_analytics(request):
    search_query = request.GET.get('q', '')
    doctors = Doctor.objects.all()
    today = date.today()

    if search_query:
        doctors = doctors.filter(
            Q(name__icontains=search_query) | 
            Q(specialization__name__icontains=search_query)
        )

    # Date Range Filtering
    date_range = request.GET.get('range', 'all')
    start_date = None
    
    if date_range == 'today':
        start_date = today
    elif date_range == '1_month':
        start_date = today - timedelta(days=30)
    elif date_range == '1_year':
        start_date = today - timedelta(days=365)
    elif date_range == '5_years':
        start_date = today - timedelta(days=365*5)
    
    # Label for the column
    range_label = "All Time"
    if date_range == 'today': range_label = "Today"
    elif date_range == '1_month': range_label = "Last 30 Days"
    elif date_range == '1_year': range_label = "Last 1 Year"
    elif date_range == '5_years': range_label = "Last 5 Years"

    analytics_data = []
    for doctor in doctors:
        # Filter based on range
        if date_range == 'today':
            range_count = Appointment.objects.filter(doctor=doctor, date=today).count()
        elif start_date:
            range_count = Appointment.objects.filter(doctor=doctor, date__gte=start_date).count()
        else:
            range_count = Appointment.objects.filter(doctor=doctor).count()

        # Keep other specific counts for context (or hide them? The user just asked for sorting/filtering. 
        # I'll keep Today/Arrived as they are dashboard-like metrics, but 'total_appointments' will now be 'range_count')
        
        today_appointments = Appointment.objects.filter(doctor=doctor, date=today).count()
        arrived_count = Appointment.objects.filter(doctor=doctor, date=today, status='Arrived').count()
        yet_to_come_count = Appointment.objects.filter(
            doctor=doctor, 
            date=today,
            status='Scheduled'
        ).count()

        analytics_data.append({
            'doctor': doctor,
            'total_appointments': range_count, # This is now the specific range count
            'today_appointments': today_appointments,
            'arrived_count': arrived_count,
            'yet_to_come_count': yet_to_come_count,
        })

    # Sort by the range count
    analytics_data.sort(key=lambda x: x['total_appointments'], reverse=True)

    analytics_data = get_page_obj(request, analytics_data, 'page', 10)

    # Prepare data for Main Chart (Doctors)
    chart_labels = [data['doctor'].name for data in analytics_data]
    chart_values = [data['total_appointments'] for data in analytics_data]

    # --- New Metrics Calculation ---
    # Re-query to get aggregate stats for the same range
    chart_qs = Appointment.objects.all()
    if search_query:
        chart_qs = chart_qs.filter(doctor__in=doctors)
    
    if date_range == 'today':
        chart_qs = chart_qs.filter(date=today)
    elif start_date:
        chart_qs = chart_qs.filter(date__gte=start_date)

    # 1. Specialization Popularity
    spec_stats = chart_qs.values('doctor__specialization__name').annotate(count=Count('id')).order_by('-count')
    spec_labels = [s['doctor__specialization__name'] or 'General' for s in spec_stats]
    spec_values = [s['count'] for s in spec_stats]

    # 2. Patient Demographics - Gender
    gender_stats = chart_qs.values('patient__gender').annotate(count=Count('id'))
    gender_labels = [g['patient__gender'] for g in gender_stats]
    gender_values = [g['count'] for g in gender_stats]

    # 3. Patient Demographics - Age
    ages = chart_qs.values_list('patient__age', flat=True)
    age_buckets = {'0-18': 0, '19-35': 0, '36-50': 0, '51-65': 0, '65+': 0}
    for age in ages:
        if age is None: continue
        if age <= 18: age_buckets['0-18'] += 1
        elif age <= 35: age_buckets['19-35'] += 1
        elif age <= 50: age_buckets['36-50'] += 1
        elif age <= 65: age_buckets['51-65'] += 1
        else: age_buckets['65+'] += 1
    
    age_labels = list(age_buckets.keys())
    age_values = list(age_buckets.values())

    return render(request, 'reception/count_analytics.html', {
        'analytics_data': analytics_data,
        'search_query': search_query,
        'chart_labels': chart_labels,
        'chart_values': chart_values,
        'current_range': date_range,
        'range_label': range_label,
        
        # New Context
        'spec_labels': spec_labels,
        'spec_values': spec_values,
        'gender_labels': gender_labels,
        'gender_values': gender_values,
        'age_labels': age_labels,
        'age_values': age_values,
    })

# Doctor Analytics Detail View
# Shows detailed lists of appointments (Today, Future, Past) for a specific doctor.
def doctor_analytics_detail(request, doctor_id):
    doctor = get_object_or_404(Doctor, pk=doctor_id)
    today = date.today()

    today_appointments = Appointment.objects.filter(
        doctor=doctor, 
        date=today
    ).order_by('time')

    future_appointments = Appointment.objects.filter(
        doctor=doctor, 
        date__gt=today
    ).order_by('date', 'time')

    past_appointments = Appointment.objects.filter(
        doctor=doctor, 
        date__lt=today
    ).order_by('-date', '-time')

    today_appointments = get_page_obj(request, today_appointments, 'page_today', 5)
    future_appointments = get_page_obj(request, future_appointments, 'page_future', 5)
    past_appointments = get_page_obj(request, past_appointments, 'page_past', 5)

    context = {
        'doctor': doctor,
        'today_appointments': today_appointments,
        'future_appointments': future_appointments,
        'past_appointments': past_appointments,
    }
    return render(request, 'reception/doctor_analytics_detail.html', context)


# Delete Doctor View
# Permanently removes a doctor from the system.
def delete_doctor(request, doctor_id):
    doctor = get_object_or_404(Doctor, pk=doctor_id)
    
    # Ideally should be a POST request for safety (CSRF protection).
    if request.method == 'POST':
        doctor.delete()
        messages.success(request, 'Doctor deleted successfully.')
        return redirect('doctor_list')
        
    # If GET, just redirect (prevent accidental deletion via link click if not protected).
    return redirect('doctor_list')

# Delete Appointment View
# Cancels/Removes an appointment.
def delete_appointment(request, appointment_id):
    appointment = get_object_or_404(Appointment, pk=appointment_id)
    if request.method == 'POST':
        appointment.delete()
        messages.success(request, 'Appointment deleted successfully.')
        return redirect('dashboard')
    return redirect('dashboard')

# Add Doctor View
# Handles creating a new doctor record, including photo upload.
def add_doctor(request):
    if request.method == 'POST':
        # Bind data to form. request.FILES is crucial for image upload.
        form = DoctorForm(request.POST, request.FILES)
        if form.is_valid():
            form.save() # Saves to DB and handles file storage.
            return redirect('dashboard')
    else:
        form = DoctorForm()
        
    return render(request, 'reception/add_doctor.html', {'form': form})
# ... (rest of the file)

# Only add_patient view is removed as it's merged into book_appointment, but keeping it won't hurt if we want to add strictly patients. 
# However, user said "i dont want to add patent i want directly appointment". 
# So we can effectively ignore add_patient or leave it. I'll leave it but update book_appointment.

# Add Patient View
# kept for direct patient addition if needed.
def add_patient(request):
    if request.method == 'POST':
        form = PatientForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('dashboard') 
    else:
        form = PatientForm()
    return render(request, 'reception/add_patient.html', {'form': form})

# Book Appointment View
# Handles the complex logic of booking an appointment:
# 1. Searching/Selecting Doctor.
# 2. Creating/Updating Patient.
# 3. Validating Rules (Limit, Availability, Collision).
# 4. Sending Emails.
def book_appointment(request):
    show_error_popup = False
    error_message = ""
    
    # Used for filtering the doctor dropdown if a search term is passed.
    doctor_search = request.GET.get('doctor_search', '')
    
    if request.method == 'POST':
        form = CombinedAppointmentForm(request.POST)
        
        # Re-apply search filter to queryset so the selected ID is valid in the filtered list.
        if doctor_search:
             form.fields['doctor'].queryset = Doctor.objects.filter(
                Q(name__icontains=doctor_search) | 
                Q(specialization__name__icontains=doctor_search)
            )

        if form.is_valid():
            # Extract Patient Data
            p_name = form.cleaned_data['patient_name']
            p_age = form.cleaned_data['patient_age']
            p_gender = form.cleaned_data['patient_gender']
            p_contact = form.cleaned_data['patient_contact']
            p_address = form.cleaned_data['patient_address']
            
            # Check if patient exists by contact number to avoid duplicates.
            # get_or_create returns (object, created_boolean).
            patient, created = Patient.objects.get_or_create(
                contact_number=p_contact,
                defaults={
                    'name': p_name,
                    'age': p_age,
                    'gender': p_gender,
                    'address': p_address
                }
            )
            
            # Extract Appointment Data
            doctor = form.cleaned_data['doctor']
            date = form.cleaned_data['date']
            time = form.cleaned_data['time']
            reason = form.cleaned_data['reason']
            
            # --- Business Logic Validations ---
            
            # 1. Check Appointment Limit (Max 10 per doctor per day)
            day_appointment_count = Appointment.objects.filter(doctor=doctor, date=date).count()
            limit_reached = day_appointment_count >= 10

            # 2. Check if Doctor is Available
            # Handle both normal slots (start < end) and overnight slots (start > end).
            # For overnight slots (e.g. 21:00 - 05:00), valid times on the start date are >= 21:00.
            availability_exists = Availability.objects.filter(
                doctor=doctor,
                date=date,
                status='available'
            ).filter(
                # Normal Case: Start <= End. Time must be between Start and End.
                (Q(start_time__lte=F('end_time')) & Q(start_time__lte=time) & Q(end_time__gte=time)) |
                # Overnight Case: Start > End. Time must be >= Start (for the start date).
                (Q(start_time__gt=F('end_time')) & Q(start_time__lte=time))
            ).exists()

            # 3. Check for Collision (Double Booking)
            # Ensure no other "Scheduled" appointment exists for same doctor, date, and time.
            appointment_collision = Appointment.objects.filter(
                doctor=doctor,
                date=date,
                time=time,
                status='Scheduled' 
            ).exists()

            # 4. Check Date Range
            today = date.today()
            max_booking_date = today + timedelta(days=30)
            is_date_valid = today <= date <= max_booking_date

            if not limit_reached and availability_exists and not appointment_collision and is_date_valid:
                # Create the Appointment
                Appointment.objects.create(
                    patient=patient,
                    doctor=doctor,
                    date=date,
                    time=time,
                    reason=reason,
                    status='Scheduled'
                )
                
                # Send Email Notifications (Logic wrapped in try-except to not block booking on email fail)
                try:
                    # Email to Patient
                    if patient.email:
                        subject = f"Appointment Confirmation - {doctor.name}"
                        message = f"Dear {patient.name},\n\nYour appointment with Dr. {doctor.name} has been confirmed for {date} at {time}.\n\nReason: {reason}\n\nThank you."
                        send_mail(subject, message, settings.EMAIL_HOST_USER, [patient.email], fail_silently=True)
                    
                    # Email to Doctor
                    if doctor.email:
                        subject = f"New Appointment - {patient.name}"
                        message = f"Hello Dr. {doctor.name},\n\nYou have a new appointment scheduled.\n\nPatient: {patient.name}\nDate: {date}\nTime: {time}\nReason: {reason}\nContact: {patient.contact_number}\n\nPlease check your dashboard for details."
                        send_mail(subject, message, settings.EMAIL_HOST_USER, [doctor.email], fail_silently=True)
                except Exception as e:
                    print(f"Error sending email: {e}")

                messages.success(request, 'Appointment booked successfully!')
                return redirect('add_availability', doctor_id=doctor.id)
            else:
                # Handle Errors: Show popup with specific reason
                show_error_popup = True
                if limit_reached:
                     error_message = f"Doctor {doctor.name} has reached the daily limit of 10 appointments on {date}."
                elif not availability_exists:
                     error_message = f"Doctor {doctor.name} is not marked as available at {time.strftime('%I:%M %p')} on {date}."
                elif appointment_collision:
                     error_message = f"Doctor {doctor.name} already has an appointment at {time} on {date}."
                elif not is_date_valid:
                     error_message = f"Appointments can only be booked between {today} and {max_booking_date} (within 30 days)."
    else:
        # GET Request: Initialize empty form
        form = CombinedAppointmentForm()
        if doctor_search:
            form.fields['doctor'].queryset = Doctor.objects.filter(
                Q(name__icontains=doctor_search) | 
                Q(specialization__name__icontains=doctor_search)
            )

    return render(request, 'reception/book_appointment.html', {
        'form': form,
        'show_error_popup': show_error_popup,
        'error_message': error_message,
        'doctor_search': doctor_search
    })

# Add Availability View
# Manages creating singular or recurring availability slots.
def add_availability(request, doctor_id):
    doctor = get_object_or_404(Doctor, pk=doctor_id)
    
    # Two forms: One for single date, One for recurring (weekly)
    form = AvailabilityForm()
    weekly_form = WeeklyAvailabilityForm()

    if request.method == 'POST':
        # Check which button was clicked
        if 'save_recurring' in request.POST:
            weekly_form = WeeklyAvailabilityForm(request.POST)
            if weekly_form.is_valid():
                days = weekly_form.cleaned_data['days'] # e.g. ['0', '2'] for Mon, Wed
                start_time = weekly_form.cleaned_data['start_time']
                end_time = weekly_form.cleaned_data['end_time']
                status = weekly_form.cleaned_data['status']
                
                # Generate slots for the next 365 days (1 year)
                today = date.today()
                for i in range(365):
                    current_date = today + timedelta(days=i)
                    
                    # Check if the day matches the selected recurring days
                    # current_date.weekday() returns 0-6 (Mon-Sun)
                    if str(current_date.weekday()) in days:
                        # Prevent duplicate slots
                        if not Availability.objects.filter(doctor=doctor, date=current_date, start_time=start_time, end_time=end_time).exists():
                            Availability.objects.create(
                                doctor=doctor,
                                date=current_date,
                                start_time=start_time,
                                end_time=end_time,
                                status=status
                            )
                return redirect('add_availability', doctor_id=doctor.id)

        else:
            # Handle Single Date Form
            availability_id = request.POST.get('availability_id')
            if availability_id:
                 # Edit existing logic (if ID passed)
                availability = get_object_or_404(Availability, pk=availability_id, doctor=doctor)
                form = AvailabilityForm(request.POST, instance=availability)
            else:
                form = AvailabilityForm(request.POST)

            if form.is_valid():
                availability = form.save(commit=False)
                availability.doctor = doctor
                availability.save()
                return redirect('add_availability', doctor_id=doctor.id)
    
    # Fetch all events to display on the calendar
    availabilities = doctor.availabilities.all()
    events = []
    for avail in availabilities:
        # Format for FullCalendar
        if avail.status == 'unavailable':
             color = '#6c757d' # Gray
             title = 'Not Available'
        else:
            title = 'Available'
             # Red if booked? (Logic here checks is_booked flag, but actual booking relies on counts mostly now)
            color = '#dc3545' if avail.is_booked else '#198754'

        events.append({
            'id': avail.id,
            'title': title,
            'start': f"{avail.date}T{avail.start_time}",
            'end': f"{avail.date}T{avail.end_time}",
            'color': color,
            'display': 'block',
            'extendedProps': {
                'start_time': avail.start_time.strftime('%I:%M %p'),
                'end_time': avail.end_time.strftime('%I:%M %p'),
                'status': avail.status
            }
        })

    return render(request, 'reception/add_availability.html', {
        'form': form, 
        'weekly_form': weekly_form,
        'doctor': doctor,
        'events': events 
    })

# Update Appointment View
# Similar to book appointment, but updates an existing record.
def update_appointment(request, appointment_id):
    appointment = get_object_or_404(Appointment, pk=appointment_id)
    patient = appointment.patient
    show_error_popup = False
    error_message = ""

    if request.method == 'POST':
        form = CombinedAppointmentForm(request.POST)
        if form.is_valid():
            # Extract New Data
            p_name = form.cleaned_data['patient_name']
            p_contact = form.cleaned_data['patient_contact'] 
            p_email = form.cleaned_data['patient_email']
            
            doctor = form.cleaned_data['doctor']
            date = form.cleaned_data['date']
            time = form.cleaned_data['time']
            reason = form.cleaned_data['reason']

            # Validations
            # 1. Check Availability
            availability_exists = Availability.objects.filter(
                doctor=doctor, date=date, start_time__lte=time, end_time__gt=time, status='available'
            ).exists()
            
            # 2. Collision Check (Exclude the current appointment we are updating!)
            collision = Appointment.objects.filter(
                doctor=doctor, date=date, time=time, status='Scheduled'
            ).exclude(id=appointment.id).exists()
            
            # 3. Limit Check (Exclude current appointment if it's on the same day)
            count = Appointment.objects.filter(doctor=doctor, date=date).exclude(id=appointment.id).count()
            limit_reached = count >= 10

            if not limit_reached and availability_exists and not collision:
                # Update Patient Info
                patient.name = p_name
                patient.contact_number = p_contact
                patient.age = form.cleaned_data['patient_age']
                patient.gender = form.cleaned_data['patient_gender']
                patient.address = form.cleaned_data['patient_address']
                if p_email:
                    patient.email = p_email
                patient.save()

                # Update Appointment Info
                appointment.doctor = doctor
                appointment.date = date
                appointment.time = time
                appointment.reason = reason
                appointment.save()
                
                messages.success(request, 'Appointment updated successfully.')
                return redirect('dashboard')
            else:
                show_error_popup = True
                if limit_reached:
                    error_message = f"Daily limit reached for Dr. {doctor.name} on {date}."
                elif not availability_exists:
                    error_message = f"Doctor unavailable at {time}."
                elif collision:
                     error_message = f"Slot already booked for Dr. {doctor.name}."

    else:
        # Pre-fill form with existing data
        initial_data = {
            'patient_name': patient.name,
            'patient_age': patient.age,
            'patient_gender': patient.gender,
            'patient_contact': patient.contact_number,
            'patient_email': patient.email,
            'patient_address': patient.address,
            'doctor': appointment.doctor,
            'date': appointment.date,
            'time': appointment.time,
            'reason': appointment.reason,
        }
        form = CombinedAppointmentForm(initial=initial_data)

    doctor_search = "" # Placeholder for template logic
    return render(request, 'reception/book_appointment.html', {
        'form': form,
        'show_error_popup': show_error_popup,
        'error_message': error_message,
        'doctor_search': doctor_search,
        'is_update': True # Signals template to Change 'Book' to 'Update' button
    })

from django.http import JsonResponse

# Get Availability Data API
# Called by FullCalendar in book_appointment.html via AJAX.
def get_availability_data(request, doctor_id):
    doctor = get_object_or_404(Doctor, pk=doctor_id)
    today = date.today()
    
    events = []
    
    # Fetch both available and unavailable slots from today onwards.
    availabilities = Availability.objects.filter(doctor=doctor, date__gte=today)
    
    for avail in availabilities:
        # Calculate how many appointments are booked for this day.
        appointment_count = Appointment.objects.filter(doctor=doctor, date=avail.date).count()
        is_full = appointment_count >= 10
        
        # Determine Color and Title based on Status and Counts
        if avail.status == 'unavailable':
             title = "Not Available"
             color = "#6c757d" # Gray
             is_full = True # Treat as full so it's not clickable in frontend
        elif is_full:
            title = "Slot Full"
            color = "#dc3545" # Red
        else:
            title = f"Available ({10 - appointment_count} left)"
            color = "#198754" # Green
            
        events.append({
            'title': title,
            'start': f"{avail.date}T{avail.start_time}",
            'end': f"{avail.date}T{avail.end_time}",
            'color': color,
            'display': 'block',
            'extendedProps': {
                'start_time': avail.start_time.strftime('%I:%M %p'),
                'end_time': avail.end_time.strftime('%I:%M %p'),
                'is_full': is_full
            }
        })
        
    return JsonResponse(events, safe=False)
