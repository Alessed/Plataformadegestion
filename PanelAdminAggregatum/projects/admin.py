from django.contrib import admin
from .models import Project

# Register your models here.
class ProjectAdmin(admin.ModelAdmin):
    ordering = ['id']
    list_display = ('id', 'name', 'end_date',
                    'customer', 'active', 'team', 'status')
    list_filter = ('customer', 'team', 'status')
    search_fields = ('name', 'description')
    list_per_page = 10
    readonly_fields = ('start_date',)

    fieldsets = (
        ('Main Information', {
            'fields': ('name', 'description', 'customer', 'active', 'team', 'status', 'external_users'),
        }),
        ('Dates', {
            'fields': ('start_date', 'end_date'),
            'classes': ('collapse',)
        }),
    )

admin.site.register(Project, ProjectAdmin)