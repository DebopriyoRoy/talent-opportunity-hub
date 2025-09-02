from django.urls import path

from . import views

app_name = "web"

urlpatterns = [
    path("", views.home, name="home"),
    path("register/student/", views.register_student, name="register_student"),
    path("verify/<uuid:token>/", views.verify_email, name="verify_email"),
    path("accounts/resend-verification/", views.resend_verification, name="resend_verification"),
    path("terms/", views.terms, name="terms"),
    path("privacy/", views.privacy, name="privacy"),
]
