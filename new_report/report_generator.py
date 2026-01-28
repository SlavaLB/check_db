from .connect_db import DB_CONFIG
from .comparison_schemas import quick_compare_schemas, quick_after_migrations_compare_schemas


def get_info():
    """Основная функция"""
    quick_compare_schemas(DB_CONFIG['source'], DB_CONFIG['target'])
    return True


def get_info_after_migration():
    print("\033[31;1mПосле применненной миграции\033[0m")
    quick_after_migrations_compare_schemas(DB_CONFIG['source'], DB_CONFIG['target'])
    return True
