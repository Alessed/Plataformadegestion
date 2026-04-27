from django.db import models, transaction
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.models import User
from projects.models import Project
from tasks.models import Status, Priority

# Create your models here.

# Ticket model to define the tickets
class Ticket(models.Model):
    title = models.CharField(_('Title'), max_length=64)
    ticket_number = models.PositiveIntegerField(_('Ticket Number'), editable=False, null=False, blank=True)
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
        ordering = ['project', 'ticket_number'] #Este campo ordena predeterminadamente
    
    def save(self, *args, **kwargs):
        if self.ticket_number is None:
            with transaction.atomic():
                # Buscamos el último ticket_number asignado a este proyecto específico
                last_ticket = Ticket.objects.filter(project=self.project).order_by('-ticket_number').first()

                if last_ticket:
                    self.ticket_number = last_ticket.ticket_number + 1
                else:
                    self.ticket_number = 1
        super().save(*args, **kwargs)
    def __str__(self):
        return f'{self.title}'
