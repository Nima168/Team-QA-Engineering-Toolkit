# Test Cases: E-commerce User Registration

**Source:** `requirements/requirements.md` (E-commerce User Registration)  
**Total:** 38 test cases  
**Execution status:** every test case is Not Executed.

## How to read this document

- **Requirement ID** is the requirement each case is counted against. **Related requirements** are also touched by the case but are not counted.
- **Priority** is a QA-assigned assumption (ASM-01). The requirements define no priorities.
- **Expected result basis** is one of:
  - **Documented:** the outcome follows from the requirement text, without relying on how QA interprets it.
  - **Assumption:** the outcome also relies on a QA assumption, including that the test data is valid.
  - **Needs clarification:** no pass or fail verdict is possible until the listed gap is resolved.
- **Assumptions** lists only those that apply to that case, and why. A Documented case can still use assumptions for its setup or test data.
- **Database access is not a general precondition.** Only the NFR-002 cases need to read stored records (ASM-10). Cases that check whether an account was created may use any suitable method (ASM-05).
- **There is no shared baseline data.** Each case lists its own data and the assumption behind each value.
- `GAP` and `ASM` IDs are explained in [coverage_report.md](coverage_report.md).
- Reset the test data between cases so that emails are unregistered unless the preconditions say otherwise.

## FR-001: User Registration

### TC-FR001-01: Register with valid details

| Field | Details |
|---|---|
| Test Case ID | TC-FR001-01 |
| Requirement ID | FR-001 |
| Related requirements | FR-002 |
| Test Scenario | TS-FR001-01: Register with a valid full name, email and password |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.fr001.01@example.com` (treated as valid under ASM-03)<br>Password: `Secure#2026` (`#` counted as special under ASM-04) |
| Expected Result | Under FR-001, registration with full name, email and password succeeds and an account is created.<br>**Open conflict (GAP-01):** the Overview mentions only email and password, so it is unconfirmed whether full name is part of registration. A result here is judged against FR-001 only. Review this case when the product owner answers GAP-01. |
| Expected result basis | Assumption |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-01 |
| Priority | High (QA-assigned, ASM-01) |
| Test Type | Functional / Positive |
| Execution Status | Not Executed |

### TC-FR001-02: Name with hyphen and apostrophe

| Field | Details |
|---|---|
| Test Case ID | TC-FR001-02 |
| Requirement ID | FR-001 |
| Related requirements | None |
| Test Scenario | TS-FR001-02: Register with a name containing a hyphen and apostrophe |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Anne-Marie O'Neil` (acceptance open under GAP-02)<br>Email: `qa.fr001.02@example.com` (treated as valid under ASM-03)<br>Password: `Secure#2026` (`#` counted as special under ASM-04) |
| Expected Result | **Needs clarification.** The requirements do not say whether these characters are accepted. Record the actual behaviour. |
| Expected result basis | Needs clarification |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check) |
| Open gaps | GAP-01, GAP-02 |
| Priority | Low (QA-assigned, ASM-01) |
| Test Type | Functional / Positive |
| Execution Status | Not Executed |

## FR-002: Mandatory Fields

### TC-FR002-01: Empty full name

| Field | Details |
|---|---|
| Test Case ID | TC-FR002-01 |
| Requirement ID | FR-002 |
| Related requirements | FR-007 |
| Test Scenario | TS-FR002-01: Submit with exactly one mandatory field empty |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: (empty)<br>Email: `qa.fr002.01@example.com` (treated as valid under ASM-03)<br>Password: `Secure#2026` (`#` counted as special under ASM-04) |
| Expected Result | Registration is prevented, an appropriate validation message is displayed, and no account is created. This follows FR-001 and FR-002.<br>**Open conflict (GAP-01):** the Overview does not mention full name. Review this case if the product owner decides it is not required. |
| Expected result basis | Assumption |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-08 (message for empty field) |
| Open gaps | GAP-11, GAP-01 |
| Priority | High (QA-assigned, ASM-01) |
| Test Type | Functional / Negative |
| Execution Status | Not Executed |

