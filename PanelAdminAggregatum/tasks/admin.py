from django.contrib import admin
from .models import Task, Status, Priority

# Register your models here.
class StatusAdmin(admin.ModelAdmin):
    ordering = ['id'] # Order by id
    list_display = ('id','status', 'category') # Show the fields in the list
    list_filter = ('category',) # Filter by category
    search_fields = ('status',) # Search by status
    list_per_page = 10 # Number of elements to show in the list


class PriorityAdmin(admin.ModelAdmin):
    ordering = ['id'] # Order by id
    list_display = ('id','priority') # Show the fields in the list
    search_fields = ('priority',) # Search by priority
    list_per_page = 10 # Number of elements to show in the list


class TaskAdmin(admin.ModelAdmin):
    ordering = ['id']  # Order by id
    list_display = ('id', 'title', 'start_date', 
                    'estimated_end_date', 'end_date', 
                    'priority', 'status', 'project', 'get_assigned_users')  # Show the fields in the list
    list_filter = ('priority', 'status', 'project')  # Filter by priority, status and project
    search_fields = ('title', 'description')  # Search by title and description
    list_per_page = 10  # Number of elements to show in the list
    readonly_fields = ('created_at', 'last_updated')  # Fields that are read-only in the form

    fieldsets = ( # Define the fields to show in the form
        ('Main Information', {
            'fields': ('title', 'description', 'priority', 'status', 'estimated_hours', 'real_hours'),
        }),
        ('Dates', {
            'fields': ('created_at', 'start_date', 'estimated_end_date', 'end_date', 'last_updated'),
            'classes': ('collapse',) 
        }),
        ('Assign', {
            'fields': ('project', 'assigned_to'),
        }),
        ('Documentation', {
            'fields': ('doc_link',),
        }),
    )

    def get_assigned_users(self, obj):
        return ", ".join([user.username for user in obj.assigned_to.all()])  # Show the assigned users in the list

    get_assigned_users.short_description = "Assigned To"

admin.site.register(Task, TaskAdmin)
admin.site.register(Priority, PriorityAdmin)
admin.site.register(Status, StatusAdmin)