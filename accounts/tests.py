from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
import hashlib

from .models import Profile, EmailOTP
from .services import (
    create_and_send_otp,
    verify_otp,
    MAX_OTP_ATTEMPTS,
)


class OTPTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="otp@test.com",
            email="otp@test.com",
            password="password123"
        )

        Profile.objects.create(
            user=self.user,
            role=Profile.Role.SEEKER,
            is_verified=False
        )

    def test_expired_otp_is_rejected(self):

        otp = "123456"

        otp_hash = hashlib.sha256(
            otp.encode()
        ).hexdigest()

        EmailOTP.objects.create(
            user=self.user,
            otp_hash=otp_hash,
            expires_at=timezone.now() - timedelta(minutes=1)
        )

        success, message = verify_otp(
            self.user,
            otp
        )

        self.assertFalse(success)

        self.assertEqual(
            message,
            "OTP has expired."
        )

        self.user.profile.refresh_from_db()

        self.assertFalse(
            self.user.profile.is_verified
        )

    def test_failed_attempt_limit(self):

        correct_otp = "123456"

        otp_hash = hashlib.sha256(
            correct_otp.encode()
        ).hexdigest()

        otp_record = EmailOTP.objects.create(
            user=self.user,
            otp_hash=otp_hash,
            expires_at=timezone.now() + timedelta(minutes=5)
        )

        for i in range(MAX_OTP_ATTEMPTS):

            success, message = verify_otp(
                self.user,
                "000000"
            )

            self.assertFalse(success)

            self.assertEqual(
                message,
                "Invalid OTP."
            )

        otp_record.refresh_from_db()

        self.assertEqual(
            otp_record.attempts,
            MAX_OTP_ATTEMPTS
        )

        success, message = verify_otp(
            self.user,
            correct_otp
        )

        self.assertFalse(success)

        self.assertEqual(
            message,
            "Too many failed attempts."
        )

    def test_resend_replaces_previous_otp(self):

        create_and_send_otp(
            self.user
        )

        first_otp = EmailOTP.objects.get(
            user=self.user
        )

        first_otp_id = first_otp.id

        create_and_send_otp(
            self.user
        )

        otp_records = EmailOTP.objects.filter(
            user=self.user
        )

        self.assertEqual(
            otp_records.count(),
            1
        )

        second_otp = otp_records.first()

        self.assertNotEqual(
            second_otp.id,
            first_otp_id
        )

    def test_correct_otp_verifies_email(self):

        otp = "123456"

        otp_hash = hashlib.sha256(
            otp.encode()
        ).hexdigest()

        EmailOTP.objects.create(
            user=self.user,
            otp_hash=otp_hash,
            expires_at=timezone.now() + timedelta(minutes=5)
        )

        success, message = verify_otp(
            self.user,
            otp
        )

        self.assertTrue(success)

        self.assertEqual(
            message,
            "Email verified successfully."
        )

        self.user.profile.refresh_from_db()

        self.assertTrue(
            self.user.profile.is_verified
        )

        self.assertFalse(
            EmailOTP.objects.filter(
                user=self.user
            ).exists()
        )