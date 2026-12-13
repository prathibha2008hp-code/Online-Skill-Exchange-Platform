# Online Skill Exchange Platform — Database Documentation

## 1. Overview

The Online Skill Exchange Platform uses a relational **MySQL** database (`InnoDB`, `utf8mb4`) to manage user profiles, skill catalogs, peer-to-peer skill exchange requests, scheduled learning sessions, direct messaging, post-exchange reviews, in-app notifications, and saved user bookmarks.

### Verified Schema Baseline

| Metric | Verified Count | Source |
| --- | --- | --- |
| Base Tables | 9 | `database/migrations/001`–`009` |
| Foreign Keys | 16 | `INFORMATION_SCHEMA.TABLE_CONSTRAINTS` |
| Triggers | 7 | `INFORMATION_SCHEMA.TRIGGERS` |
| Storage Engine | `InnoDB` | `INFORMATION_SCHEMA.TABLES` |

### Migration Inventory

| Order | Migration File | Primary Object(s) Created |
| --- | --- | --- |
| 001 | `database/migrations/001_create_users.sql` | `users` table |
| 002 | `database/migrations/002_create_skills.sql` | `skills` table |
| 003 | `database/migrations/003_create_user_skills.sql` | `user_skills` table (2 FKs) |
| 004 | `database/migrations/004_create_exchange_requests.sql` | `exchange_requests` table (4 FKs, 2 CHECKs) |
| 005 | `database/migrations/005_create_sessions.sql` | `sessions` table (1 FK, 1 CHECK) |
| 006 | `database/migrations/006_create_messages.sql` | `messages` table (3 FKs, 2 CHECKs, 4 indexes, 2 triggers) |
| 007 | `database/migrations/007_create_reviews.sql` | `reviews` table (3 FKs, 1 CHECK, 3 indexes, 3 triggers) |
| 008 | `database/migrations/008_create_notifications.sql` | `notifications` table (1 FK, 4 CHECKs, 3 indexes) |
| 009 | `database/migrations/009_create_saved_users.sql` | `saved_users` table (2 FKs, 2 indexes, 2 triggers) |

### Application Connectivity & Verification Scripts

- **Connection Pool (`src/config/database.js`)**: Creates and exports a `mysql2/promise` connection pool configured with `utf8mb4`, `waitForConnections: true`, `connectionLimit: 10`, and `queueLimit: 0`. Validates presence of `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` (and optional integer range `1–65535` for `DB_PORT`) as documented in `.env.example`.
- **Connection Smoke Test (`npm run db:test` -> `scripts/test-db-connection.js`)**: Executes `SELECT 1 AS connection_test` and closes the pool.
- **Read-Only Schema Verification (`npm run db:verify` -> `scripts/verify-database.js`)**:
  - Confirms an active database via `SELECT DATABASE() AS active_db`.
  - Queries `INFORMATION_SCHEMA.TABLES` (`TABLE_SCHEMA = DATABASE()`, `TABLE_TYPE = 'BASE TABLE'`) to verify all 9 expected tables exist.
  - Executes `SELECT COUNT(*) AS row_count FROM <table>` across each of the 9 allowlisted tables to confirm `SELECT` query execution.
  - Queries `INFORMATION_SCHEMA.TABLE_CONSTRAINTS` and `INFORMATION_SCHEMA.TRIGGERS` to report total base tables, foreign keys, and triggers.

---

## 2. Entity-Relationship (ER) Overview & Database Workflow

### ER Diagram

