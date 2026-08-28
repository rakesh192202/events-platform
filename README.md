# Events Platform API

A Django REST Framework backend for managing events, facilitators, seekers, email verification, event enrollment, capacity handling, and JWT authentication.

## Features

- User signup
- Email OTP verification
- OTP expiry and failed-attempt protection
- OTP resend behavior
- JWT authentication
- Access/refresh token flow
- Facilitator and seeker roles
- Event creation and management
- Event search and filtering
- Pagination
- Event ownership protection
- Event enrollment
- Enrollment cancellation
- Re-enrollment after cancellation
- Event capacity enforcement
- Transaction-based enrollment protection
- Database constraint for one enrollment per seeker/event
- Facilitator event statistics
- Automated tests

---

## Tech Stack

- Python 3.9+
- Django 4.2
- Django REST Framework
- Simple JWT
- SQLite for local development/testing

---

## Project Structure

```text
events-platform/
├── accounts/
│   ├── models.py
│   ├── serializers.py
│   ├── services.py
│   ├── views.py
│   ├── urls.py
│   └── tests.py
│
├── events/
│   ├── models.py
│   ├── serializers.py
│   ├── permissions.py
│   ├── views.py
│   ├── urls.py
│   └── tests.py
│
├── todos/
│
├── config/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── manage.py
├── DECISIONS.md
├── DEBUGGING.md
├── PROMPT_LOG.md
└── README.md
```

---

## Setup

Create and activate a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

Install dependencies:

```bash
pip install django djangorestframework djangorestframework-simplejwt
```

Apply migrations:

```bash
python3 manage.py migrate
```

Run the development server:

```bash
python3 manage.py runserver
```

---

## API Base URL

```text
/api/
```

### Authentication

```text
POST /api/auth/signup/
POST /api/auth/verify-email/
POST /api/auth/login/
POST /api/auth/refresh/
```

### Events

```text
GET    /api/events/
POST   /api/events/
GET    /api/events/<id>/
PUT    /api/events/<id>/
DELETE /api/events/<id>/
GET    /api/events/mine/
```

### Enrollment

```text
POST /api/events/<id>/enroll/
POST /api/events/<id>/cancel/
GET  /api/enrollments/
```

---

## Event Filtering

The event listing endpoint supports:

```text
/api/events/?q=django
/api/events/?location=Bangalore
/api/events/?language=English
/api/events/?starts_after=2026-09-01T00:00:00Z
/api/events/?starts_before=2026-09-30T23:59:59Z
```

Multiple filters can be combined.

Events are ordered by start time and paginated with a default page size of 10.

---

## Enrollment and Capacity

Enrollment is protected using a database transaction and event-row locking:

```python
@transaction.atomic
```

and:

```python
Event.objects.select_for_update().get(pk=pk)
```

The `Enrollment` model also enforces one enrollment record per seeker/event combination using a database uniqueness constraint.

Cancellation changes the enrollment status instead of deleting the record, allowing the seeker to re-enroll later.

---

## Testing

Run the complete test suite:

```bash
python3 manage.py test
```

Current verification:

```text
Found 10 test(s).
..........
Ran 10 tests

OK
```

Django system checks also pass without issues.

---

## Engineering Documentation

Additional engineering decisions and debugging information are documented in:

- `DECISIONS.md` — important design and database decisions
- `DEBUGGING.md` — real development issues, fixes, and verification
- `PROMPT_LOG.md` — AI-assisted development and corrections

---

## Database

SQLite is used for local development and testing.

For production, a database with appropriate row-level locking support, such as PostgreSQL, is recommended for the concurrent enrollment design.

---

## Development Verification

The project has been verified using:

- Manual API testing
- Automated Django tests
- Django system checks
- Database migrations
- Enrollment capacity tests
- Enrollment lifecycle tests
- Authentication and OTP tests


---

## Evaluation

Clone the repository and install dependencies:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

Apply migrations:

python3 manage.py migrate

Run the automated tests:

python3 manage.py test

Start the API:

python3 manage.py runserver

The automated test suite covers authentication, OTP behavior, role restrictions, event ownership, enrollment, cancellation/re-enrollment, and capacity enforcement.

The API can be tested using Postman against:

http://127.0.0.1:8000/api/

### Do this now

Open:

```bash
nano README.md