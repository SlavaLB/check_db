import psycopg2
from typing import Dict, List

DB_CONFIG = {
    'source': {
        'host': 'localhost',
        'port': 5433,
        'dbname': 'test_db',
        'user': 'admin',
        'password': 'admin123'
    },
    'target': {
        'host': 'localhost',
        'port': 5434,
        'dbname': 'prod_db',
        'user': 'admin',
        'password': 'admin123'
    }
}


def connect_to_db(config: Dict) -> psycopg2.extensions.connection:
    """Подключается к базе данных"""
    # Конвертируем dbname в database для psycopg2
    conn_config = config.copy()
    if 'dbname' in conn_config:
        conn_config['database'] = conn_config.pop('dbname')

    print(f"Подключение к {conn_config.get('database')}...")
    return psycopg2.connect(**conn_config)
