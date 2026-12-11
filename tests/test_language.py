"""Синтаксис, вложенность и семантика всех конструкций варианта 21."""
import unittest
from src.evaluator import translate
from src.syntax import ConfigError, parse


class LanguageTests(unittest.TestCase):
    """Позитивные и негативные проверки языка."""

    def test_hex_numbers(self):
        """Оба префикса, оба регистра цифр, ноль и большое целое."""
        for text, expected in (("0x0", 0), ("0XfF", 255),
                               ("0xABCDEF", 11259375),
                               ("0x10000000000000000", 1 << 64)):
            with self.subTest(text=text):
                self.assertEqual(translate(text), expected)

    def test_arrays(self):
        """Пустые, вложенные массивы и словари внутри массивов."""
        self.assertEqual(translate("[]"), [])
        self.assertEqual(translate("[0x1 [0x2 []] {a: 0x3;} ]"),
                         [1, [2, []], {"a": 3}])

    def test_dictionaries(self):
        """Пустые словари и смешанная многоуровневая вложенность."""
        self.assertEqual(translate("{}"), {})
        text = "{a1: [0x1 {B2: [0x2];}]; nested: {x: 0x3;};}"
        self.assertEqual(translate(text),
                         {"a1": [1, {"B2": [2]}], "nested": {"x": 3}})

    def test_number_constant(self):
        """Объявление удаляется из JSON; ссылки вычисляются."""
        text = "(define limit 0x10); {value: !(limit); same: !(limit);}"
        self.assertEqual(translate(text), {"value": 16, "same": 16})

    def test_array_constant(self):
        """Константный массив может содержать константные значения."""
        text = "(define n 0x2); (define a [!(n) [0x3]]); [!(a) !(n)]"
        self.assertEqual(translate(text), [[2, [3]], 2])

    def test_dictionary_constant(self):
        """Константный словарь поддерживает вложенные ссылки."""
        text = "(define a {x: 0x5;}); {items: [!(a)]; copy: !(a);}"
        self.assertEqual(translate(text),
                         {"items": [{"x": 5}], "copy": {"x": 5}})

    def test_constant_alias(self):
        """Значение константы может быть ссылкой на предыдущую."""
        self.assertEqual(translate("(define a 0x2); (define b !(a)); !(b)"),
                         2)

    def test_references_are_independent(self):
        """Изменение результата не меняет соседнюю копию массива."""
        result = translate("(define a [0x1]); [!(a) !(a)]")
        result[0].append(99)
        self.assertEqual(result[1], [1])

    def test_constants_do_not_leak(self):
        """Разные документы не разделяют таблицу констант."""
        translate("(define secret 0x1); !(secret)")
        with self.assertRaises(ConfigError):
            translate("!(secret)")

    def test_case_sensitive_names(self):
        """Имена регистрозависимы и могут содержать цифры."""
        self.assertEqual(translate("(define A1 0x1); {a: !(A1); A: 0x2;}"),
                         {"a": 1, "A": 2})
        with self.assertRaises(ConfigError):
            translate("(define A 0x1); !(a)")

    def test_unknown_and_forward_references(self):
        """Неизвестные имена, ссылки вперёд и на себя запрещены."""
        for text in ("!(missing)", "{a: [!(missing)];}",
                     "(define a !(b)); (define b 0x1); !(a)",
                     "(define a !(a)); !(a)"):
            with self.subTest(text=text):
                with self.assertRaisesRegex(ConfigError, "константа"):
                    translate(text)

    def test_duplicate_constant(self):
        """Повторное объявление не замещает старое значение молча."""
        with self.assertRaisesRegex(ConfigError, "уже объявлена"):
            translate("(define a 0x1); (define a 0x2); !(a)")

    def test_duplicate_keys(self):
        """Повторяющиеся ключи запрещены на любом уровне."""
        for text in ("{a: 0x1; a: 0x2;}", "[{x: {a: 0x1; a: 0x2;};}]"):
            with self.assertRaisesRegex(ConfigError, "ключ"):
                translate(text)

    def test_invalid_numbers(self):
        """Десятичные, знаковые, дробные и неполные числа запрещены."""
        for text in ("12", "-0x1", "+0x1", "0x", "0xGG", "0x1.2",
                     "0x1Z", "[0x1abcXYZ]", "0x10x2"):
            with self.subTest(text=text):
                with self.assertRaises(ConfigError):
                    translate(text)

    def test_invalid_names(self):
        """Имя начинается с латинской буквы, без подчёркивания."""
        for text in ("{1a: 0x1;}", "{a_b: 0x1;}", "{имя: 0x1;}",
                     "(define _a 0x1); 0x2"):
            with self.subTest(text=text):
                with self.assertRaises(ConfigError):
                    translate(text)

    def test_invalid_structure(self):
        """Весь ввод проверяется, включая пунктуацию и границы документа."""
        bad = ("", "[0x1, 0x2]", "[0x1", "{a: 0x1}", "{a 0x1;}",
               "(define a 0x1) !(a)", "(define a 0x1);", "0x1 0x2",
               "{a: 0x1;};", "[ (define a 0x1); !(a) ]", '"text"',
               "true", "(definea 0x1); 0x2", "# comment\n0x1", "0x1 trailing")
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ConfigError):
                    translate(text)

    def test_diagnostic_location(self):
        """Синтаксические и семантические ошибки содержат координаты."""
        for text in ("{\n a: 0x1\n}", "{\n a: !(unknown);\n}"):
            with self.assertRaisesRegex(ConfigError, "строка.*столбец"):
                translate(text)

    def test_whitespace_and_tree(self):
        """Пробельные символы игнорируются, Lark возвращает дерево."""
        self.assertEqual(translate(" \n[\t0X01\n0x2]\r\n"), [1, 2])
        self.assertEqual(parse("0x1").data, "start")
