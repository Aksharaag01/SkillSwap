from django.urls import path

from . import api

urlpatterns = [
    path("csrf/", api.CsrfView.as_view()),
    path("register/", api.RegisterView.as_view()),
    path("login/", api.LoginView.as_view()),
    path("logout/", api.LogoutView.as_view()),
    path("me/", api.MeView.as_view()),
    path("verify-email/", api.VerifyEmailView.as_view()),
    path("verify-email/resend/", api.ResendVerificationView.as_view()),
    path("password/forgot/", api.ForgotPasswordView.as_view()),
    path("password/reset/", api.ResetPasswordView.as_view()),
    path("password/change/", api.ChangePasswordView.as_view()),
    path("account/delete/", api.DeleteAccountView.as_view()),
    path("blocks/", api.BlockListView.as_view()),
    path("blocks/<uuid:user_id>/", api.BlockDetailView.as_view()),
]
