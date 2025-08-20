import logging
from typing import cast
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.db import transaction
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods
from django.conf import settings
from django.core.exceptions import ValidationError

from .models import (
    User,
    EmailValidationToken,
    PasswordResetToken,
    StudentProfile,
    EmployerProfile,
)

logger = logging.getLogger(__name__)


class AuthError(Exception):
    """Custom exception for authentication errors"""

    pass


def sanitize_input(data: str) -> str:
    """Basic input sanitization"""
    if not isinstance(data, str):
        return ""
    return data.strip()


def validate_required_fields(data: dict, required_fields: list) -> None:
    """Validate that required fields are present and not empty"""
    for field in required_fields:
        if not data.get(field) or not data[field].strip():
            raise AuthError(f"{field.replace('_', ' ').title()} is required.")


def register(request: HttpRequest) -> HttpResponse:
    """Main registration page - can be customized per project"""
    return render(request, "accounts/register.html")


@require_http_methods(["POST"])
def create_account(request: HttpRequest) -> JsonResponse:
    """Create user account with email verification"""
    try:
        # Get and sanitize form data
        email = sanitize_input(request.POST.get("email", "")).lower()
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")
        first_name = sanitize_input(request.POST.get("first_name", ""))
        last_name = sanitize_input(request.POST.get("last_name", ""))
        user_type = sanitize_input(request.POST.get("user_type", "student"))

        # Validate required fields
        form_data = {
            "email": email,
            "password": password,
            "first_name": first_name,
            "last_name": last_name,
        }
        validate_required_fields(
            form_data, ["email", "password", "first_name", "last_name"]
        )

        # Validate email format
        if "@" not in email:
            raise AuthError("Please enter a valid email address.")

        # Check domain restrictions if configured
        required_domains = getattr(settings, "ACCOUNTS_REQUIRED_EMAIL_DOMAINS", {})
        if user_type in required_domains:
            required_domain = required_domains[user_type]
            if not email.endswith(required_domain):
                raise AuthError(
                    f"Only {required_domain} email addresses are accepted for {user_type} accounts."
                )

        if len(email) > 254:
            raise AuthError("Email address is too long.")

        # Validate name fields
        if len(first_name) < 1 or len(last_name) < 1:
            raise AuthError("First and last names must be provided.")

        if len(first_name) > 100 or len(last_name) > 100:
            raise AuthError("Names are too long.")

        # Validate password strength
        min_password_length = getattr(settings, "ACCOUNTS_MIN_PASSWORD_LENGTH", 8)
        if len(password) < min_password_length:
            raise AuthError(
                f"Password must be at least {min_password_length} characters long."
            )

        if len(password) > 128:
            raise AuthError("Password is too long.")

        if password != confirm_password:
            raise AuthError("Passwords do not match.")

        logger.info(f"Creating account for email: {email}")

        # Use atomic transaction for account creation
        with transaction.atomic():
            # Check email uniqueness within transaction
            if User.objects.filter(email=email).exists():
                raise AuthError(
                    "An account with this email already exists. Please sign in instead."
                )

            # Create user account (not verified yet)
            user = User.objects.create_user(
                username=email,  # Use email as username
                email=email,
                first_name=first_name,
                last_name=last_name,
                password=password,
                user_type=user_type,
                email_verified=False,
            )

            # Validate user
            user.full_clean()

            # Create appropriate profile based on user type
            if user_type == "student":
                StudentProfile.objects.create(user=user)
            elif user_type == "employer":
                EmployerProfile.objects.create(
                    user=user,
                    company_name=f"{first_name} {last_name}'s Company",  # Placeholder
                )

            # Create email validation token
            validation_token = EmailValidationToken.objects.create(user=user)

            logger.info(f"Account created successfully for: {email} (ID: {user.id})")

            # Get redirect URL from settings or use default
            from django.urls import reverse

            base_redirect_url = getattr(
                settings,
                "ACCOUNTS_POST_REGISTRATION_REDIRECT",
                reverse("accounts:email_validation_sent"),
            )
            # Add token parameter for demo purposes in development
            redirect_url = f"{base_redirect_url}?token={validation_token.token}"

            return JsonResponse(
                {
                    "status": "success",
                    "message": "Account created! Please check your email to verify your account.",
                    "redirect": redirect_url,
                    "token": str(validation_token.token),  # For development/testing
                }
            )

    except AuthError as e:
        logger.warning(f"Account creation failed: {e}")
        return JsonResponse({"status": "error", "message": str(e)}, status=400)
    except ValidationError as e:
        logger.warning(f"Validation error during account creation: {e}")
        return JsonResponse(
            {
                "status": "error",
                "message": "Invalid data provided. Please check your information.",
            },
            status=400,
        )
    except Exception as e:
        logger.error(f"Unexpected error during account creation: {e}")
        return JsonResponse(
            {
                "status": "error",
                "message": "An unexpected error occurred. Please try again.",
            },
            status=500,
        )


