"""Грамматика языка и синтаксический разбор средствами Lark."""
from lark import Lark, UnexpectedInput

GRAMMAR = r"""
start: declaration* value
declaration: "(" _DEFINE NAME value ")" ";"
?value: HEX -> number
      | array
      | dictionary
      | reference
array: "[" value* "]"
dictionary: "{" pair* "}"
pair: NAME ":" value ";"
reference: "!" "(" NAME ")"
_DEFINE: /define(?![a-zA-Z0-9_])/
HEX: /0[xX][0-9a-fA-F]+(?![a-zA-Z0-9_])/
NAME: /[a-zA-Z][a-zA-Z0-9]*(?![a-zA-Z0-9_])/
%import common.WS
%ignore WS
"""
PARSER = Lark(GRAMMAR, parser="lalr", propagate_positions=True)


class ConfigError(ValueError):
    """Понятная пользователю ошибка исходной конфигурации."""


def parse(text):
    """Разобрать весь документ в дерево, указав место ошибки."""
    try:
        return PARSER.parse(text)
    except UnexpectedInput as error:
        message = (f"Синтаксическая ошибка: строка {error.line}, "
                   f"столбец {error.column}\n{error.get_context(text)}")
        raise ConfigError(message) from error
