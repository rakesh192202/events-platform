# Debugging Log

This document records real issues found during development and how they were diagnosed, fixed, and verified.

---

## 1. Missing User Profile in Tests

### Symptom

Event tests failed with:

```text
User.profile.RelatedObjectDoesNotExist:
User has no profile.
```

### Root Cause

The tests created a Django `User`, but the project stores role and verification information in a separate `Profile` model.

### Fix

Created the profile explicitly in the test setup:

```python
Profile.objects.create(
    user=user,
    role=Profile.Role.SEEKER,
    is_verified=True
)
```

### Verification

```bash
python3 manage.py test events
```

Result:

```text
Found 6 test(s).
......
Ran 6 tests
OK
```

---

## 2. Wrong Test Client

### Symptom

The capacity test failed with:

```text
AttributeError:
'Client' object has no attribute 'force_authenticate'
```

### Root Cause

Django's `Client` was being used instead of DRF's `APIClient`.

### Fix

Changed the test client to:

```python
from rest_framework.test import APIClient

self.client = APIClient()
```

### Verification

```bash
python3 manage.py test events
```

Result:

```text
Found 6 test(s).
......
Ran 6 tests
OK
```

---

## 3. Enrollment Status Inconsistency

### Symptom

The model used:

```text
canceled
```

while some view logic used:

```text
cancelled
```

### Root Cause

The cancellation status had two different spellings.

### Fix

Changed the implementation to consistently use the model enum:

```python
Enrollment.Status.CANCELED
Enrollment.Status.ENROLLED
```

### Verification

The enrollment lifecycle was tested:

```text
enrolled → canceled → enrolled
```

The event tests passed.

---

# API Status Codes Verified

During manual API testing, the following responses were verified:

| Scenario | Status |
|---|---:|
| Successful enrollment | `201 Created` |
| Duplicate enrollment | `400 Bad Request` |
| Facilitator attempts enrollment | `403 Forbidden` |
| Non-owner updates event | `403 Forbidden` |
| Successful event deletion | `204 No Content` |
| Successful cancellation | `200 OK` |
| Event capacity reached | `409 Conflict` |

Example capacity response:

```json
{
    "detail": "Event is full.",
    "code": "event_full"
}
```

---

# Final Verification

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

Django system check:

```text
System check identified no issues (0 silenced).
```

All documented issues were fixed and verified through automated tests and manual API testing.