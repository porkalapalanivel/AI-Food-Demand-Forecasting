-- ============================================================================
-- AI-Based Food Demand Forecasting and Waste Optimization
-- Sample Seed Data for Testing and Demonstration
-- Note: Users are registered through the app so password hashes are generated
-- securely at runtime (no credentials stored in SQL/source code).
-- ============================================================================

USE food_demand_forecasting;

-- ----------------------------------------------------------------------------
-- Sample Food Preparation, Sales & Waste Records (36 Records)
-- ----------------------------------------------------------------------------
INSERT INTO food_records (
    record_date, food_name, category, meal_type, day_of_week,
    is_weekend, is_holiday, promotion_active, weather_condition,
    unit_cost, selling_price, quantity_prepared, quantity_sold, quantity_wasted, waste_reason
) VALUES
('2026-11-01', 'Vegetable Biryani', 'Main Course', 'Lunch', 'Sunday', 1, 0, 1, 'Sunny', 2.40, 6.50, 150, 142, 8, 'Overproduction'),
('2026-11-01', 'Whole Wheat Croissant', 'Bakery', 'Breakfast', 'Sunday', 1, 0, 0, 'Sunny', 0.85, 2.50, 110, 96, 14, 'End-of-day surplus'),
('2026-11-01', 'Fresh Mango Smoothie', 'Beverages', 'Snack', 'Sunday', 1, 0, 1, 'Sunny', 1.10, 3.75, 95, 91, 4, 'Spoilage'),
('2026-11-02', 'Grilled Chicken Bowl', 'Main Course', 'Lunch', 'Monday', 0, 0, 0, 'Cloudy', 3.10, 7.90, 130, 108, 22, 'Overproduction'),
('2026-11-02', 'Greek Yogurt Parfait', 'Dairy', 'Breakfast', 'Monday', 0, 0, 0, 'Cloudy', 1.25, 3.50, 80, 64, 16, 'Short shelf life'),
('2026-11-02', 'Garden Caesar Salad', 'Produce', 'Dinner', 'Monday', 0, 0, 0, 'Rainy', 1.60, 5.25, 90, 66, 24, 'Low rainy-day footfall'),
('2026-11-03', 'Paneer Tikka Wrap', 'Main Course', 'Lunch', 'Tuesday', 0, 0, 1, 'Sunny', 2.20, 5.95, 125, 119, 6, 'Overproduction'),
('2026-11-03', 'Sourdough Loaf', 'Bakery', 'Breakfast', 'Tuesday', 0, 0, 0, 'Sunny', 1.40, 4.20, 70, 58, 12, 'End-of-day surplus'),
('2026-11-03', 'Dark Chocolate Mousse', 'Dessert', 'Dinner', 'Tuesday', 0, 0, 0, 'Sunny', 1.50, 4.50, 65, 52, 13, 'Overproduction'),
('2026-11-04', 'Vegetable Biryani', 'Main Course', 'Lunch', 'Wednesday', 0, 0, 0, 'Cloudy', 2.40, 6.50, 130, 115, 15, 'Overproduction'),
('2026-11-04', 'Oatmeal Berry Bowl', 'Produce', 'Breakfast', 'Wednesday', 0, 0, 0, 'Rainy', 1.15, 3.60, 85, 68, 17, 'Weather drop'),
('2026-11-04', 'Iced Matcha Latte', 'Beverages', 'Snack', 'Wednesday', 0, 0, 1, 'Sunny', 0.95, 3.80, 100, 94, 6, 'Preparation excess'),
('2026-11-05', 'Grilled Chicken Bowl', 'Main Course', 'Dinner', 'Thursday', 0, 0, 1, 'Sunny', 3.10, 7.90, 140, 133, 7, 'Overproduction'),
('2026-11-05', 'Blueberry Muffin', 'Bakery', 'Breakfast', 'Thursday', 0, 0, 0, 'Cloudy', 0.70, 2.40, 120, 98, 22, 'End-of-day surplus'),
('2026-11-05', 'Fruit Custard Cup', 'Dessert', 'Snack', 'Thursday', 0, 0, 0, 'Cloudy', 1.05, 3.20, 75, 55, 20, 'Short shelf life'),
('2026-11-06', 'Paneer Tikka Wrap', 'Main Course', 'Dinner', 'Friday', 0, 0, 1, 'Sunny', 2.20, 5.95, 145, 139, 6, 'Overproduction'),
('2026-11-06', 'Garden Caesar Salad', 'Produce', 'Lunch', 'Friday', 0, 0, 0, 'Sunny', 1.60, 5.25, 100, 87, 13, 'Wilted greens'),
('2026-11-06', 'Greek Yogurt Parfait', 'Dairy', 'Breakfast', 'Friday', 0, 0, 1, 'Sunny', 1.25, 3.50, 95, 88, 7, 'Short shelf life'),
('2026-11-07', 'Vegetable Biryani', 'Main Course', 'Lunch', 'Saturday', 1, 0, 1, 'Sunny', 2.40, 6.50, 165, 159, 6, 'Overproduction'),
('2026-11-07', 'Whole Wheat Croissant', 'Bakery', 'Breakfast', 'Saturday', 1, 0, 1, 'Sunny', 0.85, 2.50, 130, 122, 8, 'End-of-day surplus'),
('2026-11-07', 'Fresh Mango Smoothie', 'Beverages', 'Snack', 'Saturday', 1, 0, 0, 'Sunny', 1.10, 3.75, 115, 108, 7, 'Preparation excess'),
('2026-11-08', 'Grilled Chicken Bowl', 'Main Course', 'Dinner', 'Sunday', 1, 1, 1, 'Sunny', 3.10, 7.90, 175, 168, 7, 'Overproduction'),
('2026-11-08', 'Dark Chocolate Mousse', 'Dessert', 'Dinner', 'Sunday', 1, 1, 1, 'Sunny', 1.50, 4.50, 95, 89, 6, 'Overproduction'),
('2026-11-08', 'Sourdough Loaf', 'Bakery', 'Breakfast', 'Sunday', 1, 1, 0, 'Cloudy', 1.40, 4.20, 90, 82, 8, 'End-of-day surplus'),
('2026-11-09', 'Paneer Tikka Wrap', 'Main Course', 'Lunch', 'Monday', 0, 0, 0, 'Rainy', 2.20, 5.95, 120, 94, 26, 'Low rainy-day footfall'),
('2026-11-09', 'Oatmeal Berry Bowl', 'Produce', 'Breakfast', 'Monday', 0, 0, 0, 'Rainy', 1.15, 3.60, 80, 63, 17, 'Weather drop'),
('2026-11-09', 'Iced Matcha Latte', 'Beverages', 'Snack', 'Monday', 0, 0, 0, 'Rainy', 0.95, 3.80, 85, 58, 27, 'Cold weather drop'),
('2026-11-10', 'Vegetable Biryani', 'Main Course', 'Lunch', 'Tuesday', 0, 0, 1, 'Sunny', 2.40, 6.50, 135, 128, 7, 'Overproduction'),
('2026-11-10', 'Blueberry Muffin', 'Bakery', 'Breakfast', 'Tuesday', 0, 0, 0, 'Sunny', 0.70, 2.40, 110, 91, 19, 'End-of-day surplus'),
('2026-11-10', 'Fruit Custard Cup', 'Dessert', 'Snack', 'Tuesday', 0, 0, 0, 'Cloudy', 1.05, 3.20, 70, 51, 19, 'Short shelf life'),
('2026-11-11', 'Grilled Chicken Bowl', 'Main Course', 'Lunch', 'Wednesday', 0, 0, 0, 'Cloudy', 3.10, 7.90, 125, 112, 13, 'Overproduction'),
('2026-11-11', 'Garden Caesar Salad', 'Produce', 'Dinner', 'Wednesday', 0, 0, 1, 'Sunny', 1.60, 5.25, 95, 89, 6, 'Wilted greens'),
('2026-11-12', 'Greek Yogurt Parfait', 'Dairy', 'Breakfast', 'Thursday', 0, 0, 0, 'Cloudy', 1.25, 3.50, 85, 67, 18, 'Short shelf life'),
('2026-11-12', 'Whole Wheat Croissant', 'Bakery', 'Breakfast', 'Thursday', 0, 0, 1, 'Sunny', 0.85, 2.50, 115, 108, 7, 'End-of-day surplus'),
('2026-11-13', 'Fresh Mango Smoothie', 'Beverages', 'Snack', 'Friday', 0, 0, 1, 'Sunny', 1.10, 3.75, 110, 104, 6, 'Preparation excess'),
('2026-11-13', 'Dark Chocolate Mousse', 'Dessert', 'Dinner', 'Friday', 0, 0, 1, 'Sunny', 1.50, 4.50, 85, 80, 5, 'Overproduction');

-- ----------------------------------------------------------------------------
-- Sample Recommendations (Initial Actionable Insights)
-- ----------------------------------------------------------------------------
INSERT INTO recommendations (
    food_name, category, issue_type, priority, recommendation_text, estimated_savings, status
) VALUES
('Garden Caesar Salad', 'Produce', 'High Waste', 'High', 'Reduce Monday and rainy-day dinner preparation by 20% and prep greens in two smaller batches.', 145.50, 'Pending'),
('Blueberry Muffin', 'Bakery', 'Overproduction', 'High', 'Lower weekday breakfast batch size from 115 to 95 units and introduce a 4 PM happy-hour bundle.', 112.00, 'Pending'),
('Iced Matcha Latte', 'Beverages', 'Seasonal Shift', 'Medium', 'Cut cold beverage prep estimates by 25% on rainy weekdays and shift focus to warm drinks.', 84.25, 'Pending'),
('Greek Yogurt Parfait', 'Dairy', 'High Waste', 'Medium', 'Align morning prep with historical 70-unit weekday baseline to prevent spoilage losses.', 96.00, 'Applied');
