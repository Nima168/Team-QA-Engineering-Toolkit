# Coverage Report: E-commerce User Registration

**Source:** `requirements/requirements.md` (E-commerce User Registration)  
**Execution status:** no tests have been executed. This report measures test design, not product quality.

## 1. Summary

| Measure | Result | Meaning |
|---|---|---|
| Requirement coverage | 9 of 9 (100.0%) | Requirements with at least one test case |
| Requirements with a usable expected result | 8 of 9 (88.9%) | Requirements with at least one case that can be judged pass or fail. NFR-001 cannot yet. |
| Scenario coverage | 28 of 33 (84.8%) | Identified scenarios with at least one test case |
| Scenarios ready to judge | 20 of 33 (60.6%) | Scenarios whose test cases can all be judged pass or fail |
| - Documented only | 6 of 33 (18.2%) | Every expected result follows from the requirement text |
| - Using assumptions | 14 of 33 (42.4%) | At least one expected result relies on a QA assumption and may change if it is rejected |

**100% requirement coverage does not mean the requirements are fully tested.** 8 scenarios have no confirmed expected result, and 5 have no test case. Scenario coverage is measured against the scenarios QA identified, not every possible scenario.

## 2. Coverage limitations

### Scenarios with no test case

| Scenario | Requirement | Description | Reason |
|---|---|---|---|
| TS-FR001-03 | FR-001 | Full name at its minimum and maximum length | GAP-04: no limits documented |
| TS-FR003-05 | FR-003 | Email at its maximum length | GAP-04: no limit documented |
| TS-FR005-07 | FR-005 | Password at its maximum length | GAP-07: no maximum documented |
| TS-FR006-03 | FR-006 | Behaviour after the confirmation message | GAP-12: behaviour not documented |
| TS-NFR002-03 | NFR-002 | Security of the password-hashing mechanism | GAP-15: mechanism not specified and no implementation evidence |

### Scenarios with an outcome pending

Test cases exist, but they cannot be judged pass or fail until the gap is resolved.

| Scenario | Requirement | Test Cases | Gaps |
|---|---|---|---|
| TS-FR001-02 | FR-001 | TC-FR001-02 | GAP-01, GAP-02 |
| TS-FR002-03 | FR-002 | TC-FR002-05 | GAP-01, GAP-03 |
| TS-FR003-04 | FR-003 | TC-FR003-08 | GAP-05 |
| TS-FR004-03 | FR-004 | TC-FR004-03 | GAP-06 |
| TS-FR005-06 | FR-005 | TC-FR005-10 | GAP-08 |
| TS-FR007-04 | FR-007 | TC-FR007-04 | GAP-16 |
| TS-NFR001-01 | NFR-001 | TC-NFR001-01 | GAP-13, GAP-14 |
| TS-NFR001-02 | NFR-001 | TC-NFR001-02 | GAP-13, GAP-14 |

### Conflict affecting full name (GAP-01)

The Overview says users register with email and password, while FR-001 also requires full name. TC-FR001-01 and TC-FR002-01 follow FR-001, so their verdicts are provisional until the product owner confirms. TC-FR001-02 and TC-FR002-05 also depend on the answer.

### Performance sample

TC-NFR001-02 uses 20 registrations. This is a QA-proposed sample (ASM-11), not a requirement-defined standard.

### NFR-002: what is and is not covered

| Question | Status |
|---|---|
| Is the password stored in plain text? | Test cases designed: TC-NFR002-01 and TC-NFR002-02. Not Executed. |
| Is the password-hashing mechanism secure? | **Not covered and not claimed.** The requirements name no mechanism, and there is no implementation evidence to review. |

Passing both NFR-002 cases would show only that the plain-text password was not found in the user record. Encoded or reversibly encrypted passwords could also pass. Assessing the mechanism needs the algorithm, salting and work-factor details, plus access to the implementation or configuration. Other locations, such as logs and backups, are also not checked.

## 3. Requirement-to-test-case traceability matrix

Each test case is counted once, against its primary requirement.

