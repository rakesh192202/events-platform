from django.urls import path


from .views import (
    SignupView,
    VerifyEmailView,
    LoginView,
)

from rest_framework_simplejwt.views import TokenRefreshView

urlpatterns = [
    path("auth/signup/", SignupView.as_view()),
    path("auth/verify-email/", VerifyEmailView.as_view()),
    path("auth/login/", LoginView.as_view()),
    path("auth/refresh/", TokenRefreshView.as_view()),
]