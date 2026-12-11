"""Воспроизводимая проверка трёх примеров через CLI."""
import json
import subprocess
import sys
from pathlib import Path

EXAMPLES = ("server", "education", "warehouse")


def main():
    """Сопоставить stdout CLI с сохранёнными JSON-эталонами."""
    root = Path(__file__).resolve().parents[1]
    for name in EXAMPLES:
        process = subprocess.run(
            [sys.executable, "-m", "src", "--input",
             str(root / "examples" / f"{name}.conf")],
            cwd=root, capture_output=True, text=True, check=True)
        actual = json.loads(process.stdout)
        path = root / "results" / f"{name}.json"
        expected = json.loads(path.read_text(encoding="utf-8"))
        if actual != expected:
            raise ValueError(f"Результат {name} не совпадает с эталоном")
        print(f"{name}: OK")
        print(process.stdout, end="")


if __name__ == "__main__":
    main()
