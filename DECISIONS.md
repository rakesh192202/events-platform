# Engineering Decisions

This document explains the main engineering decisions made while implementing the Events Platform backend.

---

## 1. Concurrent Enrollment

### Problem

Multiple seekers may attempt to enroll in the same event at approximately the same time.

The system must prevent the number of active enrollments from exceeding the event capacity.

### Approach

Enrollment is handled inside a database transaction using:

```python
@transaction.atomic
```

The event being enrolled in is locked using:

```python
Event.objects.select_for_update().get(pk=pk)
```

The enrollment flow is:

```text
Start transaction
       ↓
Lock event row
       ↓
Check existing enrollment
       ↓
Count active enrollments
       ↓
Check event capacity
       ↓
Create/reactivate enrollment
       ↓
Commit transaction
```

The capacity check therefore happens inside the transaction while the event row is locked.

### Why this approach

Without transaction protection, two requests could both observe an available seat and both create enrollments.

The transaction and row-locking strategy is intended to serialize enrollment attempts for the same event when using a database that supports row-level locking.

### Database consideration

The current development and test environment uses SQLite.

SQLite has different locking behavior from PostgreSQL or MySQL and does not provide the same row-level locking semantics expected from a production database.

Therefore, the code uses Django's transaction and locking APIs while a production deployment should use a database with appropriate row-level locking support, such as PostgreSQL.

### Verification

An automated capacity invariant test was added.

The test verifies that repeated enrollment attempts cannot result in more active enrollments than the configured event capacity.

The event test suite passes successfully.

---

## 2. Enrollment Lifecycle

### Problem

A seeker should be able to:

```text
enroll
   ↓
cancel
   ↓
enroll again
```

without creating duplicate enrollment records for the same event.

### Approach

Cancellation does not delete the enrollment record.

Instead, the enrollment status changes:

```text
enrolled
   ↓
canceled
```

When the seeker enrolls again, the existing enrollment record is reused:

```text
canceled
   ↓
enrolled
```

Therefore the lifecycle is:

```text
enrolled
   ↓
canceled
   ↓
enrolled
```

### Database constraint

The `Enrollment` model contains a unique constraint:

```python
models.UniqueConstraint(
    fields=["event", "seeker"],
    name="unique_event_seeker"
)
```

This guarantees that only one enrollment record exists for a particular:

```text
event + seeker
```

combination.

### Why this approach

A canceled enrollment remains useful as an existing enrollment record.

Reusing the record avoids creating duplicate rows while still allowing the seeker to enroll again.

The application therefore does not need to remove the uniqueness constraint to support re-enrollment.

### Verification

Automated tests cover:

- Initial enrollment
- Duplicate enrollment rejection
- Cancellation
- Re-enrollment
- Capacity behavior

The lifecycle tests pass successfully.

---

## 3. OTP Security

### Problem

Email verification requires an OTP that should expire, limit brute-force attempts, and avoid storing the plaintext OTP.

### OTP generation

A six-digit OTP is generated using Python's `secrets` module.

The generated OTP is not stored directly in the database.

Instead, a SHA-256 hash is stored.

The verification process hashes the supplied OTP and compares it with the stored hash.

### OTP expiry

Each OTP has a five-minute lifetime.

The OTP record stores an `expires_at` timestamp.

During verification, an OTP is rejected when:

```text
current time > expires_at
```

### Failed attempts

A maximum of five failed verification attempts is allowed.

Each incorrect OTP increments the attempt counter.

After five failed attempts, further verification attempts return:

```text
Too many failed attempts.
```

### Successful verification

When the correct OTP is supplied:

1. The user's profile is marked as verified.
2. The OTP record is deleted.

This prevents the same OTP from being reused after successful verification.

---

## 4. OTP Resend Behavior

### Problem

When a user requests another OTP, the previous OTP should no longer remain valid.

### Approach

Before creating a new OTP, existing OTP records for the user are deleted.

The behavior is therefore:

```text
OTP 1 created
      ↓
User requests resend
      ↓
OTP 1 deleted
      ↓
OTP 2 created
```