```mermaid
erDiagram
    users {
        INT user_id PK
        VARCHAR full_name
        VARCHAR email UK
        VARCHAR password_hash
        TEXT bio
        VARCHAR profile_picture
        VARCHAR location
        BOOLEAN is_active
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    skills {
        INT skill_id PK
        VARCHAR skill_name UK
        VARCHAR category
        TEXT description
        TIMESTAMP created_at
    }

    user_skills {
        INT user_skill_id PK
        INT user_id FK
        INT skill_id FK
        ENUM skill_type
        ENUM proficiency_level
        TIMESTAMP created_at
    }

    exchange_requests {
        INT request_id PK
        INT requester_id FK
        INT receiver_id FK
        INT offered_skill_id FK
        INT requested_skill_id FK
        TEXT message
        ENUM status
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    sessions {
        INT session_id PK
        INT request_id FK
        VARCHAR session_title
        TEXT session_description
        DATETIME scheduled_at
        INT duration_minutes
        VARCHAR meeting_link
        ENUM status
        TIMESTAMP created_at
    }

    messages {
        INT message_id PK
        INT sender_id FK
        INT receiver_id FK
        INT request_id FK
        TEXT message_text
        BOOLEAN is_read
        TIMESTAMP read_at
        TIMESTAMP created_at
    }

    reviews {
        INT review_id PK
        INT request_id FK
        INT reviewer_id FK
        INT reviewee_id FK
        TINYINT rating
        TEXT comment
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    notifications {
        INT notification_id PK
        INT user_id FK
        ENUM notification_type
        VARCHAR title
        TEXT message
        ENUM related_entity_type
        INT related_entity_id
        BOOLEAN is_read
        TIMESTAMP read_at
        TIMESTAMP created_at
    }

    saved_users {
        INT saved_id PK
        INT user_id FK
        INT saved_user_id FK
        VARCHAR note
        TIMESTAMP created_at
    }

    users ||--o{ user_skills : "declares"
    skills ||--o{ user_skills : "categorized in"

    users ||--o{ exchange_requests : "initiates (requester_id)"
    users ||--o{ exchange_requests : "receives (receiver_id)"
    skills ||--o{ exchange_requests : "offered in (offered_skill_id)"
    skills ||--o{ exchange_requests : "requested in (requested_skill_id)"

    exchange_requests ||--o{ sessions : "schedules"
    exchange_requests o|--o{ messages : "contextualizes (nullable)"
    exchange_requests ||--o{ reviews : "evaluated by"

    users ||--o{ messages : "sends (sender_id)"
    users ||--o{ messages : "receives (receiver_id)"

    users ||--o{ reviews : "writes (reviewer_id)"
    users ||--o{ reviews : "receives (reviewee_id)"

    users ||--o{ notifications : "receives"

    users ||--o{ saved_users : "bookmarks (user_id)"
    users ||--o{ saved_users : "bookmarked by (saved_user_id)"
```

### Overall Database Workflow

1. **User Onboarding & Skill Profiling (`users`, `skills`, `user_skills`)**:
   - Accounts are stored in `users` with unique `email` addresses and `is_active` status flags.
   - Canonical skill entries live in `skills` (`skill_name` is unique).
   - `user_skills` acts as the junction table linking a user to skills they want to `'TEACH'` or `'LEARN'`, along with their `'BEGINNER'`, `'INTERMEDIATE'`, or `'ADVANCED'` proficiency level.
2. **Discovery & Bookmarking (`saved_users`)**:
   - Users can bookmark other users of interest in `saved_users` (with an optional private `note`). Database triggers prevent self-bookmarking, and a unique pair constraint prevents duplicate bookmarks.
3. **Skill Exchange Negotiation (`exchange_requests`)**:
   - A requester proposes a swap to a receiver: offering one skill (`offered_skill_id`) in exchange for another (`requested_skill_id`).
   - Database `CHECK` constraints enforce that a user cannot send a request to themselves and cannot offer the exact same skill they are requesting.
   - The request lifecycle progresses through `'PENDING'` -> `'ACCEPTED'` / `'REJECTED'` / `'CANCELLED'` -> `'COMPLETED'`.
4. **Session Scheduling (`sessions`)**:
   - Once an exchange is active, one or more learning sessions are scheduled under `sessions`, tied to the parent `exchange_requests.request_id` with a positive `duration_minutes`, `scheduled_at`, optional `meeting_link`, and status (`'SCHEDULED'`, `'COMPLETED'`, `'CANCELLED'`).
5. **Communication (`messages`)**:
   - Users exchange direct messages stored in `messages`. Messages may optionally reference an `exchange_requests.request_id` (set to `NULL` if the request is deleted).
   - Read-state consistency (`is_read` vs. `read_at`), non-empty text, and no self-messaging are enforced at the database layer.
