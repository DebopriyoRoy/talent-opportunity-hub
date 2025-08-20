import uuid
from datetime import timedelta
from typing import TYPE_CHECKING

from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.conf import settings

if TYPE_CHECKING:
    from django.db.models import Manager


class User(AbstractUser):
    """Custom user model with email verification support"""
    # Explicit type hint for id field (inherited from AbstractUser)
    id: int

    # User type choices - can be overridden via settings
    USER_TYPE_CHOICES = getattr(settings, 'ACCOUNTS_USER_TYPES', [
        ("student", "Student"),
        ("employer", "Employer"),
        ("admin", "Administrator"),
    ])

    user_type = models.CharField(
        max_length=20, 
        choices=USER_TYPE_CHOICES, 
        blank=True,
        default="student"
    )
    email_verified = models.BooleanField(default=False)
    verification_code = models.CharField(max_length=6, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Override the inherited many-to-many fields to avoid conflicts
    groups = models.ManyToManyField(
        'auth.Group',
        verbose_name='groups',
        blank=True,
        help_text='The groups this user belongs to.',
        related_name='accounts_user_set',
        related_query_name='accounts_user',
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        verbose_name='user permissions',
        blank=True,
        help_text='Specific permissions for this user.',
        related_name='accounts_user_set',
        related_query_name='accounts_user',
    )

    class Meta:
        # Use default table name for accounts app
        db_table = 'accounts_user'

    def clean(self) -> None:
        """Custom validation for user model"""
        super().clean()
        
        # Get email domain validation from settings
        required_domains = getattr(settings, 'ACCOUNTS_REQUIRED_EMAIL_DOMAINS', {})
        
        if self.user_type in required_domains and self.email:
            required_domain = required_domains[self.user_type]
            if not self.email.endswith(required_domain):
                raise ValidationError(
                    {"email": f"{self.user_type.title()} email must be from {required_domain} domain"}
                )


class EmailValidationToken(models.Model):
    """Token for email verification with configurable expiry"""
    id: int
    
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="email_validation_token"
    )
    token = models.UUIDField(default=uuid.uuid4, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    def save(self, *args, **kwargs) -> None:
        if not self.expires_at:
            expiry_hours = getattr(settings, 'ACCOUNTS_EMAIL_TOKEN_EXPIRY_HOURS', 24)
            self.expires_at = timezone.now() + timedelta(hours=expiry_hours)
        super().save(*args, **kwargs)

    def is_expired(self) -> bool:
        return timezone.now() > self.expires_at

    def __str__(self) -> str:
        return f"Token for {self.user.email} - {'Expired' if self.is_expired() else 'Active'}"


class PasswordResetToken(models.Model):
    """Token for password reset with configurable expiry"""
    id: int
    
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="password_reset_token"
    )
    token = models.UUIDField(default=uuid.uuid4, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    def save(self, *args, **kwargs) -> None:
        if not self.expires_at:
            expiry_hours = getattr(settings, 'ACCOUNTS_PASSWORD_TOKEN_EXPIRY_HOURS', 1)
            self.expires_at = timezone.now() + timedelta(hours=expiry_hours)
        super().save(*args, **kwargs)

    def is_expired(self) -> bool:
        return timezone.now() > self.expires_at

    def __str__(self) -> str:
        return f"Password reset for {self.user.email} - {'Expired' if self.is_expired() else 'Active'}"


class StudentProfile(models.Model):
    """Extended profile information for students"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="student_profile")
    
    # Academic Information
    academic_year = models.CharField(max_length=20, blank=True, help_text="e.g. 3rd Year, Graduate")
    program = models.CharField(max_length=100, blank=True, help_text="e.g. Computer Science, Business Administration")
    gpa = models.DecimalField(max_digits=3, decimal_places=2, null=True, blank=True, help_text="Out of 4.0")
    graduation_date = models.DateField(null=True, blank=True)
    
    # Skills and Experience
    skills = models.JSONField(default=list, blank=True, help_text="List of skills with proficiency levels")
    employment_history = models.TextField(blank=True, help_text="Previous work experience")
    
    # Preferences and Availability
    work_type_preferences = models.JSONField(default=list, blank=True, help_text="Preferred work types: internship, co-op, etc.")
    location_preferences = models.JSONField(default=list, blank=True, help_text="Preferred work locations")
    remote_work_preference = models.CharField(
        max_length=20,
        choices=[
            ('remote', 'Remote Only'),
            ('hybrid', 'Hybrid'),
            ('onsite', 'On-site Only'),
            ('flexible', 'Flexible'),
        ],
        default='flexible'
    )
    availability_start = models.DateField(null=True, blank=True)
    availability_end = models.DateField(null=True, blank=True)
    
    # External Links
    linkedin_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    portfolio_url = models.URLField(blank=True)
    resume = models.FileField(upload_to='resumes/', blank=True, null=True)
    
    # Career Goals
    career_goals = models.TextField(blank=True, help_text="Career aspirations and goals")
    additional_info = models.TextField(blank=True, help_text="Any additional information")
    
    # Profile completion tracking
    profile_completion_percentage = models.IntegerField(default=0)
    profile_completed = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self) -> str:
        return f"{self.user.get_full_name()} - Student Profile"
    
    def calculate_completion_percentage(self) -> int:
        """Calculate profile completion percentage"""
        required_fields = [
            'academic_year', 'program', 'skills', 'work_type_preferences', 
            'location_preferences', 'availability_start'
        ]
        optional_fields = [
            'gpa', 'graduation_date', 'employment_history', 'linkedin_url',
            'github_url', 'portfolio_url', 'resume', 'career_goals'
        ]
        
        completed_required = sum(1 for field in required_fields if getattr(self, field))
        completed_optional = sum(1 for field in optional_fields if getattr(self, field))
        
        # Required fields worth 70%, optional fields worth 30%
        required_percentage = (completed_required / len(required_fields)) * 70
        optional_percentage = (completed_optional / len(optional_fields)) * 30
        
        return int(required_percentage + optional_percentage)


class EmployerProfile(models.Model):
    """Extended profile information for employers"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="employer_profile")
    
    # Company Information
    company_name = models.CharField(max_length=200)
    company_description = models.TextField(blank=True)
    industry = models.CharField(max_length=100, blank=True)
    company_size = models.CharField(
        max_length=20,
        choices=[
            ('startup', '1-10 employees'),
            ('small', '11-50 employees'),
            ('medium', '51-200 employees'),
            ('large', '201-1000 employees'),
            ('enterprise', '1000+ employees'),
        ],
        blank=True
    )
    company_location = models.CharField(max_length=200, blank=True)
    
    # Contact Information
    contact_title = models.CharField(max_length=100, blank=True, help_text="Job title of primary contact")
    phone_number = models.CharField(max_length=20, blank=True)
    alternate_contact_email = models.EmailField(blank=True)
    
    # Company Links and Verification
    company_website = models.URLField(blank=True)
    linkedin_company_url = models.URLField(blank=True)
    
    # Approval and Verification Status
    APPROVAL_STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('suspended', 'Suspended'),
    ]
    approval_status = models.CharField(
        max_length=20,
        choices=APPROVAL_STATUS_CHOICES,
        default='pending'
    )
    approval_notes = models.TextField(blank=True, help_text="Admin notes about approval status")
    approved_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name="approved_employers"
    )
    approval_date = models.DateTimeField(null=True, blank=True)
    
    # Company verification through domain matching
    domain_verified = models.BooleanField(default=False)
    verification_notes = models.TextField(blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self) -> str:
        return f"{self.company_name} ({self.user.email})"
    
    def can_post_opportunities(self) -> bool:
        """Check if employer can post new opportunities"""
        return self.approval_status == 'approved'
    
    def verify_domain(self) -> bool:
        """Verify if user email matches company domain"""
        if not self.company_website or not self.user.email:
            return False
        
        # Extract domain from website
        from urllib.parse import urlparse
        website_domain = urlparse(self.company_website).netloc.lower()
        if website_domain.startswith('www.'):
            website_domain = website_domain[4:]
        
        # Check if email domain matches
        email_domain = self.user.email.split('@')[1].lower()
        
        return email_domain == website_domain


class AdminApproval(models.Model):
    """Track admin approval actions for employers"""
    employer_profile = models.ForeignKey(EmployerProfile, on_delete=models.CASCADE, related_name="approval_history")
    admin_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="admin_approvals")
    
    ACTION_CHOICES = [
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('suspended', 'Suspended'),
        ('reactivated', 'Reactivated'),
    ]
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self) -> str:
        return f"{self.action.title()} {self.employer_profile.company_name} by {self.admin_user.username}"