### TC-FR002-02: Empty email

| Field | Details |
|---|---|
| Test Case ID | TC-FR002-02 |
| Requirement ID | FR-002 |
| Related requirements | FR-007 |
| Test Scenario | TS-FR002-01: Submit with exactly one mandatory field empty |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: (empty)<br>Password: `Secure#2026` (`#` counted as special under ASM-04) |
| Expected Result | Registration is prevented, an appropriate validation message is displayed, and no account is created. |
| Expected result basis | Assumption |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data); ASM-08 (message for empty field) |
| Open gaps | GAP-11 |
| Priority | High (QA-assigned, ASM-01) |
| Test Type | Functional / Negative |
| Execution Status | Not Executed |

### TC-FR002-03: Empty password

| Field | Details |
|---|---|
| Test Case ID | TC-FR002-03 |
| Requirement ID | FR-002 |
| Related requirements | FR-007 |
| Test Scenario | TS-FR002-01: Submit with exactly one mandatory field empty |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.fr002.03@example.com` (treated as valid under ASM-03)<br>Password: (empty) |
| Expected Result | Registration is prevented, an appropriate validation message is displayed, and no account is created. |
| Expected result basis | Assumption |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-05 (account check); ASM-07 (name data); ASM-08 (message for empty field) |
| Open gaps | GAP-11 |
| Priority | High (QA-assigned, ASM-01) |
| Test Type | Functional / Negative |
| Execution Status | Not Executed |

### TC-FR002-04: All fields empty

| Field | Details |
|---|---|
| Test Case ID | TC-FR002-04 |
| Requirement ID | FR-002 |
| Related requirements | FR-007 |
| Test Scenario | TS-FR002-02: Submit with all fields empty |
| Preconditions | The registration form is available. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: (empty)<br>Email: (empty)<br>Password: (empty) |
| Expected Result | Registration is prevented, an appropriate validation message is displayed, and no account is created. |
| Expected result basis | Assumption |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-05 (account check); ASM-08 (message for empty field) |
| Open gaps | GAP-11 |
| Priority | Medium (QA-assigned, ASM-01) |
| Test Type | Functional / Negative |
| Execution Status | Not Executed |

### TC-FR002-05: Full name containing one space only

| Field | Details |
|---|---|
| Test Case ID | TC-FR002-05 |
| Requirement ID | FR-002 |
| Related requirements | None |
| Test Scenario | TS-FR002-03: Submit with a spaces-only full name |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: one space character (treatment open under GAP-03)<br>Email: `qa.fr002.05@example.com` (treated as valid under ASM-03)<br>Password: `Secure#2026` (`#` counted as special under ASM-04) |
| Expected Result | **Needs clarification.** The requirements do not say whether a space counts as a filled field. Record the actual behaviour. |
| Expected result basis | Needs clarification |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check) |
| Open gaps | GAP-01, GAP-03 |
| Priority | Medium (QA-assigned, ASM-01) |
| Test Type | Functional / Boundary |
| Execution Status | Not Executed |

## FR-003: Email Validation

### TC-FR003-01: Standard email

| Field | Details |
|---|---|
| Test Case ID | TC-FR003-01 |
| Requirement ID | FR-003 |
| Related requirements | None |
| Test Scenario | TS-FR003-01: Register with standard email formats |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.standard@example.com` (treated as valid under ASM-03)<br>Password: `Secure#2026` (`#` counted as special under ASM-04) |
| Expected Result | Registration succeeds and an account is created. |
| Expected result basis | Assumption |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-05 |
| Priority | High (QA-assigned, ASM-01) |
| Test Type | Functional / Positive |
| Execution Status | Not Executed |

### TC-FR003-02: Email with a subdomain

| Field | Details |
|---|---|
| Test Case ID | TC-FR003-02 |
| Requirement ID | FR-003 |
| Related requirements | None |
| Test Scenario | TS-FR003-01: Register with standard email formats |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.user@mail.example.com` (treated as valid under ASM-03)<br>Password: `Secure#2026` (`#` counted as special under ASM-04) |
| Expected Result | Registration succeeds and an account is created. |
| Expected result basis | Assumption |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-05 |
| Priority | Low (QA-assigned, ASM-01) |
| Test Type | Functional / Positive |
| Execution Status | Not Executed |

