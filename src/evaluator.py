"""Вычисление констант и преобразование дерева Lark в JSON-данные."""
from copy import deepcopy
from .syntax import ConfigError, parse


class Evaluator:
    """Обрабатывает объявления по порядку в общей таблице констант."""

    def __init__(self):
        """Создать новую таблицу для одного документа."""
        self.constants = {}

    def fail(self, node, message):
        """Сообщить семантическую ошибку с координатами в исходнике."""
        raise ConfigError(f"{message}: строка {node.meta.line}, "
                          f"столбец {node.meta.column}")

    def evaluate(self, node):
        """Вычислить значение узла известного типа."""
        handlers = {"number": self.number, "array": self.array,
                    "dictionary": self.dictionary,
                    "reference": self.reference}
        return handlers[node.data](node)

    def number(self, node):
        """Перевести шестнадцатеричное целое в число Python."""
        return int(str(node.children[0]), 16)

    def array(self, node):
        """Рекурсивно вычислить элементы массива."""
        return [self.evaluate(item) for item in node.children]

    def dictionary(self, node):
        """Вычислить словарь и запретить повторяющиеся имена ключей."""
        result = {}
        for pair in node.children:
            name, value = pair.children
            name = str(name)
            if name in result:
                self.fail(pair, f"Повторяющийся ключ '{name}'")
            result[name] = self.evaluate(value)
        return result

    def reference(self, node):
        """Получить независимую копию ранее объявленной константы."""
        name = str(node.children[0])
        if name not in self.constants:
            self.fail(node, f"Неизвестная константа '{name}'")
        return deepcopy(self.constants[name])

    def declare(self, node):
        """Вычислить объявление; повторное определение запрещено."""
        name, value = node.children
        name = str(name)
        if name in self.constants:
            self.fail(node, f"Константа '{name}' уже объявлена")
        self.constants[name] = self.evaluate(value)

    def run(self, tree):
        """Обработать объявления и вернуть единственное корневое значение."""
        self.constants.clear()
        for node in tree.children[:-1]:
            self.declare(node)
        return self.evaluate(tree.children[-1])


def translate(text):
    """Разобрать и вычислить документ с новой таблицей констант."""
    try:
        return Evaluator().run(parse(text))
    except RecursionError as error:
        raise ConfigError("Превышена допустимая глубина вложенности") from error
