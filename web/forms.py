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

from core.models import (
    Achievement,
    Project,
    Skill,
    StudentProfile,
    StudentSkill,
    WorkExperience,
)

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


# Student Profile Forms


class StudentProfileForm(forms.ModelForm):
    """Form for editing student profile information."""

    class Meta:
        model = StudentProfile
        fields = [
            "student_id",
            "academic_level",
            "department",
            "graduation_year",
            "gpa",
            "credits_completed",
            "major",
            "minor",
            "date_of_birth",
            "phone_number",
            "address",
            "bio",
            "interests",
            "linkedin_url",
            "github_url",
            "portfolio_url",
        ]
        widgets = {
            "student_id": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "e.g., 2024123456"}
            ),
            "academic_level": forms.Select(attrs={"class": "form-select"}),
            "department": forms.Select(attrs={"class": "form-select"}),
            "graduation_year": forms.NumberInput(
                attrs={"class": "form-control", "min": "2020", "max": "2035"}
            ),
            "gpa": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01", "min": "0", "max": "4"}
            ),
            "credits_completed": forms.NumberInput(
                attrs={"class": "form-control", "min": "0"}
            ),
            "major": forms.TextInput(attrs={"class": "form-control"}),
            "minor": forms.TextInput(attrs={"class": "form-control"}),
            "date_of_birth": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "phone_number": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "+1 709 555 1234"}
            ),
            "address": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "bio": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": "Brief professional summary...",
                }
            ),
            "interests": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Your interests and hobbies...",
                }
            ),
            "linkedin_url": forms.URLInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "https://linkedin.com/in/username",
                }
            ),
            "github_url": forms.URLInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "https://github.com/username",
                }
            ),
            "portfolio_url": forms.URLInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "https://your-portfolio.com",
                }
            ),
        }


class StudentSkillForm(forms.ModelForm):
    """Form for adding/editing student skills."""

    class Meta:
        model = StudentSkill
        fields = [
            "skill",
            "proficiency_level",
            "years_of_experience",
            "certification",
            "certification_date",
            "notes",
        ]
        widgets = {
            "skill": forms.Select(attrs={"class": "form-select"}),
            "proficiency_level": forms.Select(attrs={"class": "form-select"}),
            "years_of_experience": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.1", "min": "0"}
            ),
            "certification": forms.TextInput(attrs={"class": "form-control"}),
            "certification_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }


class ProjectForm(forms.ModelForm):
    """Form for adding/editing student projects."""

    class Meta:
        model = Project
        fields = [
            "title",
            "description",
            "technologies_used",
            "project_url",
            "github_url",
            "start_date",
            "end_date",
            "is_ongoing",
            "team_size",
            "role_in_project",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "technologies_used": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Python, Django, React, etc.",
                }
            ),
            "project_url": forms.URLInput(attrs={"class": "form-control"}),
            "github_url": forms.URLInput(attrs={"class": "form-control"}),
            "start_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "end_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "is_ongoing": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "team_size": forms.NumberInput(attrs={"class": "form-control", "min": "1"}),
            "role_in_project": forms.TextInput(attrs={"class": "form-control"}),
        }


class WorkExperienceForm(forms.ModelForm):
    """Form for adding/editing work experience."""

    class Meta:
        model = WorkExperience
        fields = [
            "organization",
            "position",
            "start_date",
            "end_date",
            "is_current",
            "description",
        ]
        widgets = {
            "organization": forms.TextInput(attrs={"class": "form-control"}),
            "position": forms.TextInput(attrs={"class": "form-control"}),
            "start_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "end_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "is_current": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
        }


class AchievementForm(forms.ModelForm):
    """Form for adding/editing achievements."""

    class Meta:
        model = Achievement
        fields = [
            "title",
            "description",
            "achievement_type",
            "date_achieved",
            "issuing_organization",
            "certificate_url",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "achievement_type": forms.Select(attrs={"class": "form-select"}),
            "date_achieved": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "issuing_organization": forms.TextInput(attrs={"class": "form-control"}),
            "certificate_url": forms.URLInput(attrs={"class": "form-control"}),
        }


class StudentSearchForm(forms.Form):
    """Form for searching and filtering students."""

    search = forms.CharField(
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Search by name, email, or student ID...",
            }
        ),
    )

    department = forms.ChoiceField(
        required=False,
        choices=[("", "All Departments")] + StudentProfile.DEPARTMENT_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    academic_level = forms.ChoiceField(
        required=False,
        choices=[("", "All Levels")] + StudentProfile.ACADEMIC_LEVEL_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    skill_category = forms.ChoiceField(
        required=False,
        choices=[("", "All Skills")] + Skill.SKILL_CATEGORY_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )


class SkillCreationForm(forms.ModelForm):
    """Form for creating new skills (admin use)."""

    class Meta:
        model = Skill
        fields = ["name", "category", "description"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }
