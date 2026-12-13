CREATE TABLE notifications (
    notification_id INT AUTO_INCREMENT PRIMARY KEY,

    user_id INT NOT NULL,

    notification_type ENUM(
        'EXCHANGE_REQUEST',
        'EXCHANGE_ACCEPTED',
        'EXCHANGE_REJECTED',
        'EXCHANGE_CANCELLED',
        'EXCHANGE_COMPLETED',
        'SESSION_SCHEDULED',
        'SESSION_CANCELLED',
        'SESSION_COMPLETED',
        'NEW_MESSAGE',
        'NEW_REVIEW',
        'SYSTEM'
    ) NOT NULL,

    title VARCHAR(150) NOT NULL,

    message TEXT NOT NULL,

    related_entity_type ENUM(
        'EXCHANGE_REQUEST',
        'SESSION',
        'MESSAGE',
        'REVIEW',
        'USER'
    ) NULL,

    related_entity_id INT NULL,

    is_read BOOLEAN NOT NULL DEFAULT FALSE,

    read_at TIMESTAMP NULL DEFAULT NULL,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_notifications_user
        FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    CONSTRAINT chk_notifications_title_non_empty
        CHECK (CHAR_LENGTH(TRIM(title)) > 0),

    CONSTRAINT chk_notifications_message_non_empty
        CHECK (CHAR_LENGTH(TRIM(message)) > 0),

    CONSTRAINT chk_notifications_related_entity
        CHECK (
            (related_entity_type IS NULL AND related_entity_id IS NULL)
            OR (related_entity_type IS NOT NULL AND related_entity_id IS NOT NULL AND related_entity_id > 0)
        ),

    CONSTRAINT chk_notifications_read_state
        CHECK (
            (is_read = FALSE AND read_at IS NULL)
            OR (is_read = TRUE AND read_at IS NOT NULL)
        ),

    INDEX idx_notifications_user_unread (user_id, is_read, created_at),
    INDEX idx_notifications_user_type (user_id, notification_type, created_at),
    INDEX idx_notifications_related_entity (related_entity_type, related_entity_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
