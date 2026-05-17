-- HydroRemind MySQL 数据库初始化脚本

-- 创建数据库
CREATE DATABASE IF NOT EXISTS hydroremind CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- 创建专用用户（可选，更安全）
CREATE USER IF NOT EXISTS 'hydroremind'@'localhost' IDENTIFIED BY 'hydroremind123';
GRANT ALL PRIVILEGES ON hydroremind.* TO 'hydroremind'@'localhost';
FLUSH PRIVILEGES;

-- 使用数据库
USE hydroremind;

-- 用户表
CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(36) PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    email VARCHAR(120) UNIQUE NOT NULL,
    password_hash VARCHAR(256) NOT NULL,
    avatar VARCHAR(10) DEFAULT '💧',
    daily_goal INT DEFAULT 2000,
    cup_size INT DEFAULT 250,
    reminder_interval INT DEFAULT 60,
    reminder_enabled BOOLEAN DEFAULT TRUE,
    active_hours_start TIME DEFAULT '08:00:00',
    active_hours_end TIME DEFAULT '22:00:00',
    is_child BOOLEAN DEFAULT FALSE,
    parent_id VARCHAR(36),
    family_id INT,
    role VARCHAR(20) DEFAULT 'member',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (parent_id) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (family_id) REFERENCES family_groups(id) ON DELETE SET NULL
);

-- 饮水记录表
CREATE TABLE IF NOT EXISTS water_records (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL,
    amount INT NOT NULL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    deleted_at DATETIME,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_timestamp (user_id, timestamp)
);

-- 家庭组表
CREATE TABLE IF NOT EXISTS family_groups (
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50) DEFAULT '我的家庭',
    invite_code VARCHAR(8) UNIQUE,
    owner_id VARCHAR(36) NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 添加外键（家庭组创建后执行）
ALTER TABLE users ADD CONSTRAINT fk_family FOREIGN KEY (family_id) REFERENCES family_groups(id) ON DELETE SET NULL;

-- 微信小程序登录支持
ALTER TABLE users ADD COLUMN wechat_openid VARCHAR(64) UNIQUE DEFAULT NULL;
ALTER TABLE users ADD COLUMN wechat_unionid VARCHAR(64) DEFAULT NULL;
ALTER TABLE users MODIFY COLUMN email VARCHAR(120) NULL;

-- 发烧记录表
CREATE TABLE IF NOT EXISTS fever_records (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL COMMENT '发烧的孩子',
    recorder_id VARCHAR(36) NOT NULL COMMENT '记录人',
    temperature DECIMAL(4,1) NOT NULL COMMENT '体温',
    record_time DATETIME NOT NULL COMMENT '测量时间',
    medicine VARCHAR(100) COMMENT '用药',
    symptoms VARCHAR(500) COMMENT '症状',
    notes TEXT COMMENT '备注',
    voice_text TEXT COMMENT '语音识别原始文本',
    record_type ENUM('voice','manual') DEFAULT 'manual',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at DATETIME,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (recorder_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_time (user_id, record_time),
    INDEX idx_user_deleted (user_id, deleted_at)
);