6. **Completion & Peer Reviews (`reviews`)**:
   - Only after an exchange request reaches `'COMPLETED'` status can its two participants leave reviews for one another in `reviews` (1–5 `rating` and optional `comment`).
   - Database triggers enforce that only the actual `requester_id` and `receiver_id` of a `'COMPLETED'` request can review each other, and protect reviewed requests from having their participants changed or `'COMPLETED'` status reverted.
7. **Event Notifications (`notifications`)**:
   - Platform events (exchange updates, sessions, messages, reviews, or system notices) are persisted in `notifications` per `user_id`, with optional polymorphic references (`related_entity_type`, `related_entity_id`) and strict read-state tracking.

---

## 3. Detailed Table Reference

### 3.1 `users`
- **Migration**: `database/migrations/001_create_users.sql`
- **Purpose**: Stores registered platform user accounts, authentication credentials, profile details, and account activity status.
- **Primary Key**: `user_id`

| Column | Data Type | Constraints / Nullability | Default | Description |
| --- | --- | --- | --- | --- |
| `user_id` | `INT` | `PRIMARY KEY`, `AUTO_INCREMENT` | — | Unique user identifier |
| `full_name` | `VARCHAR(100)` | `NOT NULL` | — | User's display/full name |
| `email` | `VARCHAR(150)` | `NOT NULL`, `UNIQUE` | — | Unique email address for login/contact |
| `password_hash` | `VARCHAR(255)` | `NOT NULL` | — | Hashed password credential |
| `bio` | `TEXT` | `NULL` | `NULL` | User biography or introduction |
| `profile_picture` | `VARCHAR(255)` | `NULL` | `NULL` | Path or URL to profile image |
| `location` | `VARCHAR(100)` | `NULL` | `NULL` | User city/region/location |
| `is_active` | `BOOLEAN` | `NULL` | `TRUE` | Indicates whether the account is active |
| `created_at` | `TIMESTAMP` | `NULL` | `CURRENT_TIMESTAMP` | Record creation timestamp |
| `updated_at` | `TIMESTAMP` | `NULL` | `CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP` | Last update timestamp |

- **Foreign Keys**: None.
- **Unique Constraints**: `email` (inline `UNIQUE`).
- **Relationships**: Parent to `user_skills`, `exchange_requests` (as requester and receiver), `messages` (as sender and receiver), `reviews` (as reviewer and reviewee), `notifications`, and `saved_users` (as owner and bookmarked user).

---

### 3.2 `skills`
- **Migration**: `database/migrations/002_create_skills.sql`
- **Purpose**: Master catalog of skills available to teach, learn, and exchange on the platform.
- **Primary Key**: `skill_id`

| Column | Data Type | Constraints / Nullability | Default | Description |
| --- | --- | --- | --- | --- |
| `skill_id` | `INT` | `PRIMARY KEY`, `AUTO_INCREMENT` | — | Unique skill identifier |
| `skill_name` | `VARCHAR(100)` | `NOT NULL`, `UNIQUE` | — | Canonical name of the skill |
| `category` | `VARCHAR(100)` | `NULL` | `NULL` | Skill category grouping |
| `description` | `TEXT` | `NULL` | `NULL` | Summary of the skill |
| `created_at` | `TIMESTAMP` | `NULL` | `CURRENT_TIMESTAMP` | Record creation timestamp |

- **Foreign Keys**: None.
- **Unique Constraints**: `skill_name` (inline `UNIQUE`).
- **Relationships**: Parent to `user_skills` and `exchange_requests` (via both `offered_skill_id` and `requested_skill_id`).

---

### 3.3 `user_skills`
- **Migration**: `database/migrations/003_create_user_skills.sql`
- **Purpose**: Many-to-many association linking users to skills they can teach (`TEACH`) or wish to learn (`LEARN`), along with proficiency level.
- **Primary Key**: `user_skill_id`

| Column | Data Type | Constraints / Nullability | Default | Description |
| --- | --- | --- | --- | --- |
| `user_skill_id` | `INT` | `PRIMARY KEY`, `AUTO_INCREMENT` | — | Unique user-skill entry identifier |
| `user_id` | `INT` | `NOT NULL`, `FK` | — | References `users(user_id)` |
| `skill_id` | `INT` | `NOT NULL`, `FK` | — | References `skills(skill_id)` |
| `skill_type` | `ENUM('TEACH', 'LEARN')` | `NOT NULL` | — | Whether user teaches or wants to learn the skill |
| `proficiency_level` | `ENUM('BEGINNER', 'INTERMEDIATE', 'ADVANCED')` | `NULL` | `'BEGINNER'` | Self-assessed skill level |
| `created_at` | `TIMESTAMP` | `NULL` | `CURRENT_TIMESTAMP` | Record creation timestamp |

