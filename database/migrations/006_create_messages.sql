CREATE TABLE messages (
    message_id INT AUTO_INCREMENT PRIMARY KEY,

    sender_id INT NOT NULL,

    receiver_id INT NOT NULL,

    request_id INT NULL,

    message_text TEXT NOT NULL,

    is_read BOOLEAN NOT NULL DEFAULT FALSE,

    read_at TIMESTAMP NULL DEFAULT NULL,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_messages_sender
        FOREIGN KEY (sender_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_messages_receiver
        FOREIGN KEY (receiver_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_messages_request
        FOREIGN KEY (request_id)
        REFERENCES exchange_requests(request_id)
        ON DELETE SET NULL,

    CONSTRAINT chk_messages_non_empty
        CHECK (CHAR_LENGTH(TRIM(message_text)) > 0),

    CONSTRAINT chk_messages_read_state
        CHECK (
            (is_read = FALSE AND read_at IS NULL)
            OR (is_read = TRUE AND read_at IS NOT NULL)
        ),

    INDEX idx_messages_conversation (sender_id, receiver_id, created_at),
    INDEX idx_messages_reverse_conversation (receiver_id, sender_id, created_at),
    INDEX idx_messages_receiver_unread (receiver_id, is_read, created_at),
    INDEX idx_messages_request (request_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DELIMITER $$

CREATE TRIGGER trg_messages_before_insert
BEFORE INSERT ON messages
FOR EACH ROW
BEGIN
    IF NEW.sender_id = NEW.receiver_id THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Users cannot send messages to themselves.';
    END IF;
END$$

CREATE TRIGGER trg_messages_before_update
BEFORE UPDATE ON messages
FOR EACH ROW
BEGIN
    IF NEW.sender_id = NEW.receiver_id THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Users cannot send messages to themselves.';
    END IF;
END$$

DELIMITER ;
