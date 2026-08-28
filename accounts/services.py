import hashlib
import secrets
from datetime import timedelta

from django.core.mail import send_mail
from django.utils import timezone

from .models import EmailOTP


OTP_TTL_MINUTES = 5


def create_and_send_otp(user):
    otp = f"{secrets.randbelow(1000000):06d}"

    otp_hash = hashlib.sha256(
        otp.encode()
    ).hexdigest()

    EmailOTP.objects.filter(
        user=user
    ).delete()

    EmailOTP.objects.create(
        user=user,
        otp_hash=otp_hash,
        expires_at=timezone.now() + timedelta(
            minutes=OTP_TTL_MINUTES
        )
    )

    send_mail(
        subject="Events Platform Email Verification",
        message=f"Your verification OTP is: {otp}",
        from_email=None,
        recipient_list=[user.email],
    )

import hashlib

from django.utils import timezone

from .models import EmailOTP


MAX_OTP_ATTEMPTS = 5


def verify_otp(user, otp):
    otp_record = (
        EmailOTP.objects
        .filter(user=user)
        .order_by("-created_at")
        .first()
    )

    if not otp_record:
        return False, "OTP not found."

    if otp_record.attempts >= MAX_OTP_ATTEMPTS:
        return False, "Too many failed attempts."

    if timezone.now() > otp_record.expires_at:
        return False, "OTP has expired."

    otp_hash = hashlib.sha256(
        otp.encode()
    ).hexdigest()

    if otp_hash != otp_record.otp_hash:
        otp_record.attempts += 1
        otp_record.save(update_fields=["attempts"])

        return False, "Invalid OTP."

    user.profile.is_verified = True
    user.profile.save(update_fields=["is_verified"])

    otp_record.delete()

    return True, "Email verified successfully."