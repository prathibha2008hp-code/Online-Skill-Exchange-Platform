
CREATE TABLE user_skills (
    user_skill_id INT AUTO_INCREMENT PRIMARY KEY,

    user_id INT NOT NULL,

    skill_id INT NOT NULL,

    skill_type ENUM('TEACH', 'LEARN') NOT NULL,

    proficiency_level ENUM(
        'BEGINNER',
        'INTERMEDIATE',
        'ADVANCED'
    ) DEFAULT 'BEGINNER',

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_user_skills_user
        FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_user_skills_skill
        FOREIGN KEY (skill_id)
        REFERENCES skills(skill_id)
        ON DELETE CASCADE,

    CONSTRAINT unique_user_skill_type
        UNIQUE (user_id, skill_id, skill_type)
);