### TC-FR003-03: Email without @

| Field | Details |
|---|---|
| Test Case ID | TC-FR003-03 |
| Requirement ID | FR-003 |
| Related requirements | FR-007 |
| Test Scenario | TS-FR003-02: Submit an email with an essential part missing |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.userexample.com` (treated as invalid under ASM-03)<br>Password: `Secure#2026` (`#` counted as special under ASM-04) |
| Expected Result | Registration is prevented, an appropriate validation message is displayed, and no account is created. |
| Expected result basis | Assumption |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-05, GAP-11 |
| Priority | High (QA-assigned, ASM-01) |
| Test Type | Functional / Negative |
| Execution Status | Not Executed |

### TC-FR003-04: Email without a domain

| Field | Details |
|---|---|
| Test Case ID | TC-FR003-04 |
| Requirement ID | FR-003 |
| Related requirements | FR-007 |
| Test Scenario | TS-FR003-02: Submit an email with an essential part missing |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.user@` (treated as invalid under ASM-03)<br>Password: `Secure#2026` (`#` counted as special under ASM-04) |
| Expected Result | Registration is prevented, an appropriate validation message is displayed, and no account is created. |
| Expected result basis | Assumption |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-05, GAP-11 |
| Priority | High (QA-assigned, ASM-01) |
| Test Type | Functional / Negative |
| Execution Status | Not Executed |

### TC-FR003-05: Email without a username

| Field | Details |
|---|---|
| Test Case ID | TC-FR003-05 |
| Requirement ID | FR-003 |
| Related requirements | FR-007 |
| Test Scenario | TS-FR003-02: Submit an email with an essential part missing |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `@example.com` (treated as invalid under ASM-03)<br>Password: `Secure#2026` (`#` counted as special under ASM-04) |
| Expected Result | Registration is prevented, an appropriate validation message is displayed, and no account is created. |
| Expected result basis | Assumption |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-05, GAP-11 |
| Priority | High (QA-assigned, ASM-01) |
| Test Type | Functional / Negative |
| Execution Status | Not Executed |

### TC-FR003-06: Email with two consecutive @ signs

| Field | Details |
|---|---|
| Test Case ID | TC-FR003-06 |
| Requirement ID | FR-003 |
| Related requirements | FR-007 |
| Test Scenario | TS-FR003-03: Submit an otherwise malformed email |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.user@@example.com` (treated as invalid under ASM-03)<br>Password: `Secure#2026` (`#` counted as special under ASM-04) |
| Expected Result | Registration is prevented, an appropriate validation message is displayed, and no account is created. |
| Expected result basis | Assumption |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-05, GAP-11 |
| Priority | Medium (QA-assigned, ASM-01) |
| Test Type | Functional / Negative |
| Execution Status | Not Executed |

### TC-FR003-07: Email with an inner space

| Field | Details |
|---|---|
| Test Case ID | TC-FR003-07 |
| Requirement ID | FR-003 |
| Related requirements | FR-007 |
| Test Scenario | TS-FR003-03: Submit an otherwise malformed email |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa user@example.com` (treated as invalid under ASM-03)<br>Password: `Secure#2026` (`#` counted as special under ASM-04) |
| Expected Result | Registration is prevented, an appropriate validation message is displayed, and no account is created. |
| Expected result basis | Assumption |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-05, GAP-11 |
| Priority | Medium (QA-assigned, ASM-01) |
| Test Type | Functional / Negative |
| Execution Status | Not Executed |

### TC-FR003-08: Plus-tagged email

