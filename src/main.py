"""Инструмент визуализации графа зависимостей пакетов (Этап 1)."""

import argparse
import configparser
import sys
from pathlib import Path


def print_stage_header(stage_num: int, title: str) -> None:
    """Выводит заголовок текущего этапа."""
    print(f"\n ЭТАП {stage_num}. {title}")


def load_config(config_path: str) -> dict:
    """Загружает настройки из INI-файла."""
    path = Path(config_path)
    if not path.exists():
        print(f"Ошибка: файл '{config_path}' не найден.")
        sys.exit(1)
    parser = configparser.ConfigParser()
    parser.read(path, encoding="utf-8")
    if "Settings" not in parser:
        print("Ошибка: отсутствует секция [Settings].")
        sys.exit(1)
    return dict(parser["Settings"])


def validate_config(config: dict) -> None:
    """Проверяет обязательные параметры конфигурации."""
    req = ["package_name", "repo_url", "test_mode", "version", "filter"]
    for key in req:
        if key not in config or not config[key].strip():
            print(f"Ошибка: отсутствует параметр '{key}'.")
            sys.exit(1)
    if config["test_mode"].lower() not in ("true", "false"):
        print("Ошибка: test_mode должен быть true или false.")
        sys.exit(1)


def print_params(config: dict) -> None:
    """Выводит параметры в формате ключ: значение."""
    for key, value in config.items():
        print(f"{key}: {value}")


def main() -> None:
    """Точка входа CLI для Этапа 1."""
    parser = argparse.ArgumentParser(description="Cargo Visualizer (Var 30)")
    parser.add_argument("--config", default="config.ini", help="INI-файл")
    args = parser.parse_args()
    print_stage_header(1, "КОНФИГУРАЦИЯ")
    cfg = load_config(args.config)
    validate_config(cfg)
    print_params(cfg)


if __name__ == "__main__":
    main()
