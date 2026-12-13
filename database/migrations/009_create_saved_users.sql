CREATE TABLE saved_users (
    saved_id INT AUTO_INCREMENT PRIMARY KEY,

    user_id INT NOT NULL,

    saved_user_id INT NOT NULL,

    note VARCHAR(255),

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_saved_users_user
        FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_saved_users_saved_user
        FOREIGN KEY (saved_user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    CONSTRAINT unique_saved_user_pair
        UNIQUE (user_id, saved_user_id),

    INDEX idx_saved_users_user_created (user_id, created_at),
    INDEX idx_saved_users_saved_user (saved_user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DELIMITER $$

CREATE TRIGGER trg_saved_users_before_insert
BEFORE INSERT ON saved_users
FOR EACH ROW
BEGIN
    IF NEW.user_id = NEW.saved_user_id THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Users cannot save their own profile.';
    END IF;
END$$

CREATE TRIGGER trg_saved_users_before_update
BEFORE UPDATE ON saved_users
FOR EACH ROW
BEGIN
    IF NEW.user_id = NEW.saved_user_id THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Users cannot save their own profile.';
    END IF;
END$$

DELIMITER ;