| Requirement | Name | Test Cases | Positive | Negative | Boundary | Total | Scenarios with cases |
|---|---|---|---|---|---|---|---|
| FR-001 | User Registration | TC-FR001-01, TC-FR001-02 | 2 | 0 | 0 | 2 | 2 of 3 |
| FR-002 | Mandatory Fields | TC-FR002-01, TC-FR002-02, TC-FR002-03, TC-FR002-04, TC-FR002-05 | 0 | 4 | 1 | 5 | 3 of 3 |
| FR-003 | Email Validation | TC-FR003-01, TC-FR003-02, TC-FR003-03, TC-FR003-04, TC-FR003-05, TC-FR003-06, TC-FR003-07, TC-FR003-08 | 3 | 5 | 0 | 8 | 4 of 5 |
| FR-004 | Duplicate Email | TC-FR004-01, TC-FR004-02, TC-FR004-03 | 1 | 1 | 1 | 3 | 3 of 3 |
| FR-005 | Password Validation | TC-FR005-01, TC-FR005-02, TC-FR005-03, TC-FR005-04, TC-FR005-05, TC-FR005-06, TC-FR005-07, TC-FR005-08, TC-FR005-09, TC-FR005-10 | 2 | 3 | 5 | 10 | 6 of 7 |
| FR-006 | Successful Registration | TC-FR006-01, TC-FR006-02 | 1 | 1 | 0 | 2 | 2 of 3 |
| FR-007 | Invalid Registration | TC-FR007-01, TC-FR007-02, TC-FR007-03, TC-FR007-04 | 1 | 3 | 0 | 4 | 4 of 4 |
| NFR-001 | Performance | TC-NFR001-01, TC-NFR001-02 | 1 | 0 | 1 | 2 | 2 of 2 |
| NFR-002 | Security | TC-NFR002-01, TC-NFR002-02 | 1 | 1 | 0 | 2 | 2 of 3 |
| **Total** |  |  | 12 | 18 | 8 | 38 | 28 of 33 |

Where a type shows 0:

- **FR-001 negative:** invalid registrations are covered under FR-002, FR-003, FR-005 and FR-007.
- **FR-001 and FR-003 boundary:** blocked by missing length limits (GAP-04).
- **FR-002 positive:** exercised by TC-FR001-01, where all fields are filled.
- **FR-006, FR-007 and NFR-002 boundary:** these requirements define no numeric or range limit.
- **NFR-001 negative:** exceeding the limit is judged within TC-NFR001-02.

## 4. Test case breakdown

| Group | Value | Count |
|---|---|---|
| Expected result basis | Documented | 9 |
| Expected result basis | Assumption | 21 |
| Expected result basis | Needs clarification | 8 |
| Priority (QA-assigned) | High | 19 |
| Priority (QA-assigned) | Medium | 13 |
| Priority (QA-assigned) | Low | 6 |
| Execution status | Not Executed | 38 |

### Priority basis

All priorities are QA-assigned assumptions (ASM-01), not requirement-defined:

- **High:** core registration, main validation rules and password storage.
- **Medium:** messages, performance and secondary validation.
- **Low:** minor variations.

## 5. Gaps and open questions

All 16 items are open and need an answer from the product owner.

