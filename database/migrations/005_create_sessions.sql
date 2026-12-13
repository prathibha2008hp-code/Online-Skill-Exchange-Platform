
CREATE TABLE sessions (
    session_id INT AUTO_INCREMENT PRIMARY KEY,

    request_id INT NOT NULL,

    session_title VARCHAR(150) NOT NULL,

    session_description TEXT,

    scheduled_at DATETIME NOT NULL,

    duration_minutes INT DEFAULT 60,

    meeting_link VARCHAR(500),

    status ENUM(
        'SCHEDULED',
        'COMPLETED',
        'CANCELLED'
    ) DEFAULT 'SCHEDULED',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_sessions_request
        FOREIGN KEY (request_id)
        REFERENCES exchange_requests(request_id)
        ON DELETE CASCADE,

    CONSTRAINT chk_session_duration
        CHECK (duration_minutes > 0)
);
