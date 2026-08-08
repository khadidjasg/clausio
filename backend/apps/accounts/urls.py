from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    ChangePasswordView,
    ConfirmEmailChangeView,
    DeleteAccountView,
    EmailTokenObtainPairView,
    ForgotPasswordView,
    GithubAuthView,
    GoogleAuthView,
    MeView,
    RegisterView,
    RequestEmailChangeView,
    ResendVerificationEmailView,
    ResetPasswordView,
    VerifyEmailView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", EmailTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("me/", MeView.as_view(), name="me"),
    path("delete-account/", DeleteAccountView.as_view(), name="delete_account"),
    path("google/", GoogleAuthView.as_view(), name="google_auth"),
    path("github/", GithubAuthView.as_view(), name="github_auth"),
    path("verify-email/", VerifyEmailView.as_view(), name="verify_email"),
    path("resend-verification/", ResendVerificationEmailView.as_view(), name="resend_verification"),
    path("forgot-password/", ForgotPasswordView.as_view(), name="forgot_password"),
    path("reset-password/", ResetPasswordView.as_view(), name="reset_password"),
    path("change-password/", ChangePasswordView.as_view(), name="change_password"),
    path("change-email/", RequestEmailChangeView.as_view(), name="change_email"),
    path("confirm-email-change/", ConfirmEmailChangeView.as_view(), name="confirm_email_change"),
]
