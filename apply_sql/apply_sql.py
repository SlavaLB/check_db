import psycopg2
import time

from .config_db import DATABASES


def apply_sql_file(host, port, database, user, password, sql_file, db_name=""):
    """
    Применяет SQL файл к указанной базе данных.

    Args:
        host: Хост БД
        port: Порт БД
        database: Имя базы данных
        user: Имя пользователя
        password: Пароль
        sql_file: Путь к SQL файлу
        db_name: Имя для вывода в логах (опционально)
    """
    display_name = db_name or database

    try:
        with open(sql_file, 'r', encoding='utf-8') as f:
            sql_content = f.read()

        conn = psycopg2.connect(
            host=host,
            port=port,
            dbname=database,
            user=user,
            password=password
        )
        conn.autocommit = True

        with conn.cursor() as cursor:
            cursor.execute(sql_content)

        conn.close()

    except FileNotFoundError:
        print(f"❌ Файл {sql_file} не найден")
        return False
    except psycopg2.OperationalError as e:
        print(f"❌ Ошибка подключения к {display_name}: {e}")
        return False
    except Exception as e:
        print(f"❌ Ошибка при выполнении SQL: {e}")
        import traceback
        traceback.print_exc()
        return False

    return True


def wait_for_db(host, port, database, user, password, max_retries=30):
    """Ожидание доступности БД"""
    print(f"⏳ Ожидание доступности {database}...")

    for i in range(max_retries):
        try:
            conn = psycopg2.connect(
                host=host,
                port=port,
                dbname=database,
                user=user,
                password=password,
                connect_timeout=5
            )
            conn.close()
            print(f"   ✅ База данных {database} доступна")
            return True
        except:
            if i % 5 == 0:  # Показываем прогресс каждые 5 попыток
                print(f"   ⏳ Попытка {i + 1}/{max_retries}...")
            time.sleep(1)

    print(f"❌ База данных {database} не доступна после {max_retries} попыток")
    return False


def apply_migration():
    apply_sql_file(
        host='localhost',
        port=5434,
        db_name='prod_db',
        database='prod_db',
        user='admin',
        password='admin123',
        sql_file='init_sql/before_migration.sql'
    )
    return True


def main():
    """Основная функция"""
    # Применяем SQL файлы
    success_count = 0

    for db in DATABASES:
        print(f"\n {db['db_name']}")
        print(f"   Подключение: {db['host']}:{db['port']}/{db['database']}")

        # Ждем доступности БД
        if not wait_for_db(**{k: v for k, v in db.items() if k != 'sql_file' and k != 'db_name'}):
            continue

        # Применяем SQL
        if apply_sql_file(**db):
            success_count += 1

        # Небольшая пауза между БД
        time.sleep(1)

    # Итог
    print("\n" + "=" * 60)
    if success_count == len(DATABASES):
        print("✅ Все базы данных успешно инициализированы!")
        print()
        print("📊 Проверьте структуру БД:")
        print("   Тестовая БД: docker exec -it postgres-source-db psql -U admin -d test_db -c '\\dt'")
        print("   Боевая БД:   docker exec -it postgres-target-db psql -U admin -d prod_db -c '\\dt'")
    else:
        print(f"⚠️  Инициализировано {success_count} из {len(DATABASES)} БД")
        print("   Проверьте ошибки выше")

    return True
