"""Сквозные проверки процесса CLI и трёх предметных примеров."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "server": {
        "server": {"port": 8080, "workers": 4, "retry": [5, 10, 30]},
        "replicas": [{"id": 1, "port": 8080}, {"id": 2, "port": 8080}]},
    "education": {
        "course": {"id": 21, "passmark": 60, "grades": [80, 90, 100]},
        "groups": [{"id": 18, "students": 25}, {"id": 19, "students": 24}],
        "attendance": [[1, 1], [1, 0]]},
    "warehouse": {
        "warehouse": {"id": 2, "capacity": 4096},
        "products": [{"id": 257, "quantity": 10},
                     {"id": 258, "quantity": 32}],
        "thresholds": [10, 20, 50], "reserved": [], "metadata": {}},
}


class CliTests(unittest.TestCase):
    """JSON в stdout, диагностика в stderr, коды завершения."""

    def invoke(self, *args):
        """Выполнить настоящий CLI в отдельном процессе."""
        return subprocess.run([sys.executable, "-m", "src", *map(str, args)],
                              cwd=ROOT, capture_output=True, text=True)

    def test_three_examples(self):
        """Результаты сверяются с независимо заданными структурами."""
        for name, expected in EXPECTED.items():
            with self.subTest(example=name):
                result = self.invoke("--input", ROOT / f"examples/{name}.conf")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")
                self.assertEqual(json.loads(result.stdout), expected)
                saved = (ROOT / f"results/{name}.json").read_text()
                self.assertEqual(json.loads(saved), expected)

    def test_error_has_no_json(self):
        """Ошибка не смешивается с потоком выходного JSON."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.conf"
            path.write_text("{x: 0x1}", encoding="utf-8")
            result = self.invoke("-i", path)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")
            self.assertIn("строка", result.stderr)
            self.assertNotIn("Traceback", result.stderr)

    def test_missing_file(self):
        """Отсутствующий входной файл выдаёт управляемую ошибку."""
        with tempfile.TemporaryDirectory() as directory:
            result = self.invoke("--input", Path(directory) / "missing")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)

    def test_required_input_flag(self):
        """Путь принимается обязательным ключом, а не позиционно."""
        self.assertEqual(self.invoke().returncode, 2)
        self.assertEqual(self.invoke("examples/server.conf").returncode, 2)

    def test_utf8_bom(self):
        """Файлы из Windows с UTF-8 BOM поддерживаются."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bom.conf"
            path.write_text("{a: 0xF;}", encoding="utf-8-sig")
            result = self.invoke("-i", path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"a": 15})
