from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

# Create your models here.
class Team(models.Model):
    name = models.CharField(_('Name'),max_length=64)
    description = models.TextField(_('Description'),blank=True, null=True)

    # Apply the Member relationship only to internal users
    members = models.ManyToManyField(
        User,
        verbose_name=_('Members'),
        related_name='teams',
        limit_choices_to={'groups__name': 'Aggregatum Internal'},
        blank=True
    )

    class Meta:
        verbose_name = 'Team'
        verbose_name_plural = 'Teams'
        ordering = ['name']

    def __str__(self):
        return f'{self.name}'
    

    