import uuid
from django.db import models

class Employee(models.Model):
    """
    Stores employee information and their biometric data for recognition.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    # Stores the face embedding as a comma-separated string or JSON string of numbers.
    # This is what 'deepface' will generate and compare against.
    face_embedding = models.TextField(blank=True, null=True, help_text="Face embedding vector")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class Location(models.Model):
    """
    Defines a physical, named location, like a desk or a meeting room.
    This is the central model that links everything.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, unique=True, help_text="e.g., 'Desk 101, West Wing'")
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.name

class ComputerStation(models.Model):
    """
    Links a specific computer (by its ID) to a physical Location.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # The unique ID from the client agent (e.g., "DESKTOP-007")
    computer_id = models.CharField(max_length=255, unique=True)
    location = models.OneToOneField(Location, on_delete=models.SET_NULL, null=True, blank=True)
    assigned_employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"{self.computer_id} @ {self.location.name if self.location else 'Unassigned'}"

class CctvCamera(models.Model):
    """
    Stores connection details for a single CCTV camera.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    rtsp_url = models.CharField(max_length=1024, help_text="RTSP stream URL for the camera")

    def __str__(self):
        return self.name

class RegionOfInterest(models.Model):
    """
    Defines a specific pixel box within a CctvCamera's feed and links it to a Location.
    This is how we know *where* a detected person is.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    camera = models.ForeignKey(CctvCamera, on_delete=models.CASCADE, related_name='rois')
    location = models.ForeignKey(Location, on_delete=models.CASCADE, related_name='rois')
    # Storing coordinates as 'x1,y1,x2,y2'
    coordinates = models.CharField(max_length=100, help_text="Pixel coordinates: 'x1,y1,x2,y2'")

    def __str__(self):
        return f"ROI for {self.location.name} on {self.camera.name}"

class ActivityLog(models.Model):
    """
    Stores all system interaction events (keyboard/mouse) from client agents.
    """
    class Status(models.TextChoices):
        ACTIVE = 'active', 'Active'
        IDLE = 'idle', 'Idle'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # We log against the computer_id, and find the location via the ComputerStation model
    computer_id = models.CharField(max_length=255, db_index=True)
    timestamp = models.DateTimeField(db_index=True)
    status = models.CharField(max_length=10, choices=Status.choices)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.computer_id} was {self.status} at {self.timestamp}"

class PresenceLog(models.Model):
    """
    Stores all presence detection events from the CCTV Processing Server.
    """
    class Status(models.TextChoices):
        PRESENT = 'present', 'Present'
        NO_PERSON = 'no_person', 'No Person'
        UNRECOGNIZED = 'unrecognized', 'Unrecognized'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    location = models.ForeignKey(Location, on_delete=models.CASCADE, db_index=True)
    # Can be null if status is NO_PERSON or UNRECOGNIZED
    employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True)
    timestamp = models.DateTimeField(db_index=True)
    status = models.CharField(max_length=20, choices=Status.choices)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.employee or self.status} at {self.location} at {self.timestamp}"