- **Foreign Keys**:
  - `fk_user_skills_user`: `user_id` -> `users(user_id)` (`ON DELETE CASCADE`)
  - `fk_user_skills_skill`: `skill_id` -> `skills(skill_id)` (`ON DELETE CASCADE`)
- **Unique Constraints**:
  - `unique_user_skill_type`: `UNIQUE (user_id, skill_id, skill_type)` — allows a user to have at most one `'TEACH'` entry and one `'LEARN'` entry per skill, preventing duplicate rows of the same type.
- **Relationships**: Joins `users` and `skills`. Deleting a user or skill automatically cascades to remove matching `user_skills` rows.

---

### 3.4 `exchange_requests`
- **Migration**: `database/migrations/004_create_exchange_requests.sql`
- **Purpose**: Tracks skill-swap proposals between two users, specifying the offered skill, requested skill, proposal message, and lifecycle status.
- **Primary Key**: `request_id`

| Column | Data Type | Constraints / Nullability | Default | Description |
| --- | --- | --- | --- | --- |
| `request_id` | `INT` | `PRIMARY KEY`, `AUTO_INCREMENT` | — | Unique exchange request identifier |
| `requester_id` | `INT` | `NOT NULL`, `FK` | — | User initiating the request (`users.user_id`) |
| `receiver_id` | `INT` | `NOT NULL`, `FK` | — | User receiving the request (`users.user_id`) |
| `offered_skill_id` | `INT` | `NOT NULL`, `FK` | — | Skill offered by requester (`skills.skill_id`) |
| `requested_skill_id` | `INT` | `NOT NULL`, `FK` | — | Skill requested from receiver (`skills.skill_id`) |
| `message` | `TEXT` | `NULL` | `NULL` | Optional introductory note |
| `status` | `ENUM('PENDING', 'ACCEPTED', 'REJECTED', 'CANCELLED', 'COMPLETED')` | `NULL` | `'PENDING'` | Current request state |
| `created_at` | `TIMESTAMP` | `NULL` | `CURRENT_TIMESTAMP` | Record creation timestamp |
| `updated_at` | `TIMESTAMP` | `NULL` | `CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP` | Last update timestamp |

- **Foreign Keys** (no `ON DELETE` clause specified; MySQL defaults to `RESTRICT` / `NO ACTION`):
  - `fk_request_requester`: `requester_id` -> `users(user_id)`
  - `fk_request_receiver`: `receiver_id` -> `users(user_id)`
  - `fk_request_offered_skill`: `offered_skill_id` -> `skills(skill_id)`
  - `fk_request_requested_skill`: `requested_skill_id` -> `skills(skill_id)`
- **Check Constraints**:
  - `chk_different_users`: `CHECK (requester_id <> receiver_id)`
  - `chk_different_skills`: `CHECK (offered_skill_id <> requested_skill_id)`
- **Triggers**:
  - `trg_exchange_requests_protect_reviewed_update` (defined in `007_create_reviews.sql`) prevents changing `requester_id`, `receiver_id`, or reverting `status` from `'COMPLETED'` when reviews already exist for that `request_id`.
- **Relationships**: Child of `users` (twice) and `skills` (twice); parent to `sessions`, `messages` (optional), and `reviews`.

---

### 3.5 `sessions`
- **Migration**: `database/migrations/005_create_sessions.sql`
- **Purpose**: Stores scheduled skill-exchange sessions associated with an exchange request.
- **Primary Key**: `session_id`

