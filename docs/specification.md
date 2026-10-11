# SimpleBlog Application Specification

Status: Requirements draft for review

## Purpose

Build SimpleBlog for CNS3005 Assignment 1. Version 1 provides a working local blogging application with deliberate SQL injection, cross-site scripting, and cross-site request forgery vulnerabilities. Version 2 preserves the core blogging workflows, fixes the vulnerabilities, and demonstrates that the fixes work.

This document records the assignment requirements and the user's confirmed template and agent assignments. Proposed design choices below remain subject to review before implementation.

## Confirmed decisions

- Use the supplied CSS3 educational website template as the visual baseline for the application specification and implementation. Its bundled name is Edukate - Online Education Website Template by HTML Codex.
- Version 1 uses Yuuji as its sole development agent. Do not automatically involve other DZP agents in Version 1 implementation or review.
- Version 2 involves all nine DZP agents: Gojo, Yuuji, Megumi, Nobara, Todo, Maki, Panda, Inumaki, and Sukuna.
- Preserve the deliberately vulnerable Version 1 separately from the secured Version 2.
- Keep Version 1 local. The assignment explicitly instructs students not to deploy the vulnerable app to the public internet.

## Source material

- Assignment brief: `../Ethical Hacking Assignment 1 - September 2026.docx`, relative to the project root.
- Template identity: `READ-ME.txt` in the project root.
- Template terms: `LICENSE.txt` in the project root. Retain the supplied HTML Codex attribution as required by those terms.
- Existing project setup: `README.md`, with separate `vulnerable/` and `secured/` directories and a Python/Flask stack. Stack selection is an existing setup choice, not an assignment mandate.

## Version 1 mandatory requirements

| ID | Requirement | Acceptance criteria |
| --- | --- | --- |
| V1-FR-01 | User registration | A visitor can create an account and subsequently use it to log in. |
| V1-FR-02 | User login | A registered user can log in and access the blogging workflows. |
| V1-FR-03 | Blog post creation | A user can create and save a blog post. |
| V1-FR-04 | Blog post editing | A user can edit an existing post and view the saved changes. |
| V1-FR-05 | Commenting system | A user can submit a comment and view it on the associated post. |
| V1-VUL-01 | SQL injection | A login form or search field concatenates user input directly into SQL queries. A repeatable local demonstration proves the intended vulnerability works. |
| V1-VUL-02 | Cross-site scripting | A comment or post field renders unsanitized HTML/JavaScript. A repeatable local demonstration proves script execution in that field. |
| V1-VUL-03 | Cross-site request forgery | A state-changing action lacks CSRF token validation. A repeatable local demonstration proves an unintended state change through a cross-origin request using the victim's authenticated session. |
| V1-DEL-01 | Working application | Deliver source code and a running instance, with reproducible setup instructions. |
| V1-DEL-02 | Vulnerability explanations | Explain how each vulnerability works, its potential impact on the app and users, and a realistic attack scenario. |
| V1-DEL-03 | Report material | Provide a vulnerable-app overview and relevant code snippets for the final report. |

The vulnerable application and its explanations are worth 40 marks. A missing protection alone is not sufficient evidence of exploitability; each intended flaw must be demonstrated successfully in the local environment.

## Proposed Version 1 design

The following choices translate the brief into a small application. They are proposals, not additional lecturer requirements.

### Vulnerability placement

- SQL injection in the login flow.
- Stored XSS in comments displayed on the post detail page.
- CSRF in post deletion. Deletion is an added demonstration action; the brief also permits other state-changing actions, such as password changes.

### Supporting behavior

- Visitors can browse posts and read comments.
- Registered users can log in and log out.
- Logged-in users can create posts and comment on posts.
- Authors can edit and delete their own posts during ordinary use.
- Store accounts, posts, and comments persistently.
- Use fabricated accounts and content for demonstrations.
- Provide a repeatable data initialization/reset procedure for local testing.
- Keep accidental defects separate from the three intentional vulnerabilities; intentional vulnerability does not require unrelated features to be broken.

### Data model

| Entity | Proposed fields |
| --- | --- |
| User | ID, username, password representation, creation timestamp |
| Post | ID, author ID, title, body, creation timestamp, update timestamp |
| Comment | ID, post ID, author ID, body, creation timestamp |

Credential handling and validation details will be resolved during design review. Plaintext password storage is not an assignment requirement.

## Template adaptation

Template assets are already present in the project root: `css/`, `scss/`, `js/`, `lib/`, and `img/`. The supplied preview is `online-education-website-template.jpg`.

Reuse the template's typography, blue primary color, navigation, responsive layout, card styling, form styling, spacing, and footer treatment. Adapt its education content to blogging.

| Application screen | Template reference | Proposed adaptation |
| --- | --- | --- |
| Home and post list | `index.html` and `course.html` | Replace education messaging and course cards with SimpleBlog messaging and post cards. |
| Post detail and comments | `detail.html` | Display post title, author, body, comments, and comment form. |
| Registration and login | Existing template form styles | Create account forms consistent with the supplied visual design. |
| Create and edit post | Existing template form styles | Provide title and body fields with save controls. |
| Navigation and footer | Shared elements across template pages | Provide Home, account actions, and New Post according to login state; preserve required attribution. |

Course enrollment, instructor profiles, testimonials, newsletters, and contact-message processing are outside the proposed Version 1 scope. Existing decorative template forms must not imply working features unless implemented and included in scope.

## Version 1 verification and evidence

- Verify registration, ordinary login, post creation, post editing, and commenting.
- Demonstrate SQL injection, XSS, and CSRF against the local Version 1 instance.
- Record each demonstration's prerequisites, affected screen/action, expected result, observed result, and supporting screenshots.
- Preserve Version 1 evidence for the assignment's later before/after comparisons.
- Document setup, test data initialization, and how to reproduce the demonstrations.

Yuuji performs the Version 1 implementation and verification. These checks prove the requested functionality and deliberate vulnerabilities; they do not apply Version 2 remediation prematurely.

## Version 2 baseline and agent allocation

Version 2 must implement input sanitization and output encoding, parameterized queries, CSRF tokens for all state-changing requests, and security headers. The code must explain what each measure does, which vulnerability it mitigates, and why it is effective.

Retest all three vulnerabilities, document successful and unsuccessful attempts honestly, and provide screenshots, before/after comparisons, and the required result table. A full Version 2 design will be developed separately.

| Agent | Proposed Version 2 responsibility |
| --- | --- |
| Gojo | Coordinate scope, handoffs, and acceptance checks. |
| Yuuji | Implement security changes and functional regression checks. |
| Megumi | Assess vulnerabilities, retest attacks, and review security measures. |
| Nobara | Maintain template consistency and understandable user feedback. |
| Todo | Review database access and parameterized queries. |
| Maki | Check performance and regressions introduced by the fixes. |
| Panda | Verify reproducible setup and packaging of both versions. |
| Inumaki | Review request handling, state-changing actions, and response headers. |
| Sukuna | Challenge the proposed fixes and evidence through adversarial review. |

All-agent participation in Version 2 is confirmed. The responsibility allocation is proposed. Sukuna's project review role does not authorize changes to DZP protocol files.

## Decisions for the next design discussion

1. Confirm the proposed login/comment/deletion locations for the three vulnerabilities.
2. Confirm the proposed page set and template adaptations.
3. Confirm the existing Python/Flask setup and select the database.
4. Define account validation, ownership behavior, and the repeatable demonstration environment.

Implementation begins after the design and implementation plan have been reviewed.