| Field | Details |
|---|---|
| Test Case ID | TC-FR003-08 |
| Requirement ID | FR-003 |
| Related requirements | None |
| Test Scenario | TS-FR003-04: Register with a plus-tagged email |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.user+tag@example.com` (validity open under GAP-05)<br>Password: `Secure#2026` (`#` counted as special under ASM-04) |
| Expected Result | **Needs clarification.** The accepted email format is not defined. Record the actual behaviour. |
| Expected result basis | Needs clarification |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-05 |
| Priority | Low (QA-assigned, ASM-01) |
| Test Type | Functional / Positive |
| Execution Status | Not Executed |

## FR-004: Duplicate Email

### TC-FR004-01: Unregistered email while another account exists

| Field | Details |
|---|---|
| Test Case ID | TC-FR004-01 |
| Requirement ID | FR-004 |
| Related requirements | FR-001 |
| Test Scenario | TS-FR004-01: Register with an email that is not yet registered while other accounts exist |
| Preconditions | The registration form is available. An account already exists for `existing.user@example.com` (treated as valid under ASM-03). No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.fr004.01@example.com` (treated as valid under ASM-03)<br>Password: `Secure#2026` (`#` counted as special under ASM-04) |
| Expected Result | Registration succeeds, a new account is created, and the existing account is still present. |
| Expected result basis | Assumption |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | None |
| Priority | High (QA-assigned, ASM-01) |
| Test Type | Functional / Positive |
| Execution Status | Not Executed |

### TC-FR004-02: Already registered email

| Field | Details |
|---|---|
| Test Case ID | TC-FR004-02 |
| Requirement ID | FR-004 |
| Related requirements | None |
| Test Scenario | TS-FR004-02: Register with an already registered email |
| Preconditions | The registration form is available. An account already exists for `existing.user@example.com` (treated as valid under ASM-03). |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Arjun Mehta` (accepted under ASM-07)<br>Email: `existing.user@example.com` (treated as valid under ASM-03)<br>Password: `Another#2026` (`#` counted as special under ASM-04) |
| Expected Result | Registration is prevented and no second account is created for the email. The message shown is checked separately in TC-FR007-04. |
| Expected result basis | Documented |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-16 |
| Priority | High (QA-assigned, ASM-01) |
| Test Type | Functional / Negative |
| Execution Status | Not Executed |

### TC-FR004-03: Registered email in different letter case

| Field | Details |
|---|---|
| Test Case ID | TC-FR004-03 |
| Requirement ID | FR-004 |
| Related requirements | None |
| Test Scenario | TS-FR004-03: Register with a registered email in different letter case |
| Preconditions | The registration form is available. An account already exists for `existing.user@example.com` (treated as valid under ASM-03). |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `Existing.User@Example.com` (treated as valid under ASM-03)<br>Password: `Secure#2026` (`#` counted as special under ASM-04) |
| Expected Result | **Needs clarification.** The requirements do not say whether letter case matters. Record whether a second account is created. |
| Expected result basis | Needs clarification |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-06 |
| Priority | Medium (QA-assigned, ASM-01) |
| Test Type | Functional / Boundary |
| Execution Status | Not Executed |

## FR-005: Password Validation

### TC-FR005-01: Password meeting every rule

| Field | Details |
|---|---|
| Test Case ID | TC-FR005-01 |
| Requirement ID | FR-005 |
| Related requirements | None |
| Test Scenario | TS-FR005-01: Register with a password that meets every rule |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.fr005.01@example.com` (treated as valid under ASM-03)<br>Password: `Secure#2026` (`#` counted as special under ASM-04)<br>Password has 11 characters |
| Expected Result | Registration succeeds and an account is created. |
| Expected result basis | Assumption |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-08 |
| Priority | High (QA-assigned, ASM-01) |
| Test Type | Functional / Positive |
| Execution Status | Not Executed |

### TC-FR005-02: No uppercase letter

| Field | Details |
|---|---|
| Test Case ID | TC-FR005-02 |
| Requirement ID | FR-005 |
| Related requirements | FR-007 |
| Test Scenario | TS-FR005-02: Submit a password that lacks one required character type |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.fr005.02@example.com` (treated as valid under ASM-03)<br>Password: `secure#2026` (`#` counted as special under ASM-04)<br>All other password rules are met |
| Expected Result | Registration is prevented, an appropriate validation message is displayed, and no account is created. |
| Expected result basis | Documented |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-11 |
| Priority | High (QA-assigned, ASM-01) |
| Test Type | Functional / Negative |
| Execution Status | Not Executed |

