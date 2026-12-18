"""Инструмент визуализации графа зависимостей пакетов (Вариант 30)."""

import argparse
import configparser
import io
import subprocess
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


def get_test_graph() -> dict[str, list[str]]:
    """Возвращает тестовый граф зависимостей с циклами."""
    return {
        "A": ["B", "C"],
        "B": ["D", "E"],
        "C": ["F"],
        "D": ["B"],
        "E": [],
        "F": [],
    }


def resolve_children(
    node: str, ver: str, cfg: dict, mock: dict[str, list[str]]
) -> list[tuple[str, str]]:
    """Возвращает список дочерних пакетов для текущего узла."""
    if cfg["test_mode"].lower() == "true":
        return [(child, "test") for child in mock.get(node, [])]
    toml_text = fetch_cargo_toml(node, ver, cfg["repo_url"])
    return parse_cargo_toml(toml_text)


def dfs_visit(
    node: str,
    ver: str,
    cfg: dict,
    graph: dict[str, list[str]],
    visited: set[str],
    mock: dict[str, list[str]],
) -> None:
    """Рекурсивно обходит зависимости в глубину (DFS)."""
    filt = cfg.get("filter", "").strip()
    if (filt and filt in node) or node in visited:
        return
    visited.add(node)
    graph[node] = []
    for dep_name, dep_ver in resolve_children(node, ver, cfg, mock):
        if filt and filt in dep_name:
            continue
        graph[node].append(dep_name)
        dfs_visit(dep_name, dep_ver, cfg, graph, visited, mock)


def run_stage_2(config: dict) -> None:
    """Выполняет сбор и вывод прямых зависимостей."""
    print_stage_header(2, "СБОР ДАННЫХ (ПРЯМЫЕ ЗАВИСИМОСТИ)")
    pkg = config["package_name"]
    ver, url = config["version"], config["repo_url"]
    if config["test_mode"].lower() == "true":
        content = Path("test_data/test_cargo.toml").read_text(encoding="utf-8")
    else:
        content = fetch_cargo_toml(pkg, ver, url)
    for name, d_ver in parse_cargo_toml(content):
        print(f" - {name} ({d_ver})")


def run_stage_3(config: dict) -> dict[str, list[str]]:
    """Строит и выводит транзитивный граф зависимостей."""
    print_stage_header(3, "ПОСТРОЕНИЕ ГРАФА ЗАВИСИМОСТЕЙ (DFS)")
    graph: dict[str, list[str]] = {}
    visited: set[str] = set()
    mock = get_test_graph()
    dfs_visit(
        config["package_name"], config["version"], config, graph, visited, mock
    )
    for pkg, deps in graph.items():
        print(f" {pkg} -> {', '.join(deps) if deps else 'нет зависимостей'}")
    return graph


def get_load_order(graph: dict[str, list[str]]) -> list[str]:
    """Вычисляет порядок загрузки зависимостей."""
    visited: set[str] = set()
    order: list[str] = []

    def visit(node: str) -> None:
        if node in visited:
            return
        visited.add(node)
        for child in graph.get(node, []):
            visit(child)
        order.append(node)

    for root in graph:
        visit(root)
    return order


def generate_graphviz(graph: dict[str, list[str]], out_svg: str) -> None:
    """Генерирует DOT-описание и сохраняет SVG-изображение."""
    lines = ["digraph G {", "  rankdir=LR;", "  node [shape=box];"]
    for src, dst_list in graph.items():
        if not dst_list:
            lines.append(f'  "{src}";')
        for dst in dst_list:
            lines.append(f'  "{src}" -> "{dst}";')
    lines.append("}")
    Path("graph.dot").write_text("\n".join(lines), encoding="utf-8")
    try:
        subprocess.run(["dot", "-Tsvg", "graph.dot", "-o", out_svg], check=True)
        print(f"Граф сохранён в {out_svg}")
    except FileNotFoundError:
        print("Утилита dot не найдена; сохранён graph.dot.")


def run_stage_4(graph: dict[str, list[str]]) -> None:
    """Выводит порядок загрузки зависимостей."""
    print_stage_header(4, "ПОРЯДОК ЗАГРУЗКИ ЗАВИСИМОСТЕЙ")
    for idx, pkg in enumerate(get_load_order(graph), start=1):
        print(f" {idx}. {pkg}")


def run_stage_5(graph: dict[str, list[str]], out_svg: str) -> None:
    """Запускает визуализацию графа зависимостей."""
    print_stage_header(5, "ВИЗУАЛИЗАЦИЯ ГРАФА (GRAPHVIZ)")
    generate_graphviz(graph, out_svg)


def main() -> None:
    """Точка входа CLI для Этапа 5."""
    parser = argparse.ArgumentParser(description="Cargo Visualizer (Var 30)")
    parser.add_argument("--config", default="config.ini", help="INI-файл")
    args = parser.parse_args()
    print_stage_header(1, "КОНФИГУРАЦИЯ")
    cfg = load_config(args.config)
    validate_config(cfg)
    print_params(cfg)
    run_stage_2(cfg)
    graph = run_stage_3(cfg)
    run_stage_4(graph)
    run_stage_5(graph, cfg.get("output_file", "my_graph.svg"))


if __name__ == "__main__":
    main()