| Column | Data Type | Constraints / Nullability | Default | Description |
| --- | --- | --- | --- | --- |
| `session_id` | `INT` | `PRIMARY KEY`, `AUTO_INCREMENT` | — | Unique session identifier |
| `request_id` | `INT` | `NOT NULL`, `FK` | — | Associated exchange request (`exchange_requests.request_id`) |
| `session_title` | `VARCHAR(150)` | `NOT NULL` | — | Title of the scheduled session |
| `session_description` | `TEXT` | `NULL` | `NULL` | Agenda or details for the session |
| `scheduled_at` | `DATETIME` | `NOT NULL` | — | Scheduled date and time |
| `duration_minutes` | `INT` | `NULL` | `60` | Session length in minutes |
| `meeting_link` | `VARCHAR(500)` | `NULL` | `NULL` | Video call or meeting URL |
| `status` | `ENUM('SCHEDULED', 'COMPLETED', 'CANCELLED')` | `NULL` | `'SCHEDULED'` | Current session state |
| `created_at` | `TIMESTAMP` | `NULL` | `CURRENT_TIMESTAMP` | Record creation timestamp |

- **Foreign Keys**:
  - `fk_sessions_request`: `request_id` -> `exchange_requests(request_id)` (`ON DELETE CASCADE`)
- **Check Constraints**:
  - `chk_session_duration`: `CHECK (duration_minutes > 0)`
- **Relationships**: Many-to-one with `exchange_requests`. Deleting an exchange request cascades to delete its sessions.

---

### 3.6 `messages`
- **Migration**: `database/migrations/006_create_messages.sql`
- **Engine / Charset**: `InnoDB`, `utf8mb4` (`utf8mb4_unicode_ci`)
- **Purpose**: Stores direct messages exchanged between two users, optionally linked to an exchange request, with read tracking.
- **Primary Key**: `message_id`

| Column | Data Type | Constraints / Nullability | Default | Description |
| --- | --- | --- | --- | --- |
| `message_id` | `INT` | `PRIMARY KEY`, `AUTO_INCREMENT` | — | Unique message identifier |
| `sender_id` | `INT` | `NOT NULL`, `FK` | — | Message author (`users.user_id`) |
| `receiver_id` | `INT` | `NOT NULL`, `FK` | — | Message recipient (`users.user_id`) |
| `request_id` | `INT` | `NULL`, `FK` | `NULL` | Optional linked exchange request (`exchange_requests.request_id`) |
| `message_text` | `TEXT` | `NOT NULL` | — | Message body |
| `is_read` | `BOOLEAN` | `NOT NULL` | `FALSE` | Read status flag |
| `read_at` | `TIMESTAMP` | `NULL` | `NULL` | Timestamp when marked read |
| `created_at` | `TIMESTAMP` | `NOT NULL` | `CURRENT_TIMESTAMP` | Message sent timestamp |

- **Foreign Keys**:
  - `fk_messages_sender`: `sender_id` -> `users(user_id)` (`ON DELETE CASCADE`)
  - `fk_messages_receiver`: `receiver_id` -> `users(user_id)` (`ON DELETE CASCADE`)
  - `fk_messages_request`: `request_id` -> `exchange_requests(request_id)` (`ON DELETE SET NULL`)
- **Check Constraints**:
  - `chk_messages_non_empty`: `CHECK (CHAR_LENGTH(TRIM(message_text)) > 0)`
  - `chk_messages_read_state`: `CHECK ((is_read = FALSE AND read_at IS NULL) OR (is_read = TRUE AND read_at IS NOT NULL))`
- **Indexes**:
  - `idx_messages_conversation (sender_id, receiver_id, created_at)`
  - `idx_messages_reverse_conversation (receiver_id, sender_id, created_at)`
  - `idx_messages_receiver_unread (receiver_id, is_read, created_at)`
  - `idx_messages_request (request_id, created_at)`
- **Triggers**: `trg_messages_before_insert`, `trg_messages_before_update` (disallow `sender_id = receiver_id`).
- **Relationships**: Connects two `users` and optionally references an `exchange_requests` row (`ON DELETE SET NULL` preserves message history if the linked request is removed).

---

### 3.7 `reviews`
- **Migration**: `database/migrations/007_create_reviews.sql`
- **Engine / Charset**: `InnoDB`, `utf8mb4` (`utf8mb4_unicode_ci`)
- **Purpose**: Stores ratings and feedback left by one participant for the other after a completed skill exchange.
- **Primary Key**: `review_id`

