import subprocess
import sys
import os

from apply_sql.apply_sql import main, apply_migration
from new_report.report_generator import get_info, get_info_after_migration


def run_docker_compose():
    try:

        subprocess.run(
            ["docker", "compose", "up", "-d"],
            capture_output=True,
            text=True,
            check=True
        )

        return True

    except subprocess.CalledProcessError as e:
        print(f"Ошибка при выполнении команды: {e}")
        return False


def run_apply_sql():
    return main()


def run_report_on_db():
    return get_info()


def run_report_on_db_after_migration():
    return get_info_after_migration()


def check_migration():
    return apply_migration()


if __name__ == "__main__":
    # Проверяем текущую директорию на наличие docker-compose.yml
    if not os.path.exists("docker-compose.yml") and not os.path.exists("compose.yml"):
        print("Предупреждение: docker-compose.yml не найден в текущей директории")

    print("=" * 60)
    print("ЗАПУСКАЕМ БАЗЫ ДАННЫХ В КОНТЕЙНЕРАХ")
    result_compose = run_docker_compose()
    print("БАЗЫ ДАННЫХ ЗАПУЩЕННЫ")
    print("=" * 60)

    print()
    print("=" * 60)
    print("ИНИЦИАЛИЗАЦИЯ БАЗ ДАННЫХ")
    print("=" * 60)
    result_apply_sql = run_apply_sql()

    print()
    print("=" * 60)
    print("ЗАПУСК ПРОВЕРКИ БАЗ ДАННЫХ")
    print("=" * 60)
    result_run_report_on_db = run_report_on_db()

    print()
    print("=" * 60)
    print("\033[31;1mПрименяем файл миграции\033[0m")
    print("=" * 60)
    result_check_migration = check_migration()

    print()
    print("=" * 60)
    print("Запускаем повторную проверку")
    print("=" * 60)
    result_run_report_on_db_after_migration = run_report_on_db_after_migration()
    print("start.py выполнение завершено")
    sys.exit(0)
