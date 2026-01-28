from django.contrib import admin
from .models import Ticket

# Register your models here.
class TicketAdmin(admin.ModelAdmin):
    ordering = ['id']  # Order by id
    list_display = ('id', 'title', 'created_by', 
                    'end_datetime', 'type_ticket', 'priority',
                    'status', 'project', 'get_assigned_users')  # Show the fields in the list
    list_filter = ('type_ticket', 'priority', 'status', 'project', 'created_by')  # Filter by type_ticket, priority, status and project
    search_fields = ('title', 'description')  # Search by title and description
    list_per_page = 10  # Number of elements to show in the list
    readonly_fields = ('created_at', 'last_updated')  # Fields that are read-only in the form
    
    fieldsets = (   # Define the fields to show in the form 
        ('Main Information', {
            'fields': ('title', 'description', 'type_ticket', 'priority', 'status', 'created_by'),
        }),
        ('Dates', {
            'fields': ('created_at', 'end_datetime', 'last_updated'),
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
        return ", ".join([user.username for user in obj.assigned_to.all()])
    
    get_assigned_users.short_description = 'Assigned Users'
    
admin.site.register(Ticket, TicketAdmin)
