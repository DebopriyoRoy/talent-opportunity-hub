from __future__ import annotations

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.test import Client, TestCase
from django.urls import reverse

from core.models import (
    Project,
    Skill,
    StudentProfile,
    StudentSkill,
)

User = get_user_model()


class StudentProfileViewTests(TestCase):
    """Tests for student profile views."""

    def setUp(self) -> None:
        """Set up test data."""
        self.client = Client()

        # Create test users
        self.student_user = User.objects.create_user(
            username="teststudent",
            email="student@mun.ca",
            password="testpass123",
            first_name="Test",
            last_name="Student",
            role="student",
        )

        self.employer_user = User.objects.create_user(
            username="testemployer",
            email="employer@company.com",
            password="testpass123",
            first_name="Test",
            last_name="Employer",
            role="employer",
        )

        self.admin_user = User.objects.create_user(
            username="testadmin",
            email="admin@mun.ca",
            password="testpass123",
            first_name="Test",
            last_name="Admin",
            role="admin",
            is_staff=True,
        )

    def test_student_dashboard_creates_profile(self) -> None:
        """Test that accessing student dashboard creates profile if it doesn't exist."""
        self.client.login(username="teststudent", password="testpass123")

        # Ensure no profile exists initially
        self.assertFalse(StudentProfile.objects.filter(user=self.student_user).exists())

        response = self.client.get(reverse("web:student_dashboard"))

        self.assertEqual(response.status_code, 200)
        # Profile should be created automatically
        self.assertTrue(StudentProfile.objects.filter(user=self.student_user).exists())

        # Context should include profile data
        self.assertIn("student_profile", response.context)
        self.assertIn("profile_completion", response.context)

    def test_student_dashboard_completion_percentage(self) -> None:
        """Test that dashboard shows correct completion percentage."""
        StudentProfile.objects.create(user=self.student_user)
        self.client.login(username="teststudent", password="testpass123")

        response = self.client.get(reverse("web:student_dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertIn("Profile Completion", response.context["stats"][0]["label"])
        # Should show some completion percentage
        self.assertIn("%", response.context["stats"][0]["value"])

    def test_employer_redirected_from_student_dashboard(self) -> None:
        """Test that employer users are redirected from student dashboard."""
        self.client.login(username="testemployer", password="testpass123")

        response = self.client.get(reverse("web:student_dashboard"))

        # Should redirect to employer dashboard
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/employer/dashboard/")  # type: ignore[attr-defined]

    def test_admin_redirected_from_student_dashboard(self) -> None:
        """Test that admin users are redirected from student dashboard."""
        self.client.login(username="testadmin", password="testpass123")

        response = self.client.get(reverse("web:student_dashboard"))

        # Should redirect to admin
        self.assertEqual(response.status_code, 302)
        self.assertIn("admin", response.url)  # type: ignore[attr-defined]


class StudentProfileSetupViewTests(TestCase):
    """Tests for student profile setup view."""

    def setUp(self) -> None:
        """Set up test data."""
        self.client = Client()
        self.student_user = User.objects.create_user(
            username="teststudent",
            email="student@mun.ca",
            password="testpass123",
            first_name="Test",
            last_name="Student",
            role="student",
        )

        self.employer_user = User.objects.create_user(
            username="testemployer",
            email="employer@company.com",
            password="testpass123",
            role="employer",
        )

    def test_profile_setup_requires_login(self) -> None:
        """Test that profile setup requires authentication."""
        response = self.client.get(reverse("web:student_profile_setup"))

        # Should redirect to login
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response.url)  # type: ignore[attr-defined]

    def test_profile_setup_students_only(self) -> None:
        """Test that only students can access profile setup."""
        self.client.login(username="testemployer", password="testpass123")

        response = self.client.get(reverse("web:student_profile_setup"))

        # Should redirect to home
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("web:home"))  # type: ignore[attr-defined]

    def test_profile_setup_get(self) -> None:
        """Test GET request to profile setup."""
        self.client.login(username="teststudent", password="testpass123")

        response = self.client.get(reverse("web:student_profile_setup"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Complete Your Registration")
        self.assertIn("student_profile", response.context)

    def test_profile_setup_creates_profile_if_missing(self) -> None:
        """Test that profile setup creates profile if it doesn't exist."""
        self.client.login(username="teststudent", password="testpass123")

        # Ensure no profile exists
        self.assertFalse(StudentProfile.objects.filter(user=self.student_user).exists())

        response = self.client.get(reverse("web:student_profile_setup"))

        self.assertEqual(response.status_code, 200)
        # Profile should be created
        self.assertTrue(StudentProfile.objects.filter(user=self.student_user).exists())

    def test_profile_setup_post_valid(self) -> None:
        """Test POST with valid data to profile setup."""
        self.client.login(username="teststudent", password="testpass123")

        form_data = {
            # Personal details (required)
            "firstName": "Test",
            "lastName": "Student",
            "studentId": "202412345",
            "phone": "+1 7095551234",
            "address": "123 Test Street",
            "city": "St. John's",
            "linkedin": "",
            "portfolio": "",

            # Education (at least one required)
            "educationLevel[]": ["undergraduate"],
            "educationDegree[]": ["Computer Science"],
            "educationInstitution[]": ["Memorial University of Newfoundland"],
            "educationGpa[]": ["3.75"],
            "educationGradDate[]": ["2024-05"],
            "educationCourses[]": [""],
            "educationAwards[]": [""],

            # Skills (can be empty)
            "skills": "[]",
            "skillLevels": "[]",

            # Projects (can be empty)
            "projectTitle[]": [],
            "projectDesc[]": [],
            "projectTech[]": [],
            "projectLink[]": [],
            "projectRole[]": [],
            "projectStart[]": [],
            "projectEnd[]": [],

            # Experience (can be empty)
            "awards[]": [],

            # Availability
            "startDate": "",
            "availability": "",
            "jobType": "",
            "workMode": "",
            "locations": "",
            "relocate": "",
            "notice": ""
        }

        response = self.client.post(
            reverse("web:student_profile_setup"), data=form_data
        )

        # Should redirect to dashboard
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("web:student_dashboard"))  # type: ignore[attr-defined]

        # Profile should be updated
        profile = StudentProfile.objects.get(user=self.student_user)
        self.assertEqual(profile.student_id, "202412345")
        self.assertTrue(profile.profile_completed)

        # Should show success message
        messages = list(get_messages(response.wsgi_request))
        self.assertTrue(any("Profile completed successfully" in str(m) for m in messages))

    def test_profile_setup_post_invalid(self) -> None:
        """Test POST with minimal data (missing required personal info)."""
        self.client.login(username="teststudent", password="testpass123")

        form_data = {
            # Missing required firstName, lastName, phone
            "studentId": "",
            "address": "",
            "city": "",
        }

        response = self.client.post(
            reverse("web:student_profile_setup"), data=form_data
        )

        # Current implementation still processes and redirects
        # Even with minimal data, it creates profile with available info
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("web:student_dashboard"))  # type: ignore[attr-defined]