### TC-FR005-03: No number

| Field | Details |
|---|---|
| Test Case ID | TC-FR005-03 |
| Requirement ID | FR-005 |
| Related requirements | FR-007 |
| Test Scenario | TS-FR005-02: Submit a password that lacks one required character type |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.fr005.03@example.com` (treated as valid under ASM-03)<br>Password: `Secure#Pass` (`#` counted as special under ASM-04)<br>All other password rules are met |
| Expected Result | Registration is prevented, an appropriate validation message is displayed, and no account is created. |
| Expected result basis | Documented |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-11 |
| Priority | High (QA-assigned, ASM-01) |
| Test Type | Functional / Negative |
| Execution Status | Not Executed |

### TC-FR005-04: No special character

| Field | Details |
|---|---|
| Test Case ID | TC-FR005-04 |
| Requirement ID | FR-005 |
| Related requirements | FR-007 |
| Test Scenario | TS-FR005-02: Submit a password that lacks one required character type |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.fr005.04@example.com` (treated as valid under ASM-03)<br>Password: `Secure2026`<br>All other password rules are met |
| Expected Result | Registration is prevented, an appropriate validation message is displayed, and no account is created. |
| Expected result basis | Documented |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-11 |
| Priority | High (QA-assigned, ASM-01) |
| Test Type | Functional / Negative |
| Execution Status | Not Executed |

### TC-FR005-05: Password of 7 characters

| Field | Details |
|---|---|
| Test Case ID | TC-FR005-05 |
| Requirement ID | FR-005 |
| Related requirements | FR-007 |
| Test Scenario | TS-FR005-03: Password length just below, at and just above 8 characters |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.fr005.05@example.com` (treated as valid under ASM-03)<br>Password: `Abcd#12` (`#` counted as special under ASM-04)<br>Password has 7 characters; all other rules are met |
| Expected Result | Registration is prevented, an appropriate validation message is displayed, and no account is created. |
| Expected result basis | Documented |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-11 |
| Priority | High (QA-assigned, ASM-01) |
| Test Type | Functional / Boundary |
| Execution Status | Not Executed |

### TC-FR005-06: Password of 8 characters

| Field | Details |
|---|---|
| Test Case ID | TC-FR005-06 |
| Requirement ID | FR-005 |
| Related requirements | None |
| Test Scenario | TS-FR005-03: Password length just below, at and just above 8 characters |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.fr005.06@example.com` (treated as valid under ASM-03)<br>Password: `Abcde#12` (`#` counted as special under ASM-04)<br>Password has 8 characters |
| Expected Result | Registration succeeds and an account is created. |
| Expected result basis | Assumption |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-08 |
| Priority | High (QA-assigned, ASM-01) |
| Test Type | Functional / Boundary |
| Execution Status | Not Executed |

### TC-FR005-07: Password of 9 characters

| Field | Details |
|---|---|
| Test Case ID | TC-FR005-07 |
| Requirement ID | FR-005 |
| Related requirements | None |
| Test Scenario | TS-FR005-03: Password length just below, at and just above 8 characters |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.fr005.07@example.com` (treated as valid under ASM-03)<br>Password: `Abcdef#12` (`#` counted as special under ASM-04)<br>Password has 9 characters |
| Expected Result | Registration succeeds and an account is created. |
| Expected result basis | Assumption |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-08 |
| Priority | Low (QA-assigned, ASM-01) |
| Test Type | Functional / Boundary |
| Execution Status | Not Executed |

### TC-FR005-08: Exactly one uppercase letter, number and special character