| ID | Requirement | Type | Gap | Question |
|---|---|---|---|---|
| GAP-01 | FR-001 | Conflict | The Overview says users register with email and password. FR-001 also requires full name. | Is full name required at registration? |
| GAP-02 | FR-001 | Missing | No rules for the full name: allowed characters, or whether one word is enough. | Which characters and name formats are accepted? |
| GAP-03 | FR-002 | Ambiguous | Not stated whether spaces alone count as a filled field, or whether surrounding spaces are trimmed. | Should a spaces-only value be treated as empty? Are values trimmed? |
| GAP-04 | FR-001, FR-003 | Missing | No minimum or maximum length for full name or email. | What are the length limits for full name and email? |
| GAP-05 | FR-003 | Ambiguous | "Email address format" is not defined. | Which format rule or standard applies? Are plus-tags such as `name+tag@example.com` accepted? |
| GAP-06 | FR-004 | Ambiguous | Not stated whether letter case matters when comparing emails. | Are `User@example.com` and `user@example.com` the same account? |
| GAP-07 | FR-005 | Missing | No maximum password length. | What is the maximum length, and what happens above it? |
| GAP-08 | FR-005 | Ambiguous | "Special character" is not defined. | Which characters count as special? Does a space count? |
| GAP-09 | FR-005 | Possible omission | Lowercase letters are not mentioned, so they are not treated as required. | Is it intentional that a password with no lowercase letter is accepted? |
| GAP-10 | FR-006 | Missing | Confirmation message text and location are not given. | What is the exact message, and where does it appear? |
| GAP-11 | FR-007 | Ambiguous | "Appropriate validation message" is not defined: text, location, and whether all errors or only the first are shown. | What is the message for each error, and are all errors shown together? |
| GAP-12 | FR-006 | Missing | Behaviour after success is not described (for example sign-in, redirect or email verification). | What happens after the confirmation message? |
| GAP-13 | NFR-001 | Ambiguous | "Normal operating conditions" is not defined. | What user load, data volume, environment and network count as normal? |
| GAP-14 | NFR-001 | Ambiguous | "Should" may mean a target or a strict limit. Start and end points of the measurement, sample size, pass rule, and whether rejected requests count are not stated. | Is 3 seconds mandatory, and exactly how is it measured and judged? |
| GAP-15 | NFR-002 | Missing | No storage method is specified, such as a hashing algorithm, salting or work factor. | What password protection mechanism and settings are required? |
| GAP-16 | FR-004, FR-007 | Ambiguous | FR-004 requires prevention but no message. It is unclear whether a duplicate email is "invalid information" under FR-007. A specific message would also reveal that an account exists. | What should the user see when the email is already registered? |

## 6. Assumptions

These are QA interpretations, **not documented requirements**. If one is rejected, review the affected cases.

Each test case lists only the assumptions it uses.

| ID | Assumption | Related gap | Applies to |
|---|---|---|---|
| ASM-01 | Priorities are assigned by QA. The requirements define none. This affects only the Priority field, never an expected result. | None | All 38 cases |
| ASM-02 | Registration is done through a form with full name, email and password inputs and a submit action. The requirements describe no interface. | GAP-01 | All 38 cases |
| ASM-03 | `name@domain.tld` is a valid email shape. An email with no `@`, no domain, no username, two consecutive `@` signs or an inner space is invalid. Plus-tags are not covered by this assumption. | GAP-05 | 35 cases: all except TC-FR002-02, TC-FR002-04, TC-FR003-08 |
| ASM-04 | `#` counts as a special character. No other character is assumed. | GAP-08 | 33 cases: all except TC-FR002-03, TC-FR002-04, TC-FR005-04, TC-FR005-10, TC-FR007-01 |
| ASM-05 | Testers can tell whether an account was created. The method is not specified and does not have to be database access. | None | 32 cases: all except TC-FR006-01, TC-FR007-04, TC-NFR001-01, TC-NFR001-02, TC-NFR002-01, TC-NFR002-02 |
| ASM-06 | Response time runs from submitting the form to the outcome being displayed, and exactly 3.000 seconds is within the limit. | GAP-14 | 2 cases: TC-NFR001-01, TC-NFR001-02 |
| ASM-07 | An ordinary two-word name, such as `Priya Sharma`, is accepted. | GAP-02 | 34 cases: all except TC-FR001-02, TC-FR002-01, TC-FR002-04, TC-FR002-05 |
| ASM-08 | An empty mandatory field is "invalid information", so the FR-007 validation message applies. | None | 4 cases: TC-FR002-01, TC-FR002-02, TC-FR002-03, TC-FR002-04 |
| ASM-09 | The confirmation message appears only after success. FR-006 does not say this directly. | None | 1 case: TC-FR006-02 |
| ASM-10 | Testers can read stored user records in a test environment. | GAP-15 | 2 cases: TC-NFR002-01, TC-NFR002-02 |
| ASM-11 | A sample of 20 registrations is proposed by QA. The requirements define no sample size. | GAP-14 | 1 case: TC-NFR001-02 |

