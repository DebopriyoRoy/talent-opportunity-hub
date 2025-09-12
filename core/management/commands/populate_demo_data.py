"""
Django management command to populate demo accounts for testing and presentations.

Creates predefined admin, student, and employer accounts with known credentials.
Safe to run multiple times - will not create duplicate accounts.
"""

from __future__ import annotations

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from core.models import (
    Achievement,
    Project,
    Skill,
    StudentProfile,
    StudentSkill,
    WorkExperience,
)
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
                self.create_student_profile(student_user)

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

    def create_student_profile(self, user: UserType) -> None:
        """Create a comprehensive student profile with sample data."""
        try:
            # Check if profile already exists
            if hasattr(user, "student_profile"):
                self.stdout.write(
                    self.style.WARNING(
                        f"⚠️  Student profile for '{user.username}' already exists - skipping"
                    )
                )
                return

            # Create the student profile
            profile = StudentProfile.objects.create(
                user=user,
                student_id="202401234",
                academic_level="undergraduate",
                department="computer_science",
                graduation_year=2025,
                gpa=Decimal("3.75"),
                credits_completed=90,
                major="Computer Science",
                minor="Mathematics",
                date_of_birth="2002-03-15",
                phone_number="+1 709-555-0123",
                address="123 University Ave, St. John's, NL A1B 2C3",
                bio="Passionate computer science student with experience in full-stack development and machine learning. Looking for internship opportunities to apply my skills in real-world projects.",
                interests="Web development, artificial intelligence, open source contributions, hackathons",
                linkedin_url="https://linkedin.com/in/demo-student",
                github_url="https://github.com/demostudent",
                portfolio_url="https://demostudent.dev",
                profile_completed=True,
                profile_completion_date=timezone.now(),
            )

            # Create skills
            skills_data = [
                (
                    "python",
                    "technical",
                    4,
                    "3.0",
                    "Python Institute Certified Associate",
                ),
                ("javascript", "technical", 3, "2.0", ""),
                ("django", "technical", 3, "1.5", ""),
                ("react", "technical", 3, "1.0", ""),
                ("sql", "technical", 3, "2.5", ""),
                ("git", "technical", 4, "2.5", ""),
                ("problem solving", "soft", 4, "4.0", ""),
                ("teamwork", "soft", 4, "3.5", ""),
                ("communication", "soft", 3, "3.0", ""),
                ("english", "language", 5, "20.0", "Native speaker"),
                ("french", "language", 2, "1.0", ""),
            ]

            for (
                skill_name,
                category,
                proficiency,
                experience,
                certification,
            ) in skills_data:
                skill, _ = Skill.objects.get_or_create(
                    name=skill_name,
                    category=category,
                    defaults={"description": f"{skill_name.title()} skill"},
                )
                StudentSkill.objects.get_or_create(
                    student_profile=profile,
                    skill=skill,
                    defaults={
                        "proficiency_level": proficiency,
                        "years_of_experience": Decimal(experience),
                        "certification": certification,
                        "notes": "Developed through coursework and personal projects",
                    },
                )

            # Create projects
            Project.objects.create(
                student_profile=profile,
                title="E-Commerce Web Application",
                description="Full-stack e-commerce platform built with Django and React. Features include user authentication, product catalog, shopping cart, payment integration, and admin dashboard.",
                technologies_used="Python, Django, React, PostgreSQL, Bootstrap, Stripe API",
                project_url="https://demo-ecommerce.herokuapp.com",
                github_url="https://github.com/demostudent/ecommerce-app",
                start_date="2024-01-15",
                end_date="2024-05-30",
                is_ongoing=False,
                team_size=1,
                role_in_project="Full Stack Developer",
            )

            Project.objects.create(
                student_profile=profile,
                title="Machine Learning Stock Predictor",
                description="Predictive model using LSTM neural networks to forecast stock prices. Includes data preprocessing, feature engineering, model training, and web interface for visualization.",
                technologies_used="Python, TensorFlow, Pandas, NumPy, Flask, Chart.js",
                project_url="https://stock-predictor-ml.herokuapp.com",
                github_url="https://github.com/demostudent/ml-stock-predictor",
                start_date="2024-06-01",
                is_ongoing=True,
                team_size=2,
                role_in_project="ML Engineer & Backend Developer",
            )

            # Create work experience
            WorkExperience.objects.create(
                student_profile=profile,
                organization="TechStart Solutions",
                position="Junior Web Developer Intern",
                start_date="2023-05-01",
                end_date="2023-08-31",
                is_current=False,
                description="Developed responsive web applications using HTML, CSS, JavaScript, and PHP. Collaborated with senior developers on client projects and participated in code reviews.",
            )

            WorkExperience.objects.create(
                student_profile=profile,
                organization="Memorial University IT Services",
                position="Student Technology Assistant",
                start_date="2024-01-01",
                is_current=True,
                description="Provide technical support to students and faculty. Maintain computer labs, troubleshoot hardware/software issues, and assist with AV equipment setup.",
            )

            # Create achievements
            Achievement.objects.create(
                student_profile=profile,
                title="Dean's List",
                description="Achieved Dean's List recognition for Fall 2023 semester with GPA above 3.8",
                achievement_type="academic",
                date_achieved="2023-12-15",
                issuing_organization="Memorial University of Newfoundland",
                certificate_url="",
            )

            Achievement.objects.create(
                student_profile=profile,
                title="Atlantic Canadian Hackathon - 2nd Place",
                description="Developed an AI-powered study assistant app that helps students organize notes and generate practice questions. Won 2nd place out of 50+ teams.",
                achievement_type="competition",
                date_achieved="2024-03-20",
                issuing_organization="Atlantic Tech Alliance",
                certificate_url="https://certificates.atlantictechalliance.ca/hackathon2024/2ndplace",
            )

            Achievement.objects.create(
                student_profile=profile,
                title="AWS Certified Cloud Practitioner",
                description="Earned foundational certification in Amazon Web Services cloud computing concepts and services.",
                achievement_type="certification",
                date_achieved="2024-07-10",
                issuing_organization="Amazon Web Services",
                certificate_url="https://aws.amazon.com/verification/ABC123DEF",
            )

            self.stdout.write(
                self.style.SUCCESS(
                    f"✅ Created comprehensive student profile for '{user.username}'"
                )
            )

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(
                    f"❌ Failed to create student profile for '{user.username}': {e}"
                )
            )
