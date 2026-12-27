from django.urls import path

from . import api

urlpatterns = [
    path("interests/", api.InterestListView.as_view()),
    path("profile/", api.ProfileView.as_view()),
    path("profile/avatar/", api.AvatarView.as_view()),
    path("profile/availability/", api.AvailabilityView.as_view()),
    path("profile/complete-onboarding/", api.CompleteOnboardingView.as_view()),
    path("profile/college-email/", api.CollegeEmailView.as_view()),
    path("profile/college-email/confirm/", api.ConfirmCollegeEmailView.as_view()),
    path("profile/verification/", api.VerificationView.as_view()),
]
