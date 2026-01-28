-- БОЕВАЯ БД
DROP TABLE IF EXISTS activity_log, reviews, orders, products, users CASCADE;

-- 1. Таблица пользователей
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    full_name VARCHAR(100),
    age INTEGER,
    status VARCHAR(20) DEFAULT 'new',
    created_at DATE,
    updated_at TIMESTAMP
);

-- 2. Таблица товаров
CREATE TABLE products (
    id SERIAL PRIMARY KEY,
    sku VARCHAR(50) NOT NULL,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    price NUMERIC,
    category INTEGER,
    in_stock BOOLEAN,
    stock_quantity INTEGER,
    created_at TIMESTAMP
);

-- 3. Таблица заказов
CREATE TABLE orders (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL,
    total_price DECIMAL(10,2) NOT NULL,
    status VARCHAR(30),
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. Таблица отзывов
CREATE TABLE reviews (
    id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id),
    user_id INTEGER NOT NULL REFERENCES users(id),
    rating INTEGER NOT NULL,
    comment TEXT,
    is_verified BOOLEAN,
    helpful_count INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Существующие данные
INSERT INTO users (username, email, full_name, age, status, created_at) VALUES
('alex_ivanov', 'alex@example.com', 'Алексей Иванов', 25, 'active', '2024-01-15'),
('maria_petrova', 'maria@example.com', 'Мария Петрова', 30, 'active', '2024-01-16'),
('sergey_sidorov', 'sergey@example.com', 'Сергей Сидоров', 19, 'active', '2024-01-17'),
('old_user', 'old@example.com', 'Старый Пользователь', 45, 'new', '2024-01-10');

INSERT INTO products (sku, name, description, price, category, in_stock, stock_quantity, created_at) VALUES
('NB001', 'Ноутбук', 'Игровой ноутбук', 85000, 1, true, 10, '2024-01-15'),
('PH002', 'Смартфон', 'Флагманский смартфон', 65000, 1, true, 20, '2024-01-16'),
('BK003', 'Книга', 'Программирование на Python', 1500, 2, true, 50, '2024-01-17');

INSERT INTO orders (user_id, product_id, quantity, total_price, status) VALUES
(1, 1, 1, 85000, 'completed'),
(2, 2, 2, 130000, 'processing');

INSERT INTO reviews (product_id, user_id, rating, comment, is_verified, helpful_count) VALUES
(1, 1, 5, 'Отличный ноутбук!', true, 10),
(1, 2, 4, 'Нормально', false, 2);


SELECT '✅ Боевая БД создана и заполнена!' as message;