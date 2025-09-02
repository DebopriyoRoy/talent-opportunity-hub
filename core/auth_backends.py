from __future__ import annotations

from typing import TYPE_CHECKING, Any

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q
from django.http import HttpRequest

if TYPE_CHECKING:
    from core.models import User as CoreUser


class EmailOrUsernameModelBackend(ModelBackend):
    """Authenticate with either username or email (case-insensitive)."""

    def authenticate(
        self,
        request: HttpRequest | None,
        username: str | None = None,
        password: str | None = None,
        **kwargs: Any,  # noqa: ANN401 - Django backend contract requires Any here
    ) -> "CoreUser | None":
        User = get_user_model()
        username = (username or kwargs.get(User.USERNAME_FIELD))
        # password comes from explicit arg signature to match ModelBackend
        # (it may also be present in kwargs when called by Django)
        if username is None or password is None:
            return None

        try:
            user = User.objects.get(
                Q(username__iexact=username) | Q(email__iexact=username)
            )
        except User.DoesNotExist:
            return None

        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None
