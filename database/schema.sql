-- ============================================================================
-- AI-Based Food Demand Forecasting and Waste Optimization
-- MySQL Database Schema
-- ============================================================================

CREATE DATABASE IF NOT EXISTS food_demand_forecasting
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE food_demand_forecasting;

-- ----------------------------------------------------------------------------
-- 1. Users Table (Authentication & Role Management)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('admin', 'student', 'staff', 'analyst') NOT NULL DEFAULT 'student',
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_users_email (email)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 2. Food Records Table (Historical Preparation, Sales & Waste Data)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS food_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    record_date DATE NOT NULL,
    food_name VARCHAR(120) NOT NULL,
    category ENUM(
        'Main Course',
        'Bakery',
        'Dairy',
        'Produce',
        'Beverages',
        'Dessert',
        'Snacks'
    ) NOT NULL,
    meal_type ENUM('Breakfast', 'Lunch', 'Dinner', 'Snack') NOT NULL,
    day_of_week VARCHAR(15) NOT NULL,
    is_weekend TINYINT(1) NOT NULL DEFAULT 0,
    is_holiday TINYINT(1) NOT NULL DEFAULT 0,
    promotion_active TINYINT(1) NOT NULL DEFAULT 0,
    weather_condition ENUM('Sunny', 'Cloudy', 'Rainy', 'Stormy') NOT NULL DEFAULT 'Sunny',
    unit_cost DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    selling_price DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    quantity_prepared INT NOT NULL,
    quantity_sold INT NOT NULL,
    quantity_wasted INT NOT NULL,
    waste_reason VARCHAR(120) DEFAULT 'Overproduction',
    created_by INT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT chk_qty_prepared CHECK (quantity_prepared >= 0),
    CONSTRAINT chk_qty_sold CHECK (quantity_sold >= 0),
    CONSTRAINT chk_qty_wasted CHECK (quantity_wasted >= 0),
    CONSTRAINT fk_food_records_user
        FOREIGN KEY (created_by) REFERENCES users(id)
        ON DELETE SET NULL,
    INDEX idx_food_records_date (record_date),
    INDEX idx_food_records_name (food_name),
    INDEX idx_food_records_category (category),
    INDEX idx_food_records_meal (meal_type)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 3. Demand Predictions Table (ML Forecast Logs)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS demand_predictions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    food_name VARCHAR(120) NOT NULL,
    category VARCHAR(60) NOT NULL,
    meal_type ENUM('Breakfast', 'Lunch', 'Dinner', 'Snack') NOT NULL,
    prediction_date DATE NOT NULL,
    is_weekend TINYINT(1) NOT NULL DEFAULT 0,
    is_holiday TINYINT(1) NOT NULL DEFAULT 0,
    promotion_active TINYINT(1) NOT NULL DEFAULT 0,
    weather_condition ENUM('Sunny', 'Cloudy', 'Rainy', 'Stormy') NOT NULL DEFAULT 'Sunny',
    predicted_demand INT NOT NULL,
    recommended_prep_qty INT NOT NULL,
    expected_waste_reduction_pct DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
    confidence_score DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
    model_used VARCHAR(100) NOT NULL DEFAULT 'RandomForestRegressor',
    created_by INT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_predictions_user
        FOREIGN KEY (created_by) REFERENCES users(id)
        ON DELETE SET NULL,
    INDEX idx_predictions_date (prediction_date),
    INDEX idx_predictions_food (food_name)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 4. Smart Recommendations Table (Waste Optimization Actions)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS recommendations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    food_name VARCHAR(120) NOT NULL,
    category VARCHAR(60) NOT NULL,
    issue_type ENUM(
        'Overproduction',
        'Understock',
        'High Waste',
        'Seasonal Shift',
        'Pricing Opportunity'
    ) NOT NULL,
    priority ENUM('High', 'Medium', 'Low') NOT NULL DEFAULT 'Medium',
    recommendation_text TEXT NOT NULL,
    estimated_savings DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    status ENUM('Pending', 'Applied', 'Dismissed') NOT NULL DEFAULT 'Pending',
    created_by INT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_recommendations_user
        FOREIGN KEY (created_by) REFERENCES users(id)
        ON DELETE SET NULL,
    INDEX idx_recommendations_status (status),
    INDEX idx_recommendations_priority (priority)
) ENGINE=InnoDB;
