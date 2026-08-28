from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination

from django.db import transaction
from django.db.models import Q, Count

from .models import Event, Enrollment
from .serializers import EventSerializer, EnrollmentSerializer
from .permissions import IsFacilitator


class EventListCreateView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        events = Event.objects.all()

        q = request.query_params.get("q")
        location = request.query_params.get("location")
        language = request.query_params.get("language")
        starts_after = request.query_params.get("starts_after")
        starts_before = request.query_params.get("starts_before")

        if q:
            events = events.filter(
                Q(title__icontains=q) |
                Q(description__icontains=q)
            )

        if location:
            events = events.filter(
                location__icontains=location
            )

        if language:
            events = events.filter(
                language__iexact=language
            )

        if starts_after:
            events = events.filter(
                starts_at__gte=starts_after
            )

        if starts_before:
            events = events.filter(
                starts_at__lte=starts_before
            )

        events = events.order_by("starts_at")

        paginator = PageNumberPagination()
        paginator.page_size = 10

        page = paginator.paginate_queryset(
            events,
            request
        )

        serializer = EventSerializer(
            page,
            many=True
        )

        return paginator.get_paginated_response(
            serializer.data
        )

    def post(self, request):

        if not IsFacilitator().has_permission(request, self):
            return Response(
                {
                    "detail": "Only facilitators can create events.",
                    "code": "forbidden"
                },
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = EventSerializer(
            data=request.data
        )

        if serializer.is_valid():

            serializer.save(
                created_by=request.user
            )

            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


class EventDetailView(APIView):

    permission_classes = [IsAuthenticated]

    def get_object(self, pk):

        try:
            return Event.objects.get(pk=pk)

        except Event.DoesNotExist:
            return None

    def get(self, request, pk):

        event = self.get_object(pk)

        if not event:
            return Response(
                {
                    "detail": "Event not found.",
                    "code": "not_found"
                },
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(
            EventSerializer(event).data
        )

    def put(self, request, pk):

        event = self.get_object(pk)

        if not event:
            return Response(
                {
                    "detail": "Event not found.",
                    "code": "not_found"
                },
                status=status.HTTP_404_NOT_FOUND
            )

        if event.created_by != request.user:
            return Response(
                {
                    "detail": "You do not own this event.",
                    "code": "not_owner"
                },
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = EventSerializer(
            event,
            data=request.data
        )

        if serializer.is_valid():

            serializer.save()

            return Response(
                serializer.data
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    def delete(self, request, pk):

        event = self.get_object(pk)

        if not event:
            return Response(
                {
                    "detail": "Event not found.",
                    "code": "not_found"
                },
                status=status.HTTP_404_NOT_FOUND
            )

        if event.created_by != request.user:
            return Response(
                {
                    "detail": "You do not own this event.",
                    "code": "not_owner"
                },
                status=status.HTTP_403_FORBIDDEN
            )

        event.delete()

        return Response(
            status=status.HTTP_204_NO_CONTENT
        )


class EnrollmentCreateView(APIView):

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk):

        if request.user.profile.role != "seeker":
            return Response(
                {
                    "detail": "Only seekers can enroll.",
                    "code": "forbidden"
                },
                status=status.HTTP_403_FORBIDDEN
            )

        try:

            event = Event.objects.select_for_update().get(
                pk=pk
            )

        except Event.DoesNotExist:

            return Response(
                {
                    "detail": "Event not found.",
                    "code": "not_found"
                },
                status=status.HTTP_404_NOT_FOUND
            )

        existing = Enrollment.objects.filter(
            event=event,
            seeker=request.user
        ).first()

        if existing and existing.status == Enrollment.Status.ENROLLED:

            return Response(
                {
                    "detail": "Already enrolled.",
                    "code": "already_enrolled"
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        enrolled_count = Enrollment.objects.filter(
            event=event,
            status=Enrollment.Status.ENROLLED
        ).count()

        if event.capacity is not None:

            if enrolled_count >= event.capacity:

                return Response(
                    {
                        "detail": "Event is full.",
                        "code": "event_full"
                    },
                    status=status.HTTP_409_CONFLICT
                )

        if existing:

            existing.status = Enrollment.Status.ENROLLED

            existing.save(
                update_fields=[
                    "status",
                    "updated_at"
                ]
            )

            enrollment = existing

        else:

            enrollment = Enrollment.objects.create(
                event=event,
                seeker=request.user,
                status=Enrollment.Status.ENROLLED
            )

        return Response(
            EnrollmentSerializer(enrollment).data,
            status=status.HTTP_201_CREATED
        )


class EnrollmentCancelView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):

        try:

            enrollment = Enrollment.objects.get(
                event_id=pk,
                seeker=request.user
            )

        except Enrollment.DoesNotExist:

            return Response(
                {
                    "detail": "Enrollment not found.",
                    "code": "not_found"
                },
                status=status.HTTP_404_NOT_FOUND
            )

        if enrollment.status == Enrollment.Status.CANCELED:

            return Response(
                {
                    "detail": "Enrollment already cancelled.",
                    "code": "already_cancelled"
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        enrollment.status = Enrollment.Status.CANCELED

        enrollment.save(
            update_fields=[
                "status",
                "updated_at"
            ]
        )

        return Response(
            {
                "detail": "Enrollment cancelled successfully.",
                "code": "cancelled"
            },
            status=status.HTTP_200_OK
        )


class MyEnrollmentsView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        enrollments = Enrollment.objects.filter(
            seeker=request.user
        ).select_related(
            "event"
        ).order_by(
            "event__starts_at"
        )

        serializer = EnrollmentSerializer(
            enrollments,
            many=True
        )

        return Response(
            serializer.data
        )


class MyEventsView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        if request.user.profile.role != "facilitator":

            return Response(
                {
                    "detail": "Only facilitators can access their events.",
                    "code": "forbidden"
                },
                status=status.HTTP_403_FORBIDDEN
            )

        events = Event.objects.filter(
            created_by=request.user
        ).annotate(
            enrolled_count=Count(
                "enrollments",
                filter=Q(
                    enrollments__status=Enrollment.Status.ENROLLED
                )
            )
        ).order_by(
            "starts_at"
        )

        results = []

        for event in events:

            data = EventSerializer(event).data

            data["enrolled_count"] = event.enrolled_count

            if event.capacity is None:

                data["available_seats"] = None

            else:

                data["available_seats"] = max(
                    event.capacity - event.enrolled_count,
                    0
                )

            results.append(data)

        return Response(
            results
        )