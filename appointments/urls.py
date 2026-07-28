from django.urls import path
from . import views # This imports the views.py from the SAME folder

app_name = 'appointments'
urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register_patient, name='register_patient'),
    path('login/', views.login_user, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('book/', views.book_appointment, name='book_appointment'),
    path('update/<int:pk>/', views.update_appointment, name='update_appt'),
    path('delete/<int:pk>/', views.delete_appointment, name='delete_appt'),
    path('doctor/dashboard/', views.doctor_dashboard, name='doctor_dashboard'),
    path('status/<int:pk>/<str:status>/', views.manage_status, name='status'),
    path('patient/<int:patient_id>/history/', views.patient_history, name='patient_history'),
]