Only the latest OTP remains available for verification.

### Why this approach

Keeping multiple active OTPs could allow an older OTP to remain valid.

Replacing the previous OTP makes the latest OTP the only valid verification credential.

### Verification

An automated test confirms that after requesting a new OTP:

- only one OTP record exists for the user
- the previous OTP record has been removed

---

## 5. Event Search and Filtering

The event listing endpoint supports:

- Search by title
- Search by description
- Location filtering
- Language filtering
- Start-time filtering

The search uses a case-insensitive query across both title and description.

Example:

```python
Q(title__icontains=q) |
Q(description__icontains=q)
```

Location uses a case-insensitive partial match.

Language uses a case-insensitive exact match.

Start-time filters use:

```text
starts_at >= starts_after
starts_at <= starts_before
```

Filters can be combined.

---

## 6. Event Ordering and Pagination

Events are ordered by:

```python
order_by("starts_at")
```

This returns events chronologically by their start time, placing earlier upcoming events before later events.

The event listing endpoint uses Django REST Framework's `PageNumberPagination`.

The configured page size is:

```text
10
```

### Verification

An automated event-ordering test verifies that event results are returned in ascending start-time order.

---

## 7. Role-Based Access Control

The application has two roles:

```text
seeker
facilitator
```

### Seeker

Seekers can:

- View events
- Enroll in events
- Cancel their own enrollment
- View their enrollments

### Facilitator

Facilitators can:

- Create events
- Update their own events
- Delete their own events
- View their own events

### Ownership

An event can only be modified or deleted by the facilitator who created it.

A user attempting to modify another facilitator's event receives:

```json
{
    "detail": "You do not own this event.",
    "code": "not_owner"
}
```

---

## 8. Database Indexes

Indexes were added based on queries used by the application.

### Event indexes

```text
starts_at
(created_by, starts_at)
location
language
```

### Enrollment indexes

```text
(event, status)
(seeker, status)
```

### Reasoning

The `starts_at` index supports event ordering and time-based filtering.

The `(created_by, starts_at)` index supports the facilitator's "my events" query and ordering.

The `location` and `language` indexes support common event filters.

The `(event, status)` index supports counting active enrollments for capacity checks.

The `(seeker, status)` index supports seeker enrollment queries.

---

## 9. Database Migrations

Database schema changes are managed through Django migrations.

The project includes migrations for:

- Event
- Enrollment
- Profile
- Email OTP
- Enrollment uniqueness constraint
- Event indexes
- Enrollment indexes

The latest event migration adds the indexes required for frequently used queries.

Migrations can be applied with:

```bash
python3 manage.py migrate
```

---

## 10. Testing Strategy

The project contains automated tests for the main authentication, OTP, event, and enrollment behavior.

### Event tests

Tests cover:

- Enrollment
- Duplicate enrollment
- Cancellation
- Re-enrollment
- Capacity enforcement
- Facilitator enrollment restriction
- Capacity invariant
- Event ordering

### Account tests

Tests cover:

- OTP expiry
- OTP failed-attempt limit
- OTP resend replacement
- Successful OTP verification

### Final verification

The complete test suite was run with:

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

Django also reported:

```text
System check identified no issues (0 silenced).
```

---

## 11. SQLite and Production Database

The current project uses SQLite for local development and testing.

This is convenient for development and allows the automated test suite to run without requiring an external database.

However, concurrent enrollment behavior is database-dependent.

For production deployment, PostgreSQL or another relational database with appropriate row-level locking support is recommended.

The enrollment code is intentionally written using Django's transaction and `select_for_update()` APIs so that the concurrency strategy is explicit.

---

## 12. Engineering Responsibility

The implementation was developed with AI assistance, but generated suggestions were not accepted without verification.

Implementation decisions were checked against the assessment requirements and validated using:

- Manual API testing
- Django system checks
- Automated tests
- Database migrations
- Inspection of the actual project models and behavior

When generated suggestions did not match the actual project behavior, they were corrected.

The debugging history and AI-assisted development process are documented separately in:

```text
DEBUGGING.md
PROMPT_LOG.md
```