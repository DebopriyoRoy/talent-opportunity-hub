from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    # Authentication
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("register/", views.register, name="register"),
    path("create-account/", views.create_account, name="create_account"),
    
    # Email verification
    path("verify/<uuid:token>/", views.verify_email_token, name="verify_email_token"),
    path("email-sent/", views.email_validation_sent, name="email_validation_sent"),
    path("email-verification-required/", views.email_verification_required, name="email_verification_required"),
    
    # Password reset
    path("forgot-password/", views.forgot_password, name="forgot_password"),
    path("reset-password/<uuid:token>/", views.reset_password, name="reset_password"),
    path("password-reset-sent/", views.password_reset_sent, name="password_reset_sent"),
    
    # AJAX endpoints
    path("resend-validation/<int:user_id>/", views.resend_validation, name="resend_validation"),
    path("cancel-validation/<int:user_id>/", views.cancel_validation, name="cancel_validation"),
    
    # Development/Debug views (only work when DEBUG=True)
    path("simulate-email/<uuid:token>/", views.simulate_email, name="simulate_email"),
    path("simulate-password-reset-email/<uuid:token>/", views.simulate_password_reset_email, name="simulate_password_reset_email"),
]