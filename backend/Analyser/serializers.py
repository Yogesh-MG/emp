from rest_framework import serializers
from .models import (
    Employee, Location, ComputerStation, CctvCamera, 
    RegionOfInterest, ActivityLog, PresenceLog
)

# --- Serializers for config (for CCTV server) ---

class EmployeeFaceSerializer(serializers.ModelSerializer):
    """
    Serializer to provide employee embeddings to the CCTV server.
    """
    class Meta:
        model = Employee
        fields = ['id', 'name', 'face_embedding']

class RegionOfInterestSerializer(serializers.ModelSerializer):
    """
    Nested serializer to show ROI details.
    """
    location_id = serializers.UUIDField(source='location.id')
    location_name = serializers.CharField(source='location.name')
    
    class Meta:
        model = RegionOfInterest
        fields = ['id', 'location_id', 'location_name', 'coordinates']

class CameraConfigSerializer(serializers.ModelSerializer):
    """
    Provides the full camera config (stream URL + all its ROIs) 
    to the CCTV server.
    """
    rois = RegionOfInterestSerializer(many=True, read_only=True)
    
    class Meta:
        model = CctvCamera
        fields = ['id', 'name', 'rtsp_url', 'rois']


# --- Serializers for data logging (for clients) ---

class ActivityLogSerializer(serializers.ModelSerializer):
    """
    For the PC Client Agent to POST its status.
    """
    class Meta:
        model = ActivityLog
        fields = ['computer_id', 'timestamp', 'status']

class PresenceLogSerializer(serializers.ModelSerializer):
    """
    For the CCTV Processing Server to POST its findings.
    """
    # We accept 'location_id' and 'employee_id' as writeable fields
    location_id = serializers.UUIDField(write_only=True, source='location')
    employee_id = serializers.UUIDField(write_only=True, source='employee', allow_null=True)
    
    class Meta:
        model = PresenceLog
        fields = ['location_id', 'employee_id', 'timestamp', 'status']
    
    def create(self, validated_data):
        # Handle the foreign key relationships
        validated_data['location'] = Location.objects.get(id=validated_data.pop('location'))
        
        employee_id = validated_data.pop('employee', None)
        if employee_id:
            validated_data['employee'] = Employee.objects.get(id=employee_id)
        else:
            validated_data['employee'] = None
            
        return PresenceLog.objects.create(**validated_data)
