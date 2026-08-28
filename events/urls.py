from django.urls import path



from .views import (
    EventListCreateView,
    EventDetailView,
    EnrollmentCreateView,
    EnrollmentCancelView,
    MyEnrollmentsView,
    MyEventsView,
)



urlpatterns = [
    path("events/", EventListCreateView.as_view()),
    path("events/<int:pk>/", EventDetailView.as_view()),
    path(
    "events/<int:pk>/enroll/",
    EnrollmentCreateView.as_view()),

    path(
    "events/<int:pk>/cancel/",
    EnrollmentCancelView.as_view()),
    path(
    "enrollments/",
    MyEnrollmentsView.as_view()),

    path(
    "events/mine/",
    MyEventsView.as_view()),
]