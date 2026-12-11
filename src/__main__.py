"""CLI: файл конфигурации по ключу -i, JSON только в stdout."""
import argparse
import json
import sys
from pathlib import Path
from .evaluator import translate
from .syntax import ConfigError


def main(argv=None):
    """Прочитать UTF-8 файл, вывести JSON или ошибку в stderr."""
    parser = argparse.ArgumentParser(
        description="Конфигурационный язык — вариант 21")
    parser.add_argument("-i", "--input", type=Path, required=True,
                        help="путь к исходной конфигурации UTF-8")
    args = parser.parse_args(argv)
    try:
        source = args.input.read_text(encoding="utf-8-sig")
        value = translate(source)
        output = json.dumps(value, ensure_ascii=False, indent=2)
    except (ConfigError, OSError, UnicodeError, ValueError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 2
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
