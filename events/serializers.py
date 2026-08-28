from rest_framework import serializers

from .models import Event

from .models import Event, Enrollment


class EventSerializer(serializers.ModelSerializer):

    class Meta:
        model = Event
        fields = [
            "id",
            "title",
            "description",
            "language",
            "location",
            "starts_at",
            "ends_at",
            "capacity",
            "created_by",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_by",
            "created_at",
            "updated_at",
        ]

    def validate(self, data):
        if data["ends_at"] <= data["starts_at"]:
            raise serializers.ValidationError(
                {
                    "detail": "Event end time must be after start time.",
                    "code": "invalid_time_range",
                }
            )

        if data.get("capacity") is not None and data["capacity"] <= 0:
            raise serializers.ValidationError(
                {
                    "detail": "Capacity must be greater than zero.",
                    "code": "invalid_capacity",
                }
            )

        return data

class EnrollmentSerializer(serializers.ModelSerializer):

    class Meta:
        model = Enrollment
        fields = [
            "id",
            "event",
            "seeker",
            "status",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "seeker",
            "status",
            "created_at",
            "updated_at",
        ]