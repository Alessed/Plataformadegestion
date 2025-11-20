from django.db import models
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.models import User
from teams.models import Team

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
    
# Project model to define the projects
class Project(models.Model):
    name = models.CharField(_('Name'), max_length=64)
    description = models.TextField(_('Description'), blank=True, null=True)
    created_at = models.DateTimeField(_('Created At'), auto_now_add=True)
    start_date = models.DateField(_('Start Date'), null=False)
    end_date = models.DateField(_('End Date'), blank=True, null=True)
    customer = models.CharField(_('Customer'), max_length=64, null=False)
    active = models.BooleanField(_('Active'), default=True)
    team = models.ForeignKey(Team, verbose_name=_('Team'), on_delete=models.CASCADE)
    status = models.ForeignKey(Status, verbose_name=_('Status'), on_delete=models.CASCADE)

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
    
    def clean(self):
        # Validating if start_date is before end_date
        if self.end_date and self.start_date > self.end_date:
            raise ValidationError({'start_date': _('Start date cannot be later than end date.')})
            
    

