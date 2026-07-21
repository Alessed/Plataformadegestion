from django.db import models
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.models import User
from projects.models import Project, Status
from django.db import transaction
from datetime import timedelta
# Create your models here.

# Priority model to define the priority of a task or ticket
class Priority(models.Model):

    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent')
    ]
    priority = models.CharField(max_length=8, choices=PRIORITY_CHOICES, unique=True)

    class Meta:
        verbose_name = 'Priority'
        verbose_name_plural = 'Priorities'
        ordering = ['priority']

    def __str__(self):
        return f'{self.priority}'

  
# Task model to define the tasks
class Task(models.Model):
    title = models.CharField(_('Title'), max_length=64)
    description = models.TextField(_('Description'), blank=True, null=True)
    adjustment_comments = models.TextField(_('Adjustment Comments'), blank=True, null=True)
    created_at = models.DateTimeField(_('Created At'), auto_now_add=True)
    start_date = models.DateTimeField(_('Start Date'), null=False)
    estimated_end_date = models.DateTimeField(_('Estimated End Date'), null=False)
    end_date = models.DateField(_('End Date'), blank=True, null=True)
    last_updated = models.DateTimeField(_('Last Updated'), auto_now=True)
    priority = models.ForeignKey(Priority, verbose_name=_('Priority'), on_delete=models.CASCADE)
    status = models.ForeignKey(Status, verbose_name=_('Status'), on_delete=models.CASCADE)
    project = models.ForeignKey(Project, verbose_name=_('Project'), on_delete=models.CASCADE)
    customer = models.ForeignKey('projects.Customer', verbose_name=_('Sub-Customer'), on_delete=models.SET_NULL, null=True,  blank=True)
    assigned_to = models.ManyToManyField(User, verbose_name=_('Assigned To'), blank=True)   
    estimated_hours = models.DurationField(_('Estimated Duration'),null=True,blank=True,help_text=_('Estimated task duration'))
    base_hours = models.DurationField(_('Base Duration'),default=timedelta(0),help_text=_('Initial manually entered duration'))
    real_hours = models.DurationField(_('Real Duration'),null=True,blank=True,help_text=_('Real task duration'))
    task_number = models.PositiveBigIntegerField(_('Task Number'), editable=False, null=True)
    doc_link = models.URLField(
        _('Documentation'),
        blank=True,
        null=True,
        help_text=_('Google Drive link for Document')
    )

    created_by = models.ForeignKey(
        User, 
        verbose_name=_('Created By'), 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='created_tasks'
    )
    class Meta:
        unique_together = ['project', 'task_number']
        verbose_name = 'Task'
        verbose_name_plural = 'Tasks'
        ordering = ['created_at']
    
    def save(self, *args, **kwargs):
        if self.task_number is None:
            # Usamos una transacción atómica para asegurar que el número sea correlativo
            with transaction.atomic():
                # Buscamos la tarea con el número más alto en este proyecto
                last_task = Task.objects.filter(project=self.project).order_by('-task_number').first()
                if last_task:
                    self.task_number = last_task.task_number + 1
                else:
                    self.task_number = 1
        super().save(*args, **kwargs)

    @property
    def identifier(self):
        """Devuelve el formato OT.MM.task_number.Cliente"""
        try:
            # 1. Obtener el mes (MM)
            # Usamos self.start_date. Si por alguna razón es nulo, usamos created_at
            fecha = self.start_date if self.start_date else self.created_at
            
            if fecha:
                # Si Django aún tiene el string del POST, intentamos convertirlo o manejarlo
                if isinstance(fecha, str):
                    # Caso raro: si llega como string 'YYYY-MM-DD...'
                    month_str = fecha.split('-')[1]
                else:
                    month_str = fecha.strftime('%m')
            else:
                month_str = "00"

            # 2. Obtener el nombre del cliente con seguridad
            if self.customer:
                name = self.customer.name
            elif self.project and self.project.customer:
                name = self.project.customer.name
            else:
                name = "Unknown"
            
            name = name.replace(" ", "")

            # 3. Número de tarea
            num = f"{self.task_number:02d}" if self.task_number else "00"

            return f"OT_{month_str}_{num}_{name}"
        except Exception:
            return f"OT_XX_{self.task_number}_Task"

    def __str__(self):
        return f'{self.identifier} - {self.title}'
    
    def clean(self):
        # Validating if start_date is before estimated_end_date
        if self.estimated_end_date and self.start_date > self.estimated_end_date:
            raise ValidationError({'start_date': _('Start date cannot be later than estimated end date.')})
        
        # Validating if start_date is before end_date
        if self.end_date and self.start_date > self.end_date:
            raise ValidationError({'start_date': _('Start date cannot be later than end date.')})
        
        # Validating if estimated_end_date is before end_date
        if self.end_date and self.estimated_end_date > self.end_date:
            raise ValidationError({'estimated_end_date': _('Estimated end date cannot be later than end date.')})
    
    def estimated_hours_hms(self):
        if not self.estimated_hours:
            return "00:00:00"

        total_seconds = int(self.estimated_hours.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60

        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"



class TaskExecution(models.Model):
    task = models.ForeignKey(
        Task,
        related_name='executions',
        on_delete=models.CASCADE
    )

    start_date = models.DateTimeField(_('Start Date'))
    end_date = models.DateTimeField(_('End Date'), blank=True, null=True)

    description = models.TextField(_('Work Description'), blank=True)
    performed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='task_executions'
    )

    status = models.ForeignKey(Status, on_delete=models.CASCADE)
    reopened = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-start_date']

    def __str__(self):
        return f'{self.task.title} - {self.start_date.date()}'


class SubTask(models.Model):
    # Cambiamos 'on_connection' por 'on_delete'
    parent_task = models.ForeignKey(
        'Task', 
        on_delete=models.CASCADE, 
        related_name='subtasks'
    )
    title = models.CharField(max_length=200)
    description = models.CharField(max_length=300)
    real_hours = models.DurationField(default=timedelta(0))
    is_completed = models.BooleanField(default=False)

    @property
    def hours_display(self):
        """Muestra la duración de forma amigable"""
        total_seconds = int(self.real_hours.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        return f"{hours}h {minutes}m"

    def __str__(self):
        return self.title
