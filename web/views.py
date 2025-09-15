from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any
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

from core.models import EmailVerificationToken, StudentProfile
from core.models import User as AuthUser
from utils.email_service import EmailService

from .forms import (
    LoginForm,
    PasswordResetStudentForm,
    RegisterStudentForm,
    ResendVerificationForm,
    StudentPasswordChangeForm,
)

User = get_user_model()


logger = logging.getLogger(__name__)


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

        # For students, check if profile is complete
        if role == "student":
            from typing import cast

            auth_user = cast(AuthUser, user)  # Safe since @login_required
            try:
                profile = auth_user.student_profile
                if (
                    not profile.profile_completed
                    or profile.get_completion_percentage() < 80
                ):
                    return reverse("web:student_profile_setup")
            except StudentProfile.DoesNotExist:
                return reverse("web:student_profile_setup")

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

    # Get or create student profile
    student_profile = None
    profile_completion = 0
    if role == "student":
        user = request.user  # Safe since @login_required
        try:
            student_profile = StudentProfile.objects.get(user=user)  # type: ignore[misc]
            profile_completion = student_profile.get_completion_percentage()
        except StudentProfile.DoesNotExist:
            # Create a basic profile
            student_profile = StudentProfile.objects.create(user=user)  # type: ignore[misc]
            profile_completion = student_profile.get_completion_percentage()

    # Dynamic next steps based on profile completion
    next_steps = []
    if profile_completion < 100:
        next_steps.append("Complete your profile")
    next_steps.extend(["Browse opportunities", "Set your preferences"])

    context = {
        "stats": [
            {"label": "Profile Completion", "value": f"{profile_completion}%"},
            {"label": "Applications", "value": 0},
            {"label": "Messages", "value": 0},
        ],
        "next_steps": next_steps,
        "student_profile": student_profile,
        "profile_completion": profile_completion,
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


# Student Profile Views


@login_required
def student_profile_setup(request: HttpRequest) -> HttpResponse:
    """Multi-step student profile setup after registration."""
    import json
    from datetime import date

    from django.utils import timezone

    from core.models import (
        Achievement,
        Education,
        Project,
        Skill,
        StudentSkill,
    )

    # Only students can access this
    if getattr(request.user, "role", None) != "student":
        return redirect("web:home")

    # Get or create student profile
    from typing import cast

    user = cast(AuthUser, request.user)  # Safe since @login_required
    try:
        student_profile = StudentProfile.objects.get(user=user)
    except StudentProfile.DoesNotExist:
        student_profile = StudentProfile.objects.create(user=user)

    # If profile is already completed, redirect to dashboard
    if student_profile.profile_completed:
        return redirect("web:student_dashboard")

    if request.method == "POST":
        # Parse form data (similar to reference implementation)
        data: dict[str, Any] = {}
        content_type = request.headers.get("Content-Type", "")

        if content_type.startswith("application/json"):
            try:
                body = request.body.decode("utf-8") or "{}"
                parsed = json.loads(body)
                fields = parsed.get("fields") or {}
                arrays = parsed.get("arrays") or {}
                data.update(fields)
                for k, vals in arrays.items():
                    data[k] = vals
                if "skills" in parsed:
                    data["skills"] = parsed["skills"]
            except Exception:
                data = {}
        else:
            # Process form-encoded data
            for key, values in request.POST.lists():
                if key == "csrfmiddlewaretoken":
                    continue
                if len(values) == 1:
                    v = values[0]
                    try:
                        if (v.startswith("[") and v.endswith("]")) or (
                            v.startswith("{") and v.endswith("}")
                        ):
                            data[key] = json.loads(v)
                        else:
                            data[key] = v
                    except Exception:
                        data[key] = v
                else:
                    data[key] = values

        # Update user basic fields
        user.first_name = data.get("firstName", "")[:150]
        user.last_name = data.get("lastName", "")[:150]
        user.save()

        # Update student profile fields
        student_profile.phone_number = data.get("phone", "")[:15]
        student_profile.address = (
            f"{data.get('address', '')}, {data.get('city', '')}".strip(", ")
        )
        student_profile.student_id = data.get("studentId", "")[:20]
        student_profile.linkedin_url = data.get("linkedin", "")
        student_profile.github_url = data.get("portfolio", "")

        # Handle resume file upload
        if "resume" in request.FILES:
            student_profile.resume = request.FILES["resume"]

        # Helper function for processing arrays
        def _ensure_list(value):
            if value is None:
                return []
            if isinstance(value, list):
                return value
            if isinstance(value, str):
                s = value.strip()
                try:
                    if s.startswith("[") and s.endswith("]"):
                        parsed = json.loads(s)
                        if isinstance(parsed, list):
                            return parsed
                except json.JSONDecodeError:
                    pass
                return [s] if s else []
            return [value]

        # Process multiple education records
        education_levels = _ensure_list(data.get("educationLevel[]", []))
        education_degrees = _ensure_list(data.get("educationDegree[]", []))
        education_institutions = _ensure_list(data.get("educationInstitution[]", []))
        education_gpas = _ensure_list(data.get("educationGpa[]", []))
        education_grad_dates = _ensure_list(data.get("educationGradDate[]", []))
        education_courses = _ensure_list(data.get("educationCourses[]", []))
        education_awards = _ensure_list(data.get("educationAwards[]", []))

        # Clear existing education records
        Education.objects.filter(student_profile=student_profile).delete()

        # Create education records
        education_count = max(
            len(education_levels),
            len(education_degrees),
            len(education_institutions),
            len(education_gpas),
            len(education_grad_dates),
            len(education_courses),
            len(education_awards),
        )

        for i in range(education_count):
            level = str(
                education_levels[i] if i < len(education_levels) else ""
            ).strip()
            degree = str(
                education_degrees[i] if i < len(education_degrees) else ""
            ).strip()

            if not level or not degree:
                continue

            institution = (
                education_institutions[i]
                if i < len(education_institutions)
                else "Memorial University of Newfoundland"
            )
            gpa = education_gpas[i] if i < len(education_gpas) else ""
            courses = education_courses[i] if i < len(education_courses) else ""
            awards = education_awards[i] if i < len(education_awards) else ""

            # Parse graduation date
            graduation_date = None
            try:
                grad_date_str = (
                    education_grad_dates[i] if i < len(education_grad_dates) else ""
                )
                if grad_date_str:
                    # Format: YYYY-MM
                    year, month = grad_date_str.split("-")
                    graduation_date = date(int(year), int(month), 1)
            except (ValueError, TypeError, IndexError):
                graduation_date = date.today()

            if graduation_date:
                Education.objects.create(
                    student_profile=student_profile,
                    academic_level=level,
                    degree=degree[:200],
                    institution=str(institution)[:200],
                    gpa=str(gpa)[:20],
                    graduation_date=graduation_date,
                    key_courses=str(courses),
                    awards_scholarships=str(awards),
                )

                # Update student profile with latest education info
                if i == 0:  # Use first education record for profile summary
                    student_profile.academic_level = level
                    student_profile.major = degree[:100]
                    student_profile.graduation_year = graduation_date.year

        student_profile.save()

        # Process skills
        skills = data.get("skills", [])
        skill_levels = data.get("skillLevels", [])

        if isinstance(skills, str):
            try:
                skills = json.loads(skills)
            except json.JSONDecodeError:
                skills = [s.strip() for s in skills.split(",") if s.strip()]

        if isinstance(skill_levels, str):
            try:
                skill_levels = json.loads(skill_levels)
            except json.JSONDecodeError:
                skill_levels = []

        # Clear existing skills and add new ones
        StudentSkill.objects.filter(student_profile=student_profile).delete()

        for idx, skill_name in enumerate(skills):
            if not skill_name:
                continue

            clean_name = str(skill_name).strip().lower()
            level_value = 3  # Default to intermediate

            try:
                if isinstance(skill_levels, list) and idx < len(skill_levels):
                    level_value = (
                        int(skill_levels[idx]) if skill_levels[idx] is not None else 3
                    )
            except (ValueError, TypeError):
                level_value = 3

            # Get or create skill
            skill_obj, _ = Skill.objects.get_or_create(
                name__iexact=clean_name,
                category="technical",
                defaults={"name": clean_name},
            )

            StudentSkill.objects.create(
                student_profile=student_profile,
                skill=skill_obj,
                proficiency_level=max(1, min(5, level_value)),
            )

        # Process projects
        project_titles = _ensure_list(data.get("projectTitle[]", []))
        project_descs = _ensure_list(data.get("projectDesc[]", []))
        project_techs = _ensure_list(data.get("projectTech[]", []))
        project_links = _ensure_list(data.get("projectLink[]", []))
        project_roles = _ensure_list(data.get("projectRole[]", []))
        project_starts = _ensure_list(data.get("projectStart[]", []))
        project_ends = _ensure_list(data.get("projectEnd[]", []))

        # Clear existing projects and create new ones
        Project.objects.filter(student_profile=student_profile).delete()

        count = max(
            len(project_titles),
            len(project_descs),
            len(project_techs),
            len(project_links),
            len(project_roles),
            len(project_starts),
            len(project_ends),
        )

        for i in range(count):
            title = str(project_titles[i] if i < len(project_titles) else "").strip()
            if not title:
                continue

            description = project_descs[i] if i < len(project_descs) else ""
            technologies = project_techs[i] if i < len(project_techs) else ""
            project_url = project_links[i] if i < len(project_links) else ""
            role = project_roles[i] if i < len(project_roles) else "Member"

            # Parse dates
            start_date = date.today()
            end_date = None

            try:
                start_str = project_starts[i] if i < len(project_starts) else ""
                if start_str:
                    parts = str(start_str).split("-")
                    if len(parts) >= 3:
                        start_date = date(int(parts[0]), int(parts[1]), int(parts[2]))
            except (ValueError, TypeError, IndexError):
                start_date = date.today()

            try:
                end_str = project_ends[i] if i < len(project_ends) else ""
                if end_str:
                    parts = str(end_str).split("-")
                    if len(parts) >= 3:
                        end_date = date(int(parts[0]), int(parts[1]), int(parts[2]))
            except (ValueError, TypeError, IndexError):
                end_date = None

            Project.objects.create(
                student_profile=student_profile,
                title=title[:200],
                description=description,
                technologies_used=technologies,
                project_url=project_url if project_url else "",
                start_date=start_date,
                end_date=end_date,
                is_ongoing=(end_date is None),
                role_in_project=role[:100],
                team_size=1,
            )

        # Process achievements
        achievements = _ensure_list(data.get("awards[]", []))
        if not achievements:
            single_award = data.get("awards", "").strip()
            if single_award:
                achievements = [single_award]

        # Clear existing achievements and create new ones
        Achievement.objects.filter(student_profile=student_profile).delete()

        for achievement_text in achievements:
            title = str(achievement_text).strip()
            if not title:
                continue

            Achievement.objects.create(
                student_profile=student_profile,
                title=title[:200],
                description=title,
                achievement_type="other",
                date_achieved=timezone.now().date(),
                issuing_organization="",
                certificate_url="",
            )

        # Process availability preferences
        from django.utils.dateparse import parse_date

        start_date_str = data.get("startDate", "").strip()
        if start_date_str:
            try:
                student_profile.earliest_start_date = parse_date(start_date_str)
            except (ValueError, TypeError):
                student_profile.earliest_start_date = None

        availability_hours = data.get("availability", "").strip()
        if availability_hours:
            try:
                student_profile.weekly_availability_hours = int(availability_hours)
            except (ValueError, TypeError):
                student_profile.weekly_availability_hours = None

        student_profile.preferred_job_type = data.get("jobType", "").strip()
        student_profile.preferred_work_mode = data.get("workMode", "").strip()
        student_profile.preferred_locations = data.get("locations", "").strip()
        student_profile.open_to_relocation = data.get("relocate", "").strip()
        student_profile.notice_period = data.get("notice", "").strip()

        # Mark profile as completed and save completion date
        student_profile.profile_completed = True
        student_profile.profile_completion_date = timezone.now()
        student_profile.save()

        messages.success(
            request,
            "Profile completed successfully! Welcome to Talent Opportunity Hub.",
        )
        return redirect("web:student_dashboard")

    # GET request - show the form
    context = {
        "student_profile": student_profile,
        "completion_percentage": student_profile.get_completion_percentage(),
        "user_email": user.email,
        "user_first_name": user.first_name,
        "user_last_name": user.last_name,
        "skills_list": list(
            Skill.objects.filter(category="technical")
            .order_by("name")
            .values_list("name", flat=True)
        ),
    }
    return render(request, "web/student/profile_setup.html", context)


@require_GET
def student_profile_public(request: HttpRequest, profile_slug: str) -> HttpResponse:
    """Public view of a student profile."""
    from django.shortcuts import get_object_or_404

    from core.models import Achievement, Project, WorkExperience

    student_profile = get_object_or_404(StudentProfile, profile_slug=profile_slug)

    context = {
        "student_profile": student_profile,
        "user": student_profile.user,
        "skills": student_profile.skills.select_related("skill").order_by(
            "-proficiency_level", "skill__name"
        ),
        "projects": Project.objects.filter(student_profile=student_profile).order_by(
            "-start_date"
        )[:5],
        "work_experiences": WorkExperience.objects.filter(
            student_profile=student_profile
        ).order_by("-start_date")[:3],
        "achievements": Achievement.objects.filter(
            student_profile=student_profile
        ).order_by("-date_achieved")[:3],
        "completion_percentage": student_profile.get_completion_percentage(),
    }
    return render(request, "web/student/profile_public.html", context)


@login_required
def student_profile_edit(request: HttpRequest) -> HttpResponse:
    """Edit student profile page."""
    from .forms import StudentProfileForm

    # Only students can access this
    if getattr(request.user, "role", None) != "student":
        return redirect("web:home")

    # Get or create student profile
    user = request.user  # Safe since @login_required
    try:
        student_profile = StudentProfile.objects.get(user=user)  # type: ignore[misc]
    except StudentProfile.DoesNotExist:
        student_profile = StudentProfile.objects.create(user=user)  # type: ignore[misc]

    if request.method == "POST":
        form = StudentProfileForm(request.POST, instance=student_profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully!")
            return redirect("web:student_profile_edit")
    else:
        form = StudentProfileForm(instance=student_profile)

    context = {
        "form": form,
        "student_profile": student_profile,
        "completion_percentage": student_profile.get_completion_percentage(),
    }
    return render(request, "web/student/profile_edit.html", context)


@require_GET
def student_browse(request: HttpRequest) -> HttpResponse:
    """Browse and search student profiles."""
    from django.core.paginator import Paginator
    from django.db.models import Q, Value
    from django.db.models.functions import Coalesce, Lower, Trim

    from .forms import StudentSearchForm

    # Get all student profiles with users
    profiles = (
        StudentProfile.objects.select_related("user")
        .annotate(
            sort_first=Lower(Trim(Coalesce("user__first_name", Value("")))),
            sort_last=Lower(Trim(Coalesce("user__last_name", Value("")))),
            sort_email=Lower(Trim(Coalesce("user__email", Value("")))),
        )
        .order_by("sort_first", "sort_last", "sort_email")
    )

    # Apply search filters
    search_form = StudentSearchForm(request.GET)
    if search_form.is_valid():
        search = search_form.cleaned_data.get("search")
        department = search_form.cleaned_data.get("department")
        academic_level = search_form.cleaned_data.get("academic_level")
        skill_category = search_form.cleaned_data.get("skill_category")

        if search:
            profiles = profiles.filter(
                Q(user__first_name__icontains=search)
                | Q(user__last_name__icontains=search)
                | Q(user__email__icontains=search)
                | Q(student_id__icontains=search)
            )

        if department:
            profiles = profiles.filter(department=department)

        if academic_level:
            profiles = profiles.filter(academic_level=academic_level)

        if skill_category:
            profiles = profiles.filter(
                skills__skill__category=skill_category
            ).distinct()

    # Re-apply ordering after filters
    profiles = profiles.order_by("sort_first", "sort_last", "sort_email")

    # Pagination
    paginator = Paginator(profiles, 12)  # Show 12 profiles per page
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "page_obj": page_obj,
        "search_form": search_form,
        "total_profiles": profiles.count(),
    }
    return render(request, "web/student/browse.html", context)
