from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from .models import Patient, Doctor, Appointment
from django.db.models import Q
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from datetime import datetime
from django.db.models import Value
from django.db.models.functions import Concat

# --- HOME PAGE ---
def home(request):
    doctors_list = Doctor.objects.all()

    # Search and Filter logic
    search_query = request.GET.get('search')
    dept_filter = request.GET.get('dept')

    if search_query:
        doctors_list = doctors_list.filter(name__icontains=search_query)

    if dept_filter:
        doctors_list = doctors_list.filter(specialization__icontains=dept_filter)

    return render(request, 'index.html', {
        'doctors': doctors_list,
        'search_query': search_query,
        'dept_filter': dept_filter
    })

# --- PATIENT REGISTRATION ---
def register_patient(request):
    if request.user.is_authenticated:
        return redirect('appointments:dashboard')

    if request.method == 'POST':
        u_name = request.POST.get('username')
        f_name = request.POST.get('fname')
        l_name = request.POST.get('lname')
        email = request.POST.get('email')
        passw = request.POST.get('pass')
        phone = request.POST.get('phone')
        dob = request.POST.get('dob')
        
        if User.objects.filter(username=u_name).exists():
            messages.error(request, "Username already taken!")
            return render(request, 'register.html')

        new_user = User.objects.create_user(
            username=u_name, email=email, password=passw,
            first_name=f_name, last_name=l_name
        )
        Patient.objects.create(user=new_user, phone=phone, date_of_birth=dob)
        
        messages.success(request, "Account created! You can now login.")
        return redirect('appointments:login')
        
    return render(request, 'register.html')

# --- LOGIN / LOGOUT ---
def login_user(request):
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect('appointments:doctor_dashboard')
        return redirect('appointments:dashboard')

    if request.method == 'POST':
        u_name = request.POST.get('username')
        passw = request.POST.get('password')
        user = authenticate(request, username=u_name, password=passw)
        
        if user is not None:
            login(request, user)
            if user.is_staff:
                return redirect('appointments:doctor_dashboard')
            return redirect('appointments:dashboard')
        else:
            messages.error(request, "Invalid username or password")
            
    return render(request, 'login.html')

def logout_view(request):
    logout(request)
    messages.info(request, "Logged out successfully.")
    return redirect('appointments:home')

# --- DASHBOARD (PATIENT) ---
@login_required(login_url='appointments:login')
def dashboard(request):
    if request.user.is_staff:
        return redirect('appointments:doctor_dashboard')

    try:
        patient_profile = Patient.objects.get(user=request.user)
        appointments = Appointment.objects.filter(patient=patient_profile).order_by('-date')
    except Patient.DoesNotExist:
        # Prevent crash if profile is missing; redirect to home or show error
        messages.error(request, "Profile not found.")
        return redirect('appointments:home')

    return render(request, 'dashboard.html', {'appointments': appointments})

# --- BOOKING (CRUD: CREATE) ---

@login_required(login_url='appointments:login')
def book_appointment(request):
    doctors = Doctor.objects.all()
    
    if request.method == 'POST':
        doc_id = request.POST.get('doctor')
        date = request.POST.get('date')
        time_str = request.POST.get('time') # This is "10:00 AM"
        desc = request.POST.get('symptoms')
        
        try:
            # This converts "10:00 AM" into a format Django understands
            converted_time = datetime.strptime(time_str, '%I:%M %p').time()
            
            patient_profile = Patient.objects.get(user=request.user)
            doctor_obj = Doctor.objects.get(id=doc_id)

            Appointment.objects.create(
                patient=patient_profile,
                doctor=doctor_obj,
                date=date,
                timeslot=converted_time, # Use the converted time here
                symptoms=desc
            )
            messages.success(request, "Appointment booked successfully!")
            return redirect('appointments:dashboard')
        except ValueError:
            messages.error(request, "Invalid time format selected.")
        except Exception as e:
            messages.error(request, f"Error: {str(e)}")
            
    return render(request, 'book_appointment.html', {'doctors': doctors})

