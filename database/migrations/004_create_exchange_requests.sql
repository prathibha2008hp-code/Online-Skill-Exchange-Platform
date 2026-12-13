
CREATE TABLE exchange_requests (
    request_id INT AUTO_INCREMENT PRIMARY KEY,

    requester_id INT NOT NULL,

    receiver_id INT NOT NULL,

    offered_skill_id INT NOT NULL,

    requested_skill_id INT NOT NULL,

    message TEXT,

    status ENUM(
        'PENDING',
        'ACCEPTED',
        'REJECTED',
        'CANCELLED',
        'COMPLETED'
    ) DEFAULT 'PENDING',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_request_requester
        FOREIGN KEY (requester_id)
        REFERENCES users(user_id),

    CONSTRAINT fk_request_receiver
        FOREIGN KEY (receiver_id)
        REFERENCES users(user_id),

    CONSTRAINT fk_request_offered_skill
        FOREIGN KEY (offered_skill_id)
        REFERENCES skills(skill_id),

    CONSTRAINT fk_request_requested_skill
        FOREIGN KEY (requested_skill_id)
        REFERENCES skills(skill_id),

    CONSTRAINT chk_different_users
        CHECK (requester_id <> receiver_id),

    CONSTRAINT chk_different_skills
        CHECK (offered_skill_id <> requested_skill_id)
);