| Field | Details |
|---|---|
| Test Case ID | TC-FR005-08 |
| Requirement ID | FR-005 |
| Related requirements | None |
| Test Scenario | TS-FR005-04: Password with exactly one of each required character type |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.fr005.08@example.com` (treated as valid under ASM-03)<br>Password: `Abcdefgh1#` (`#` counted as special under ASM-04)<br>Password has 10 characters |
| Expected Result | Registration succeeds and an account is created. |
| Expected result basis | Assumption |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-08 |
| Priority | Medium (QA-assigned, ASM-01) |
| Test Type | Functional / Boundary |
| Execution Status | Not Executed |

### TC-FR005-09: No lowercase letter

| Field | Details |
|---|---|
| Test Case ID | TC-FR005-09 |
| Requirement ID | FR-005 |
| Related requirements | None |
| Test Scenario | TS-FR005-05: Password that meets every documented rule but has no lowercase letter |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.fr005.09@example.com` (treated as valid under ASM-03)<br>Password: `SECURE#2026` (`#` counted as special under ASM-04) |
| Expected Result | Registration succeeds, because every documented rule is met. Confirm the intent under GAP-09 before treating a rejection as a defect. |
| Expected result basis | Assumption |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-09 |
| Priority | Low (QA-assigned, ASM-01) |
| Test Type | Functional / Positive |
| Execution Status | Not Executed |

### TC-FR005-10: Space as the only possible special character

| Field | Details |
|---|---|
| Test Case ID | TC-FR005-10 |
| Requirement ID | FR-005 |
| Related requirements | None |
| Test Scenario | TS-FR005-06: Password whose only possible special character is a space |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.fr005.10@example.com` (treated as valid under ASM-03)<br>Password: `Secure 2026` (space as special character open under GAP-08) |
| Expected Result | **Needs clarification.** The requirements do not say whether a space is a special character. Record the actual behaviour. |
| Expected result basis | Needs clarification |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-08 |
| Priority | Low (QA-assigned, ASM-01) |
| Test Type | Functional / Boundary |
| Execution Status | Not Executed |

## FR-006: Successful Registration

### TC-FR006-01: Confirmation after success

| Field | Details |
|---|---|
| Test Case ID | TC-FR006-01 |
| Requirement ID | FR-006 |
| Related requirements | FR-001 |
| Test Scenario | TS-FR006-01: Confirmation message is shown after successful registration |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe and record any message displayed. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.fr006.01@example.com` (treated as valid under ASM-03)<br>Password: `Secure#2026` (`#` counted as special under ASM-04) |
| Expected Result | A confirmation message is displayed after registration succeeds. The exact text and location cannot be checked until GAP-10 is resolved. |
| Expected result basis | Assumption |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-07 (name data) |
| Open gaps | GAP-10 |
| Priority | Medium (QA-assigned, ASM-01) |
| Test Type | Functional / Positive |
| Execution Status | Not Executed |

### TC-FR006-02: No confirmation after a failed registration

| Field | Details |
|---|---|
| Test Case ID | TC-FR006-02 |
| Requirement ID | FR-006 |
| Related requirements | FR-007 |
| Test Scenario | TS-FR006-02: Confirmation message is not shown when registration fails |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.fr006.02@example.com` (treated as valid under ASM-03)<br>Password: `Abcd#12` (`#` counted as special under ASM-04) |
| Expected Result | Registration is prevented and no confirmation message is displayed. |
| Expected result basis | Assumption |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data); ASM-09 (no confirmation on failure) |
| Open gaps | None |
| Priority | Medium (QA-assigned, ASM-01) |
| Test Type | Functional / Negative |
| Execution Status | Not Executed |

## FR-007: Invalid Registration

### TC-FR007-01: Message and prevention for one invalid value

