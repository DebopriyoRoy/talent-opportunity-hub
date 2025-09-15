from __future__ import annotations

import uuid
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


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


class StudentProfile(models.Model):
    """Extended profile for student users with academic and professional details."""

    # Academic level choices
    ACADEMIC_LEVEL_CHOICES = [
        ("diploma", "Diploma"),
        ("undergraduate", "Undergraduate"),
        ("graduate", "Graduate"),
        ("mba", "MBA"),
        ("phd", "PhD"),
        ("postdoc", "Post-Doctoral"),
    ]

    # Department choices
    DEPARTMENT_CHOICES = [
        ("computer_science", "Computer Science"),
        ("engineering", "Engineering"),
        ("mathematics", "Mathematics"),
        ("physics", "Physics"),
        ("chemistry", "Chemistry"),
        ("biology", "Biology"),
        ("business", "Business"),
        ("arts", "Arts & Humanities"),
        ("social_sciences", "Social Sciences"),
        ("other", "Other"),
    ]

    # Link to User
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
        help_text="Links to the User account for this student profile.",
    )

    # Academic information
    student_id = models.CharField(max_length=20, unique=True, blank=True, null=True)
    academic_level = models.CharField(
        max_length=20, choices=ACADEMIC_LEVEL_CHOICES, blank=True, default=""
    )
    department = models.CharField(
        max_length=30, choices=DEPARTMENT_CHOICES, blank=True, default=""
    )
    graduation_year = models.IntegerField(blank=True, null=True)
    gpa = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("0.00")),
            MaxValueValidator(Decimal("4.00")),
        ],
        blank=True,
        null=True,
        help_text="GPA on a 4.0 scale",
    )
    credits_completed = models.IntegerField(default=0)
    major = models.CharField(max_length=100, blank=True, default="")
    minor = models.CharField(max_length=100, blank=True, default="")

    # Personal information
    date_of_birth = models.DateField(blank=True, null=True)
    phone_number = models.CharField(max_length=15, blank=True, default="")
    address = models.TextField(blank=True, default="")

    # Professional information
    resume = models.FileField(
        upload_to="resumes/",
        blank=True,
        null=True,
        help_text="Upload your resume (PDF preferred)",
    )
    bio = models.TextField(
        blank=True, default="", help_text="Brief professional summary"
    )
    interests = models.TextField(blank=True, default="")
    linkedin_url = models.URLField(blank=True, default="")
    github_url = models.URLField(blank=True, default="")
    portfolio_url = models.URLField(blank=True, default="")

    # Availability and preferences
    earliest_start_date = models.DateField(blank=True, null=True)
    weekly_availability_hours = models.IntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(80)],
        help_text="Hours available per week",
    )

    JOB_TYPE_CHOICES = [
        ("internship", "Internship (Co-op)"),
        ("part-time", "Part-time"),
        ("full-time", "Full-time"),
        ("contract", "Contract"),
    ]
    preferred_job_type = models.CharField(
        max_length=20, choices=JOB_TYPE_CHOICES, blank=True, default=""
    )

    WORK_MODE_CHOICES = [
        ("onsite", "On-site"),
        ("hybrid", "Hybrid"),
        ("remote", "Remote"),
        ("all", "All of the Above"),
    ]
    preferred_work_mode = models.CharField(
        max_length=20, choices=WORK_MODE_CHOICES, blank=True, default=""
    )

    preferred_locations = models.TextField(
        blank=True, default="", help_text="Preferred work locations"
    )

    RELOCATION_CHOICES = [
        ("yes", "Yes"),
        ("no", "No"),
        ("maybe", "Maybe"),
    ]
    open_to_relocation = models.CharField(
        max_length=10, choices=RELOCATION_CHOICES, blank=True, default=""
    )
    notice_period = models.CharField(
        max_length=50, blank=True, default="", help_text="e.g., 2 weeks"
    )

    # Profile completeness tracking
    profile_slug = models.SlugField(max_length=150, unique=True, blank=True, null=True)
    profile_completed = models.BooleanField(default=False)
    profile_completion_date = models.DateTimeField(blank=True, null=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Student Profile"
        verbose_name_plural = "Student Profiles"
        indexes = [
            models.Index(fields=["graduation_year", "department"]),
            models.Index(fields=["academic_level", "department"]),
        ]

    def __str__(self) -> str:
        return f"{self.user.get_full_name()} ({self.user.email})"

    def save(self, *args, **kwargs) -> None:
        """Auto-generate profile slug if missing."""
        if not self.profile_slug:
            base = (
                self.user.get_full_name()
                or self.user.username
                or self.user.email
                or "user"
            )
            candidate = slugify(base).replace("-", "_")
            if not candidate:
                candidate = "user"

            # Ensure uniqueness
            suffix = 0
            unique = candidate
            while (
                StudentProfile.objects.filter(profile_slug=unique)
                .exclude(pk=self.pk or 0)
                .exists()
            ):
                suffix += 1
                unique = f"{candidate}_{suffix}"
            self.profile_slug = unique[:150]

        super().save(*args, **kwargs)

    def get_completion_percentage(self) -> int:
        """Calculate profile completion percentage."""
        total_fields = 15  # Key fields to track
        completed_fields = 0

        # Basic fields
        if self.user.first_name:
            completed_fields += 1
        if self.user.last_name:
            completed_fields += 1
        if self.phone_number:
            completed_fields += 1
        if self.address:
            completed_fields += 1
        if self.date_of_birth:
            completed_fields += 1

        # Academic fields
        if self.student_id:
            completed_fields += 1
        if self.academic_level:
            completed_fields += 1
        if self.department:
            completed_fields += 1
        if self.major:
            completed_fields += 1
        if self.graduation_year:
            completed_fields += 1

        # Professional fields
        if self.bio:
            completed_fields += 1
        if self.interests:
            completed_fields += 1
        if self.linkedin_url or self.github_url or self.portfolio_url:
            completed_fields += 1

        # Skills and projects (check if any exist)
        if self.skills.exists():
            completed_fields += 1
        if self.projects.exists():
            completed_fields += 1

        return int((completed_fields / total_fields) * 100)


class Education(models.Model):
    """Student education credentials and academic background."""

    ACADEMIC_LEVEL_CHOICES = [
        ("diploma", "Diploma"),
        ("undergraduate", "Undergraduate / Bachelor's"),
        ("graduate", "Graduate / Master's"),
        ("mba", "MBA"),
        ("phd", "PhD"),
        ("postdoc", "Post-Doctoral"),
    ]

    student_profile = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name="education_records"
    )
    academic_level = models.CharField(max_length=20, choices=ACADEMIC_LEVEL_CHOICES)
    degree = models.CharField(max_length=200, help_text="Degree name or program")
    institution = models.CharField(
        max_length=200, default="Memorial University of Newfoundland"
    )
    gpa = models.CharField(max_length=20, blank=True, help_text="e.g., 3.6 / 4.0")
    graduation_date = models.DateField(help_text="Actual or expected graduation date")
    key_courses = models.TextField(blank=True, help_text="Important courses taken")
    awards_scholarships = models.TextField(
        blank=True, help_text="Academic awards and scholarships"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Education Record"
        verbose_name_plural = "Education Records"
        ordering = ["-graduation_date", "-created_at"]
        indexes = [
            models.Index(fields=["student_profile", "-graduation_date"]),
            models.Index(fields=["academic_level", "-graduation_date"]),
        ]

    def __str__(self) -> str:
        return f"{self.student_profile.user.get_full_name()} - {self.degree} ({self.get_academic_level_display()})"


class Skill(models.Model):
    """Skill categories and types that students can have."""

    SKILL_CATEGORY_CHOICES = [
        ("technical", "Technical Skills"),
        ("soft", "Soft Skills"),
        ("language", "Language Skills"),
        ("certification", "Certifications"),
        ("project", "Project Experience"),
    ]

    name = models.CharField(max_length=100)
    category = models.CharField(max_length=20, choices=SKILL_CATEGORY_CHOICES)
    description = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ["name", "category"]
        indexes = [
            models.Index(fields=["category", "name"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.get_category_display()})"

    def save(self, *args, **kwargs) -> None:
        """Normalize skill name to lowercase."""
        if self.name:
            self.name = " ".join(str(self.name).split()).lower()
        super().save(*args, **kwargs)


class StudentSkill(models.Model):
    """Links students with their skills and proficiency levels."""

    PROFICIENCY_CHOICES = [
        (1, "Beginner"),
        (2, "Elementary"),
        (3, "Intermediate"),
        (4, "Advanced"),
        (5, "Expert"),
    ]

    student_profile = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name="skills"
    )
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE)
    proficiency_level = models.IntegerField(choices=PROFICIENCY_CHOICES, default=1)
    years_of_experience = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        default=Decimal("0.0"),
        validators=[MinValueValidator(Decimal("0.0"))],
    )
    certification = models.CharField(max_length=200, blank=True, default="")
    certification_date = models.DateField(blank=True, null=True)
    notes = models.TextField(blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ["student_profile", "skill"]
        indexes = [
            models.Index(fields=["student_profile", "proficiency_level"]),
        ]

    def __str__(self) -> str:
        return f"{self.student_profile.user.get_full_name()} - {self.skill.name} (Level {self.proficiency_level})"


class Project(models.Model):
    """Student projects and achievements."""

    student_profile = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name="projects"
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    technologies_used = models.TextField(
        help_text="Comma-separated list of technologies"
    )
    project_url = models.URLField(blank=True, default="")
    github_url = models.URLField(blank=True, default="")
    start_date = models.DateField()
    end_date = models.DateField(blank=True, null=True)
    is_ongoing = models.BooleanField(default=False)
    team_size = models.IntegerField(default=1, validators=[MinValueValidator(1)])
    role_in_project = models.CharField(max_length=100)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-start_date", "-created_at"]
        indexes = [
            models.Index(fields=["student_profile", "-start_date"]),
        ]

    def __str__(self) -> str:
        return f"{self.student_profile.user.get_full_name()} - {self.title}"


class WorkExperience(models.Model):
    """Student work experiences and internships."""

    student_profile = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name="work_experiences"
    )
    organization = models.CharField(max_length=200)
    position = models.CharField(max_length=150)
    start_date = models.DateField()
    end_date = models.DateField(blank=True, null=True)
    is_current = models.BooleanField(default=False)
    description = models.TextField(blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Work Experience"
        verbose_name_plural = "Work Experiences"
        ordering = ["-start_date", "-created_at"]
        indexes = [
            models.Index(fields=["student_profile", "-start_date"]),
        ]

    def __str__(self) -> str:
        return f"{self.student_profile.user.get_full_name()} - {self.position} at {self.organization}"


class Achievement(models.Model):
    """Student achievements and awards."""

    ACHIEVEMENT_TYPE_CHOICES = [
        ("academic", "Academic Achievement"),
        ("competition", "Competition/Award"),
        ("publication", "Publication"),
        ("patent", "Patent"),
        ("certification", "Certification"),
        ("other", "Other"),
    ]

    student_profile = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name="achievements"
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    achievement_type = models.CharField(max_length=20, choices=ACHIEVEMENT_TYPE_CHOICES)
    date_achieved = models.DateField()
    issuing_organization = models.CharField(max_length=200)
    certificate_url = models.URLField(blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date_achieved", "-created_at"]
        indexes = [
            models.Index(fields=["student_profile", "-date_achieved"]),
            models.Index(fields=["achievement_type", "-date_achieved"]),
        ]

    def __str__(self) -> str:
        return f"{self.student_profile.user.get_full_name()} - {self.title}"


class StudentRegistrationDraft(models.Model):
    """Temporary storage for multi-step registration data."""

    email = models.EmailField()
    data = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["email", "-updated_at"]),
        ]

    def __str__(self) -> str:
        return f"Registration draft for {self.email} ({self.updated_at:%Y-%m-%d %H:%M})"
