# Конфигурация БД
DATABASES = [
    {
        'host': 'localhost',
        'port': 5433,
        'database': 'test_db',
        'user': 'admin',
        'password': 'admin123',
        'sql_file': 'init_sql/init_source_db.sql',
        'db_name': 'Тестовая БД (образец)'
    },
    {
        'host': 'localhost',
        'port': 5434,
        'database': 'prod_db',
        'user': 'admin',
        'password': 'admin123',
        'sql_file': 'init_sql/init_target_db.sql',
        'db_name': 'Боевая БД (целевая)'
    }
]
