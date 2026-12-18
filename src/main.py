"""Инструмент визуализации графа зависимостей пакетов (Этап 2)."""

import argparse
import configparser
import io
import sys
import tarfile
import urllib.request
from pathlib import Path

try:
    import tomllib
except ImportError:
    import tomli as tomllib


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


def print_params(config: dict) -> None:
    """Выводит параметры в формате ключ: значение."""
    for key, value in config.items():
        print(f"{key}: {value}")


def fetch_cargo_toml(pkg: str, ver: str, base_url: str) -> str:
    """Скачивает крейт и извлекает текст файла Cargo.toml."""
    url = f"{base_url.rstrip('/')}/{pkg}/{ver}/download"
    try:
        with urllib.request.urlopen(url) as resp:
            data = resp.read()
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
            for member in tar.getmembers():
                if member.name.endswith("Cargo.toml"):
                    f_obj = tar.extractfile(member)
                    if f_obj:
                        return f_obj.read().decode("utf-8")
    except Exception:
        if ver != "latest":
            return fetch_cargo_toml(pkg, "latest", base_url)
    return ""


def parse_cargo_toml(content: str) -> list[tuple[str, str]]:
    """Извлекает прямые зависимости из текста Cargo.toml."""
    try:
        data = tomllib.loads(content)
    except Exception:
        return []
    deps = []
    for name, info in data.get("dependencies", {}).items():
        ver = info if isinstance(info, str) else "unknown"
        if isinstance(info, dict):
            ver = info.get("version", "unknown")
        deps.append((name, ver))
    return deps


def run_stage_2(config: dict) -> list[tuple[str, str]]:
    """Выполняет сбор и вывод прямых зависимостей."""
    print_stage_header(2, "СБОР ДАННЫХ (ПРЯМЫЕ ЗАВИСИМОСТИ)")
    pkg = config["package_name"]
    ver, url = config["version"], config["repo_url"]
    if config["test_mode"].lower() == "true":
        content = Path("test_data/test_cargo.toml").read_text(encoding="utf-8")
    else:
        content = fetch_cargo_toml(pkg, ver, url)
    deps = parse_cargo_toml(content)
    for name, d_ver in deps:
        print(f" - {name} ({d_ver})")
    return deps


def main() -> None:
    """Точка входа CLI для Этапа 2."""
    parser = argparse.ArgumentParser(description="Cargo Visualizer (Var 30)")
    parser.add_argument("--config", default="config.ini", help="INI-файл")
    args = parser.parse_args()
    print_stage_header(1, "КОНФИГУРАЦИЯ")
    cfg = load_config(args.config)
    validate_config(cfg)
    print_params(cfg)
    run_stage_2(cfg)


if __name__ == "__main__":
    main()
