from __future__ import annotations

from django.contrib.auth.models import AbstractUser
from django.db import models


class Role(models.TextChoices):
    STUDENT = "student", "Student"
    EMPLOYER = "employer", "Employer"
    ADMIN = "admin", "Admin"


class User(AbstractUser):
    """Project user model with a simple role field.

    Extends Django's AbstractUser to keep built-in auth features
    and admin compatibility while adding a role for authorization logic.
    """

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
        help_text="User role for application permissions.",
    )

    @property
    def is_student(self) -> bool:  # convenience helper
        return self.role == Role.STUDENT

    @property
    def is_employer(self) -> bool:  # convenience helper
        return self.role == Role.EMPLOYER

    @property
    def is_app_admin(self) -> bool:  # avoid clashing with is_staff/superuser
        return self.role == Role.ADMIN

    def __str__(self) -> str:  # pragma: no cover - trivial representation
        full = self.get_full_name()
        return full or self.username
