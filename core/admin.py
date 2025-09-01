from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    def get_fieldsets(self, request, obj=None):
        base = super().get_fieldsets(request, obj)
        return tuple(base) + (("Role", {"fields": ("role",)}),)
    list_display = (
        "username",
        "email",
        "first_name",
        "last_name",
        "role",
        "is_staff",
        "is_active",
    )
    def get_list_filter(self, request):
        base = super().get_list_filter(request)
        return tuple(base) + ("role",)
