-- User store for MyFlix (MySQL 8 / AWS RDS)
CREATE TABLE IF NOT EXISTS users (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(64)  NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,   -- bcrypt
    created_at    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
);
