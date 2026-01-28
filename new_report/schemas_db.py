from typing import Dict, List


def get_database_info(connection) -> Dict:
    """Получает информацию о базе данных"""
    with connection.cursor() as cursor:
        # Получаем имя БД и версию PostgreSQL
        cursor.execute("SELECT current_database(), version()")
        db_name, version = cursor.fetchone()

        # Получаем размер БД
        cursor.execute("SELECT pg_database_size(current_database())")
        size_bytes = cursor.fetchone()[0]
        size_mb = size_bytes / (1024 * 1024)

        return {
            'name': db_name,
            'version': version.split(',')[0],  # Берем только первую часть
            'size_mb': round(size_mb, 2)
        }


def get_all_tables(connection) -> List[str]:
    """Получает список всех таблиц"""
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_type = 'BASE TABLE'
            ORDER BY table_name
        """)
        return [row[0] for row in cursor.fetchall()]


def get_table_columns(connection, table_name: str) -> List[Dict]:
    """Получает информацию о колонках таблицы"""
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT 
                column_name,
                data_type,
                is_nullable,
                column_default
            FROM information_schema.columns 
            WHERE table_schema = 'public'
            AND table_name = %s
            ORDER BY ordinal_position
        """, (table_name,))

        columns = []
        for row in cursor.fetchall():
            columns.append({
                'name': row[0],
                'type': row[1],
                'nullable': row[2] == 'YES',
                'default': row[3]
            })
        return columns


def get_table_info(connection, table_name: str) -> Dict:
    """Получает полную информацию о таблице"""
    with connection.cursor() as cursor:
        # Получаем количество строк
        try:
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            row_count = cursor.fetchone()[0]
        except:
            row_count = 0

        # Получаем индексы
        cursor.execute("""
            SELECT indexname, indexdef 
            FROM pg_indexes 
            WHERE schemaname = 'public' 
            AND tablename = %s
        """, (table_name,))
        indexes = [{'name': row[0], 'definition': row[1]} for row in cursor.fetchall()]

        # Получаем первичные ключи
        cursor.execute("""
            SELECT c.column_name
            FROM information_schema.table_constraints tc
            JOIN information_schema.constraint_column_usage c
                ON tc.constraint_name = c.constraint_name
            WHERE tc.table_schema = 'public'
            AND tc.table_name = %s
            AND tc.constraint_type = 'PRIMARY KEY'
        """, (table_name,))
        primary_keys = [row[0] for row in cursor.fetchall()]

        # ПОЛУЧАЕМ CHECK ОГРАНИЧЕНИЯ - ЭТО ВАЖНО!
        cursor.execute("""
            SELECT 
                tc.constraint_name,
                cc.check_clause
            FROM information_schema.table_constraints tc
            JOIN information_schema.check_constraints cc
                ON tc.constraint_name = cc.constraint_name
            WHERE tc.table_schema = 'public'
                AND tc.table_name = %s
                AND tc.constraint_type = 'CHECK'
        """, (table_name,))
        check_constraints = [{'name': row[0], 'clause': row[1]} for row in cursor.fetchall()]

        # ПОЛУЧАЕМ FOREIGN KEYS - тоже важно
        cursor.execute("""
            SELECT
                tc.constraint_name,
                kcu.column_name,
                ccu.table_name AS foreign_table,
                ccu.column_name AS foreign_column
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
                ON tc.constraint_name = kcu.constraint_name
            JOIN information_schema.constraint_column_usage ccu
                ON ccu.constraint_name = tc.constraint_name
            WHERE tc.table_schema = 'public'
                AND tc.table_name = %s
                AND tc.constraint_type = 'FOREIGN KEY'
        """, (table_name,))
        foreign_keys = []
        for row in cursor.fetchall():
            foreign_keys.append({
                'name': row[0],
                'column': row[1],
                'foreign_table': row[2],
                'foreign_column': row[3]
            })

        return {
            'name': table_name,
            'row_count': row_count,
            'indexes': indexes,
            'primary_keys': primary_keys,
            'check_constraints': check_constraints,  # ДОБАВЛЯЕМ
            'foreign_keys': foreign_keys             # ДОБАВЛЯЕМ
        }


def get_database_schema(connection) -> Dict:
    """Получает полную схему базы данных"""
    schema = {}

    # Получаем информацию о БД
    db_info = get_database_info(connection)

    # Получаем все таблицы
    tables = get_all_tables(connection)

    # Для каждой таблицы получаем детали
    for table_name in tables:
        columns = get_table_columns(connection, table_name)
        table_info = get_table_info(connection, table_name)

        schema[table_name] = {
            'columns': columns,
            'info': table_info
        }

    return {
        'database': db_info,
        'tables': schema
    }