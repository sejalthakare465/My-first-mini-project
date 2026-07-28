from django.contrib import admin
from django.urls import path, include # Import 'include'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('appointments.urls' , namespace='appointments')), # This points to your app
]