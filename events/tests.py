from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient

from accounts.models import Profile
from .models import Event, Enrollment


class EnrollmentLifecycleTests(TestCase):

    def setUp(self):
        self.client = APIClient()

        # Create seeker
        self.seeker = User.objects.create_user(
            username="seeker@test.com",
            email="seeker@test.com",
            password="password123"
        )

        Profile.objects.create(
            user=self.seeker,
            role=Profile.Role.SEEKER,
            is_verified=True
        )

        # Create facilitator
        self.facilitator = User.objects.create_user(
            username="facilitator@test.com",
            email="facilitator@test.com",
            password="password123"
        )

        Profile.objects.create(
            user=self.facilitator,
            role=Profile.Role.FACILITATOR,
            is_verified=True
        )

        # Create event
        self.event = Event.objects.create(
            title="Test Event",
            description="Test Description",
            language="English",
            location="Bangalore",
            starts_at="2026-09-10T10:00:00Z",
            ends_at="2026-09-10T12:00:00Z",
            capacity=1,
            created_by=self.facilitator
        )

        self.client.force_authenticate(
            user=self.seeker
        )

    def test_enroll_cancel_reenroll(self):

        # Enroll
        response = self.client.post(
            f"/api/events/{self.event.id}/enroll/"
        )

        self.assertEqual(
            response.status_code,
            201
        )

        enrollment = Enrollment.objects.get(
            event=self.event,
            seeker=self.seeker
        )

        self.assertEqual(
            enrollment.status,
            Enrollment.Status.ENROLLED
        )

        # Cancel
        response = self.client.post(
            f"/api/events/{self.event.id}/cancel/"
        )

        self.assertEqual(
            response.status_code,
            200
        )

        enrollment.refresh_from_db()

        self.assertEqual(
            enrollment.status,
            Enrollment.Status.CANCELED
        )

        # Re-enroll
        response = self.client.post(
            f"/api/events/{self.event.id}/enroll/"
        )

        self.assertEqual(
            response.status_code,
            201
        )

        enrollment.refresh_from_db()

        self.assertEqual(
            enrollment.status,
            Enrollment.Status.ENROLLED
        )

    def test_duplicate_enrollment_is_rejected(self):

        # First enrollment
        response = self.client.post(
            f"/api/events/{self.event.id}/enroll/"
        )

        self.assertEqual(
            response.status_code,
            201
        )

        # Second enrollment
        response = self.client.post(
            f"/api/events/{self.event.id}/enroll/"
        )

        self.assertEqual(
            response.status_code,
            400
        )

        self.assertEqual(
            response.data["code"],
            "already_enrolled"
        )

    def test_capacity_is_enforced(self):

        # First seeker takes the only seat
        response = self.client.post(
            f"/api/events/{self.event.id}/enroll/"
        )

        self.assertEqual(
            response.status_code,
            201
        )

        # Create second seeker
        second_seeker = User.objects.create_user(
            username="second@test.com",
            email="second@test.com",
            password="password123"
        )

        Profile.objects.create(
            user=second_seeker,
            role=Profile.Role.SEEKER,
            is_verified=True
        )

        self.client.force_authenticate(
            user=second_seeker
        )

        # Second seeker should get event_full
        response = self.client.post(
            f"/api/events/{self.event.id}/enroll/"
        )

        self.assertEqual(
            response.status_code,
            409
        )

        self.assertEqual(
            response.data["code"],
            "event_full"
        )

    def test_facilitator_cannot_enroll(self):

        self.client.force_authenticate(
            user=self.facilitator
        )

        response = self.client.post(
            f"/api/events/{self.event.id}/enroll/"
        )

        self.assertEqual(
            response.status_code,
            403
        )

        self.assertEqual(
            response.data["code"],
            "forbidden"
        )

class CapacityInvariantTests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.facilitator = User.objects.create_user(
            username="capacity_facilitator@test.com",
            email="capacity_facilitator@test.com",
            password="password123"
        )

        Profile.objects.create(
            user=self.facilitator,
            role=Profile.Role.FACILITATOR,
            is_verified=True
        )

        self.event = Event.objects.create(
            title="Concurrent Capacity Test",
            description="Testing capacity protection",
            language="English",
            location="Bangalore",
            starts_at="2026-09-20T10:00:00Z",
            ends_at="2026-09-20T12:00:00Z",
            capacity=2,
            created_by=self.facilitator
        )

        self.seekers = []

        for i in range(5):
            user = User.objects.create_user(
                username=f"capacity_seeker_{i}@test.com",
                email=f"capacity_seeker_{i}@test.com",
                password="password123"
            )

            Profile.objects.create(
                user=user,
                role=Profile.Role.SEEKER,
                is_verified=True
            )

            self.seekers.append(user)

    def test_repeated_enrollment_never_exceeds_capacity(self):

        for seeker in self.seekers:

            self.client.force_authenticate(
                user=seeker
            )

            self.client.post(
                f"/api/events/{self.event.id}/enroll/"
            )

        enrolled_count = Enrollment.objects.filter(
            event=self.event,
            status=Enrollment.Status.ENROLLED
        ).count()

        self.assertLessEqual(
            enrolled_count,
            self.event.capacity
        )

        self.assertEqual(
            enrolled_count,
            2
        )

class EventOrderingTests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.user = User.objects.create_user(
            username="ordering@test.com",
            email="ordering@test.com",
            password="password123"
        )

        Profile.objects.create(
            user=self.user,
            role=Profile.Role.SEEKER,
            is_verified=True
        )

        self.event_later = Event.objects.create(
            title="Later Event",
            description="Later",
            language="English",
            location="Bangalore",
            starts_at="2026-10-10T10:00:00Z",
            ends_at="2026-10-10T12:00:00Z",
            capacity=10,
            created_by=self.user
        )

        self.event_earlier = Event.objects.create(
            title="Earlier Event",
            description="Earlier",
            language="English",
            location="Bangalore",
            starts_at="2026-09-10T10:00:00Z",
            ends_at="2026-09-10T12:00:00Z",
            capacity=10,
            created_by=self.user
        )

        self.client.force_authenticate(
            user=self.user
        )

    def test_events_are_ordered_by_start_time(self):

        response = self.client.get(
            "/api/events/"
        )

        self.assertEqual(
            response.status_code,
            200
        )

        results = response.data["results"]

        start_times = [
            event["starts_at"]
            for event in results
        ]

        self.assertEqual(
            start_times,
            sorted(start_times)
        )