"""
Django management command to populate demo accounts for testing and presentations.

Creates predefined admin, student, and employer accounts with known credentials.
Safe to run multiple times - will not create duplicate accounts.
"""

from __future__ import annotations

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from core.models import User as UserType

User = get_user_model()


class Command(BaseCommand):
    help = "Creates demo accounts for testing and presentations"

    def add_arguments(self, parser):
        parser.add_argument(
            "--skip-admin",
            action="store_true",
            help="Skip creating admin account",
        )
        parser.add_argument(
            "--skip-student",
            action="store_true",
            help="Skip creating student account",
        )
        parser.add_argument(
            "--skip-employer",
            action="store_true",
            help="Skip creating employer account",
        )

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS(
                "🚀 Creating demo accounts for Talent Opportunity Hub..."
            )
        )

        created_accounts: list[str] = []

        # Create admin account
        if not options["skip_admin"]:
            admin_user = self.create_user(
                username="admin",
                email="admin@mun.ca",
                password="AdminDemo123!",
                role="admin",
                first_name="Demo",
                last_name="Administrator",
                is_staff=True,
                is_superuser=True,
            )
            if admin_user:
                created_accounts.append("admin")

        # Create student account
        if not options["skip_student"]:
            student_user = self.create_user(
                username="student_demo",
                email="student@mun.ca",
                password="StudentDemo123!",
                role="student",
                first_name="Demo",
                last_name="Student",
            )
            if student_user:
                created_accounts.append("student_demo")

        # Create employer account
        if not options["skip_employer"]:
            employer_user = self.create_user(
                username="employer_demo",
                email="employer@example.com",
                password="EmployerDemo123!",
                role="employer",
                first_name="Demo",
                last_name="Employer",
            )
            if employer_user:
                created_accounts.append("employer_demo")

        # Summary
        if created_accounts:
            self.stdout.write(
                self.style.SUCCESS(
                    f"✅ Created {len(created_accounts)} demo account(s)"
                )
            )
            self.stdout.write("\n📋 Demo Account Credentials:")
            self.stdout.write("=" * 50)

            if "admin" in created_accounts:
                self.stdout.write("🔑 Administrator Account:")
                self.stdout.write("   Username: admin")
                self.stdout.write("   Email: admin@mun.ca")
                self.stdout.write("   Password: AdminDemo123!")
                self.stdout.write("   Role: Admin (superuser)")
                self.stdout.write("")

            if "student_demo" in created_accounts:
                self.stdout.write("🎓 Student Account:")
                self.stdout.write("   Username: student_demo")
                self.stdout.write("   Email: student@mun.ca")
                self.stdout.write("   Password: StudentDemo123!")
                self.stdout.write("   Role: Student")
                self.stdout.write("")

            if "employer_demo" in created_accounts:
                self.stdout.write("🏢 Employer Account:")
                self.stdout.write("   Username: employer_demo")
                self.stdout.write("   Email: employer@example.com")
                self.stdout.write("   Password: EmployerDemo123!")
                self.stdout.write("   Role: Employer")
                self.stdout.write("")

            self.stdout.write("🌐 Login at: https://your-domain/toh/login/")
        else:
            self.stdout.write(
                self.style.WARNING(
                    "ℹ️  All demo accounts already exist - no new accounts created"
                )
            )

    def create_user(
        self, username: str, email: str, password: str, role: str, **kwargs
    ) -> UserType | None:
        """Create a user if it doesn't already exist."""

        # Check if user already exists
        if User.objects.filter(username=username).exists():
            self.stdout.write(
                self.style.WARNING(f"⚠️  User '{username}' already exists - skipping")
            )
            return None

        if User.objects.filter(email=email).exists():
            self.stdout.write(
                self.style.WARNING(
                    f"⚠️  Email '{email}' already exists - skipping user '{username}'"
                )
            )
            return None

        try:
            # Create the user
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                role=role,
                is_active=True,
                terms_accepted_at=timezone.now(),
                **kwargs,
            )

            self.stdout.write(
                self.style.SUCCESS(f"✅ Created {role} account: {username}")
            )
            return user

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"❌ Failed to create user '{username}': {e}")
            )
            return None
