from django.urls import path
from calculator.views import process_calculation

urlpatterns = [
    path('process-calculation/', process_calculation),
]