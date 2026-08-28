# AI Prompt Log

AI tools were used during development as an engineering assistance tool. The final implementation was reviewed, tested, and corrected manually.

---

## Entry 1 — Project Architecture and API Implementation

### Tool / Model

ChatGPT

### Prompt

Help me build the Django REST backend for the Events Platform assessment according to the provided requirements. Implement authentication, email OTP verification, JWT authentication, seeker/facilitator roles, events, enrollments, capacity handling, and API filtering.

### What I used

I used AI suggestions to help structure:

- Django REST Framework API views
- Serializers
- Authentication flow
- Event CRUD
- Enrollment flow
- Role-based permissions
- OTP verification

### What I changed or verified

I reviewed the generated implementation against the assignment requirements and manually tested the endpoints using Postman.

I verified:

- Signup
- Email verification
- Login
- JWT refresh
- Event creation
- Event listing
- Event update
- Event deletion
- Event search and filtering
- Enrollment
- Cancellation
- Re-enrollment
- Capacity handling
- Ownership restrictions

---

## Entry 2 — Concurrent Enrollment and Capacity

### Tool / Model

ChatGPT

### Prompt

Help implement safe concurrent event enrollment so that event capacity cannot be exceeded when multiple seekers attempt enrollment.

### What I used

The resulting design uses:

```python
@transaction.atomic
```

together with:

```python
Event.objects.select_for_update().get(pk=pk)
```

on the event being enrolled in.

### What I changed or verified

I reviewed the enrollment flow and verified that the capacity check occurs inside the transaction after locking the event row.

I also added an automated capacity invariant test.

The test verifies that repeated enrollment attempts cannot produce more active enrollments than the event capacity.

### Limitation identified

The development and test environment uses SQLite.

SQLite does not provide the same row-level locking behavior as production databases such as PostgreSQL.

Therefore, the implementation uses Django's transaction and locking APIs, while the production recommendation is to use a database with appropriate row-level locking support.

This limitation is documented in `DECISIONS.md`.

---

## Entry 3 — Enrollment Lifecycle

### Tool / Model

ChatGPT

### Prompt

Design the enrollment lifecycle for a seeker who enrolls, cancels, and later re-enrolls, while preserving the enrollment record.

### What I used

The implementation keeps the enrollment record and changes its status:

```text
enrolled
   ↓
canceled
   ↓
enrolled
```

A unique `(event, seeker)` database constraint prevents multiple enrollment records for the same event and seeker.

### What I changed or verified

I reviewed the assessment requirement around cancellation and re-enrollment.

The final design intentionally reuses the same enrollment record after cancellation instead of creating another record.

I added an automated lifecycle test covering:

```text
enroll → cancel → re-enroll
```

The test passed.

---

## Entry 4 — OTP Security and Resend

### Tool / Model

ChatGPT

### Prompt

Implement OTP verification with expiry, failed-attempt limits, secure storage, and safe resend behavior.

### What I used

The implementation:

- Generates a six-digit OTP.
- Hashes the OTP before storing it.
- Expires OTPs after five minutes.
- Limits failed attempts to five.
- Deletes the previous OTP when a new OTP is generated.
- Deletes the OTP after successful verification.

### What I changed or verified

I inspected the OTP service and wrote automated tests for:

- Expired OTP
- Failed-attempt limit
- OTP resend behavior
- Successful OTP verification

The tests confirmed that requesting a new OTP invalidates the previous OTP.

---

# What AI Got Wrong / What I Corrected

## Example 1 — Test Assumed Profile Was Automatically Created

### AI-generated assumption

The initial enrollment tests created Django users and then accessed:

```python
user.profile
```

without creating a `Profile`.

### Failure

The test suite failed with:

```text
django.contrib.auth.models.User.profile.RelatedObjectDoesNotExist:
User has no profile.
```

### Diagnosis

The project uses a separate one-to-one `Profile` model.

Creating a Django `User` does not automatically create the related profile in the test setup.

### Correction

I inspected `accounts/models.py` and changed the test setup to explicitly create a profile:

```python
Profile.objects.create(
    user=user,
    role=Profile.Role.SEEKER,
    is_verified=True
)
```

### Verification

The event tests subsequently passed:

```text
Found 5 test(s).
.....
Ran 5 tests

OK
```

The final event test suite later expanded to six tests and also passed.

---

## Example 2 — Wrong Test Client

### AI-generated mistake

The capacity test attempted to use:

```python
self.client.force_authenticate(...)
```

while the test client was Django's regular `Client`.

### Failure

The test failed with:

```text
AttributeError:
'Client' object has no attribute 'force_authenticate'
```

### Diagnosis

`force_authenticate()` is provided by Django REST Framework's `APIClient`.

### Correction

I changed the test setup to use:

```python
from rest_framework.test import APIClient

self.client = APIClient()
```

### Verification

The event tests subsequently passed:

```text
Found 5 test(s).
.....
Ran 5 tests

OK
```

The final event test suite later expanded to six tests and also passed.

---

## Example 3 — Enrollment Status Spelling Inconsistency

### Problem discovered during review

The model defined the cancellation status as:

```text
canceled
```

while part of the view logic used:

```text
cancelled
```

### Diagnosis

I inspected the `Enrollment.Status` choices in `events/models.py` and identified the inconsistent status representation.

### Correction

The implementation was changed to use the model enum:

```python
Enrollment.Status.CANCELED
```

and:

```python
Enrollment.Status.ENROLLED
```

instead of repeating raw status strings.

### Verification

The enrollment lifecycle tests passed, and the full test suite passed.

---

# Verification Summary

The final automated test command was:

```bash
python3 manage.py test
```

Result:

```text
Found 10 test(s).
..........
Ran 10 tests

OK
```

The Django system check also reported:

```text
System check identified no issues (0 silenced).
```

The project migrations were also successfully applied, including the indexes for event and enrollment queries.

---

# Final Engineering Responsibility

AI was used to assist with implementation, debugging, testing, and documentation.

The implementation was not accepted blindly.

Generated suggestions were reviewed against the assessment requirements, tested through the API and automated tests, and corrected when assumptions did not match the actual project structure or behavior.

The final implementation and tests were manually reviewed before submission.