| Field | Details |
|---|---|
| Test Case ID | TC-FR007-01 |
| Requirement ID | FR-007 |
| Related requirements | FR-005 |
| Test Scenario | TS-FR007-01: One invalid value shows a message and creates no account |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.fr007.01@example.com` (treated as valid under ASM-03)<br>Password: `Secure2026` |
| Expected Result | A validation message relevant to the password is displayed, registration is prevented, and no account is created. The exact text cannot be checked until GAP-11 is resolved. |
| Expected result basis | Documented |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-11 |
| Priority | High (QA-assigned, ASM-01) |
| Test Type | Functional / Negative |
| Execution Status | Not Executed |

### TC-FR007-02: Several invalid values together

| Field | Details |
|---|---|
| Test Case ID | TC-FR007-02 |
| Requirement ID | FR-007 |
| Related requirements | FR-003, FR-005 |
| Test Scenario | TS-FR007-02: Several invalid values in one submission |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe the result and check whether an account was created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.userexample.com` (treated as invalid under ASM-03)<br>Password: `Abcd#12` (`#` counted as special under ASM-04) |
| Expected Result | Registration is prevented, at least one appropriate validation message is displayed, and no account is created. Whether every error must be shown is open under GAP-11; record what is shown. |
| Expected result basis | Documented |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | GAP-11 |
| Priority | Medium (QA-assigned, ASM-01) |
| Test Type | Functional / Negative |
| Execution Status | Not Executed |

### TC-FR007-03: Correct an error and resubmit

| Field | Details |
|---|---|
| Test Case ID | TC-FR007-03 |
| Requirement ID | FR-007 |
| Related requirements | FR-001 |
| Test Scenario | TS-FR007-03: Register successfully after correcting an error |
| Preconditions | The registration form is available. No account exists for the test email. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data, using the first password.<br>3. Submit the form and observe the result.<br>4. Make sure all fields are filled, replacing the password with the corrected one.<br>5. Submit again, observe the result and check which accounts were created. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.fr007.03@example.com` (treated as valid under ASM-03)<br>Password: `Secure2026`<br>Corrected password: `Secure#2026` (`#` counted as special under ASM-04) |
| Expected Result | The first submission is prevented with a validation message. The corrected submission succeeds and one account is created. |
| Expected result basis | Assumption |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-05 (account check); ASM-07 (name data) |
| Open gaps | None |
| Priority | Medium (QA-assigned, ASM-01) |
| Test Type | Functional / Positive |
| Execution Status | Not Executed |

### TC-FR007-04: Message for an already registered email

| Field | Details |
|---|---|
| Test Case ID | TC-FR007-04 |
| Requirement ID | FR-007 |
| Related requirements | FR-004 |
| Test Scenario | TS-FR007-04: Message shown for an already registered email |
| Preconditions | The registration form is available. An account already exists for `existing.user@example.com` (treated as valid under ASM-03). |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data exactly as listed, leaving any field marked (empty) blank.<br>3. Submit the form.<br>4. Observe and record any message displayed. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `existing.user@example.com` (treated as valid under ASM-03)<br>Password: `Secure#2026` (`#` counted as special under ASM-04) |
| Expected Result | **Needs clarification.** The requirements do not say what message, if any, is shown for a duplicate email. Record what is displayed. |
| Expected result basis | Needs clarification |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-07 (name data) |
| Open gaps | GAP-16 |
| Priority | Medium (QA-assigned, ASM-01) |
| Test Type | Functional / Negative |
| Execution Status | Not Executed |

## NFR-001: Performance

### TC-NFR001-01: Time for one registration

| Field | Details |
|---|---|
| Test Case ID | TC-NFR001-01 |
| Requirement ID | NFR-001 |
| Related requirements | None |
| Test Scenario | TS-NFR001-01: A single registration completes within 3 seconds |
| Preconditions | The registration form is available. No account exists for the test email. Environment, load and network conditions are recorded. |
| Test Steps | 1. Open the registration form.<br>2. Enter the test data.<br>3. Submit the form and start timing.<br>4. Stop timing when the outcome is displayed.<br>5. Record the time and the conditions. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.nfr001.01@example.com` (treated as valid under ASM-03)<br>Password: `Secure#2026` (`#` counted as special under ASM-04) |
| Expected Result | **Needs clarification.** The documented target is completion within 3 seconds. A pass or fail verdict needs a definition of "normal operating conditions". Until then, record the time as indicative only. |
| Expected result basis | Needs clarification |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-06 (timing method); ASM-07 (name data) |
| Open gaps | GAP-13, GAP-14 |
| Priority | Medium (QA-assigned, ASM-01) |
| Test Type | Performance / Positive |
| Execution Status | Not Executed |

