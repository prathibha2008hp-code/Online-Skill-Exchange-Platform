CREATE TABLE reviews (
    review_id INT AUTO_INCREMENT PRIMARY KEY,

    request_id INT NOT NULL,

    reviewer_id INT NOT NULL,

    reviewee_id INT NOT NULL,

    rating TINYINT NOT NULL,

    comment TEXT,

    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_reviews_request
        FOREIGN KEY (request_id)
        REFERENCES exchange_requests(request_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_reviews_reviewer
        FOREIGN KEY (reviewer_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_reviews_reviewee
        FOREIGN KEY (reviewee_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    CONSTRAINT unique_review_per_request_user
        UNIQUE (request_id, reviewer_id),

    CONSTRAINT chk_reviews_rating_range
        CHECK (rating BETWEEN 1 AND 5),

    INDEX idx_reviews_reviewee (reviewee_id, created_at),
    INDEX idx_reviews_reviewer (reviewer_id),
    INDEX idx_reviews_rating (reviewee_id, rating)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

DELIMITER $$

CREATE TRIGGER trg_reviews_before_insert
BEFORE INSERT ON reviews
FOR EACH ROW
BEGIN
    DECLARE v_requester_id INT;
    DECLARE v_receiver_id INT;
    DECLARE v_status VARCHAR(20);
    DECLARE v_found TINYINT DEFAULT 1;
    DECLARE CONTINUE HANDLER FOR NOT FOUND SET v_found = 0;

    IF NEW.reviewer_id = NEW.reviewee_id THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Users cannot review themselves.';
    END IF;

    SELECT requester_id, receiver_id, status
      INTO v_requester_id, v_receiver_id, v_status
      FROM exchange_requests
     WHERE request_id = NEW.request_id;

    IF v_found = 1 THEN
        IF v_status IS NULL OR v_status <> 'COMPLETED' THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Reviews can only be submitted for COMPLETED exchange requests.';
        END IF;

        IF NOT (
            (NEW.reviewer_id = v_requester_id AND NEW.reviewee_id = v_receiver_id)
            OR (NEW.reviewer_id = v_receiver_id AND NEW.reviewee_id = v_requester_id)
        ) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Reviewer and reviewee must be the participants of the exchange request.';
        END IF;
    END IF;
END$$

CREATE TRIGGER trg_reviews_before_update
BEFORE UPDATE ON reviews
FOR EACH ROW
BEGIN
    DECLARE v_requester_id INT;
    DECLARE v_receiver_id INT;
    DECLARE v_status VARCHAR(20);
    DECLARE v_found TINYINT DEFAULT 1;
    DECLARE CONTINUE HANDLER FOR NOT FOUND SET v_found = 0;

    IF NEW.reviewer_id = NEW.reviewee_id THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Users cannot review themselves.';
    END IF;

    SELECT requester_id, receiver_id, status
      INTO v_requester_id, v_receiver_id, v_status
      FROM exchange_requests
     WHERE request_id = NEW.request_id;

    IF v_found = 1 THEN
        IF v_status IS NULL OR v_status <> 'COMPLETED' THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Reviews can only be submitted for COMPLETED exchange requests.';
        END IF;

        IF NOT (
            (NEW.reviewer_id = v_requester_id AND NEW.reviewee_id = v_receiver_id)
            OR (NEW.reviewer_id = v_receiver_id AND NEW.reviewee_id = v_requester_id)
        ) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Reviewer and reviewee must be the participants of the exchange request.';
        END IF;
    END IF;
END$$

CREATE TRIGGER trg_exchange_requests_protect_reviewed_update
BEFORE UPDATE ON exchange_requests
FOR EACH ROW
BEGIN
    IF (
        OLD.requester_id <> NEW.requester_id
        OR OLD.receiver_id <> NEW.receiver_id
        OR (OLD.status = 'COMPLETED' AND NOT (NEW.status <=> 'COMPLETED'))
    ) AND EXISTS (
        SELECT 1
          FROM reviews
         WHERE request_id = OLD.request_id
    ) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Cannot change participants or revert COMPLETED status of an exchange request that already has reviews.';
    END IF;
END$$

DELIMITER ;