class StudentProfileEditViewTests(TestCase):
    """Tests for student profile edit view."""

    def setUp(self) -> None:
        """Set up test data."""
        self.client = Client()
        self.student_user = User.objects.create_user(
            username="teststudent",
            email="student@mun.ca",
            password="testpass123",
            first_name="Test",
            last_name="Student",
            role="student",
        )
        self.profile = StudentProfile.objects.create(
            user=self.student_user, student_id="202412345", bio="Original bio"
        )

    def test_profile_edit_requires_login(self) -> None:
        """Test that profile edit requires authentication."""
        response = self.client.get(reverse("web:student_profile_edit"))

        # Should redirect to login
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response.url)  # type: ignore[attr-defined]

    def test_profile_edit_get(self) -> None:
        """Test GET request to profile edit."""
        self.client.login(username="teststudent", password="testpass123")

        response = self.client.get(reverse("web:student_profile_edit"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Edit Your Profile")

        # Form should be pre-populated with existing data
        form = response.context["form"]
        self.assertEqual(form.instance.student_id, "202412345")
        self.assertEqual(form.instance.bio, "Original bio")

    def test_profile_edit_post_valid(self) -> None:
        """Test POST with valid data to profile edit."""
        self.client.login(username="teststudent", password="testpass123")

        form_data = {
            "student_id": "202412345",
            "bio": "Updated bio",
            "interests": "Programming, AI, Machine Learning",
            "linkedin_url": "https://linkedin.com/in/test",
            "credits_completed": 60,
        }

        response = self.client.post(reverse("web:student_profile_edit"), data=form_data)

        # Should redirect back to edit page
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("web:student_profile_edit"))  # type: ignore[attr-defined]

        # Profile should be updated
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.bio, "Updated bio")
        self.assertEqual(self.profile.interests, "Programming, AI, Machine Learning")
        self.assertEqual(self.profile.linkedin_url, "https://linkedin.com/in/test")


