from django.contrib import admin
from .models import (
    Employee, Location, ComputerStation, CctvCamera, 
    RegionOfInterest, ActivityLog, PresenceLog
)

# We use these to customize the admin view
class RegionOfInterestInline(admin.StackedInline):
    """Allows editing ROIs directly from the Camera's admin page."""
    model = RegionOfInterest
    extra = 1 # Show one extra blank form

class CctvCameraAdmin(admin.ModelAdmin):
    """Custom admin view for CctvCamera."""
    list_display = ('name', 'rtsp_url')
    inlines = [RegionOfInterestInline] # Add the ROI editor inline

class ComputerStationAdmin(admin.ModelAdmin):
    """Custom admin view for ComputerStation."""
    list_display = ('computer_id', 'location', 'assigned_employee')
    list_filter = ('location',)

class EmployeeAdmin(admin.ModelAdmin):
    """Custom admin view for Employee."""
    list_display = ('name', 'email', 'id')
    search_fields = ('name', 'email')

class LocationAdmin(admin.ModelAdmin):
    """Custom admin view for Location."""
    list_display = ('name', 'description', 'id')
    search_fields = ('name',)

class ActivityLogAdmin(admin.ModelAdmin):
    """Read-only view for browsing ActivityLogs."""
    list_display = ('computer_id', 'status', 'timestamp')
    list_filter = ('status', 'timestamp', 'computer_id')
    readonly_fields = ('computer_id', 'timestamp', 'status')
    search_fields = ('computer_id',)

class PresenceLogAdmin(admin.ModelAdmin):
    """Read-only view for browsing PresenceLogs."""
    list_display = ('location', 'employee', 'status', 'timestamp')
    list_filter = ('status', 'timestamp', 'location', 'employee')
    readonly_fields = ('location', 'employee', 'timestamp', 'status')
    search_fields = ('employee__name', 'location__name')

# Register your models with the admin site
admin.site.register(Employee, EmployeeAdmin)
admin.site.register(Location, LocationAdmin)
admin.site.register(ComputerStation, ComputerStationAdmin)
admin.site.register(CctvCamera, CctvCameraAdmin)
admin.site.register(ActivityLog, ActivityLogAdmin)
admin.site.register(PresenceLog, PresenceLogAdmin)

