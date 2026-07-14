from django.db import models
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.models import User
from teams.models import Team
from decimal import Decimal
from datetime import timedelta

MESES_ES = {
    1: "ENERO",
    2: "FEBRERO",
    3: "MARZO",
    4: "ABRIL",
    5: "MAYO",
    6: "JUNIO",
    7: "JULIO",
    8: "AGOSTO",
    9: "SEPTIEMBRE",
    10: "OCTUBRE",
    11: "NOVIEMBRE",
    12: "DICIEMBRE",
}

# Create your models here.


# Status model to define the status of a project, task or ticket
class Status(models.Model):
    status = models.CharField(max_length=32)
    CATEGORY_CHOICES = [
        ('project', 'Project'),
        ('task', 'Task'),
        ('ticket', 'Ticket')
    ]
    category = models.CharField(max_length=8, choices=CATEGORY_CHOICES, default='task',)

    class Meta:
        verbose_name = 'Status'
        verbose_name_plural = 'Statuses'
        ordering = ['status']
        
    def __str__(self):
        return f'{self.status}'

class Customer(models.Model):

    CUSTOMER_TYPES = [
        ('MAIN', 'Cliente Principal'),
        ('SUB', 'Subcliente'),
    ]

    name = models.CharField(_('Name'), max_length=30, null=False)
    customer_type = models.CharField(
        _('Customer Type'), 
        max_length=4, 
        choices=CUSTOMER_TYPES, 
        default='MAIN'
    )

    # on_delete=models.SET_NULL para proteger a los subclientes si se borra el padre
    parent = models.ForeignKey(
        'self', 
        verbose_name=_('Main Customer'),
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='subclientes'
    )
    
    # Este es el campo numérico real en la base de datos
    code = models.IntegerField(
        unique=True, 
        null=True, 
        blank=True
    )


    def get_formatted_code(self):
        if self.code:
            return f"{self.code:03d}"  # 001, 002, 015...
        return "000" # Por si acaso un registro aún no tiene código

    def __str__(self):
        if self.parent:
            return f"{self.get_formatted_code()} - {self.name} (Sub de: {self.parent.name})"
        return f"{self.get_formatted_code()} - {self.name}"
    
    def display_name(self):
        return self.name
    
    @property #customer.label
    def label(self):
        return self.name


# Project model to define the projects
class Project(models.Model):
    PROJECT_CHOICES = [
        ('delivery', 'Delivery'),
        ('fulltime', 'Fulltime'),
    ]
    created_by = models.ForeignKey(
        User, 
        verbose_name=_('Created By'), 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='created_projects'
    )
    title = models.CharField(_('Project Title'), max_length=128, blank=True, null=True)
    name = models.CharField(_('Project ID (ISO)'), max_length=64,editable=False)
    description = models.TextField(_('Description'), blank=True, null=True)
    project_type = models.CharField(_('Project type'),max_length=24,choices=PROJECT_CHOICES, null=True, blank=True)
    # estimated_hours = models.DecimalField(
    #     _('Estimated Hours'),
    #     max_digits=8,
    #     decimal_places=2,
    #     null=True,
    #     blank=True,
    #     help_text=_('Estimated project duration in hours')
    # )
    estimated_hours = models.DurationField(
    _('Estimated Duration'),
    null=True,
    blank=True,
    help_text=_('Estimated project duration')
    )

    total_estimated_tasks = models.DurationField(
        _('Total Tasks Estimation'),
        default=timedelta(0),
        help_text=_('Current sum of all tasks estimated durations')
    )

    total_real_hours = models.DurationField(
        _('Total Real Duration'),
        default=timedelta(0),
        help_text=_('Current sum of all tasks real durations')
    )

    created_at = models.DateTimeField(_('Created At'), auto_now_add=True)
    start_date = models.DateField(_('Start Date'), null=False)
    end_date = models.DateField(_('End Date'), blank=True, null=True)
    customer = models.ForeignKey(
        Customer,
        related_name='projects',
        verbose_name=_('Customer'),
        on_delete=models.CASCADE
    )

    sub_customers = models.ManyToManyField(
        Customer,
        related_name='sub_projects',
        verbose_name=_('Sub customers'),
        blank=True
    )
    active = models.BooleanField(_('Active'), default=True)
    team = models.ForeignKey(Team, verbose_name=_('Team'), on_delete=models.CASCADE)
    status = models.ForeignKey(Status, verbose_name=_('Status'), on_delete=models.CASCADE)

    doc_link = models.URLField(
        _('Documentation'),
        blank=True,
        null=True,
        help_text=_('Google Drive link for Document')
    )
    # Apply the User relationship only to external users
    external_users = models.ManyToManyField(
        User,
        verbose_name=_('External Users'),
        related_name='projects',
        limit_choices_to={'groups__name': 'Other Companies'},
        blank=True
    )

    class Meta:
        verbose_name = 'Project'
        verbose_name_plural = 'Projects'
        ordering = ['name']

    def __str__(self):
        return f'{self.name}'
    
    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)

        if is_new and not self.name:
            if self.start_date:
                month_num = self.start_date.month
            else:
                month_num = self.created_at.month
            custom = self.customer
            month = MESES_ES.get(month_num, "UNK")
            month_str = f"{month_num:02d}"
            project_type_label = self.get_project_type_display()

            custom_name = self.customer.name

            # self.name = f"OTG-{self.id:03d}_{month}_{project_type_label.upper()} {custom_name.upper()}"
            self.name = f"OTG_{month_str}_{project_type_label.upper()} {custom_name.upper()}"
            super().save(update_fields=["name"])



    def clean(self):
        # Validating if start_date is before end_date
        if self.end_date and self.start_date > self.end_date:
            raise ValidationError({'start_date': _('Start date cannot be later than end date.')})
        
         # No permitir que el customer esté en sub_customers
        if self.customer and self.pk:
            if self.sub_customers.filter(id=self.customer.id).exists():
                raise ValidationError(
                    "Main customer cannot be included as a sub customer."
                )
            
    def estimated_hours_hms(self):
        if not self.estimated_hours:
            return "00:00:00"

        total_seconds = int(self.estimated_hours.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60

        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    
    def total_real_hms(self):
        """Devuelve el total real de tareas en formato HH:MM:SS"""
        return self._format_timedelta(self.total_real_hours)

    def total_estimated_tasks_hms(self):
        """Devuelve el total estimado de tareas en formato HH:MM:SS"""
        return self._format_timedelta(self.total_estimated_tasks)
    

    def _format_timedelta(self, td):
        """Función auxiliar para formatear cualquier objeto timedelta"""
        if not td:
            return "00:00:00"
        total_seconds = int(td.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"