| Column | Data Type | Constraints / Nullability | Default | Description |
| --- | --- | --- | --- | --- |
| `review_id` | `INT` | `PRIMARY KEY`, `AUTO_INCREMENT` | — | Unique review identifier |
| `request_id` | `INT` | `NOT NULL`, `FK` | — | Completed exchange request (`exchange_requests.request_id`) |
| `reviewer_id` | `INT` | `NOT NULL`, `FK` | — | User writing the review (`users.user_id`) |
| `reviewee_id` | `INT` | `NOT NULL`, `FK` | — | User being reviewed (`users.user_id`) |
| `rating` | `TINYINT` | `NOT NULL` | — | Star rating from `1` to `5` |
| `comment` | `TEXT` | `NULL` | `NULL` | Optional written review |
| `created_at` | `TIMESTAMP` | `NOT NULL` | `CURRENT_TIMESTAMP` | Review creation timestamp |
| `updated_at` | `TIMESTAMP` | `NOT NULL` | `CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP` | Last update timestamp |

- **Foreign Keys**:
  - `fk_reviews_request`: `request_id` -> `exchange_requests(request_id)` (`ON DELETE CASCADE`)
  - `fk_reviews_reviewer`: `reviewer_id` -> `users(user_id)` (`ON DELETE CASCADE`)
  - `fk_reviews_reviewee`: `reviewee_id` -> `users(user_id)` (`ON DELETE CASCADE`)
- **Unique Constraints**:
  - `unique_review_per_request_user`: `UNIQUE (request_id, reviewer_id)` — each participant can submit at most one review per exchange request.
- **Check Constraints**:
  - `chk_reviews_rating_range`: `CHECK (rating BETWEEN 1 AND 5)`
- **Indexes**:
  - `idx_reviews_reviewee (reviewee_id, created_at)`
  - `idx_reviews_reviewer (reviewer_id)`
  - `idx_reviews_rating (reviewee_id, rating)`
- **Triggers**: `trg_reviews_before_insert`, `trg_reviews_before_update` (and `trg_exchange_requests_protect_reviewed_update` on `exchange_requests`).
- **Relationships**: Ties an `exchange_requests` record to two participating `users`.

---

### 3.8 `notifications`
- **Migration**: `database/migrations/008_create_notifications.sql`
- **Engine / Charset**: `InnoDB`, `utf8mb4` (`utf8mb4_unicode_ci`)
- **Purpose**: Stores user-facing notifications for exchange lifecycle events, sessions, messages, reviews, and system alerts.
- **Primary Key**: `notification_id`

| Column | Data Type | Constraints / Nullability | Default | Description |
| --- | --- | --- | --- | --- |
| `notification_id` | `INT` | `PRIMARY KEY`, `AUTO_INCREMENT` | — | Unique notification identifier |
| `user_id` | `INT` | `NOT NULL`, `FK` | — | Recipient user (`users.user_id`) |
| `notification_type` | `ENUM('EXCHANGE_REQUEST', 'EXCHANGE_ACCEPTED', 'EXCHANGE_REJECTED', 'EXCHANGE_CANCELLED', 'EXCHANGE_COMPLETED', 'SESSION_SCHEDULED', 'SESSION_CANCELLED', 'SESSION_COMPLETED', 'NEW_MESSAGE', 'NEW_REVIEW', 'SYSTEM')` | `NOT NULL` | — | Category of event |
| `title` | `VARCHAR(150)` | `NOT NULL` | — | Short notification heading |
| `message` | `TEXT` | `NOT NULL` | — | Notification body text |
| `related_entity_type` | `ENUM('EXCHANGE_REQUEST', 'SESSION', 'MESSAGE', 'REVIEW', 'USER')` | `NULL` | `NULL` | Optional target entity type |
| `related_entity_id` | `INT` | `NULL` | `NULL` | Optional positive ID of related entity |
| `is_read` | `BOOLEAN` | `NOT NULL` | `FALSE` | Read status flag |
| `read_at` | `TIMESTAMP` | `NULL` | `NULL` | Timestamp when marked read |
| `created_at` | `TIMESTAMP` | `NOT NULL` | `CURRENT_TIMESTAMP` | Notification creation timestamp |

