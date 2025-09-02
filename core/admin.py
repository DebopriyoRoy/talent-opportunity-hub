from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    # Extend base fieldsets with role field
    base_fieldsets = DjangoUserAdmin.fieldsets or ()
    fieldsets = tuple(base_fieldsets) + (("Role", {"fields": ("role",)}),)

    list_display = (
        "username",
        "email",
        "first_name",
        "last_name",
        "role",
        "is_staff",
        "is_active",
    )
    # Extend base list_filter with role
    base_list_filter = DjangoUserAdmin.list_filter or ()
    list_filter = tuple(base_list_filter) + ("role",)
