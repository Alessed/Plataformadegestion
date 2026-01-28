from django.db import models
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.models import User
from projects.models import Project, Status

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
    created_at = models.DateTimeField(_('Created At'), auto_now_add=True)
    start_date = models.DateField(_('Start Date'), null=False)
    estimated_end_date = models.DateField(_('Estimated End Date'), null=False)
    end_date = models.DateField(_('End Date'), blank=True, null=True)
    last_updated = models.DateTimeField(_('Last Updated'), auto_now=True)
    priority = models.ForeignKey(Priority, verbose_name=_('Priority'), on_delete=models.CASCADE)
    status = models.ForeignKey(Status, verbose_name=_('Status'), on_delete=models.CASCADE)
    project = models.ForeignKey(Project, verbose_name=_('Project'), on_delete=models.CASCADE)
    assigned_to = models.ManyToManyField(User, verbose_name=_('Assigned To'), blank=True)
    estimated_hours = models.DurationField(_('Estimated Duration'),null=True,blank=True,help_text=_('Estimated task duration'))
    real_hours = models.DurationField(_('Real Duration'),null=True,blank=True,help_text=_('Real task duration'))

    doc_link = models.URLField(
        _('Documentation'),
        blank=True,
        null=True,
        help_text=_('Google Drive link for Document')
    )

    class Meta:
        verbose_name = 'Task'
        verbose_name_plural = 'Tasks'
        ordering = ['created_at']

    def __str__(self):
        return f'{self.title}'
    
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