- **Foreign Keys**:
  - `fk_notifications_user`: `user_id` -> `users(user_id)` (`ON DELETE CASCADE`)
- **Check Constraints**:
  - `chk_notifications_title_non_empty`: `CHECK (CHAR_LENGTH(TRIM(title)) > 0)`
  - `chk_notifications_message_non_empty`: `CHECK (CHAR_LENGTH(TRIM(message)) > 0)`
  - `chk_notifications_related_entity`: `CHECK ((related_entity_type IS NULL AND related_entity_id IS NULL) OR (related_entity_type IS NOT NULL AND related_entity_id IS NOT NULL AND related_entity_id > 0))`
  - `chk_notifications_read_state`: `CHECK ((is_read = FALSE AND read_at IS NULL) OR (is_read = TRUE AND read_at IS NOT NULL))`
- **Indexes**:
  - `idx_notifications_user_unread (user_id, is_read, created_at)`
  - `idx_notifications_user_type (user_id, notification_type, created_at)`
  - `idx_notifications_related_entity (related_entity_type, related_entity_id)`
- **Relationships**: Many-to-one with `users`. Uses `(related_entity_type, related_entity_id)` as an application-level polymorphic reference (no foreign key on `related_entity_id`).

---

### 3.9 `saved_users`
- **Migration**: `database/migrations/009_create_saved_users.sql`
- **Engine / Charset**: `InnoDB`, `utf8mb4` (`utf8mb4_unicode_ci`)
- **Purpose**: Allows users to bookmark/favorite other user profiles with an optional personal note.
- **Primary Key**: `saved_id`

| Column | Data Type | Constraints / Nullability | Default | Description |
| --- | --- | --- | --- | --- |
| `saved_id` | `INT` | `PRIMARY KEY`, `AUTO_INCREMENT` | — | Unique bookmark identifier |
| `user_id` | `INT` | `NOT NULL`, `FK` | — | User saving the bookmark (`users.user_id`) |
| `saved_user_id` | `INT` | `NOT NULL`, `FK` | — | Bookmarked user (`users.user_id`) |
| `note` | `VARCHAR(255)` | `NULL` | `NULL` | Optional personal note about the saved user |
| `created_at` | `TIMESTAMP` | `NOT NULL` | `CURRENT_TIMESTAMP` | Bookmark creation timestamp |

- **Foreign Keys**:
  - `fk_saved_users_user`: `user_id` -> `users(user_id)` (`ON DELETE CASCADE`)
  - `fk_saved_users_saved_user`: `saved_user_id` -> `users(user_id)` (`ON DELETE CASCADE`)
- **Unique Constraints**:
  - `unique_saved_user_pair`: `UNIQUE (user_id, saved_user_id)` — prevents duplicate bookmarks of the same target user.
- **Indexes**:
  - `idx_saved_users_user_created (user_id, created_at)`
  - `idx_saved_users_saved_user (saved_user_id)`
- **Triggers**: `trg_saved_users_before_insert`, `trg_saved_users_before_update` (disallow `user_id = saved_user_id`).
- **Relationships**: Self-referential many-to-many join on `users`.

---

## 4. Constraints & Data Integrity Summary

### Referential Integrity Behavior (16 Foreign Keys)

| Child Table | Foreign Keys | Parent Table | `ON DELETE` Behavior |
| --- | --- | --- | --- |
| `user_skills` | `fk_user_skills_user`, `fk_user_skills_skill` | `users`, `skills` | `CASCADE` |
| `exchange_requests` | `fk_request_requester`, `fk_request_receiver`, `fk_request_offered_skill`, `fk_request_requested_skill` | `users` (2), `skills` (2) | Default (`RESTRICT` / `NO ACTION`) |
| `sessions` | `fk_sessions_request` | `exchange_requests` | `CASCADE` |
| `messages` | `fk_messages_sender`, `fk_messages_receiver` | `users` | `CASCADE` |
| `messages` | `fk_messages_request` | `exchange_requests` | `SET NULL` |
| `reviews` | `fk_reviews_request`, `fk_reviews_reviewer`, `fk_reviews_reviewee` | `exchange_requests`, `users` (2) | `CASCADE` |
| `notifications` | `fk_notifications_user` | `users` | `CASCADE` |
| `saved_users` | `fk_saved_users_user`, `fk_saved_users_saved_user` | `users` | `CASCADE` |

