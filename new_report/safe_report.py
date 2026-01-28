from typing import Dict, List


def print_comparison_report(result: Dict):
    """
    Выводит отчет о сравнении в консоль.
    """
    print("\n" + "=" * 80)
    print("📊 ОТЧЕТ СРАВНЕНИЯ БАЗ ДАННЫХ")
    print("=" * 80)

    # Сводка
    print(f"\n📈 СВОДКА:")
    print(f"  Таблиц в тестовой БД: {len(result.get('new_tables', [])) + len(result.get('table_differences', {}))}")
    print(f"  Таблиц в боевой БД: {len(result.get('missing_tables', [])) + len(result.get('table_differences', {}))}")
    print(f"  Новых таблиц: {len(result.get('new_tables', []))}")
    print(f"  Измененных таблиц: {len(result.get('table_differences', {}))}")
    print(f"  Всего различий: {result.get('summary', {}).get('total_differences', 0)}")

    # Новые таблицы
    if result.get('new_tables'):
        print(f"\n📗 НОВЫЕ ТАБЛИЦЫ (только в тестовой БД):")
        for table in result['new_tables']:
            print(f"  • {table}")

    # Таблицы только в боевой
    if result.get('missing_tables'):
        print(f"\n📕 ТАБЛИЦЫ ТОЛЬКО В БОЕВОЙ БД:")
        for table in result['missing_tables']:
            print(f"  • {table}")

    # Различия в таблицах
    if result.get('table_differences'):
        print(f"\n📘 ИЗМЕНЕНИЯ В ТАБЛИЦАХ:")
        print("-" * 80)

        for table_name, table_diff in sorted(result['table_differences'].items()):
            print(f"\n📋 ТАБЛИЦА: {table_name}")

            # Новые колонки
            if 'columns' in table_diff and 'new_columns' in table_diff['columns']:
                print(f"  📗 Новые колонки:")
                for col in table_diff['columns']['new_columns']:
                    default = f" DEFAULT {col['default']}" if col['default'] else ""
                    print(f"    • {col['name']} ({col['type']}) {col['nullable']}{default}")

            # Измененные колонки
            if 'columns' in table_diff and 'modified_columns' in table_diff['columns']:
                print(f"  🔄 Измененные колонки:")
                for col in table_diff['columns']['modified_columns']:
                    print(f"    • {col['name']}:")
                    for change in col['changes']:
                        print(f"      → {change}")

            # Колонки только в боевой
            if 'columns' in table_diff and 'missing_columns' in table_diff['columns']:
                print(f"  📕 Колонки только в боевой БД:")
                for col in table_diff['columns']['missing_columns']:
                    print(f"    • {col['name']} ({col['type']}) {col['nullable']}")

            # Индексы
            if 'indexes' in table_diff:
                idx = table_diff['indexes']
                if idx.get('new_indexes'):
                    print(f"  📗 Новые индексы:")
                    for idx_name in idx['new_indexes']:
                        print(f"    • {idx_name}")
                if idx.get('missing_indexes'):
                    print(f"  📕 Отсутствующие индексы:")
                    for idx_name in idx['missing_indexes']:
                        print(f"    • {idx_name}")

            # Количество строк
            if 'row_count' in table_diff:
                rc = table_diff['row_count']
                print(f"  📊 Количество строк:")
                print(f"      Боевая БД: {rc['target']}")
                print(f"      Тестовая БД: {rc['source']}")
                diff = rc['source'] - rc['target']
                if diff > 0:
                    print(f"      Добавлено: +{diff}")
                elif diff < 0:
                    print(f"      Удалено: {diff}")

    print(f"\n" + "=" * 80)
    print("✅ Сравнение завершено!")
