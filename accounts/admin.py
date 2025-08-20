from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, EmailValidationToken, PasswordResetToken, StudentProfile, EmployerProfile, AdminApproval


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    model = User
    list_display = ['email', 'user_type', 'first_name', 'last_name', 'email_verified', 'is_active', 'date_joined']
    list_filter = ['user_type', 'email_verified', 'is_active', 'is_staff', 'date_joined']
    search_fields = ['email', 'first_name', 'last_name']
    ordering = ['-date_joined']
    
    fieldsets = UserAdmin.fieldsets + (
        ('Custom Fields', {
            'fields': ('user_type', 'email_verified', 'verification_code')
        }),
    )


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'academic_year', 'program', 'profile_completion_percentage', 'created_at']
    list_filter = ['academic_year', 'remote_work_preference', 'profile_completed']
    search_fields = ['user__email', 'user__first_name', 'user__last_name', 'program']
    readonly_fields = ['profile_completion_percentage']


@admin.register(EmployerProfile)
class EmployerProfileAdmin(admin.ModelAdmin):
    list_display = ['company_name', 'user', 'approval_status', 'domain_verified', 'created_at']
    list_filter = ['approval_status', 'domain_verified', 'company_size', 'industry']
    search_fields = ['company_name', 'user__email', 'industry']
    readonly_fields = ['domain_verified']
    
    actions = ['approve_employers', 'reject_employers']
    
    def approve_employers(self, request, queryset):
        queryset.update(approval_status='approved')
    approve_employers.short_description = "Approve selected employers"
    
    def reject_employers(self, request, queryset):
        queryset.update(approval_status='rejected')
    reject_employers.short_description = "Reject selected employers"


@admin.register(AdminApproval)
class AdminApprovalAdmin(admin.ModelAdmin):
    list_display = ['employer_profile', 'action', 'admin_user', 'created_at']
    list_filter = ['action', 'created_at']
    search_fields = ['employer_profile__company_name', 'admin_user__email']
    readonly_fields = ['created_at']


@admin.register(EmailValidationToken)
class EmailValidationTokenAdmin(admin.ModelAdmin):
    list_display = ['user', 'token', 'created_at', 'expires_at', 'is_expired']
    list_filter = ['created_at', 'expires_at']
    search_fields = ['user__email']
    readonly_fields = ['token', 'created_at', 'expires_at']


@admin.register(PasswordResetToken)
class PasswordResetTokenAdmin(admin.ModelAdmin):
    list_display = ['user', 'token', 'created_at', 'expires_at', 'is_expired']
    list_filter = ['created_at', 'expires_at']
    search_fields = ['user__email']
    readonly_fields = ['token', 'created_at', 'expires_at']