### TC-NFR001-02: Repeated times against the 3-second limit

| Field | Details |
|---|---|
| Test Case ID | TC-NFR001-02 |
| Requirement ID | NFR-001 |
| Related requirements | None |
| Test Scenario | TS-NFR001-02: Repeated registration times are compared with the 3-second limit, using a QA-proposed sample of 20 |
| Preconditions | The registration form is available. No accounts exist for the test emails. Environment, load and network conditions are recorded. |
| Test Steps | 1. Open the registration form and enter the data for the first email.<br>2. Submit, and time from submission until the outcome is displayed.<br>3. Repeat for each remaining email.<br>4. Record every time, including the slowest, and the conditions. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.perf.{01-20}@example.com` (treated as valid under ASM-03)<br>Password: `Secure#2026` (`#` counted as special under ASM-04)<br>20 registrations, each with a different email. This is a QA-proposed sample (ASM-11), not a requirement-defined standard. |
| Expected Result | **Needs clarification.** Compare each time with 3.000 seconds: at or below is within the limit, above is over it. The overall pass rule, sample size and conditions are not documented, so results are indicative only. |
| Expected result basis | Needs clarification |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-06 (timing method); ASM-07 (name data); ASM-11 (sample size) |
| Open gaps | GAP-13, GAP-14 |
| Priority | Medium (QA-assigned, ASM-01) |
| Test Type | Performance / Boundary |
| Execution Status | Not Executed |

## NFR-002: Security

### TC-NFR002-01: Stored password is not plain text

| Field | Details |
|---|---|
| Test Case ID | TC-NFR002-01 |
| Requirement ID | NFR-002 |
| Related requirements | None |
| Test Scenario | TS-NFR002-01: The stored password value is not the plain-text password |
| Preconditions | The registration form is available. No account exists for the test email. The tester can read stored user records. |
| Test Steps | 1. Register using the test data.<br>2. Open the stored user record in the test environment.<br>3. Compare the stored password value with the password entered. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.nfr002.01@example.com` (treated as valid under ASM-03)<br>Password: `Secure#2026` (`#` counted as special under ASM-04) |
| Expected Result | The stored password value is not `Secure#2026`. This does not show that the storage mechanism is secure. |
| Expected result basis | Documented |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-07 (name data); ASM-10 (access to stored records) |
| Open gaps | GAP-15 |
| Priority | High (QA-assigned, ASM-01) |
| Test Type | Security / Positive |
| Execution Status | Not Executed |

### TC-NFR002-02: Plain-text password absent from the whole user record

| Field | Details |
|---|---|
| Test Case ID | TC-NFR002-02 |
| Requirement ID | NFR-002 |
| Related requirements | None |
| Test Scenario | TS-NFR002-02: The plain-text password appears nowhere in the stored user record |
| Preconditions | The registration form is available. No account exists for the test email. The tester can read stored user records. |
| Test Steps | 1. Register using the test data.<br>2. Open the stored user record in the test environment.<br>3. Search every field of the record for the exact password entered. |
| Test Data | Full name: `Priya Sharma` (accepted under ASM-07)<br>Email: `qa.nfr002.02@example.com` (treated as valid under ASM-03)<br>Password: `Secure#2026` (`#` counted as special under ASM-04) |
| Expected Result | `Secure#2026` does not appear in any field of the stored user record. This does not show that the storage mechanism is secure. |
| Expected result basis | Documented |
| Assumptions | ASM-01 (priority); ASM-02 (registration form); ASM-03 (email data); ASM-04 (`#` in password); ASM-07 (name data); ASM-10 (access to stored records) |
| Open gaps | GAP-15 |
| Priority | High (QA-assigned, ASM-01) |
| Test Type | Security / Negative |
| Execution Status | Not Executed |

