from datetime import datetime
import psycopg2
from typing import Dict, List
from collections import defaultdict


class SimpleDBSchemaComparator:

    def __init__(self, source_config: Dict, target_config: Dict):
        self.source_config = source_config
        self.target_config = target_config

    @staticmethod
    def _connect(config: Dict):
        """Подключается к БД"""
        conn_config = config.copy()
        if 'dbname' in conn_config:
            conn_config['database'] = conn_config.pop('dbname')
        return psycopg2.connect(**conn_config)

    @staticmethod
    def _get_column_info(conn, table_name: str) -> Dict:
        """Получает информацию о колонках одной таблицы"""
        with conn.cursor() as cur:
            cur.execute("""
                SELECT 
                    column_name,
                    data_type,
                    udt_name,
                    is_nullable,
                    column_default,
                    character_maximum_length,
                    numeric_precision,
                    numeric_scale,
                    datetime_precision
                FROM information_schema.columns 
                WHERE table_schema = 'public'
                AND table_name = %s
                ORDER BY ordinal_position
            """, (table_name,))

            columns = {}
            for row in cur.fetchall():
                col_info = {
                    'name': row[0],
                    'type': row[1],
                    'udt_name': row[2],  # Пользовательский тип
                    'nullable': row[3] == 'YES',
                    'default': row[4],
                    'max_length': row[5],
                    'precision': row[6],  # Для NUMERIC/DECIMAL
                    'scale': row[7],  # Для NUMERIC/DECIMAL
                    'datetime_precision': row[8]
                }
                columns[row[0]] = col_info
            return columns

    @staticmethod
    def _get_table_constraints(conn, table_name: str) -> Dict:
        """Получает ограничения таблицы, фильтруя системные NOT NULL"""
        with conn.cursor() as cur:
            # CHECK constraints - фильтруем системные NOT NULL
            cur.execute("""
                SELECT tc.constraint_name, cc.check_clause
                FROM information_schema.table_constraints tc
                JOIN information_schema.check_constraints cc
                    ON tc.constraint_name = cc.constraint_name
                WHERE tc.table_schema = 'public'
                    AND tc.table_name = %s
                    AND tc.constraint_type = 'CHECK'
            """, (table_name,))

            checks = {}
            for row in cur.fetchall():
                constraint_name = row[0]
                check_clause = row[1]

                # Проверяем, является ли это системным NOT NULL ограничением
                # Системные имеют имена типа "2200_16482_1_not_null" и условие "column IS NOT NULL"
                is_system_not_null = (
                        constraint_name
                        and constraint_name[0].isdigit()  # начинается с цифры
                        and '_not_null' in constraint_name  # содержит "_not_null"
                        and 'IS NOT NULL' in check_clause  # проверка NOT NULL
                )

                if not is_system_not_null:
                    checks[constraint_name] = check_clause

            # FOREIGN KEY constraints
            cur.execute("""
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
            fks = []
            for row in cur.fetchall():
                fks.append({
                    'name': row[0],
                    'column': row[1],
                    'foreign_table': row[2],
                    'foreign_column': row[3]
                })

            # UNIQUE constraints
            cur.execute("""
                SELECT constraint_name, column_name
                FROM information_schema.key_column_usage
                WHERE table_schema = 'public'
                    AND table_name = %s
                    AND constraint_name IN (
                        SELECT constraint_name 
                        FROM information_schema.table_constraints
                        WHERE constraint_type = 'UNIQUE'
                    )
            """, (table_name,))
            uniques = {}
            for row in cur.fetchall():
                uniques[row[0]] = uniques.get(row[0], []) + [row[1]]

            return {
                'checks': checks,
                'foreign_keys': fks,
                'unique_constraints': uniques
            }

    def compare_schemas_simple(self) -> Dict:
        """Сравнивает схемы простым способом"""
        result = {
            'new_tables': [],
            'missing_tables': [],
            'table_differences': {},
            'summary': {}
        }

        # Подключаемся к обеим БД
        with self._connect(self.source_config) as source_conn, \
                self._connect(self.target_config) as target_conn:

            # Получаем списки таблиц
            source_tables = self._get_table_list(source_conn)
            target_tables = self._get_table_list(target_conn)

            # Находим различия в таблицах
            result['new_tables'] = sorted(set(source_tables) - set(target_tables))
            result['missing_tables'] = sorted(set(target_tables) - set(source_tables))

            # Сравниваем общие таблицы
            common_tables = set(source_tables) & set(target_tables)

            for table in sorted(common_tables):
                differences = self._compare_table_simple(
                    source_conn, target_conn, table
                )
                # Только если есть реальные различия
                if differences and any(differences.values()):
                    result['table_differences'][table] = differences

            # Сводка
            result['summary'] = {
                'source_table_count': len(source_tables),
                'target_table_count': len(target_tables),
                'new_tables_count': len(result['new_tables']),
                'modified_tables_count': len(result['table_differences'])
            }

        return result

    @staticmethod
    def _get_table_list(conn) -> List[str]:
        """Получает список таблиц"""
        with conn.cursor() as cur:
            cur.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_type = 'BASE TABLE'
                ORDER BY table_name
            """)
            return [row[0] for row in cur.fetchall()]

    def _compare_table_simple(self, source_conn, target_conn, table_name: str) -> Dict:
        """Сравнивает одну таблицу"""
        differences = defaultdict(list)

        # Сравниваем колонки
        source_cols = self._get_column_info(source_conn, table_name)
        target_cols = self._get_column_info(target_conn, table_name)

        for col_name, source_col in source_cols.items():
            if col_name not in target_cols:
                differences['new_columns'].append(col_name)
            else:
                target_col = target_cols[col_name]

                # Проверяем реальные различия
                diff_desc = []

                # 1. Тип данных
                source_type = source_col['type'].lower()
                target_type = target_col['type'].lower()

                # NUMERIC и DECIMAL считаем эквивалентными
                if source_type != target_type:
                    # Для числовых типов проверяем, не являются ли они эквивалентными
                    numeric_types = {'numeric', 'decimal', 'decimal(10,2)', 'numeric(10,2)'}
                    source_norm = source_type.split('(')[0]  # Убираем precision/scale
                    target_norm = target_type.split('(')[0]

                    if not (source_norm in numeric_types and target_norm in numeric_types):
                        diff_desc.append(f"type: {target_col['type']} → {source_col['type']}")

                # 2. NULL/NOT NULL (показываем, если действительно меняется)
                if source_col['nullable'] != target_col['nullable']:
                    source_nullable = 'NULL' if source_col['nullable'] else 'NOT NULL'
                    target_nullable = 'NULL' if target_col['nullable'] else 'NOT NULL'
                    diff_desc.append(f"nullable: {target_nullable} → {source_nullable}")

                # 3. DEFAULT значение
                source_default = source_col['default']
                target_default = target_col['default']

                # Нормализуем значения DEFAULT
                def normalize_default(value):
                    if value is None:
                        return None
                    value = str(value)
                    # Убираем кавычки и CAST
                    value = value.replace("'", "")
                    # Убираем ::type
                    if '::' in value:
                        value = value.split('::')[0]
                    return value.strip()

                norm_source = normalize_default(source_default)
                norm_target = normalize_default(target_default)

                if norm_source != norm_target:
                    show_source = source_default if source_default else 'NULL'
                    show_target = target_default if target_default else 'NULL'
                    diff_desc.append(f"default: {show_target} → {show_source}")

                if diff_desc:
                    differences['modified_columns'].append({
                        'column': col_name,
                        'changes': diff_desc
                    })

        # Проверяем удаленные колонки
        for col_name in set(target_cols.keys()) - set(source_cols.keys()):
            differences['removed_columns'].append(col_name)

        # Сравниваем ограничения
        source_constraints = self._get_table_constraints(source_conn, table_name)
        target_constraints = self._get_table_constraints(target_conn, table_name)

        # CHECK constraints (фильтруем системные NOT NULL)
        def is_system_not_null(constraint_name, check_clause):
            """Определяет, является ли CHECK ограничение системным NOT NULL"""
            return (
                    constraint_name and
                    constraint_name[0].isdigit() and
                    '_not_null' in constraint_name.lower() and
                    'IS NOT NULL' in check_clause
            )

        # Фильтруем системные NOT NULL из source
        source_checks_filtered = {
            k: v for k, v in source_constraints['checks'].items()
            if not is_system_not_null(k, v)
        }

        # Фильтруем системные NOT NULL из target
        target_checks_filtered = {
            k: v for k, v in target_constraints['checks'].items()
            if not is_system_not_null(k, v)
        }

        source_checks = set(f"{k}: {v}" for k, v in source_checks_filtered.items())
        target_checks = set(f"{k}: {v}" for k, v in target_checks_filtered.items())

        new_checks = source_checks - target_checks
        removed_checks = target_checks - source_checks

        if new_checks:
            differences['new_checks'] = list(new_checks)
        if removed_checks:
            differences['removed_checks'] = list(removed_checks)

        # УНИЧТОЖАЕМ пустые списки - это важно!
        result = {}
        for key, value in differences.items():
            if value:  # Только если список не пустой
                result[key] = value

        return result if result else None

    @staticmethod
    def print_report_simple(result: Dict):
        """Выводит простой отчет"""
        print("\n" + "=" * 60)
        print("\033[31;1mСРАВНЕНИЕ СХЕМ БАЗ ДАННЫХ ПОСЛЕ МИГРАЦИИ\033[0m")
        print("=" * 60)

        summary = result['summary']
        print(f"\nСводка:")
        print(f"  Таблиц в тестовой БД: {summary['source_table_count']}")
        print(f"  Таблиц в боевой БД: {summary['target_table_count']}")
        print(f"  Новых таблиц: {summary['new_tables_count']}")
        print(f"  Измененных таблиц: {summary['modified_tables_count']}")

        if result['new_tables']:
            print(f"\nНовые таблицы:")
            for table in result['new_tables']:
                print(f"  • {table}")

        if result['table_differences']:
            print(f"\nИзменения в таблицах:")
            for table, diffs in result['table_differences'].items():
                print(f"\n{table}:")
                if diffs.get('new_columns'):
                    print(f"  Новые колонки: {', '.join(diffs['new_columns'])}")
                if diffs.get('modified_columns'):
                    print(f"  Измененные колонки:")
                    for col in diffs['modified_columns']:
                        print(f"    • {col['column']}: {', '.join(col['changes'])}")
                if diffs.get('new_checks'):
                    print(f"  Новые CHECK ограничения:")
                    for check in diffs['new_checks']:
                        print(f"    • {check}")

    @staticmethod
    def generate_report(result: Dict, filename: str) -> str:
        """Генерирует текстовый отчет"""
        lines = []
        lines.append("=" * 80)
        lines.append("ОТЧЕТ О СРАВНЕНИИ СХЕМ БАЗ ДАННЫХ")
        lines.append("=" * 80)
        lines.append(f"Дата генерации: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"Источник: test_db (тестовая БД)")
        lines.append(f"Цель: prod_db (боевая БД)")
        lines.append("")

        summary = result['summary']
        lines.append("СВОДКА:")
        lines.append("-" * 40)
        lines.append(f"  • Таблиц в тестовой БД: {summary['source_table_count']}")
        lines.append(f"  • Таблиц в боевой БД: {summary['target_table_count']}")
        lines.append(f"  • Новых таблиц: {summary['new_tables_count']}")
        lines.append(f"  • Измененных таблиц: {summary['modified_tables_count']}")
        lines.append("")

        if result['new_tables']:
            lines.append("НОВЫЕ ТАБЛИЦЫ (только в тестовой БД):")
            lines.append("-" * 40)
            for table in result['new_tables']:
                lines.append(f"  • {table}")
            lines.append("")

        if result['missing_tables']:
            lines.append("ТАБЛИЦЫ ТОЛЬКО В БОЕВОЙ БД:")
            lines.append("-" * 40)
            for table in result['missing_tables']:
                lines.append(f"  • {table}")
            lines.append("")

        if result['table_differences']:
            lines.append("ИЗМЕНЕНИЯ В ТАБЛИЦАХ:")
            lines.append("=" * 80)

            for table_name, diffs in sorted(result['table_differences'].items()):
                lines.append(f"\nТаблица: {table_name}")
                lines.append("-" * 40)

                if diffs.get('new_columns'):
                    lines.append("  Новые колонки:")
                    for col in diffs['new_columns']:
                        lines.append(f"    • {col}")

                if diffs.get('modified_columns'):
                    lines.append("  Измененные колонки:")
                    for col in diffs['modified_columns']:
                        lines.append(f"    • {col['column']}:")
                        for change in col['changes']:
                            lines.append(f"      → {change}")

                if diffs.get('removed_columns'):
                    lines.append("  Удаленные колонки (только в боевой БД):")
                    for col in diffs['removed_columns']:
                        lines.append(f"    • {col}")

                if diffs.get('new_checks'):
                    lines.append("  Новые CHECK ограничения:")
                    for check in diffs['new_checks']:
                        lines.append(f"    • {check}")

        lines.append("\n" + "=" * 80)
        lines.append(f"Файл миграции сгенерирован: {filename}")
        lines.append("Перед выполнением создайте резервную копию БД!")
        lines.append("=" * 80)

        return "\n".join(lines)

    def generate_migration_sql(self, result: Dict) -> str:
        """Генерирует SQL для миграции"""
        sql_lines = []

        # Заголовок
        sql_lines.append("-- SQL МИГРАЦИЯ ДЛЯ СИНХРОНИЗАЦИИ БОЕВОЙ БД С ТЕСТОВОЙ")
        sql_lines.append(f"-- Создано: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        sql_lines.append("-- Источник: test_db (тестовая БД)")
        sql_lines.append("-- Цель: prod_db (боевая БД)")
        sql_lines.append("-- ВНИМАНИЕ: Перед выполнением создайте резервную копию БД!")
        sql_lines.append("")
        sql_lines.append("BEGIN;")
        sql_lines.append("")

        # Новые таблицы
        if result.get('new_tables'):
            sql_lines.append("-- НОВЫЕ ТАБЛИЦЫ (требуют ручного создания)")
            sql_lines.append("-- Внимание: здесь только заглушки!")
            sql_lines.append("-- Нужно создать таблицы по образцу из тестовой БД")
            for table in result['new_tables']:
                sql_lines.append(f"-- CREATE TABLE {table} (...);")
            sql_lines.append("")

        # Изменения в таблицах
        if result.get('table_differences'):
            sql_lines.append("-- ИЗМЕНЕНИЯ В СУЩЕСТВУЮЩИХ ТАБЛИЦАХ")

            for table_name, diffs in sorted(result['table_differences'].items()):
                sql_lines.append(f"\n-- Таблица: {table_name}")

                # Новые колонки
                if diffs.get('new_columns'):
                    # Нужно получить информацию о новых колонках
                    with self._connect(self.source_config) as conn:
                        source_cols = self._get_column_info(conn, table_name)

                        for col_name in diffs['new_columns']:
                            if col_name in source_cols:
                                col_info = source_cols[col_name]
                                nullable = "" if not col_info['nullable'] else "NULL"
                                default = f" DEFAULT {col_info['default']}" if col_info['default'] else ""
                                sql = f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_info['type']}"

                                # Добавляем precision/scale для NUMERIC/DECIMAL
                                if col_info['type'].lower() in ['numeric', 'decimal'] and col_info.get('precision'):
                                    if col_info.get('scale') is not None:
                                        sql += f"({col_info['precision']},{col_info['scale']})"
                                    else:
                                        sql += f"({col_info['precision']})"

                                if nullable:
                                    sql += f" {nullable}"
                                if default:
                                    sql += default
                                sql_lines.append(sql + ";")

                # Измененные колонки - нужно получить информацию о колонках для деталей
                if diffs.get('modified_columns'):
                    # Получаем информацию о колонках из обеих БД
                    with self._connect(self.source_config) as source_conn, \
                            self._connect(self.target_config) as target_conn:

                        source_cols = self._get_column_info(source_conn, table_name)
                        target_cols = self._get_column_info(target_conn, table_name)

                        for col in diffs['modified_columns']:
                            col_name = col['column']

                            # Получаем информацию о колонках
                            source_col = source_cols.get(col_name)
                            target_col = target_cols.get(col_name)

                            if not source_col or not target_col:
                                continue

                            for change in col['changes']:
                                if change.startswith('type:'):
                                    # Изменение типа
                                    new_type = change.split(' → ')[1]
                                    sql = f"ALTER TABLE {table_name} ALTER COLUMN {col_name} TYPE {new_type}"

                                    # Добавляем precision/scale для NUMERIC/DECIMAL
                                    if new_type.lower() in ['numeric', 'decimal'] and source_col.get('precision'):
                                        if source_col.get('scale') is not None:
                                            sql += f"({source_col['precision']},{source_col['scale']})"
                                        else:
                                            sql += f"({source_col['precision']})"

                                    sql_lines.append(sql + ";")

                                elif change.startswith('nullable:'):
                                    # Изменение NULL/NOT NULL
                                    if '→ NOT NULL' in change:
                                        sql_lines.append(
                                            f"ALTER TABLE {table_name} ALTER COLUMN {col_name} SET NOT NULL;")
                                    elif '→ NULL' in change:
                                        sql_lines.append(
                                            f"ALTER TABLE {table_name} ALTER COLUMN {col_name} DROP NOT NULL;")

                                elif change.startswith('default:'):
                                    # Изменение DEFAULT
                                    parts = change.split(' → ')
                                    new_default = parts[1]

                                    if new_default == 'NULL':
                                        sql_lines.append(
                                            f"ALTER TABLE {table_name} ALTER COLUMN {col_name} DROP DEFAULT;")
                                    else:
                                        # Получаем реальное значение DEFAULT из source
                                        if source_col['default']:
                                            sql_lines.append(
                                                f"ALTER TABLE {table_name} ALTER COLUMN {col_name} SET DEFAULT {source_col['default']};")
                                        else:
                                            sql_lines.append(
                                                f"ALTER TABLE {table_name} ALTER COLUMN {col_name} DROP DEFAULT;")

                # Удаленные колонки
                if diffs.get('removed_columns'):
                    sql_lines.append("-- ВНИМАНИЕ: Колонки, которые есть только в боевой БД")
                    sql_lines.append("-- Возможно, их нужно удалить или переименовать")
                    for col in diffs['removed_columns']:
                        sql_lines.append(f"-- ALTER TABLE {table_name} DROP COLUMN {col};")

                # Новые CHECK ограничения
                if diffs.get('new_checks'):
                    for check in diffs['new_checks']:
                        if ': ' in check:
                            check_name, check_condition = check.split(': ', 1)

                            # Пропускаем системные NOT NULL
                            if check_name[0].isdigit() and 'IS NOT NULL' in check_condition:
                                continue

                            # Безопасное имя
                            if check_name and check_name[0].isdigit():
                                quoted_check_name = f'"{check_name}"'
                            else:
                                quoted_check_name = check_name

                            sql_lines.append(
                                f"ALTER TABLE {table_name} ADD CONSTRAINT {quoted_check_name} CHECK ({check_condition});")

        sql_lines.append("")
        sql_lines.append("COMMIT;")
        sql_lines.append("-- Миграция завершена")

        return "\n".join(sql_lines)

    def save_report_to_file(self, result: Dict, report_filename: str = "schema_comparison_report.txt"):
        """Сохраняет отчет в файл"""
        report_text = self.generate_report(result, filename="init_sql/before_migration.txt")

        with open(report_filename, 'w', encoding='utf-8') as f:
            f.write(report_text)

        print(f"\033[31;1m📄 Отчет сохранен в файл: {report_filename}\033[0m")

    def save_migration_to_file(self, result: Dict, sql_filename: str = "init_sql/migration.sql"):
        """Сохраняет SQL миграцию в файл"""
        sql_text = self.generate_migration_sql(result)

        with open(sql_filename, 'w', encoding='utf-8') as f:
            f.write(sql_text)

        print(f"\033[31;1m💾 SQL миграция сохранена в файл: {sql_filename}\033[0m")


# Простая функция для быстрого сравнения
def quick_compare_schemas(source_config: Dict, target_config: Dict):
    comparator = SimpleDBSchemaComparator(source_config, target_config)
    result = comparator.compare_schemas_simple()
    comparator.save_report_to_file(result, report_filename="report_before_migration.txt")
    comparator.save_migration_to_file(result, sql_filename="init_sql/before_migration.sql")
    comparator.generate_report(result, filename="init_sql/before_migration.txt")


def quick_after_migrations_compare_schemas(source_config: Dict, target_config: Dict):
    comparator = SimpleDBSchemaComparator(source_config, target_config)
    result = comparator.compare_schemas_simple()
    comparator.save_report_to_file(result, report_filename="report_after_migration.txt")
    comparator.save_migration_to_file(result, sql_filename="init_sql/after_migration.sql")
    comparator.print_report_simple(result)
