# Test Scenarios: E-commerce User Registration

**Source:** `requirements/requirements.md` (E-commerce User Registration)  
**Execution status:** no tests have been executed.

This document lists 33 scenarios for 9 requirements. 28 have test cases, and 5 have none because a requirement is unresolved.

- **Ready (documented):** every expected result follows from the requirement text.
- **Ready (uses assumptions):** at least one expected result also relies on a QA assumption.
- **Outcome pending:** a test case exists, but its expected result needs clarification.
- **Blocked:** no test case can be written yet.

`GAP` and `ASM` IDs are explained in [coverage_report.md](coverage_report.md). Test cases are in [test_cases.md](test_cases.md).

## FR-001: User Registration

| Scenario ID | Type | Scenario | Test Cases | Readiness |
|---|---|---|---|---|
| TS-FR001-01 | Positive | Register with a valid full name, email and password | TC-FR001-01 | Ready (uses assumptions) |
| TS-FR001-02 | Positive | Register with a name containing a hyphen and apostrophe | TC-FR001-02 | Outcome pending (GAP-01, GAP-02) |
| TS-FR001-03 | Boundary | Full name at its minimum and maximum length | None | Blocked (GAP-04: no limits documented) |

**Open conflict (GAP-01):** FR-001 includes full name, but the Overview mentions only email and password. These scenarios follow FR-001 until the product owner confirms.

## FR-002: Mandatory Fields

| Scenario ID | Type | Scenario | Test Cases | Readiness |
|---|---|---|---|---|
| TS-FR002-01 | Negative | Submit with exactly one mandatory field empty | TC-FR002-01, TC-FR002-02, TC-FR002-03 | Ready (uses assumptions) |
| TS-FR002-02 | Negative | Submit with all fields empty | TC-FR002-04 | Ready (uses assumptions) |
| TS-FR002-03 | Boundary | Submit with a spaces-only full name | TC-FR002-05 | Outcome pending (GAP-01, GAP-03) |

The case where all fields are filled is exercised by TC-FR001-01 and is not repeated here.

## FR-003: Email Validation

| Scenario ID | Type | Scenario | Test Cases | Readiness |
|---|---|---|---|---|
| TS-FR003-01 | Positive | Register with standard email formats | TC-FR003-01, TC-FR003-02 | Ready (uses assumptions) |
| TS-FR003-02 | Negative | Submit an email with an essential part missing | TC-FR003-03, TC-FR003-04, TC-FR003-05 | Ready (uses assumptions) |
| TS-FR003-03 | Negative | Submit an otherwise malformed email | TC-FR003-06, TC-FR003-07 | Ready (uses assumptions) |
| TS-FR003-04 | Positive | Register with a plus-tagged email | TC-FR003-08 | Outcome pending (GAP-05) |
| TS-FR003-05 | Boundary | Email at its maximum length | None | Blocked (GAP-04: no limit documented) |

## FR-004: Duplicate Email

| Scenario ID | Type | Scenario | Test Cases | Readiness |
|---|---|---|---|---|
| TS-FR004-01 | Positive | Register with an email that is not yet registered while other accounts exist | TC-FR004-01 | Ready (uses assumptions) |
| TS-FR004-02 | Negative | Register with an already registered email | TC-FR004-02 | Ready (documented) |
| TS-FR004-03 | Boundary | Register with a registered email in different letter case | TC-FR004-03 | Outcome pending (GAP-06) |

## FR-005: Password Validation

| Scenario ID | Type | Scenario | Test Cases | Readiness |
|---|---|---|---|---|
| TS-FR005-01 | Positive | Register with a password that meets every rule | TC-FR005-01 | Ready (uses assumptions) |
| TS-FR005-02 | Negative | Submit a password that lacks one required character type | TC-FR005-02, TC-FR005-03, TC-FR005-04 | Ready (documented) |
| TS-FR005-03 | Boundary | Password length just below, at and just above 8 characters | TC-FR005-05, TC-FR005-06, TC-FR005-07 | Ready (uses assumptions) |
| TS-FR005-04 | Boundary | Password with exactly one of each required character type | TC-FR005-08 | Ready (uses assumptions) |
| TS-FR005-05 | Positive | Password that meets every documented rule but has no lowercase letter | TC-FR005-09 | Ready (uses assumptions) |
| TS-FR005-06 | Boundary | Password whose only possible special character is a space | TC-FR005-10 | Outcome pending (GAP-08) |
| TS-FR005-07 | Boundary | Password at its maximum length | None | Blocked (GAP-07: no maximum documented) |

## FR-006: Successful Registration

| Scenario ID | Type | Scenario | Test Cases | Readiness |
|---|---|---|---|---|
| TS-FR006-01 | Positive | Confirmation message is shown after successful registration | TC-FR006-01 | Ready (uses assumptions) |
| TS-FR006-02 | Negative | Confirmation message is not shown when registration fails | TC-FR006-02 | Ready (uses assumptions) |
| TS-FR006-03 | Positive | Behaviour after the confirmation message | None | Blocked (GAP-12: behaviour not documented) |

## FR-007: Invalid Registration

| Scenario ID | Type | Scenario | Test Cases | Readiness |
|---|---|---|---|---|
| TS-FR007-01 | Negative | One invalid value shows a message and creates no account | TC-FR007-01 | Ready (documented) |
| TS-FR007-02 | Negative | Several invalid values in one submission | TC-FR007-02 | Ready (documented) |
| TS-FR007-03 | Positive | Register successfully after correcting an error | TC-FR007-03 | Ready (uses assumptions) |
| TS-FR007-04 | Negative | Message shown for an already registered email | TC-FR007-04 | Outcome pending (GAP-16) |

## NFR-001: Performance

| Scenario ID | Type | Scenario | Test Cases | Readiness |
|---|---|---|---|---|
| TS-NFR001-01 | Positive | A single registration completes within 3 seconds | TC-NFR001-01 | Outcome pending (GAP-13, GAP-14) |
| TS-NFR001-02 | Boundary | Repeated registration times are compared with the 3-second limit, using a QA-proposed sample of 20 | TC-NFR001-02 | Outcome pending (GAP-13, GAP-14) |

The sample of 20 is proposed by QA (ASM-11). It is not a requirement-defined standard.

## NFR-002: Security

| Scenario ID | Type | Scenario | Test Cases | Readiness |
|---|---|---|---|---|
| TS-NFR002-01 | Positive | The stored password value is not the plain-text password | TC-NFR002-01 | Ready (documented) |
| TS-NFR002-02 | Negative | The plain-text password appears nowhere in the stored user record | TC-NFR002-02 | Ready (documented) |
| TS-NFR002-03 | Positive | Security of the password-hashing mechanism | None | Blocked (GAP-15: mechanism not specified and no implementation evidence) |

TS-NFR002-01 and TS-NFR002-02 check only that the password is not stored in plain text. TS-NFR002-03 is a separate question, and nothing in this phase verifies it.