def login_view(request: HttpRequest) -> HttpResponse:
    """Login view with email verification check"""
    # Check if user is already authenticated
    if request.user.is_authenticated:
        redirect_url = getattr(settings, "ACCOUNTS_LOGIN_REDIRECT_URL", "/")
        return redirect(redirect_url)

    # Handle prefilled email (from email verification)
    prefilled_email = request.GET.get("email", "")

    # Handle password reset success
    password_reset = request.GET.get("password_reset") == "success"

    # Handle email verification success
    verified = request.GET.get("verified") == "success"

    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")
        remember_me = request.POST.get("remember_me")

        if not email or not password:
            messages.error(request, "Email and password are required.")
        else:
            # Authenticate user
            user = authenticate(request, username=email, password=password)

            if user is not None:
                # Check if email verification is required
                require_verification = getattr(
                    settings, "ACCOUNTS_REQUIRE_EMAIL_VERIFICATION", True
                )

                if require_verification and not user.email_verified:
                    # Check if verification is required for this user type
                    verification_required_types = getattr(
                        settings, "ACCOUNTS_VERIFICATION_REQUIRED_TYPES", []
                    )

                    if (
                        not verification_required_types
                        or user.user_type in verification_required_types
                    ):
                        messages.error(
                            request,
                            "Please verify your email address before signing in.",
                        )
                        return redirect("accounts:email_verification_required")

                # Check employer approval status
                if user.user_type == "employer" and hasattr(user, "employer_profile"):
                    if user.employer_profile.approval_status != "approved":
                        messages.error(
                            request,
                            "Your employer account is pending approval. Please wait for admin review.",
                        )
                        return redirect("accounts:login")

                # Login successful
                login(request, user)

                # Set session expiry based on remember_me
                if not remember_me:
                    request.session.set_expiry(0)  # Session expires when browser closes

                # Redirect to next URL or default
                next_url = request.GET.get("next") or getattr(
                    settings, "ACCOUNTS_LOGIN_REDIRECT_URL", "/"
                )
                return redirect(next_url)
            else:
                messages.error(request, "Invalid email or password.")

    return render(
        request,
        "accounts/login.html",
        {
            "prefilled_email": prefilled_email,
            "password_reset": password_reset,
            "verified": verified,
        },
    )


def logout_view(request: HttpRequest) -> HttpResponse:
    """Logout view"""
    logout(request)
    messages.success(request, "You have been signed out successfully.")
    from django.urls import reverse

    redirect_url = getattr(
        settings, "ACCOUNTS_LOGOUT_REDIRECT_URL", reverse("accounts:login")
    )
    return redirect(redirect_url)


