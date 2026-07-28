from django.contrib import admin
from .models import Patient, Doctor, Appointment

# This makes the Doctor list look professional with columns
class DoctorAdmin(admin.ModelAdmin):
    list_display = ('name', 'specialization')
    search_fields = ('name', 'specialization')

# This makes Appointments easy to manage for hospital staff
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('patient', 'doctor', 'date', 'timeslot', 'status')
    list_filter = ('status', 'date', 'doctor')
    search_fields = ('patient__user__username', 'doctor__name')

# Registering the models
admin.site.register(Patient)
admin.site.register(Doctor, DoctorAdmin)
admin.site.register(Appointment, AppointmentAdmin)

admin.site.site_header = "MedSync Hospital Administration"
admin.site.site_title = "MedSync Admin Portal"
admin.site.index_title = "Welcome to the MedSync Hospital Management System"