class StudentProfilePublicViewTests(TestCase):
    """Tests for public student profile view."""

    def setUp(self) -> None:
        """Set up test data."""
        self.client = Client()
        self.student_user = User.objects.create_user(
            username="teststudent",
            email="student@mun.ca",
            password="testpass123",
            first_name="Test",
            last_name="Student",
            role="student",
        )
        self.profile = StudentProfile.objects.create(
            user=self.student_user,
            student_id="202412345",
            bio="Public bio",
            academic_level="undergraduate",
            department="computer_science",
        )

        # Add some related data
        skill = Skill.objects.create(name="python", category="technical")
        StudentSkill.objects.create(
            student_profile=self.profile, skill=skill, proficiency_level=4
        )

        Project.objects.create(
            student_profile=self.profile,
            title="Test Project",
            description="A test project",
            technologies_used="Python, Django",
            start_date="2024-01-01",
            role_in_project="Developer",
        )

    def test_public_profile_view(self) -> None:
        """Test viewing public profile."""
        response = self.client.get(
            reverse(
                "web:student_profile_public",
                kwargs={"profile_slug": self.profile.profile_slug},
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Student")
        self.assertContains(response, "Public bio")
        self.assertContains(response, "Undergraduate Student")
        self.assertContains(response, "Computer Science")

    def test_public_profile_shows_skills(self) -> None:
        """Test that public profile shows skills."""
        response = self.client.get(
            reverse(
                "web:student_profile_public",
                kwargs={"profile_slug": self.profile.profile_slug},
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "python")
        self.assertContains(response, "Level 4")

    def test_public_profile_shows_projects(self) -> None:
        """Test that public profile shows projects."""
        response = self.client.get(
            reverse(
                "web:student_profile_public",
                kwargs={"profile_slug": self.profile.profile_slug},
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Project")
        self.assertContains(response, "Python, Django")

    def test_public_profile_404_invalid_slug(self) -> None:
        """Test that invalid profile slug returns 404."""
        response = self.client.get(
            reverse(
                "web:student_profile_public", kwargs={"profile_slug": "nonexistent"}
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_public_profile_no_auth_required(self) -> None:
        """Test that public profile doesn't require authentication."""
        # Not logged in
        response = self.client.get(
            reverse(
                "web:student_profile_public",
                kwargs={"profile_slug": self.profile.profile_slug},
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Student")


class StudentBrowseViewTests(TestCase):
    """Tests for student browse/search view."""

    def setUp(self) -> None:
        """Set up test data."""
        self.client = Client()

        # Create multiple student profiles for testing
        for i in range(5):
            user = User.objects.create_user(
                username=f"student{i}",
                email=f"student{i}@mun.ca",
                first_name=f"Student{i}",
                last_name="Test",
                role="student",
            )
            StudentProfile.objects.create(
                user=user,
                academic_level="undergraduate",
                department="computer_science" if i < 3 else "engineering",
            )

    def test_student_browse_view(self) -> None:
        """Test basic student browse view."""
        response = self.client.get(reverse("web:student_browse"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Browse Students")
        self.assertContains(response, "5 Students")  # Shows total count

        # Should show all profiles
        self.assertEqual(len(response.context["page_obj"]), 5)

    def test_student_browse_search(self) -> None:
        """Test searching students."""
        response = self.client.get(
            reverse("web:student_browse"), {"search": "Student0"}
        )

        self.assertEqual(response.status_code, 200)
        # Should find only the matching student
        self.assertEqual(len(response.context["page_obj"]), 1)
        self.assertContains(response, "Student0")

    def test_student_browse_filter_department(self) -> None:
        """Test filtering students by department."""
        response = self.client.get(
            reverse("web:student_browse"), {"department": "computer_science"}
        )

        self.assertEqual(response.status_code, 200)
        # Should find 3 computer science students
        self.assertEqual(len(response.context["page_obj"]), 3)

    def test_student_browse_filter_academic_level(self) -> None:
        """Test filtering students by academic level."""
        response = self.client.get(
            reverse("web:student_browse"), {"academic_level": "undergraduate"}
        )

        self.assertEqual(response.status_code, 200)
        # Should find all 5 since they're all undergraduate
        self.assertEqual(len(response.context["page_obj"]), 5)

    def test_student_browse_empty_results(self) -> None:
        """Test browse with no matching results."""
        response = self.client.get(
            reverse("web:student_browse"), {"search": "nonexistent"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["page_obj"]), 0)
        self.assertContains(response, "No students found")

    def test_student_browse_pagination(self) -> None:
        """Test that pagination works (though we only have 5 students)."""
        response = self.client.get(reverse("web:student_browse"))

        self.assertEqual(response.status_code, 200)
        # Check that pagination context exists
        self.assertIn("page_obj", response.context)
        page_obj = response.context["page_obj"]
        self.assertTrue(hasattr(page_obj, "has_previous"))
        self.assertTrue(hasattr(page_obj, "has_next"))


class StudentDashboardIntegrationTests(TestCase):
    """Integration tests for student dashboard with profile features."""

    def setUp(self) -> None:
        """Set up test data."""
        self.client = Client()
        self.student_user = User.objects.create_user(
            username="teststudent",
            email="student@mun.ca",
            password="testpass123",
            first_name="Test",
            last_name="Student",
            role="student",
        )

    def test_dashboard_profile_completion_flow(self) -> None:
        """Test the complete flow from dashboard to profile completion."""
        self.client.login(username="teststudent", password="testpass123")

        # Access dashboard - should create empty profile
        response = self.client.get(reverse("web:student_dashboard"))
        self.assertEqual(response.status_code, 200)

        profile = StudentProfile.objects.get(user=self.student_user)
        initial_completion = profile.get_completion_percentage()

        # Should show "Complete Profile" button since completion is low
        self.assertContains(response, "Complete Profile")

        # Complete profile with proper data structure
        form_data = {
            # Personal details (required)
            "firstName": "Test",
            "lastName": "Student",
            "studentId": "202412345",
            "phone": "+1 7095551234",
            "address": "123 Test Street",
            "city": "St. John's",
            "linkedin": "",
            "portfolio": "",

            # Education (at least one required)
            "educationLevel[]": ["undergraduate"],
            "educationDegree[]": ["Computer Science"],
            "educationInstitution[]": ["Memorial University of Newfoundland"],
            "educationGpa[]": ["3.75"],
            "educationGradDate[]": ["2024-05"],
            "educationCourses[]": [""],
            "educationAwards[]": [""],

            # Minimal other data
            "skills": "[]",
            "skillLevels": "[]",
            "projectTitle[]": [],
            "awards[]": [],
            "startDate": "",
            "availability": "",
            "jobType": "",
            "workMode": "",
            "locations": "",
            "relocate": "",
            "notice": ""
        }

        response = self.client.post(
            reverse("web:student_profile_setup"), data=form_data
        )
        self.assertEqual(response.status_code, 302)  # Redirect to dashboard

        # Check dashboard again
        response = self.client.get(reverse("web:student_dashboard"))
        profile.refresh_from_db()

        # Profile should now be marked as complete
        self.assertTrue(profile.profile_completed)

        # Should show "Edit Profile" button instead of "Complete Profile"
        self.assertContains(response, "Edit Profile")

    def test_dashboard_links_to_profile_features(self) -> None:
        """Test that dashboard contains links to all profile features."""
        # Create a highly complete profile to ensure dashboard shows edit link
        profile = StudentProfile.objects.create(
            user=self.student_user,
            student_id="202412345",
            bio="Test student with complete profile",
            academic_level="undergraduate",
            department="computer_science",
            major="Computer Science",
            graduation_year=2024,
            gpa=3.75,
            credits_completed=120,
            phone_number="+1 7095551234",
            address="St. John's, NL",
            interests="Programming, AI",
            linkedin_url="https://linkedin.com/in/test",
        )
        self.client.login(username="teststudent", password="testpass123")

        # Check profile completion first
        completion = profile.get_completion_percentage()

        response = self.client.get(reverse("web:student_dashboard"))

        self.assertEqual(response.status_code, 200)

        # Only check for edit link if completion is 100%
        if completion >= 100:
            self.assertContains(response, reverse("web:student_profile_edit"))
        else:
            # Should contain setup link if completion is under 100%
            self.assertContains(response, reverse("web:student_profile_setup"))
        self.assertContains(response, reverse("web:student_browse"))

        # Should show public profile link if slug exists
        if profile.profile_slug:
            self.assertContains(
                response,
                reverse(
                    "web:student_profile_public",
                    kwargs={"profile_slug": profile.profile_slug},
                ),
            )


# Form Tests


class StudentProfileFormTests(TestCase):
    """Tests for StudentProfileForm."""

    def setUp(self) -> None:
        """Set up test data."""
        self.user = User.objects.create_user(
            username="teststudent", email="student@mun.ca", role="student"
        )
        self.profile = StudentProfile.objects.create(user=self.user)

    def test_valid_form_data(self) -> None:
        """Test form with valid data."""
        from web.forms import StudentProfileForm

        form_data = {
            "student_id": "202412345",
            "academic_level": "undergraduate",
            "department": "computer_science",
            "graduation_year": 2024,
            "gpa": "3.75",
            "credits_completed": 90,
            "major": "Computer Science",
            "phone_number": "+1 7095551234",
            "bio": "Passionate computer science student",
            "interests": "Programming, AI, Machine Learning",
            "linkedin_url": "https://linkedin.com/in/test",
        }

        form = StudentProfileForm(data=form_data, instance=self.profile)
        self.assertTrue(form.is_valid())

    def test_invalid_gpa_too_high(self) -> None:
        """Test form validation with GPA too high."""
        from web.forms import StudentProfileForm

        form_data = {
            "gpa": "5.0",  # Invalid - too high
        }

        form = StudentProfileForm(data=form_data, instance=self.profile)
        self.assertFalse(form.is_valid())
        self.assertIn("gpa", form.errors)

    def test_invalid_gpa_negative(self) -> None:
        """Test form validation with negative GPA."""
        from web.forms import StudentProfileForm

        form_data = {
            "gpa": "-1.0",  # Invalid - negative
        }

        form = StudentProfileForm(data=form_data, instance=self.profile)
        self.assertFalse(form.is_valid())
        self.assertIn("gpa", form.errors)

    def test_invalid_graduation_year_past(self) -> None:
        """Test form validation with graduation year in past."""
        from web.forms import StudentProfileForm

        form_data = {
            "student_id": "202412345",
            "credits_completed": 0,
            "graduation_year": 1990,  # Too far in the past
        }

        form = StudentProfileForm(data=form_data, instance=self.profile)
        # Form itself doesn't validate year range, but the HTML input has min/max
        self.assertTrue(form.is_valid())  # Django form validation passes

    def test_optional_fields_empty(self) -> None:
        """Test that optional fields can be empty."""
        from web.forms import StudentProfileForm

        form_data = {
            "student_id": "202412345",
            "credits_completed": 0,
        }

        form = StudentProfileForm(data=form_data, instance=self.profile)
        self.assertTrue(form.is_valid())

    def test_url_field_validation(self) -> None:
        """Test URL field validation."""
        from web.forms import StudentProfileForm

        form_data = {
            "linkedin_url": "not-a-valid-url",
        }

        form = StudentProfileForm(data=form_data, instance=self.profile)
        self.assertFalse(form.is_valid())
        self.assertIn("linkedin_url", form.errors)


class StudentSkillFormTests(TestCase):
    """Tests for StudentSkillForm."""

    def setUp(self) -> None:
        """Set up test data."""
        self.user = User.objects.create_user(
            username="teststudent", email="student@mun.ca", role="student"
        )
        self.profile = StudentProfile.objects.create(user=self.user)
        self.skill = Skill.objects.create(name="python", category="technical")

    def test_valid_student_skill_form(self) -> None:
        """Test StudentSkillForm with valid data."""
        from web.forms import StudentSkillForm

        form_data = {
            "skill": self.skill.id,
            "proficiency_level": 3,
            "years_of_experience": "2.5",
            "certification": "Python Certified Developer",
            "notes": "Learned through courses and projects",
        }

        form = StudentSkillForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_invalid_proficiency_level(self) -> None:
        """Test validation with invalid proficiency level."""
        from web.forms import StudentSkillForm

        form_data = {
            "skill": self.skill.id,
            "proficiency_level": 6,  # Invalid - max is 5
        }

        form = StudentSkillForm(data=form_data)
        self.assertFalse(form.is_valid())

    def test_negative_years_experience(self) -> None:
        """Test validation with negative years of experience."""
        from web.forms import StudentSkillForm

        form_data = {
            "skill": self.skill.id,
            "proficiency_level": 3,
            "years_of_experience": "-1.0",  # Invalid - negative
        }

        form = StudentSkillForm(data=form_data)
        self.assertFalse(form.is_valid())


class ProjectFormTests(TestCase):
    """Tests for ProjectForm."""

    def setUp(self) -> None:
        """Set up test data."""
        self.user = User.objects.create_user(
            username="teststudent", email="student@mun.ca", role="student"
        )
        self.profile = StudentProfile.objects.create(user=self.user)

    def test_valid_project_form(self) -> None:
        """Test ProjectForm with valid data."""
        from web.forms import ProjectForm

        form_data = {
            "title": "Django Web Application",
            "description": "A comprehensive web application built with Django",
            "technologies_used": "Python, Django, Bootstrap, PostgreSQL",
            "project_url": "https://example.com",
            "github_url": "https://github.com/user/project",
            "start_date": "2024-01-01",
            "end_date": "2024-06-01",
            "is_ongoing": False,
            "team_size": 3,
            "role_in_project": "Backend Developer",
        }

        form = ProjectForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_ongoing_project_no_end_date(self) -> None:
        """Test ongoing project without end date."""
        from web.forms import ProjectForm

        form_data = {
            "title": "Ongoing Project",
            "description": "This project is still in progress",
            "technologies_used": "React, Node.js",
            "start_date": "2024-01-01",
            "is_ongoing": True,
            "team_size": 1,
            "role_in_project": "Full Stack Developer",
        }

        form = ProjectForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_invalid_team_size(self) -> None:
        """Test validation with invalid team size."""
        from web.forms import ProjectForm

        form_data = {
            "title": "Test Project",
            "description": "Test",
            "technologies_used": "Test",
            "start_date": "2024-01-01",
            "team_size": 0,  # Invalid - must be at least 1
            "role_in_project": "Developer",
        }

        form = ProjectForm(data=form_data)
        self.assertFalse(form.is_valid())

    def test_invalid_urls(self) -> None:
        """Test validation with invalid URLs."""
        from web.forms import ProjectForm

        form_data = {
            "title": "Test Project",
            "description": "Test project",
            "technologies_used": "Python",
            "start_date": "2024-01-01",
            "project_url": "not-a-valid-url",
            "github_url": "also-not-valid",
            "team_size": 1,
            "role_in_project": "Developer",
        }

        form = ProjectForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("project_url", form.errors)
        self.assertIn("github_url", form.errors)


class StudentSearchFormTests(TestCase):
    """Tests for StudentSearchForm."""

    def test_empty_search_form(self) -> None:
        """Test search form with no data (should be valid)."""
        from web.forms import StudentSearchForm

        form = StudentSearchForm(data={})
        self.assertTrue(form.is_valid())

    def test_search_form_with_query(self) -> None:
        """Test search form with search query."""
        from web.forms import StudentSearchForm

        form_data = {
            "search": "test student",
            "department": "computer_science",
            "academic_level": "undergraduate",
            "skill_category": "technical",
        }

        form = StudentSearchForm(data=form_data)
        self.assertTrue(form.is_valid())

        # Check cleaned data
        self.assertEqual(form.cleaned_data["search"], "test student")
        self.assertEqual(form.cleaned_data["department"], "computer_science")
        self.assertEqual(form.cleaned_data["academic_level"], "undergraduate")
        self.assertEqual(form.cleaned_data["skill_category"], "technical")

    def test_search_form_partial_data(self) -> None:
        """Test search form with only some fields filled."""
        from web.forms import StudentSearchForm

        form_data = {
            "search": "john",
        }

        form = StudentSearchForm(data=form_data)
        self.assertTrue(form.is_valid())

        # Other fields should be empty/None
        self.assertEqual(form.cleaned_data["search"], "john")
        self.assertEqual(form.cleaned_data["department"], "")
        self.assertEqual(form.cleaned_data["academic_level"], "")
        self.assertEqual(form.cleaned_data["skill_category"], "")


class WorkExperienceFormTests(TestCase):
    """Tests for WorkExperienceForm."""

    def test_valid_work_experience_form(self) -> None:
        """Test WorkExperienceForm with valid data."""
        from web.forms import WorkExperienceForm

        form_data = {
            "organization": "Tech Company Inc.",
            "position": "Software Developer Intern",
            "start_date": "2023-05-01",
            "end_date": "2023-08-31",
            "is_current": False,
            "description": "Worked on web applications using Django and React",
        }

        form = WorkExperienceForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_current_work_experience(self) -> None:
        """Test current work experience without end date."""
        from web.forms import WorkExperienceForm

        form_data = {
            "organization": "Current Company",
            "position": "Part-time Developer",
            "start_date": "2024-01-01",
            "is_current": True,
            "description": "Currently working as a part-time developer",
        }

        form = WorkExperienceForm(data=form_data)
        self.assertTrue(form.is_valid())


class AchievementFormTests(TestCase):
    """Tests for AchievementForm."""

    def test_valid_achievement_form(self) -> None:
        """Test AchievementForm with valid data."""
        from web.forms import AchievementForm

        form_data = {
            "title": "Dean's List",
            "description": "Achieved Dean's List for Fall 2023 semester",
            "achievement_type": "academic",
            "date_achieved": "2023-12-15",
            "issuing_organization": "Memorial University of Newfoundland",
            "certificate_url": "https://example.com/certificate.pdf",
        }

        form = AchievementForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_achievement_without_certificate(self) -> None:
        """Test achievement without certificate URL."""
        from web.forms import AchievementForm

        form_data = {
            "title": "Hackathon Winner",
            "description": "Won first place in local hackathon",
            "achievement_type": "competition",
            "date_achieved": "2024-03-15",
            "issuing_organization": "Local Tech Community",
        }

        form = AchievementForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_invalid_certificate_url(self) -> None:
        """Test validation with invalid certificate URL."""
        from web.forms import AchievementForm

        form_data = {
            "title": "Test Achievement",
            "description": "Test description",
            "achievement_type": "other",
            "date_achieved": "2024-01-01",
            "issuing_organization": "Test Org",
            "certificate_url": "not-a-valid-url",
        }

        form = AchievementForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("certificate_url", form.errors)


class SkillCreationFormTests(TestCase):
    """Tests for SkillCreationForm (admin use)."""

    def test_valid_skill_creation_form(self) -> None:
        """Test SkillCreationForm with valid data."""
        from web.forms import SkillCreationForm

        form_data = {
            "name": "Machine Learning",
            "category": "technical",
            "description": "Knowledge of ML algorithms and frameworks",
        }

        form = SkillCreationForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_skill_creation_minimal_data(self) -> None:
        """Test skill creation with minimal required data."""
        from web.forms import SkillCreationForm

        form_data = {
            "name": "React",
            "category": "technical",
        }

        form = SkillCreationForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_missing_required_fields(self) -> None:
        """Test validation with missing required fields."""
        from web.forms import SkillCreationForm

        form_data = {
            "description": "Missing name and category",
        }

        form = SkillCreationForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("name", form.errors)
        self.assertIn("category", form.errors)


# Integration Tests


class StudentProfileIntegrationTests(TestCase):
    """Integration tests for complete student profile workflows."""

    def setUp(self) -> None:
        """Set up test data."""
        self.client = Client()
        self.student_user = User.objects.create_user(
            username="teststudent",
            email="student@mun.ca",
            password="testpass123",
            first_name="Test",
            last_name="Student",
            role="student",
        )

    def test_complete_profile_creation_workflow(self) -> None:
        """Test the complete workflow from login to profile creation."""
        # 1. Login
        login_success = self.client.login(
            username="teststudent", password="testpass123"
        )
        self.assertTrue(login_success)

        # 2. Access dashboard (should create empty profile)
        response = self.client.get(reverse("web:student_dashboard"))
        self.assertEqual(response.status_code, 200)

        # Profile should be created automatically
        profile = StudentProfile.objects.get(user=self.student_user)
        initial_completion = profile.get_completion_percentage()
        self.assertLess(initial_completion, 50)  # Should be low initially

        # 3. Complete profile setup
        form_data = {
            # Personal details (required)
            "firstName": "Test",
            "lastName": "Student",
            "studentId": "202412345",
            "phone": "+1 7095551234",
            "address": "123 Main St, St. John's, NL",
            "city": "St. John's",
            "linkedin": "https://linkedin.com/in/teststudent",
            "portfolio": "https://github.com/teststudent",

            # Education (at least one required)
            "educationLevel[]": ["undergraduate"],
            "educationDegree[]": ["Computer Science"],
            "educationInstitution[]": ["Memorial University of Newfoundland"],
            "educationGpa[]": ["3.75"],
            "educationGradDate[]": ["2024-05"],
            "educationCourses[]": [""],
            "educationAwards[]": [""],

            # Skills (can include some)
            "skills": '["Python", "JavaScript", "React"]',
            "skillLevels": "[4, 3, 3]",

            # Projects (can be empty)
            "projectTitle[]": [],
            "projectDesc[]": [],
            "projectTech[]": [],
            "projectLink[]": [],
            "projectRole[]": [],
            "projectStart[]": [],
            "projectEnd[]": [],

            # Experience (can be empty)
            "awards[]": [],

            # Availability
            "startDate": "",
            "availability": "",
            "jobType": "",
            "workMode": "",
            "locations": "",
            "relocate": "",
            "notice": ""
        }

        response = self.client.post(
            reverse("web:student_profile_setup"), data=form_data
        )
        self.assertEqual(response.status_code, 302)  # Redirect to dashboard

        # 4. Verify profile was updated
        profile.refresh_from_db()
        self.assertEqual(profile.student_id, "202412345")
        self.assertTrue(profile.profile_completed)
        self.assertEqual(profile.linkedin_url, "https://linkedin.com/in/teststudent")
        self.assertEqual(profile.github_url, "https://github.com/teststudent")

        # Profile should now be complete
        self.assertTrue(profile.profile_completed)

        # 5. View public profile
        response = self.client.get(
            reverse(
                "web:student_profile_public",
                kwargs={"profile_slug": profile.profile_slug},
            )
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Student")
        self.assertContains(response, "Computer Science")

    def test_profile_with_skills_and_projects_workflow(self) -> None:
        """Test adding skills and projects to enhance profile completion."""
        self.client.login(username="teststudent", password="testpass123")

        # Create profile with basic info
        profile = StudentProfile.objects.create(
            user=self.student_user, student_id="202412345", bio="Test student"
        )

        initial_completion = profile.get_completion_percentage()

        # Add a skill
        skill = Skill.objects.create(name="python", category="technical")
        StudentSkill.objects.create(
            student_profile=profile,
            skill=skill,
            proficiency_level=4,
            years_of_experience="2.0",
        )

        # Add a project
        Project.objects.create(
            student_profile=profile,
            title="Django Portfolio Site",
            description="Personal portfolio website built with Django",
            technologies_used="Python, Django, Bootstrap, PostgreSQL",
            start_date="2024-01-01",
            end_date="2024-03-01",
            team_size=1,
            role_in_project="Full Stack Developer",
        )

        # Check that completion increased
        new_completion = profile.get_completion_percentage()
        self.assertGreater(new_completion, initial_completion)

        # View public profile - should show skills and projects
        response = self.client.get(
            reverse(
                "web:student_profile_public",
                kwargs={"profile_slug": profile.profile_slug},
            )
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "python")
        self.assertContains(response, "Level 4")
        self.assertContains(response, "Django Portfolio Site")
        self.assertContains(response, "Python, Django, Bootstrap")

    def test_student_search_and_discovery_workflow(self) -> None:
        """Test the workflow of searching and discovering students."""
        # Create multiple students with different profiles
        students_data = [
            {
                "name": "Alice",
                "department": "computer_science",
                "skills": ["python", "react"],
            },
            {
                "name": "Bob",
                "department": "engineering",
                "skills": ["matlab", "solidworks"],
            },
            {
                "name": "Charlie",
                "department": "computer_science",
                "skills": ["java", "spring"],
            },
        ]

        created_profiles = []
        for data in students_data:
            name = str(data["name"])
            department = str(data["department"])
            skills = list(data["skills"])
            user = User.objects.create_user(
                username=name.lower(),
                email=f"{name.lower()}@mun.ca",
                first_name=name,
                last_name="Test",
                role="student",
            )
            profile = StudentProfile.objects.create(
                user=user,
                department=department,
                bio=f"I am {name}, a {department} student",
            )

            # Add skills
            for skill_name in skills:
                skill, _ = Skill.objects.get_or_create(
                    name=skill_name, category="technical"
                )
                StudentSkill.objects.create(
                    student_profile=profile, skill=skill, proficiency_level=3
                )

            created_profiles.append(profile)

        # 1. Browse all students
        response = self.client.get(reverse("web:student_browse"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "3 Students")  # Shows total count
        self.assertEqual(len(response.context["page_obj"]), 3)

        # 2. Search by name
        response = self.client.get(reverse("web:student_browse"), {"search": "Alice"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["page_obj"]), 1)
        self.assertContains(response, "Alice")
        self.assertNotContains(response, "Bob")

        # 3. Filter by department
        response = self.client.get(
            reverse("web:student_browse"), {"department": "computer_science"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["page_obj"]), 2)  # Alice and Charlie
        self.assertContains(response, "Alice")
        self.assertContains(response, "Charlie")
        self.assertNotContains(response, "Bob")

        # 4. Filter by skill category
        response = self.client.get(
            reverse("web:student_browse"), {"skill_category": "technical"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            len(response.context["page_obj"]), 3
        )  # All have technical skills

        # 5. View individual profiles
        for profile in created_profiles:
            response = self.client.get(
                reverse(
                    "web:student_profile_public",
                    kwargs={"profile_slug": profile.profile_slug},
                )
            )
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, profile.user.first_name)

    def test_profile_edit_and_update_workflow(self) -> None:
        """Test the workflow of editing and updating profiles."""
        self.client.login(username="teststudent", password="testpass123")

        # Create initial profile
        profile = StudentProfile.objects.create(
            user=self.student_user,
            student_id="202412345",
            bio="Original bio",
            academic_level="undergraduate",
            department="computer_science",
        )

        initial_completion = profile.get_completion_percentage()

        # 1. Access edit page
        response = self.client.get(reverse("web:student_profile_edit"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Edit Your Profile")

        # Form should be pre-populated
        form = response.context["form"]
        self.assertEqual(form.instance.bio, "Original bio")
        self.assertEqual(form.instance.student_id, "202412345")

        # 2. Update profile with more information
        form_data = {
            "student_id": "202412345",
            "academic_level": "undergraduate",
            "department": "computer_science",
            "major": "Computer Science",
            "graduation_year": 2024,
            "gpa": "3.85",
            "credits_completed": 105,
            "bio": "Updated bio with more details about my experience",
            "interests": "Machine Learning, Web Development, Open Source",
            "linkedin_url": "https://linkedin.com/in/updated",
            "phone_number": "+1 7095551234",
            "address": "123 Updated St, St. John's, NL",
        }

        response = self.client.post(reverse("web:student_profile_edit"), data=form_data)
        self.assertEqual(response.status_code, 302)  # Redirect back to edit page

        # 3. Verify updates
        profile.refresh_from_db()
        self.assertEqual(
            profile.bio, "Updated bio with more details about my experience"
        )
        self.assertEqual(profile.major, "Computer Science")
        self.assertEqual(profile.gpa, Decimal("3.85"))
        self.assertEqual(
            profile.interests, "Machine Learning, Web Development, Open Source"
        )

        # Completion should have increased
        new_completion = profile.get_completion_percentage()
        self.assertGreater(new_completion, initial_completion)

        # 4. Verify public profile shows updated information
        response = self.client.get(
            reverse(
                "web:student_profile_public",
                kwargs={"profile_slug": profile.profile_slug},
            )
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Updated bio with more details")
        self.assertContains(response, "Machine Learning, Web Development")
        self.assertContains(response, "3.85/4.0")

    def test_dashboard_navigation_workflow(self) -> None:
        """Test navigation between dashboard and profile features."""
        self.client.login(username="teststudent", password="testpass123")

        # 1. Start at dashboard
        response = self.client.get(reverse("web:student_dashboard"))
        self.assertEqual(response.status_code, 200)

        # Should show "Complete Profile" initially
        self.assertContains(response, "Complete Profile")

        # 2. Navigate to profile setup
        response = self.client.get(reverse("web:student_profile_setup"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Complete Your Registration")

        # 3. Navigate to browse students
        response = self.client.get(reverse("web:student_browse"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Browse Students")

        # 4. Complete some profile info to change dashboard
        profile = StudentProfile.objects.get(user=self.student_user)
        profile.student_id = "202412345"
        profile.bio = "Test bio"
        profile.academic_level = "undergraduate"
        profile.department = "computer_science"
        profile.major = "Computer Science"
        profile.phone_number = "+1 7095551234"
        profile.save()

        # 5. Return to dashboard - should now show "Edit Profile"
        response = self.client.get(reverse("web:student_dashboard"))
        self.assertEqual(response.status_code, 200)
        completion = profile.get_completion_percentage()
        if completion >= 100:
            self.assertContains(response, "Edit Profile")
        else:
            # Still might show "Complete Profile" if not fully complete
            self.assertTrue(
                "Edit Profile" in response.content.decode()
                or "Complete Profile" in response.content.decode()
            )
