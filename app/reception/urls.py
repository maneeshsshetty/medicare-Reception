from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('doctors/', views.doctor_list, name='doctor_list'),
    path('analytics/', views.count_analytics, name='count_analytics'),
    path('analytics/<int:doctor_id>/', views.doctor_analytics_detail, name='doctor_analytics_detail'),
    path('add_doctor/', views.add_doctor, name='add_doctor'),
    path('add_patient/', views.add_patient, name='add_patient'),
    path('book_appointment/', views.book_appointment, name='book_appointment'),
    path('add_availability/<int:doctor_id>/', views.add_availability, name='add_availability'),
    path('doctors/<int:doctor_id>/delete/', views.delete_doctor, name='delete_doctor'),
    path('appointments/<int:appointment_id>/delete/', views.delete_appointment, name='delete_appointment'),
    path('appointments/<int:appointment_id>/update/', views.update_appointment, name='update_appointment'),
    path('appointments/<int:appointment_id>/status/<str:status>/', views.update_appointment_status, name='update_appointment_status'),
    path('get_availability_data/<int:doctor_id>/', views.get_availability_data, name='get_availability_data'),
]