# --- CRUD: UPDATE & DELETE ---
@login_required(login_url='appointments:login')
def update_appointment(request, pk):
    appointment = get_object_or_404(Appointment, id=pk, patient__user=request.user)
    doctors = Doctor.objects.all()
    
    if request.method == 'POST':
        try:
            appointment.doctor = Doctor.objects.get(id=request.POST.get('doctor'))
            appointment.date = request.POST.get('date')
            appointment.timeslot = request.POST.get('time')
            appointment.symptoms = request.POST.get('symptoms')
            appointment.save()
            
            messages.success(request, "Your appointment has been successfully updated!")
            return redirect('appointments:dashboard')
        except Doctor.DoesNotExist:
            messages.error(request, "Invalid Doctor selected.")
        
    return render(request, 'update_appointment.html', {'appt': appointment, 'doctors': doctors})

@login_required(login_url='appointments:login')
def delete_appointment(request, pk):
    appointment = get_object_or_404(Appointment, id=pk, patient__user=request.user)
    appointment.delete()
    messages.info(request, "Appointment has been removed.")
    return redirect('appointments:dashboard') 

# --- DOCTOR VIEWS ---
@staff_member_required(login_url='appointments:login')
def doctor_dashboard(request):
    # 1. Always start with an empty queryset to avoid UnboundLocalError
    appointments = Appointment.objects.none()
    
    # 2. Grab search data from the URL (The 'name' attributes from your HTML)
    search_val = request.GET.get('search', '').strip()
    date_val = request.GET.get('date_filter', '').strip()

    if request.user.is_staff:
        # Base filter for the logged-in doctor
        appointments = Appointment.objects.filter(doctor__name__icontains=request.user.first_name)

        # 3. Apply Name Search
        if search_val:
            appointments = appointments.annotate(
                full_name=Concat('patient__user__first_name', Value(' '), 'patient__user__last_name')
            ).filter(
                Q(full_name__icontains=search_val) |
                Q(patient__user__first_name__icontains=search_val) | 
                Q(patient__user__last_name__icontains=search_val)
            )

        # 4. Apply Date Filter
        if date_val:
            appointments = appointments.filter(date=date_val)

        # 5. Final sorting
        appointments = appointments.order_by('-date', '-timeslot')

    # 6. The Context MUST match your template variables exactly
    context = {
        'appointments': appointments,
        'search_query': search_val,  # This fixes the NameError
        'date_filter': date_val,    # This keeps the date in the box after refresh
    }
    
    return render(request, 'doctor_dashboard.html', context)

@staff_member_required(login_url='appointments:login')
def manage_status(request, pk, status):
    appointment = get_object_or_404(Appointment, id=pk)
    appointment.status = status
    appointment.save()

    if status == 'Confirmed':
        subject = 'Appointment Confirmed - MedSync'
        message = f"Hello {appointment.patient.user.first_name},\n\nYour appointment with Dr. {appointment.doctor.name} on {appointment.date} at {appointment.timeslot} has been CONFIRMED."
        email_from = settings.EMAIL_HOST_USER
        recipient_list = [appointment.patient.user.email]
        
        try:
            send_mail(subject, message, email_from, recipient_list)
            messages.success(request, f"Status updated to {status} and Patient notified via email!")
        except Exception:
            messages.warning(request, "Status updated, but email failed to send. Check SMTP settings.")

    return redirect('appointments:doctor_dashboard')

def update_status(request, appt_id, new_status):
    appt = Appointment.objects.get(id=appt_id)
    appt.status = new_status
    appt.save()

    # Send Email to Patient
    subject = f"Appointment {new_status}: MedSync Hospital"
    message = f"Hello {appt.patient.user.first_name},\n\nYour appointment with Dr. {appt.doctor.name} on {appt.date} at {appt.timeslot} has been {new_status}."
    email_from = settings.EMAIL_HOST_USER
    recipient_list = [appt.patient.user.email , request.user.email]

    try:
        send_mail(subject, message, email_from, recipient_list)
    except Exception as e:
        print(f"Email failed: {e}")

    return redirect('appointments:doctor_dashboard')

@staff_member_required(login_url='appointments:login')
def patient_history(request, patient_id):
    # Get the specific patient
    patient = get_object_or_404(Patient, id=patient_id)
    
    # Get ALL appointments for this patient across ALL doctors
    history = Appointment.objects.filter(patient=patient).order_by('-date', '-timeslot')
    
    return render(request, 'patient_history.html', {
        'patient': patient,
        'history': history
    })