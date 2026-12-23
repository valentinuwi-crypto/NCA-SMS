from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Roles(models.TextChoices):
        ADMIN = 'ADMIN', 'Admin'
        TEACHER = 'TEACHER', 'Teacher'

    role = models.CharField(max_length=20, choices=Roles.choices, default=Roles.TEACHER)

    def is_admin_role(self):
        return self.role == self.Roles.ADMIN or self.is_superuser

    def is_teacher_role(self):
        return self.role == self.Roles.TEACHER

    @property
    def role_label(self):
        return self.get_role_display()
