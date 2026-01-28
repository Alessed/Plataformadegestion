from django.db import models
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.models import User
from projects.models import Project
from tasks.models import Status, Priority

# Create your models here.

# Ticket model to define the tickets
class Ticket(models.Model):
    title = models.CharField(_('Title'), max_length=64)
    description = models.TextField(_('Description'), null=False)
    created_at = models.DateTimeField(_('Created At'), auto_now_add=True)
    end_datetime = models.DateTimeField(_('End Date'), blank=True, null=True)
    last_updated = models.DateTimeField(_('Last Updated'), auto_now=True)

    TYPE_CHOICES = [
        ('feature', 'Feature'),
        ('bug', 'Bug/Issue'),
        ('support', 'Support Request'),
        ('access', 'Access Request')
    ]
    type_ticket = models.CharField(_('Type'), max_length=8, choices=TYPE_CHOICES, default='support')
    priority = models.ForeignKey(Priority, verbose_name=_('Priority'), on_delete=models.CASCADE)
    status = models.ForeignKey(Status, verbose_name=_('Status'), on_delete=models.CASCADE)
    project = models.ForeignKey(Project, verbose_name=_('Project'), on_delete=models.CASCADE)
    created_by = models.ForeignKey(User, verbose_name=_('Created By'), on_delete=models.CASCADE, related_name='created_tickets', default=None)
    assigned_to = models.ManyToManyField(User, verbose_name=_('Assigned To'), blank=True, related_name='assigned_tickets')


    doc_link = models.URLField(
        _('Documentation'),
        blank=True,
        null=True,
        help_text=_('Google Drive link for Document')
    )
    class Meta:
        verbose_name = 'Ticket'
        verbose_name_plural = 'Tickets'
        ordering = ['created_at']

    def __str__(self):
        return f'{self.title}'
