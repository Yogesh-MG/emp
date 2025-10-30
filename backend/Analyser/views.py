import json
import os
from datetime import datetime, time
from django.utils import timezone
from rest_framework import generics, views
from rest_framework.response import Response
from rest_framework import status
from .models import Employee, CctvCamera, ActivityLog, PresenceLog, ComputerStation
from .serializers import (
    EmployeeFaceSerializer, CameraConfigSerializer, 
    ActivityLogSerializer, PresenceLogSerializer
)

# --- API Views for Data Ingestion ---

class ActivityLogCreateAPIView(generics.CreateAPIView):
    """
    Endpoint for the PC Client Agent to POST activity logs.
    e.g., POST {"computer_id": "DESKTOP-007", "timestamp": "...", "status": "idle"}
    """
    queryset = ActivityLog.objects.all()
    serializer_class = ActivityLogSerializer

class PresenceLogCreateAPIView(generics.CreateAPIView):
    """
    Endpoint for the CCTV Processing Server to POST presence logs.
    e.g., POST {"location_id": "...", "employee_id": "...", "timestamp": "...", "status": "present"}
    """
    queryset = PresenceLog.objects.all()
    serializer_class = PresenceLogSerializer

# --- API Views for Configuration (for CCTV Server) ---

class EmployeeFaceListAPIView(generics.ListAPIView):
    """
    Endpoint for the CCTV server to GET all known employee face embeddings.
    """
    queryset = Employee.objects.exclude(face_embedding__isnull=True).exclude(face_embedding__exact='')
    serializer_class = EmployeeFaceSerializer

class CameraConfigListAPIView(generics.ListAPIView):
    """
    Endpoint for the CCTV server to GET all camera stream URLs and their
    associated Regions of Interest (ROIs).
    """
    queryset = CctvCamera.objects.prefetch_related('rois', 'rois__location').all()
    serializer_class = CameraConfigSerializer

# --- API View for Analysis (for React Frontend) ---

class GeminiReportAPIView(views.APIView):
    """
    Endpoint for the React frontend to request an analysis.
    This view will gather data, format a prompt, and call the Gemini API.
    
    Example GET request: /api/reports/gemini/?employee_id=...&date=2025-10-30
    """
    
    # In a real app, you would use a proper exponential backoff retry mechanism
    async def call_gemini_api(self, system_prompt, user_prompt):
        """
        Asynchronously calls the Gemini API.
        """
        try:
            api_key = "" # Leave empty
            api_url = f"https://generativelace.googleapis.com/v1beta/models/gemini-2.5-flash-preview-09-2025:generateContent?key={api_key}"
            
            payload = {
                "contents": [{"parts": [{"text": user_prompt}]}],
                "systemInstruction": {
                    "parts": [{"text": system_prompt}]
                }
            }
            
            headers = {'Content-Type': 'application/json'}
            
            # Using fetch in a production Django app is not standard.
            # This is a placeholder. In a real Django async view, you'd use
            # an HTTP client library like 'httpx'.
            # Since this is a simple example, we'll just mock the response.
            
            # --- MOCKED RESPONSE ---
            print("--- SIMULATING GEMINI API CALL ---")
            print(f"SYSTEM PROMPT: {system_prompt}")
            print(f"USER PROMPT: {user_prompt[:500]}...") # Print first 500 chars
            
            # This is where the real API call would be
            # response = await httpx.post(api_url, json=payload, headers=headers, timeout=30.0)
            # response.raise_for_status()
            # result = response.json()
            # text = result.candidates[0].content.parts[0].text
            
            # Mocked text for demonstration
            text = f"""
Based on the correlated logs, here is the analysis:
- **Total Idle Events:** 12
- **Idle While Present:** 8 events (e.g., reading, on a call).
- **Idle While Away:** 4 events (e.g., away from desk, on break).
- **Unusual Pattern:** A 2-minute 'active' period was logged while no person was detected at the desk, which may indicate remote access or an error.
"""
            return text, "mock" # Return text and "mock" status
            # --- END MOCKED RESPONSE ---

        except Exception as e:
            print(f"Error calling Gemini API: {e}")
            return f"Error analyzing data: {e}", "error"

    async def get(self, request, *args, **kwargs):
        """
        Handles the GET request from the React frontend.
        """
        employee_id = request.query_params.get('employee_id')
        date_str = request.query_params.get('date') # Expects 'YYYY-MM-DD'

        if not employee_id or not date_str:
            return Response(
                {"error": "employee_id and date (YYYY-MM-DD) are required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            start_datetime = timezone.make_aware(datetime.combine(target_date, time.min))
            end_datetime = timezone.make_aware(datetime.combine(target_date, time.max))

            # 1. Find the employee and their computer/location
            employee = await Employee.objects.aget(id=employee_id)
            station = await ComputerStation.objects.select_related('location').aget(assigned_employee=employee)
            
            if not station or not station.location:
                return Response(
                    {"error": "Employee has no assigned computer station or location."},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            location = station.location
            computer_id = station.computer_id

            # 2. Get all logs for that day, computer, and location
            activity_logs = ActivityLog.objects.filter(
                computer_id=computer_id,
                timestamp__range=(start_datetime, end_datetime)
            ).order_by('timestamp')

            presence_logs = PresenceLog.objects.filter(
                location=location,
                timestamp__range=(start_datetime, end_datetime)
            ).order_by('timestamp')

            # 3. Format the data for the prompt (asynchronously)
            activity_data = "\n".join([f"{log.timestamp.isoformat()} - system: {log.status}" async for log in activity_logs])
            presence_data = "\n".join([f"{log.timestamp.isoformat()} - presence: {log.status} (Employee: {log.employee.name if log.employee else 'N/A'})" async for log in presence_logs])

            if not activity_data and not presence_data:
                 return Response(
                    {"analysis": "No activity or presence data found for this employee on this date.", "source": "db"},
                    status=status.HTTP_200_OK
                )

            # 4. Create prompts and call Gemini
            system_prompt = (
                "You are an AI assistant analyzing employee activity. "
                "You will receive two sets of logs: system interaction (keyboard/mouse) and CCTV presence. "
                "Your task is to correlate these logs and provide a concise, bulleted summary. "
                "Specifically, identify the total number of 'idle' events and differentiate between 'idle' events that occurred while the employee was 'present' (e.g., reading, on call) "
                "and 'idle' events that occurred while the employee was 'no_person' (e.g., on break)."
            )
            
            user_prompt = f"""
Here is the data for employee '{employee.name}' at location '{location.name}' on {date_str}.

**System Activity Logs (from computer '{computer_id}'):**
{activity_data if activity_data else "No system activity logged."}

**CCTV Presence Logs (from location '{location.name}'):**
{presence_data if presence_data else "No presence data logged."}

Please provide your analysis.
"""

            # 5. Get response from Gemini
            analysis_text, source = await self.call_gemini_api(system_prompt, user_prompt)
            
            return Response(
                {"analysis": analysis_text, "source": source},
                status=status.HTTP_200_OK
            )

        except Employee.DoesNotExist:
            return Response({"error": "Employee not found."}, status=status.HTTP_404_NOT_FOUND)
        except ComputerStation.DoesNotExist:
            return Response({"error": "Computer station not found for this employee."}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"error": f"An error occurred: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