def verify_email_token(request: HttpRequest, token: str) -> HttpResponse:
    """Verify email address using token"""
    try:
        validation_token = EmailValidationToken.objects.get(token=token)

        if validation_token.is_expired():
            messages.error(
                request, "This verification link has expired. Please request a new one."
            )
            return redirect("accounts:email_verification_required")

        # Activate the user account
        user = validation_token.user
        user.email_verified = True
        user.save()

        # Delete the token (one-time use)
        validation_token.delete()

        # Redirect to login with prefilled email
        from django.urls import reverse

        login_url = reverse("accounts:login")
        return redirect(f"{login_url}?verified=success&email={user.email}")

    except EmailValidationToken.DoesNotExist:
        messages.error(request, "Invalid or expired verification link.")
        return redirect("accounts:email_verification_required")


def simulate_email(request: HttpRequest, token: str) -> HttpResponse:
    """Show simulated email content for development"""
    if not getattr(settings, "DEBUG", False):
        return redirect("accounts:login")

    try:
        validation_token = EmailValidationToken.objects.get(token=token)

        if validation_token.is_expired():
            messages.warning(request, "This verification link has expired.")
            expired = True
        else:
            expired = False

        return render(
            request,
            "accounts/email_verification/simulate_email.html",
            {
                "token": token,
                "user": validation_token.user,
                "expired": expired,
                "expires_at": validation_token.expires_at,
            },
        )

    except EmailValidationToken.DoesNotExist:
        messages.error(request, "Invalid verification link.")
        return render(
            request,
            "accounts/email_verification/simulate_email.html",
            {"invalid": True},
        )


@require_http_methods(["POST"])
def resend_validation(request: HttpRequest, user_id: int) -> JsonResponse:
    """Resend validation email (generate new token)"""
    try:
        user = User.objects.get(id=user_id, email_verified=False)

        # Delete existing token if any
        EmailValidationToken.objects.filter(user=user).delete()

        # Create new token
        validation_token = EmailValidationToken.objects.create(user=user)

        return JsonResponse(
            {
                "status": "success",
                "message": "Verification email sent!",
                "token": str(validation_token.token),  # For development
            }
        )

    except User.DoesNotExist:
        return JsonResponse(
            {"status": "error", "message": "User not found or already verified."},
            status=404,
        )


@require_http_methods(["POST"])
def cancel_validation(request: HttpRequest, user_id: int) -> JsonResponse:
    """Cancel pending validation (delete token and user account)"""
    try:
        user = User.objects.get(id=user_id, email_verified=False)

        # Delete validation token
        EmailValidationToken.objects.filter(user=user).delete()

        # Delete unverified user account
        user.delete()

        return JsonResponse(
            {"status": "success", "message": "Registration cancelled successfully."}
        )

    except User.DoesNotExist:
        return JsonResponse(
            {"status": "error", "message": "User not found."}, status=404
        )


def forgot_password(request: HttpRequest) -> HttpResponse:
    """Password reset request"""
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()

        if not email:
            messages.error(request, "Email address is required.")
        else:
            try:
                user = User.objects.get(email=email)

                # Check if email verification is required
                require_verification = getattr(
                    settings, "ACCOUNTS_REQUIRE_EMAIL_VERIFICATION", True
                )
                if require_verification and not user.email_verified:
                    # Don't reveal account status for security
                    pass
                else:
                    # Delete existing reset token if any
                    PasswordResetToken.objects.filter(user=user).delete()

                    # Create new reset token
                    reset_token = PasswordResetToken.objects.create(user=user)

                    logger.info(f"Password reset requested for: {email}")

                    # Store token for demo purposes in session
                    request.session["demo_reset_token"] = str(reset_token.token)

                # Always show success message for security
                messages.success(
                    request,
                    "If an account with this email exists, you will receive password reset instructions.",
                )

                # Add token parameter for demo purposes if available
                redirect_url = "accounts:password_reset_sent"
                demo_token = request.session.get("demo_reset_token")
                if demo_token:
                    from django.urls import reverse

                    redirect_url = (
                        f"{reverse('accounts:password_reset_sent')}?token={demo_token}"
                    )
                    # Clear the token from session
                    del request.session["demo_reset_token"]
                    return redirect(redirect_url)

                return redirect(redirect_url)

            except User.DoesNotExist:
                # Don't reveal that the account doesn't exist
                messages.success(
                    request,
                    "If an account with this email exists, you will receive password reset instructions.",
                )
                return redirect("accounts:password_reset_sent")

    return render(request, "accounts/password_reset/forgot_password.html")