Because `exchange_requests` omits `ON DELETE CASCADE`, users or skills referenced by an exchange request cannot be deleted directly while requests exist, preserving historical audit integrity.

### Key `CHECK` & `UNIQUE` Constraints

- **Uniqueness**:
  - `users.email` (`UNIQUE`)
  - `skills.skill_name` (`UNIQUE`)
  - `user_skills` (`unique_user_skill_type` on `(user_id, skill_id, skill_type)`)
  - `reviews` (`unique_review_per_request_user` on `(request_id, reviewer_id)`)
  - `saved_users` (`unique_saved_user_pair` on `(user_id, saved_user_id)`)
- **Domain & Business Rules (`CHECK`)**:
  - `exchange_requests`: `chk_different_users` (`requester_id <> receiver_id`), `chk_different_skills` (`offered_skill_id <> requested_skill_id`).
  - `sessions`: `chk_session_duration` (`duration_minutes > 0`).
  - `messages`: `chk_messages_non_empty` (`CHAR_LENGTH(TRIM(message_text)) > 0`), `chk_messages_read_state` (requires `read_at IS NULL` when `is_read = FALSE` and `read_at IS NOT NULL` when `is_read = TRUE`).
  - `reviews`: `chk_reviews_rating_range` (`rating BETWEEN 1 AND 5`).
  - `notifications`: `chk_notifications_title_non_empty`, `chk_notifications_message_non_empty`, `chk_notifications_read_state` (same read-state invariant as `messages`), and `chk_notifications_related_entity` (both `related_entity_type` and `related_entity_id` must be `NULL` together, or both non-`NULL` with `related_entity_id > 0`).

---

## 5. Triggers Reference (7 Triggers)

Where user-pair foreign keys use `ON DELETE CASCADE` (`messages`, `reviews`, `saved_users`), MySQL disallows referencing those FK columns inside table-level `CHECK` constraints, so self-interaction rules and cross-table invariants are enforced with `BEFORE INSERT` and `BEFORE UPDATE` triggers raising `SQLSTATE '45000'`:

| # | Trigger Name | Table | Timing / Event | Rule Enforced | Error Message (`SQLSTATE '45000'`) |
| --- | --- | --- | --- | --- | --- |
| 1 | `trg_messages_before_insert` | `messages` | `BEFORE INSERT` | Rejects `NEW.sender_id = NEW.receiver_id` | `Users cannot send messages to themselves.` |
| 2 | `trg_messages_before_update` | `messages` | `BEFORE UPDATE` | Rejects `NEW.sender_id = NEW.receiver_id` | `Users cannot send messages to themselves.` |
| 3 | `trg_reviews_before_insert` | `reviews` | `BEFORE INSERT` | Rejects `NEW.reviewer_id = NEW.reviewee_id`; verifies the linked `exchange_requests` row has `status = 'COMPLETED'` and that `(reviewer_id, reviewee_id)` matches the request's `(requester_id, receiver_id)` pair | `Users cannot review themselves.` / `Reviews can only be submitted for COMPLETED exchange requests.` / `Reviewer and reviewee must be the participants of the exchange request.` |
| 4 | `trg_reviews_before_update` | `reviews` | `BEFORE UPDATE` | Same self-review, `'COMPLETED'` status, and participant-pair validation on review updates | Same as `trg_reviews_before_insert` |
| 5 | `trg_exchange_requests_protect_reviewed_update` | `exchange_requests` | `BEFORE UPDATE` | Blocks changing `requester_id`, `receiver_id`, or reverting `status` away from `'COMPLETED'` if any row in `reviews` references `OLD.request_id` | `Cannot change participants or revert COMPLETED status of an exchange request that already has reviews.` |
| 6 | `trg_saved_users_before_insert` | `saved_users` | `BEFORE INSERT` | Rejects `NEW.user_id = NEW.saved_user_id` | `Users cannot save their own profile.` |
| 7 | `trg_saved_users_before_update` | `saved_users` | `BEFORE UPDATE` | Rejects `NEW.user_id = NEW.saved_user_id` | `Users cannot save their own profile.` |
