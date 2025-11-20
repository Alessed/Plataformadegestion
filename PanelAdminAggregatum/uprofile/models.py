from django.contrib.auth.models import User
from django.db import models

# Create your models here.

# Profile model entend the User model to add the role field to identify internal or external users
class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    
    class Meta:
        verbose_name = 'Profile'
        verbose_name_plural = 'Profiles'
        ordering = ['user']
        
    def __str__(self):
        return f'{self.user.username}'
