from __future__ import annotations

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase

from .models import (
    Achievement,
    Project,
    Skill,
    StudentProfile,
    StudentRegistrationDraft,
    StudentSkill,
    WorkExperience,
)

User = get_user_model()


class StudentProfileModelTests(TestCase):
    """Tests for the StudentProfile model."""

    def setUp(self) -> None:
        """Create a test user for each test."""
        self.user = User.objects.create_user(
            username="teststudent",
            email="test@mun.ca",
            first_name="Test",
            last_name="Student",
            role="student",
        )

    def test_student_profile_creation(self) -> None:
        """Test creating a basic StudentProfile."""
        profile = StudentProfile.objects.create(user=self.user)

        self.assertEqual(profile.user, self.user)
        self.assertIsNotNone(profile.profile_slug)
        self.assertFalse(profile.profile_completed)
        self.assertEqual(profile.credits_completed, 0)

    def test_profile_slug_generation(self) -> None:
        """Test that profile slug is auto-generated from user name."""
        profile = StudentProfile.objects.create(user=self.user)

        # Should create slug from first and last name
        self.assertEqual(profile.profile_slug, "test_student")

    def test_profile_slug_uniqueness(self) -> None:
        """Test that profile slugs are unique."""
        # Create first profile
        profile1 = StudentProfile.objects.create(user=self.user)

        # Create another user with same name
        user2 = User.objects.create_user(
            username="teststudent2",
            email="test2@mun.ca",
            first_name="Test",
            last_name="Student",
            role="student",
        )
        profile2 = StudentProfile.objects.create(user=user2)

        # Slugs should be different
        self.assertEqual(profile1.profile_slug, "test_student")
        self.assertEqual(profile2.profile_slug, "test_student_1")

    def test_gpa_validation(self) -> None:
        """Test GPA field validation."""
        profile = StudentProfile.objects.create(user=self.user)

        # Valid GPA
        profile.gpa = Decimal("3.75")
        profile.full_clean()  # Should not raise

        # Invalid GPA (too high)
        profile.gpa = Decimal("5.0")
        with self.assertRaises(ValidationError):
            profile.full_clean()

        # Invalid GPA (negative)
        profile.gpa = Decimal("-1.0")
        with self.assertRaises(ValidationError):
            profile.full_clean()

    def test_completion_percentage_empty_profile(self) -> None:
        """Test completion percentage for empty profile."""
        profile = StudentProfile.objects.create(user=self.user)

        # Only has user first/last name from setup
        completion = profile.get_completion_percentage()
        # Should be low since most fields are empty
        self.assertGreaterEqual(completion, 13)  # First name + last name = 2/15 fields
        self.assertLess(completion, 20)

    def test_completion_percentage_full_profile(self) -> None:
        """Test completion percentage for completed profile."""
        profile = StudentProfile.objects.create(
            user=self.user,
            student_id="202412345",
            academic_level="undergraduate",
            department="computer_science",
            major="Computer Science",
            graduation_year=2024,
            phone_number="+1 7095551234",
            address="St. John's, NL",
            date_of_birth="2000-01-01",
            bio="Test bio",
            interests="Programming, AI",
            linkedin_url="https://linkedin.com/in/test",
        )

        # Create a skill to boost completion
        skill = Skill.objects.create(name="python", category="technical")
        StudentSkill.objects.create(
            student_profile=profile, skill=skill, proficiency_level=3
        )

        # Create a project to boost completion
        Project.objects.create(
            student_profile=profile,
            title="Test Project",
            description="A test project",
            technologies_used="Python, Django",
            start_date="2024-01-01",
            role_in_project="Developer",
        )

        completion = profile.get_completion_percentage()
        # Should be high since most fields are filled
        self.assertGreaterEqual(completion, 80)

    def test_str_representation(self) -> None:
        """Test string representation of StudentProfile."""
        profile = StudentProfile.objects.create(user=self.user)
        expected = f"{self.user.get_full_name()} ({self.user.email})"
        self.assertEqual(str(profile), expected)


