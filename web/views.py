from __future__ import annotations

import logging
from datetime import timedelta
from urllib.parse import quote

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import (
    LoginView,
    LogoutView,
    PasswordChangeDoneView,
    PasswordChangeView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.core.mail import EmailMultiAlternatives
from django.core.signing import BadSignature, SignatureExpired, TimestampSigner
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from core.models import EmailVerificationToken
from utils.email_service import EmailService

from .forms import (
    LoginForm,
    PasswordResetStudentForm,
    RegisterStudentForm,
    ResendVerificationForm,
    StudentPasswordChangeForm,
)


@require_GET
def home(request: HttpRequest) -> HttpResponse:
    # If a user is already authenticated, send them to their appropriate dashboard
    if request.user.is_authenticated:
        role = getattr(request.user, "role", None)
        if getattr(request.user, "is_staff", False) or role == "admin":
            return redirect("admin:index")
        if role == "employer":
            return redirect("web:employer_dashboard")
        return redirect("web:student_dashboard")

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


@require_http_methods(["GET", "POST"])
def register_student(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        form = RegisterStudentForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"].lower().strip()
            username = _unique_username_from_email(email)

            user = User.objects.create(
                username=username,
                email=email,
                first_name=form.cleaned_data["first_name"].strip(),
                last_name=form.cleaned_data["last_name"].strip(),
                role="student",
                is_active=False,
                terms_accepted_at=timezone.now(),
            )
            user.set_password(form.cleaned_data["password1"])  # set hashed password
            user.save()
            logger.info(f"Created new student user: {username} ({email})")

            # Create a verification token valid for 24 hours
            token = EmailVerificationToken.objects.create(
                user=user,
                expires_at=timezone.now() + timedelta(hours=24),
            )
            # Generate a signed token for the URL (also enforce 24h max_age on verify)
            signer = TimestampSigner()
            signed_token = signer.sign(str(token.id))
            verification_url = request.build_absolute_uri(
                reverse("web:verify_email_signed", args=[signed_token])
            )
            logger.debug(f"Generated verification URL for {email}: {verification_url}")

            # Send verification email using EmailService
            email_sent = EmailService.send_verification_email(
                email=email,
                user=user,
                verification_url=verification_url,
            )

            if not email_sent:
                user.delete()
                form.add_error(
                    None,
                    "Failed to send verification email. Please try again or contact support.",
                )
                return render(request, "auth/register_student.html", {"form": form})

            # Redirect to a clean confirmation screen
            return redirect(f"{reverse('web:check_email')}?email={quote(email)}")
    else:
        form = RegisterStudentForm()

    return render(request, "auth/register_student.html", {"form": form})


def register_choice(request: HttpRequest) -> HttpResponse:
    # If already logged in, take users to their dashboard rather than showing registration
    if request.user.is_authenticated:
        role = getattr(request.user, "role", None)
        if getattr(request.user, "is_staff", False) or role == "admin":
            return redirect("admin:index")
        if role == "employer":
            return redirect("web:employer_dashboard")
        return redirect("web:student_dashboard")
    return render(request, "auth/register_choice.html")


def register_employer_placeholder(request: HttpRequest) -> HttpResponse:
    # Placeholder until employer registration flow is implemented
    return render(request, "auth/register_employer_placeholder.html")


def _activate_token_and_user(request: HttpRequest, token_id: str) -> HttpResponse:
    try:
        ev = EmailVerificationToken.objects.select_related("user").get(pk=token_id)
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


@require_GET
def verify_email(request: HttpRequest, token: str) -> HttpResponse:
    # Legacy UUID-based route for compatibility
    return _activate_token_and_user(request, token)


@require_GET
def verify_email_signed(request: HttpRequest, token: str) -> HttpResponse:
    signer = TimestampSigner()
    try:
        original = signer.unsign(token, max_age=24 * 3600)
    except SignatureExpired:
        messages.error(
            request, "This verification link has expired. Please resend a new one."
        )
        return redirect("login")
    except BadSignature:
        messages.error(request, "Invalid verification link.")
        return redirect("login")
    return _activate_token_and_user(request, original)


class RegisterLoginView(LoginView):
    template_name = "registration/login.html"
    authentication_form = LoginForm

    def get_success_url(self) -> str:
        user = self.request.user
        role = getattr(user, "role", None)
        if getattr(user, "is_staff", False) or role == "admin":
            return reverse("admin:index")
        if role == "employer":
            return reverse("web:employer_dashboard")
        return reverse("web:student_dashboard")


class RegisterLogoutView(LogoutView):
    http_method_names = ["post"]
    next_page = "login"

    def dispatch(
        self, request: HttpRequest, *args: object, **kwargs: object
    ) -> HttpResponse:
        messages.success(
            request, "You have been logged out. Please sign in to continue."
        )
        return super().dispatch(request, *args, **kwargs)


@require_http_methods(["GET", "POST"])
def resend_verification(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        form = ResendVerificationForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"].lower().strip()
            user = (
                User.objects.filter(email__iexact=email).only("id", "is_active").first()
            )
            if user and not user.is_active:
                # Rate limit: allow one resend every 5 minutes
                five_minutes_ago = timezone.now() - timedelta(minutes=5)
                recent = (
                    EmailVerificationToken.objects.filter(
                        user=user,
                        used_at__isnull=True,
                        created_at__gte=five_minutes_ago,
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
                signer = TimestampSigner()
                signed_token = signer.sign(str(token.id))
                verification_url = request.build_absolute_uri(
                    reverse("web:verify_email_signed", args=[signed_token])
                )
                # Resend verification email using EmailService
                email_sent = EmailService.resend_verification_email(
                    email=email,
                    user=user,
                    verification_url=verification_url,
                )

                if not email_sent:
                    messages.error(
                        request,
                        "We couldn't send the verification email. Please ensure MailHog is running and try again.",
                    )
                    return redirect("login")
            elif user and user.is_active:
                messages.info(
                    request, "Your account is already verified. You can log in now."
                )
                return redirect("login")

            messages.success(
                request,
                "If an inactive account exists for that email, a new verification link has been sent.",
            )
            return redirect("login")
    else:
        form = ResendVerificationForm()

    return render(request, "auth/resend_verification.html", {"form": form})


@require_GET
def check_email(request: HttpRequest) -> HttpResponse:
    email = request.GET.get("email")
    return render(request, "auth/check_email.html", {"email": email})


@require_GET
def terms(request: HttpRequest) -> HttpResponse:
    return render(request, "web/terms.html")


@require_GET
def privacy(request: HttpRequest) -> HttpResponse:
    return render(request, "web/privacy.html")


@require_GET
@login_required
@never_cache
def student_dashboard(request: HttpRequest) -> HttpResponse:
    role = getattr(request.user, "role", None)
    if getattr(request.user, "is_staff", False) or role == "admin":
        return redirect("admin:index")
    if role == "employer":
        return redirect("web:employer_dashboard")
    context = {
        "stats": [
            {"label": "Matches", "value": 0},
            {"label": "Applications", "value": 0},
            {"label": "Messages", "value": 0},
        ],
        "next_steps": [
            "Complete your profile",
            "Browse opportunities",
            "Set your preferences",
        ],
    }
    return render(request, "web/student_dashboard.html", context)


@login_required
@never_cache
def employer_dashboard(request: HttpRequest) -> HttpResponse:
    role = getattr(request.user, "role", None)
    if getattr(request.user, "is_staff", False) or role == "admin":
        return redirect("admin:index")
    if role == "student":
        return redirect("web:student_dashboard")
    context = {
        "stats": [
            {"label": "Open Postings", "value": 0},
            {"label": "Applicants", "value": 0},
            {"label": "Messages", "value": 0},
        ],
        "next_steps": [
            "Create your company profile",
            "Post your first opportunity",
            "Review applicants",
        ],
    }
    return render(request, "web/employer_dashboard.html", context)


class StudentPasswordResetView(PasswordResetView):
    template_name = "registration/password_reset_form.html"
    email_template_name = "registration/password_reset_email.txt"
    html_email_template_name = "web/emails/password_reset_email.html"
    subject_template_name = "registration/password_reset_subject.txt"
    success_url = reverse_lazy("web_password_reset_done")
    form_class = PasswordResetStudentForm


class StudentPasswordResetDoneView(PasswordResetDoneView):
    template_name = "registration/password_reset_done.html"


class StudentPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = "registration/password_reset_confirm.html"
    success_url = reverse_lazy("web_password_reset_complete")
    from .forms import StudentSetPasswordForm  # local import to avoid cycles

    form_class = StudentSetPasswordForm


class StudentPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = "registration/password_reset_complete.html"


class StudentPasswordChangeView(PasswordChangeView):
    template_name = "registration/password_change_form.html"
    success_url = reverse_lazy("web_password_change_done")
    form_class = StudentPasswordChangeForm

    def form_valid(self, form: StudentPasswordChangeForm) -> HttpResponse:
        response = super().form_valid(form)
        # Send confirmation email after successful password change
        if self.request.user.is_authenticated:
            user = self.request.user
            if user.email:
                subject = "Your Talent Opportunity Hub password was changed"
                html_body = render_to_string(
                    "web/emails/password_changed_email.html",
                    {"user": user},
                )
                msg = EmailMultiAlternatives(subject, html_body, to=[user.email])
                msg.attach_alternative(html_body, "text/html")
                msg.send(fail_silently=True)
        return response


class StudentPasswordChangeDoneView(PasswordChangeDoneView):
    template_name = "registration/password_change_done.html"
