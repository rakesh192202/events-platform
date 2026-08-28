from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status


from .services import create_and_send_otp, verify_otp
from django.contrib.auth.models import User

from .serializers import SignupSerializer
from .services import create_and_send_otp



from rest_framework_simplejwt.tokens import RefreshToken

from rest_framework.permissions import AllowAny

from .serializers import (
    SignupSerializer,
    VerifyEmailSerializer,
    LoginSerializer,
)

from rest_framework_simplejwt.serializers import TokenRefreshSerializer


class SignupView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = SignupSerializer(data=request.data)

        if serializer.is_valid():
            user = serializer.save()
            create_and_send_otp(user)

            return Response(
                {
                    "detail": "Signup successful. Please verify your email."
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            {
                "detail": "Invalid signup data.",
                "code": "validation_error",
                "errors": serializer.errors
            },
            status=status.HTTP_400_BAD_REQUEST
        )

class VerifyEmailView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {
                    "detail": "Invalid verification data.",
                    "code": "validation_error",
                    "errors": serializer.errors
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        email = serializer.validated_data["email"]
        otp = serializer.validated_data["otp"]

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response(
                {
                    "detail": "Invalid email or OTP.",
                    "code": "invalid_verification"
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        success, message = verify_otp(user, otp)

        if not success:
            return Response(
                {
                    "detail": message,
                    "code": "invalid_otp"
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            {
                "detail": "Email verified successfully."
            },
            status=status.HTTP_200_OK
        )

class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {
                    "detail": "Login failed.",
                    "code": "login_failed",
                    "errors": serializer.errors
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        user = serializer.validated_data["user"]

        refresh = RefreshToken.for_user(user)

        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            },
            status=status.HTTP_200_OK
        )

class RefreshTokenView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = TokenRefreshSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                {
                    "detail": "Invalid refresh token.",
                    "code": "invalid_refresh_token",
                    "errors": serializer.errors
                },
                status=status.HTTP_401_UNAUTHORIZED
            )

        return Response(
            {
                "access": serializer.validated_data["access"]
            },
            status=status.HTTP_200_OK
        )