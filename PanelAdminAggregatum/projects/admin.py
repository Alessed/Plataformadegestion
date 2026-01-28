from django.contrib import admin
from .models import Project, Customer

# Register your models here.
class ProjectAdmin(admin.ModelAdmin):
    ordering = ['id']
    list_display = ('id', 'name', 'end_date',
                    'customer', 'active', 'team', 'status')
    list_filter = ('customer', 'team', 'status')
    search_fields = ('name', 'description')
    list_per_page = 15
    readonly_fields = ('name',)
    filter_horizontal = ('sub_customers',)
    fieldsets = (
        ('Main Information', {
            'fields': ('name', 'description','project_type', 'customer','sub_customers','estimated_hours', 'active', 'team', 'status', 'external_users'),
        }),
        ('Dates', {
            'fields': ('start_date', 'end_date'),
            'classes': ('collapse',)
        }),
        ('Documentation', {
            'fields': ('doc_link',),
        }),
    )

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('formatted_id', 'name')
    search_fields = ('name',)
    ordering = ('id',)

    def formatted_id(self, obj):
        return f"{obj.id:03d}"
    formatted_id.short_description = "Code"


admin.site.register(Project, ProjectAdmin)