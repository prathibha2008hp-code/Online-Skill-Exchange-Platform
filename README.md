# SkillSwap

**Share Your Skills. Discover New Possibilities.**

SkillSwap is a responsive peer-to-peer learning platform where students can teach skills they know and learn skills from other students in return. The frontend demo uses browser storage and sample profiles so the core experience can be explored without a server.

## Problem statement

Students often want to learn practical skills but have limited access to affordable, personal instruction. At the same time, their peers already have useful knowledge to share. SkillSwap helps both sides find each other and arrange a reciprocal learning exchange.

## Objectives

- Make it easy for students to showcase what they can teach and what they want to learn.
- Help students find compatible learning partners by skill and category.
- Support a clear request, response, and notification flow.
- Provide a polished, accessible experience across desktop, tablet, and mobile.
- Keep the frontend data layer simple to replace with a Flask API and SQLite later.

## Features

- Responsive marketing landing page with platform overview, categories, student profiles, benefits, and testimonials.
- Demo registration and login with client-side validation and password visibility toggle.
- Personalized dashboard with profile completion, skills, incoming requests, active exchanges, and recent activity.
- Searchable student discovery with working category filters and skill cards.
- Student profiles with editable bio, school, skills offered, learning goals, and availability.
- Incoming and sent exchange request management: accept, decline, or cancel.
- Notifications with individual and bulk mark-as-read actions.
- Browser `localStorage` persistence for demo accounts, session, requests, profiles, and notifications.
- Semantic page landmarks, keyboard focus states, and reduced-motion support.

## Technology stack

- HTML5
- CSS3 (responsive layouts, no CSS framework)
- Vanilla JavaScript (hash-based single-page navigation)
- Bootstrap Icons (CDN)
- Google Fonts: Inter and Manrope (CDN)
- `localStorage` for temporary frontend data

No build step or package installation is required. Internet access is needed to load the hosted fonts and icon font; the application itself is static.

## Project structure

```text
Online-Skill-Exchange-Platform/
├── index.html          # App entry point and shared page metadata
├── css/
│   └── style.css       # Shared components, module styles, and responsive rules
├── js/
│   └── app.js          # Routing, demo data, views, validation, and interactions
├── .gitignore
└── README.md
```

The frontend is organized as a single-page application to keep routing simple without introducing dependencies. Views are rendered from a shared app module, while reusable visual patterns and the local demo data layer are centralized for a future API migration.

## Installation and run

1. Clone or download this repository.
2. Open `index.html` in a modern browser, or serve the project directory with any static file server. For example:

   ```bash
   python -m http.server 8000
   ```

3. Visit `http://localhost:8000`.
4. Sign in with the seeded demo account:

   - Email: `maya@skillswap.demo`
   - Password: `swap123`

   Or create a new demo account from the registration page.

All demo accounts and changes are stored in the browser's local storage. To restore the original sample data, clear the site's local storage and reload the page.

## Future backend integration plan

The current state module keeps the data boundary small, making the demo ready to evolve into a Flask and SQLite application:

1. Define Flask endpoints for registration/authentication, student profiles, skills, exchange requests, and notifications.
2. Replace localStorage reads and writes with a small API client using `fetch`, retaining the existing UI and view boundaries.
3. Model users, skills, requests, and notifications in SQLite with foreign keys and indexed lookup fields.
4. Add server-side validation, secure password hashing, authorization checks, and session/token handling; demo credentials and client-side validation are not production authentication.
5. Add integration tests for matching, request state transitions, and notification delivery.

## Team contributions

| Member | Name | Contribution |
| --- | --- | --- |
| Member 1 | [Name] | [Contribution] |
| Member 2 | [Name] | [Contribution] |
| Member 3 | [Name] | [Contribution] |
| Member 4 | [Name] | [Contribution] |
| Member 5 | [Name] | [Contribution] |
