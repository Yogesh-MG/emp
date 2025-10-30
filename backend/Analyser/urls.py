from django.urls import path
from . import views

# Convert async views as needed
gemini_report_view = views.GeminiReportAPIView.as_view()

urlpatterns = [
    # --- Data Ingestion Endpoints ---
    path('log/activity/', views.ActivityLogCreateAPIView.as_view(), name='log-activity'),
    path('log/presence/', views.PresenceLogCreateAPIView.as_view(), name='log-presence'),
    
    # --- Config Endpoints (for CCTV Server) ---
    path('config/employees/', views.EmployeeFaceListAPIView.as_view(), name='config-employees'),
    path('config/cameras/', views.CameraConfigListAPIView.as_view(), name='config-cameras'),
    
    # --- Analysis Endpoint (for React Frontend) ---
    path('reports/gemini/', gemini_report_view, name='report-gemini'),
]
