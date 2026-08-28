from django.db import models
from django.contrib.auth.models import User


class Profile(models.Model):

    class Role(models.TextChoices):
        SEEKER = "seeker", "Seeker"
        FACILITATOR = "facilitator", "Facilitator"

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile"
    )

    role = models.CharField(
        max_length=20,
        choices=Role.choices
    )

    is_verified = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.email} - {self.role}"

class EmailOTP(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="email_otps"
    )

    otp_hash = models.CharField(max_length=128)

    expires_at = models.DateTimeField()

    attempts = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"OTP for {self.user.email}"