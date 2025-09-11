from django.urls import path

from . import views

app_name = "web"

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register_choice, name="register_choice"),
    path("register/student/", views.register_student, name="register_student"),
    path(
        "register/employer/",
        views.register_employer_placeholder,
        name="register_employer",
    ),
    path("verify/<uuid:token>/", views.verify_email, name="verify_email"),
    path(
        "verify-email/<str:token>/",
        views.verify_email_signed,
        name="verify_email_signed",
    ),
    path(
        "accounts/resend-verification/",
        views.resend_verification,
        name="resend_verification",
    ),
    path("check-email/", views.check_email, name="check_email"),
    path("terms/", views.terms, name="terms"),
    path("privacy/", views.privacy, name="privacy"),
    path("student/dashboard/", views.student_dashboard, name="student_dashboard"),
    path("employer/dashboard/", views.employer_dashboard, name="employer_dashboard"),
]
