from __future__ import annotations

import logging
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.views import LoginView
from django.core.mail import EmailMultiAlternatives
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from core.models import EmailVerificationToken

from .forms import LoginForm, RegisterStudentForm, ResendVerificationForm


def home(request: HttpRequest) -> HttpResponse:
    return render(request, "web/home.html")


User = get_user_model()
logger = logging.getLogger(__name__)


def _unique_username_from_email(email: str) -> str:
    base = email.split("@", 1)[0]
    candidate = base
    suffix = 1
    while User.objects.filter(username=candidate).exists():
        suffix += 1
        candidate = f"{base}{suffix}"
    return candidate


def register_student(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        form = RegisterStudentForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"].lower().strip()
            username = _unique_username_from_email(email)

            user = User.objects.create(
                username=username,
                email=email,
                role="student",
                is_active=False,
                terms_accepted_at=timezone.now(),
            )
            user.set_password(form.cleaned_data["password1"])  # set hashed password
            user.save()

            # Create a verification token valid for 24 hours
            token = EmailVerificationToken.objects.create(
                user=user,
                expires_at=timezone.now() + timedelta(hours=24),
            )
            verification_url = request.build_absolute_uri(
                reverse("web:verify_email", args=[str(token.id)])
            )

            # Send HTML email via MailHog (configured in settings for containers)
            subject = "Verify your Talent Opportunity Hub account"
            html_body = render_to_string(
                "web/emails/verification_email.html",
                {"user": user, "verification_url": verification_url},
            )
            msg = EmailMultiAlternatives(subject, html_body, to=[email])
            msg.attach_alternative(html_body, "text/html")
            msg.send(fail_silently=True)

            messages.success(
                request,
                "Registration received. Please check your email to verify your account.",
            )
            return redirect("login")
    else:
        form = RegisterStudentForm()

    return render(request, "auth/register_student.html", {"form": form})


def verify_email(request: HttpRequest, token: str) -> HttpResponse:
    try:
        ev = EmailVerificationToken.objects.select_related("user").get(pk=token)
    except EmailVerificationToken.DoesNotExist:
        messages.error(request, "Invalid or expired verification link.")
        return redirect("login")

    if ev.used_at or ev.is_expired:
        messages.error(request, "This verification link is no longer valid.")
        return redirect("login")

    user = ev.user
    user.is_active = True
    user.save(update_fields=["is_active"])
    ev.mark_used()

    messages.success(request, "Email verified. You can now log in.")
    return redirect("login")


class RegisterLoginView(LoginView):
    template_name = "registration/login.html"
    authentication_form = LoginForm


def resend_verification(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        form = ResendVerificationForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"].lower().strip()
            user = (
                User.objects.filter(email__iexact=email)
                .only("id", "is_active")
                .first()
            )
            if user and not user.is_active:
                # Rate limit: allow one resend every 5 minutes
                five_minutes_ago = timezone.now() - timedelta(minutes=5)
                recent = (
                    EmailVerificationToken.objects.filter(
                        user=user, used_at__isnull=True, created_at__gte=five_minutes_ago
                    )
                    .order_by("-created_at")
                    .first()
                )
                if recent:
                    messages.info(
                        request,
                        "If an inactive account exists, a verification email was sent recently. Please check your inbox or try again in a few minutes.",
                    )
                    return redirect("login")

                # Invalidate any previous unused tokens
                EmailVerificationToken.objects.filter(
                    user=user, used_at__isnull=True
                ).update(used_at=timezone.now())

                token = EmailVerificationToken.objects.create(
                    user=user,
                    expires_at=timezone.now() + timedelta(hours=24),
                )
                verification_url = request.build_absolute_uri(
                    reverse("web:verify_email", args=[str(token.id)])
                )
                subject = "Verify your Talent Opportunity Hub account"
                html_body = render_to_string(
                    "web/emails/verification_email.html",
                    {"user": user, "verification_url": verification_url},
                )
                msg = EmailMultiAlternatives(subject, html_body, to=[email])
                msg.attach_alternative(html_body, "text/html")
                try:
                    sent = msg.send(fail_silently=False)
                    logger.info("Resent verification email to %s (sent=%s)", email, sent)
                except Exception as exc:  # pragma: no cover - dev visibility only
                    logger.exception("Error sending verification email to %s: %s", email, exc)
                    messages.error(
                        request,
                        "We couldn't send the verification email. Please ensure MailHog is running and try again.",
                    )
                    return redirect("login")
            elif user and user.is_active:
                messages.info(request, "Your account is already verified. You can log in now.")
                return redirect("login")

            messages.success(
                request,
                "If an inactive account exists for that email, a new verification link has been sent.",
            )
            return redirect("login")
    else:
        form = ResendVerificationForm()

    return render(request, "auth/resend_verification.html", {"form": form})


def terms(request: HttpRequest) -> HttpResponse:
    return render(request, "web/terms.html")


def privacy(request: HttpRequest) -> HttpResponse:
    return render(request, "web/privacy.html")