class SkillModelTests(TestCase):
    """Tests for the Skill model."""

    def test_skill_creation(self) -> None:
        """Test creating a basic skill."""
        skill = Skill.objects.create(
            name="Python Programming",
            category="technical",
            description="Programming in Python language",
        )

        self.assertEqual(
            skill.name, "python programming"
        )  # Should be normalized to lowercase
        self.assertEqual(skill.category, "technical")
        self.assertEqual(skill.description, "Programming in Python language")

    def test_skill_name_normalization(self) -> None:
        """Test that skill names are normalized to lowercase."""
        skill = Skill.objects.create(
            name="  JavaScript   Programming  ", category="technical"
        )

        # Should normalize whitespace and convert to lowercase
        self.assertEqual(skill.name, "javascript programming")

    def test_skill_uniqueness(self) -> None:
        """Test that skills are unique by name and category combination."""
        from django.db import transaction

        Skill.objects.create(name="python", category="technical")

        # Same name, same category should fail
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Skill.objects.create(name="python", category="technical")

        # Same name, different category should work
        Skill.objects.create(name="python", category="language")

    def test_skill_str_representation(self) -> None:
        """Test string representation of Skill."""
        skill = Skill.objects.create(name="python", category="technical")
        self.assertEqual(str(skill), "python (Technical Skills)")


class StudentSkillModelTests(TestCase):
    """Tests for the StudentSkill model."""

    def setUp(self) -> None:
        """Set up test data."""
        self.user = User.objects.create_user(
            username="teststudent", email="test@mun.ca", role="student"
        )
        self.profile = StudentProfile.objects.create(user=self.user)
        self.skill = Skill.objects.create(name="python", category="technical")

    def test_student_skill_creation(self) -> None:
        """Test creating a StudentSkill."""
        student_skill = StudentSkill.objects.create(
            student_profile=self.profile,
            skill=self.skill,
            proficiency_level=3,
            years_of_experience=Decimal("2.5"),
            certification="Python Certified Developer",
            notes="Learned through courses and projects",
        )

        self.assertEqual(student_skill.student_profile, self.profile)
        self.assertEqual(student_skill.skill, self.skill)
        self.assertEqual(student_skill.proficiency_level, 3)
        self.assertEqual(student_skill.years_of_experience, Decimal("2.5"))

    def test_student_skill_uniqueness(self) -> None:
        """Test that a student can't have duplicate skills."""
        StudentSkill.objects.create(
            student_profile=self.profile, skill=self.skill, proficiency_level=3
        )

        # Duplicate should fail
        with self.assertRaises(IntegrityError):
            StudentSkill.objects.create(
                student_profile=self.profile, skill=self.skill, proficiency_level=4
            )

    def test_years_experience_validation(self) -> None:
        """Test years of experience validation."""
        student_skill = StudentSkill(
            student_profile=self.profile,
            skill=self.skill,
            proficiency_level=3,
            years_of_experience=Decimal("-1.0"),  # Invalid
        )

        with self.assertRaises(ValidationError):
            student_skill.full_clean()


class ProjectModelTests(TestCase):
    """Tests for the Project model."""

    def setUp(self) -> None:
        """Set up test data."""
        self.user = User.objects.create_user(
            username="teststudent", email="test@mun.ca", role="student"
        )
        self.profile = StudentProfile.objects.create(user=self.user)

    def test_project_creation(self) -> None:
        """Test creating a project."""
        project = Project.objects.create(
            student_profile=self.profile,
            title="Django Web App",
            description="A web application built with Django",
            technologies_used="Python, Django, Bootstrap",
            project_url="https://example.com",
            github_url="https://github.com/user/project",
            start_date="2024-01-01",
            end_date="2024-06-01",
            is_ongoing=False,
            team_size=3,
            role_in_project="Backend Developer",
        )

        self.assertEqual(project.title, "Django Web App")
        self.assertEqual(project.team_size, 3)
        self.assertFalse(project.is_ongoing)

    def test_ongoing_project(self) -> None:
        """Test ongoing project without end date."""
        project = Project.objects.create(
            student_profile=self.profile,
            title="Ongoing Project",
            description="This project is still in progress",
            technologies_used="React, Node.js",
            start_date="2024-01-01",
            is_ongoing=True,
            team_size=1,
            role_in_project="Full Stack Developer",
        )

        self.assertTrue(project.is_ongoing)
        self.assertIsNone(project.end_date)

    def test_team_size_validation(self) -> None:
        """Test team size validation."""
        project = Project(
            student_profile=self.profile,
            title="Test Project",
            description="Test",
            technologies_used="Test",
            start_date="2024-01-01",
            team_size=0,  # Invalid - must be at least 1
            role_in_project="Developer",
        )

        with self.assertRaises(ValidationError):
            project.full_clean()