def reset_password(request: HttpRequest, token: str) -> HttpResponse:
    """Reset password using token"""
    try:
        reset_token = PasswordResetToken.objects.get(token=token)

        if reset_token.is_expired():
            messages.error(
                request,
                "This password reset link has expired. Please request a new one.",
            )
            return redirect("accounts:forgot_password")

        if request.method == "POST":
            new_password = request.POST.get("new_password", "")
            confirm_password = request.POST.get("confirm_password", "")

            if not new_password or not confirm_password:
                messages.error(request, "Both password fields are required.")
            elif new_password != confirm_password:
                messages.error(request, "Passwords do not match.")
            else:
                # Validate password strength
                min_password_length = getattr(
                    settings, "ACCOUNTS_MIN_PASSWORD_LENGTH", 8
                )
                if len(new_password) < min_password_length:
                    messages.error(
                        request,
                        f"Password must be at least {min_password_length} characters long.",
                    )
                else:
                    # Update password
                    user = reset_token.user
                    user.set_password(new_password)
                    user.save()

                    # Delete the token (one-time use)
                    reset_token.delete()

                    from django.urls import reverse

                    login_url = reverse("accounts:login")
                    return redirect(f"{login_url}?password_reset=success")

        return render(
            request,
            "accounts/password_reset/reset_password.html",
            {
                "token": token,
                "user": reset_token.user,
            },
        )

    except PasswordResetToken.DoesNotExist:
        messages.error(request, "Invalid or expired password reset link.")
        return redirect("accounts:forgot_password")


def simulate_password_reset_email(request: HttpRequest, token: str) -> HttpResponse:
    """Show simulated password reset email for development"""
    if not getattr(settings, "DEBUG", False):
        return redirect("accounts:login")

    try:
        reset_token = PasswordResetToken.objects.get(token=token)

        if reset_token.is_expired():
            messages.warning(request, "This password reset link has expired.")
            expired = True
        else:
            expired = False

        return render(
            request,
            "accounts/password_reset/simulate_password_reset_email.html",
            {
                "token": token,
                "user": reset_token.user,
                "expired": expired,
                "expires_at": reset_token.expires_at,
            },
        )

    except PasswordResetToken.DoesNotExist:
        messages.error(request, "Invalid password reset link.")
        return render(
            request,
            "accounts/password_reset/simulate_password_reset_email.html",
            {"invalid": True},
        )


# Helper views for common pages
def email_validation_sent(request: HttpRequest) -> HttpResponse:
    """Show email validation sent confirmation"""
    # Get token from URL parameter for demo purposes
    token = request.GET.get("token")
    context = {
        "demo_token": token,
        "debug_mode": getattr(settings, "DEBUG", False),
    }
    return render(
        request, "accounts/email_verification/email_validation_sent.html", context
    )


def email_verification_required(request: HttpRequest) -> HttpResponse:
    """Show email verification required page"""
    return render(
        request, "accounts/email_verification/email_verification_required.html"
    )


def password_reset_sent(request: HttpRequest) -> HttpResponse:
    """Show password reset sent confirmation"""
    # Get token from URL parameter for demo purposes
    token = request.GET.get("token")
    context = {
        "demo_token": token,
        "debug_mode": getattr(settings, "DEBUG", False),
    }
    return render(request, "accounts/password_reset/password_reset_sent.html", context)
