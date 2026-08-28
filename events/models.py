from django.db import models
from django.contrib.auth.models import User


class Event(models.Model):

    title = models.CharField(max_length=200)

    description = models.TextField()

    language = models.CharField(max_length=100)

    location = models.CharField(max_length=200)

    starts_at = models.DateTimeField()

    ends_at = models.DateTimeField()

    capacity = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="events"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        indexes = [
            models.Index(
                fields=["starts_at"],
                name="event_starts_at_idx"
            ),
            models.Index(
                fields=["created_by", "starts_at"],
                name="event_owner_start_idx"
            ),
            models.Index(
                fields=["location"],
                name="event_location_idx"
            ),
            models.Index(
                fields=["language"],
                name="event_language_idx"
            ),
        ]

    def __str__(self):
        return self.title


class Enrollment(models.Model):

    class Status(models.TextChoices):

        ENROLLED = "enrolled", "Enrolled"

        CANCELED = "canceled", "Canceled"

    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name="enrollments"
    )

    seeker = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="enrollments"
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ENROLLED
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["event", "seeker"],
                name="unique_event_seeker"
            )
        ]

        indexes = [
            models.Index(
                fields=["event", "status"],
                name="enroll_event_status_idx"
            ),
            models.Index(
                fields=["seeker", "status"],
                name="enroll_seeker_status_idx"
            ),
        ]