class WorkExperienceModelTests(TestCase):
    """Tests for the WorkExperience model."""

    def setUp(self) -> None:
        """Set up test data."""
        self.user = User.objects.create_user(
            username="teststudent", email="test@mun.ca", role="student"
        )
        self.profile = StudentProfile.objects.create(user=self.user)

    def test_work_experience_creation(self) -> None:
        """Test creating work experience."""
        experience = WorkExperience.objects.create(
            student_profile=self.profile,
            organization="Tech Company Inc.",
            position="Software Developer Intern",
            start_date="2023-05-01",
            end_date="2023-08-31",
            is_current=False,
            description="Worked on web applications using Django",
        )

        self.assertEqual(experience.organization, "Tech Company Inc.")
        self.assertEqual(experience.position, "Software Developer Intern")
        self.assertFalse(experience.is_current)

    def test_current_work_experience(self) -> None:
        """Test current work experience without end date."""
        experience = WorkExperience.objects.create(
            student_profile=self.profile,
            organization="Current Company",
            position="Part-time Developer",
            start_date="2024-01-01",
            is_current=True,
            description="Currently working here",
        )

        self.assertTrue(experience.is_current)
        self.assertIsNone(experience.end_date)


class AchievementModelTests(TestCase):
    """Tests for the Achievement model."""

    def setUp(self) -> None:
        """Set up test data."""
        self.user = User.objects.create_user(
            username="teststudent", email="test@mun.ca", role="student"
        )
        self.profile = StudentProfile.objects.create(user=self.user)

    def test_achievement_creation(self) -> None:
        """Test creating an achievement."""
        achievement = Achievement.objects.create(
            student_profile=self.profile,
            title="Dean's List",
            description="Achieved Dean's List for Fall 2023 semester",
            achievement_type="academic",
            date_achieved="2023-12-15",
            issuing_organization="Memorial University of Newfoundland",
            certificate_url="https://example.com/certificate.pdf",
        )

        self.assertEqual(achievement.title, "Dean's List")
        self.assertEqual(achievement.achievement_type, "academic")
        self.assertEqual(
            achievement.issuing_organization, "Memorial University of Newfoundland"
        )

    def test_achievement_ordering(self) -> None:
        """Test that achievements are ordered by date (newest first)."""
        # Create achievements with different dates
        achievement1 = Achievement.objects.create(
            student_profile=self.profile,
            title="First Achievement",
            description="First",
            achievement_type="academic",
            date_achieved="2023-01-01",
            issuing_organization="Org",
        )

        achievement2 = Achievement.objects.create(
            student_profile=self.profile,
            title="Second Achievement",
            description="Second",
            achievement_type="competition",
            date_achieved="2024-01-01",
            issuing_organization="Org",
        )

        # Should be ordered by date (newest first)
        achievements = Achievement.objects.all()
        self.assertEqual(achievements[0], achievement2)  # 2024 first
        self.assertEqual(achievements[1], achievement1)  # 2023 second


class StudentRegistrationDraftModelTests(TestCase):
    """Tests for the StudentRegistrationDraft model."""

    def test_draft_creation(self) -> None:
        """Test creating a registration draft."""
        draft_data = {
            "firstName": "John",
            "lastName": "Doe",
            "phone": "+17095551234",
            "address": "123 Main St",
            "skills": ["python", "django"],
        }

        draft = StudentRegistrationDraft.objects.create(
            email="john@mun.ca", data=draft_data
        )

        self.assertEqual(draft.email, "john@mun.ca")
        self.assertEqual(draft.data["firstName"], "John")
        self.assertEqual(len(draft.data["skills"]), 2)

    def test_draft_str_representation(self) -> None:
        """Test string representation of registration draft."""
        draft = StudentRegistrationDraft.objects.create(email="test@mun.ca", data={})

        str_repr = str(draft)
        self.assertIn("Registration draft for test@mun.ca", str_repr)
        self.assertIn(draft.updated_at.strftime("%Y-%m-%d %H:%M"), str_repr)
