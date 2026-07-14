from django.contrib import admin
from .models import Project, Customer

# Register your models here.
class ProjectAdmin(admin.ModelAdmin):
    ordering = ['id']
    # Añadimos los nuevos totales a la lista principal
    list_display = ('id', 'name', 'customer', 'total_estimated_tasks', 'total_real_hours', 'active', 'status')
    list_filter = ('customer', 'team', 'status')
    search_fields = ('name', 'description')
    list_per_page = 15
    
    # Marcamos los totales como solo lectura para proteger la integridad de las Signals
    readonly_fields = ('name', 'total_estimated_tasks', 'total_real_hours')
    filter_horizontal = ('sub_customers',)

    fieldsets = (
        ('Main Information', {
            'fields': ('name', 'description', 'project_type', 'customer', 'sub_customers', 'estimated_hours', 'active', 'team', 'status', 'external_users', 'created_by'),
        }),
        # Nueva sección para ver los tiempos sumados por las señales
        ('Time Metrics', {
            'fields': ('total_estimated_tasks', 'total_real_hours'),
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