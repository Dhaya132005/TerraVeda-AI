-- TerraVeda AI MySQL Schema (Stage 7)
-- Safe idempotent table definitions that preserve existing tables and data.

CREATE TABLE IF NOT EXISTS farmers (
    id CHAR(36) NOT NULL,
    name VARCHAR(80) NOT NULL,
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at DATETIME(6) NOT NULL,
    updated_at DATETIME(6) NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_farmers_email (email),
    INDEX idx_farmers_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS farmer_profiles (
    farmer_id CHAR(36) NOT NULL,
    phone VARCHAR(32) NOT NULL DEFAULT '',
    farm_location VARCHAR(120) NOT NULL DEFAULT '',
    updated_at DATETIME(6) NOT NULL,
    PRIMARY KEY (farmer_id),
    CONSTRAINT fk_profile_farmer
        FOREIGN KEY (farmer_id) REFERENCES farmers (id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS prediction_history (
    id CHAR(36) NOT NULL,
    farmer_id CHAR(36) NOT NULL,
    nitrogen DOUBLE NOT NULL,
    phosphorus DOUBLE NOT NULL,
    potassium DOUBLE NOT NULL,
    temperature DOUBLE NOT NULL,
    humidity DOUBLE NOT NULL,
    ph DOUBLE NOT NULL,
    rainfall DOUBLE NOT NULL,
    recommended_crop VARCHAR(64) NOT NULL,
    probability DOUBLE NOT NULL,
    confidence_pct DOUBLE NOT NULL,
    alternatives_json JSON NOT NULL,
    distribution_notes_json JSON NOT NULL,
    created_at DATETIME(6) NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT fk_prediction_farmer
        FOREIGN KEY (farmer_id) REFERENCES farmers (id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    INDEX idx_prediction_farmer_created (farmer_id, created_at DESC),
    INDEX idx_prediction_crop (recommended_crop)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
