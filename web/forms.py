from __future__ import annotations

from typing import Any, Iterable, cast

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    PasswordResetForm,
    SetPasswordForm,
)
from django.contrib.auth.models import AbstractBaseUser
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db.models import Q

User = get_user_model()


class RegisterStudentForm(forms.Form):
    first_name = forms.CharField(
        label="First name",
        max_length=150,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "First name"}
        ),
    )
    last_name = forms.CharField(
        label="Last name",
        max_length=150,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Last name"}
        ),
    )
    email = forms.EmailField(
        label="MUN Email",
        widget=forms.EmailInput(
            attrs={"class": "form-control", "placeholder": "name@mun.ca"}
        ),
    )
    password1 = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )
    password2 = forms.CharField(
        label="Confirm Password",
        strip=False,
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )
    agree_terms = forms.BooleanField(
        label="I agree to the terms and privacy policy",
        required=True,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )

    def clean_email(self) -> str:
        raw = cast(str, self.cleaned_data["email"])  # django-stubs: Any
        email = raw.lower().strip()
        if not email.endswith("@mun.ca"):
            raise forms.ValidationError(
                "Registration requires a valid @mun.ca email address."
            )
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean_first_name(self) -> str:
        raw = cast(str, self.cleaned_data.get("first_name", ""))
        name = raw.strip()
        if not name:
            raise forms.ValidationError("Please enter your first name.")
        return name

    def clean_last_name(self) -> str:
        raw = cast(str, self.cleaned_data.get("last_name", ""))
        name = raw.strip()
        if not name:
            raise forms.ValidationError("Please enter your last name.")
        return name

    def clean(self) -> dict[str, Any]:
        cleaned_opt = super().clean()
        cleaned: dict[str, Any] = cleaned_opt or {}
        pwd1 = cast(str | None, cleaned.get("password1"))
        pwd2 = cast(str | None, cleaned.get("password2"))
        if pwd1 and pwd2 and pwd1 != pwd2:
            self.add_error("password2", "Passwords do not match.")
        # Run Django's password validators
        if pwd1:
            try:
                validate_password(pwd1)
            except (
                ValidationError
            ) as exc:  # pragma: no cover - simple mapping to form errors
                self.add_error("password1", exc)
        return cleaned


class LoginForm(AuthenticationForm):
    """Authentication form that adds a clear message for inactive accounts
    and supports username or email input.
    """

    def confirm_login_allowed(self, user: AbstractBaseUser) -> None:
        # Keep Django's default check but customize the message
        if getattr(user, "is_active", None) is False:
            raise forms.ValidationError(
                "Your account is not active. Please verify your email via the link we sent.",
                code="inactive",
            )

    def clean(self) -> dict[str, Any]:
        try:
            return super().clean()
        except forms.ValidationError as err:
            # If credentials are wrong, check if the identifier matches an inactive user
            identifier = cast(str, self.data.get("username", ""))
            if identifier:
                user = User.objects.filter(
                    Q(username__iexact=identifier) | Q(email__iexact=identifier)
                ).first()
                if user is not None and not getattr(user, "is_active", True):
                    raise forms.ValidationError(
                        "Your account is not active. Please verify your email via the link we sent.",
                        code="inactive",
                    ) from None
            raise err


class ResendVerificationForm(forms.Form):
    email = forms.EmailField(
        label="MUN Email",
        widget=forms.EmailInput(
            attrs={"class": "form-control", "placeholder": "name@mun.ca"}
        ),
    )

    def clean_email(self) -> str:
        raw = cast(str, self.cleaned_data.get("email", ""))
        email = raw.lower().strip()
        if not email.endswith("@mun.ca"):
            raise forms.ValidationError(
                "Please enter your @mun.ca email address.", code="invalid_domain"
            )
        return email


class PasswordResetStudentForm(PasswordResetForm):
    """Password reset limited to active student users.

    Does not disclose account existence; filters to active student users.
    """

    def get_users(self, email: str) -> Iterable[AbstractBaseUser]:  # type: ignore[override]
        addr = email.lower().strip()
        return User.objects.filter(
            email__iexact=addr, is_active=True, role="student"
        ).iterator()


class StudentSetPasswordForm(SetPasswordForm):
    """SetPasswordForm with Bootstrap classes for consistent styling."""

    def __init__(self, *args: object, **kwargs: object) -> None:
        super().__init__(*args, **kwargs)
        for name in ("new_password1", "new_password2"):
            widget = self.fields[name].widget
            # Merge classes while preserving any existing classes
            existing = widget.attrs.get("class", "")
            widget.attrs["class"] = (existing + " form-control pe-5").strip()
            widget.attrs.setdefault("autocomplete", "new-password")


class StudentPasswordChangeForm(PasswordChangeForm):
    """PasswordChangeForm with Bootstrap classes to match the theme."""

    def __init__(self, *args: object, **kwargs: object) -> None:
        super().__init__(*args, **kwargs)
        mapping = {
            "old_password": {"autocomplete": "current-password"},
            "new_password1": {"autocomplete": "new-password"},
            "new_password2": {"autocomplete": "new-password"},
        }
        for name, extra in mapping.items():
            widget = self.fields[name].widget
            existing = widget.attrs.get("class", "")
            widget.attrs["class"] = (existing + " form-control pe-5").strip()
            for k, v in extra.items():
                widget.attrs.setdefault(k, v)
