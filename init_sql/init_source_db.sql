-- ТЕСТОВАЯ БД (образец с изменениями)
DROP TABLE IF EXISTS audit_log, reviews, orders, products, users CASCADE;

-- 1. Таблица пользователей (ОБНОВЛЕНА)
-- Изменение: age было >= 0, стало >= 18, status новый default, created_at стало TIMESTAMP, updated_at стало CURRENT_TIMESTAMP
-- НОВАЯ колонка (phone)
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    full_name VARCHAR(100),
    age INTEGER CHECK (age >= 18),
    status VARCHAR(20) DEFAULT 'active',
    phone VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Таблица товаров (ОБНОВЛЕНА)
-- Изменение: category было INTEGER, стало VARCHAR, price теперь правильный тип
-- Добавлено: updated_at
CREATE TABLE products (
    id SERIAL PRIMARY KEY,
    sku VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    price DECIMAL(10,2) NOT NULL CHECK (price > 0),
    category VARCHAR(50),
    in_stock BOOLEAN DEFAULT true,
    stock_quantity INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Таблица заказов
-- Изменение: status новый default
CREATE TABLE orders (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    total_price DECIMAL(10,2) NOT NULL CHECK (total_price > 0),
    status VARCHAR(30) DEFAULT 'pending',
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. Таблица отзывов (ОБНОВЛЕНА)
-- НОВЫЙ unique_user_product_review
-- Изменение: is_verified, helpful_count
CREATE TABLE reviews (
    id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id),
    user_id INTEGER NOT NULL REFERENCES users(id),
    rating INTEGER NOT NULL CHECK (rating >= 1 AND rating <= 5),
    comment TEXT,
    is_verified BOOLEAN DEFAULT false,
    helpful_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT unique_user_product_review UNIQUE(user_id, product_id)
);

-- Тестовые данные
INSERT INTO users (username, email, full_name, age, phone) VALUES
('alex_ivanov', 'alex@example.com', 'Алексей Иванов', 25, '+79991234567'),
('maria_petrova', 'maria@example.com', 'Мария Петрова', 30, '+79997654321'),
('sergey_sidorov', 'sergey@example.com', 'Сергей Сидоров', 22, NULL);

INSERT INTO products (sku, name, description, price, category, stock_quantity) VALUES
('NB001', 'Ноутбук', 'Игровой ноутбук', 89999.99, 'electronics', 15),
('PH002', 'Смартфон', 'Флагманский смартфон', 69999.50, 'electronics', 30),
('BK003', 'Книга', 'Программирование на Python', 1999.99, 'books', 100);

INSERT INTO orders (user_id, product_id, quantity, total_price, status) VALUES
(1, 1, 1, 89999.99, 'completed'),
(2, 2, 1, 69999.50, 'pending'),
(3, 3, 2, 3999.98, 'shipped');

INSERT INTO reviews (product_id, user_id, rating, comment, is_verified) VALUES
(1, 1, 5, 'Отличный ноутбук!', true),
(2, 2, 4, 'Хороший телефон, но дорогой', false),
(3, 3, 5, 'Лучшая книга по Python', true);


SELECT '✅ Тестовая БД создана и заполнена!' as message;