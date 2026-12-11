-- Run this once in MySQL Workbench (File > Open SQL Script, then click the lightning bolt).
-- Connect as "root" (or any admin account) first.

CREATE DATABASE IF NOT EXISTS event_manager
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Dedicated application user (change the password, then use the same one in your .env file).
CREATE USER IF NOT EXISTS 'event_user'@'localhost' IDENTIFIED BY 'ChangeMe_123!';
GRANT ALL PRIVILEGES ON event_manager.* TO 'event_user'@'localhost';
FLUSH PRIVILEGES;

USE event_manager;
