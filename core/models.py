from __future__ import annotations

import uuid

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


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
    terms_accepted_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="UTC timestamp when Terms & Privacy were accepted.",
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


class EmailVerificationToken(models.Model):
    """One-time token for verifying a user's email address."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="email_tokens"
    )
    created_at = models.DateTimeField(default=timezone.now)
    used_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField()

    class Meta:
        indexes = [
            models.Index(fields=["user", "expires_at"]),
        ]

    def __str__(self) -> str:  # pragma: no cover - admin readability
        return f"EmailVerificationToken<{self.id}> for {self.user_id}"

    def mark_used(self) -> None:
        self.used_at = timezone.now()
        self.save(update_fields=["used_at"])

    @property
    def is_expired(self) -> bool:
        return timezone.now() >= self.expires_at
