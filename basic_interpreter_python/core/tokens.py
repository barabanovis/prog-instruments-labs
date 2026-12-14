"""
core/tokens.py
==============
Описание всех типов токенов и таблицы ключевых слов.
Используется лексером (при создании токенов) и парсером (при разборе).
"""

from enum import Enum, auto
from dataclasses import dataclass


class TokenType(Enum):
    """
    Перечисление типов токенов языка.
    auto() автоматически присваивает уникальные числовые значения.
    """
    # --- Литералы ---
    INT = auto()        # целое число (например, 42)
    REAL = auto()       # вещественное число (например, 3.14)
    STRING = auto()     # строковый литерал ("hello")

    # --- Идентификатор ---
    IDENT = auto()      # имя переменной/функции/метки

    # --- Ключевые слова ---
    DIM = auto()        # объявление переменной
    AS = auto()         # указание типа
    INTEGER = auto()    # тип INTEGER
    REAL_T = auto()     # тип REAL (суффикс _T, чтобы не путать с REAL-литералом)
    STRING_T = auto()   # тип STRING
    IF = auto()
    THEN = auto()
    ELSE = auto()
    ENDIF = auto()
    DO = auto()
    LOOP = auto()
    WHILE = auto()
    UNTIL = auto()
    FOR = auto()
    TO = auto()
    STEP = auto()
    NEXT = auto()
    SELECT = auto()
    CASE = auto()
    ENDSELECT = auto()
    GOTO = auto()
    RETURN = auto()
    FUNCTION = auto()
    ENDFUNCTION = auto()
    PRINT = auto()
    INPUT = auto()
    CALL = auto()
    AND = auto()
    OR = auto()
    NOT = auto()

    # --- Операторы и разделители ---
    PLUS = auto()       # +
    MINUS = auto()      # -
    MUL = auto()        # *
    DIV = auto()        # /
    GT = auto()         # >
    LT = auto()         # <
    GE = auto()         # >=
    LE = auto()         # <=
    EQ = auto()         # =
    NE = auto()         # <>
    ASSIGN = auto()     # :=
    LPAREN = auto()     # (
    RPAREN = auto()     # )
    COMMA = auto()      # ,
    COLON = auto()      # :
    EOL = auto()        # конец строки
    EOF = auto()        # конец файла


# Словарь: строковое представление ключевого слова (в верхнем регистре) -> TokenType.
# Лексер ищет идентификаторы здесь, чтобы определить, ключевое слово это или просто имя.
KEYWORDS = {
    'DIM': TokenType.DIM, 'AS': TokenType.AS,
    'INTEGER': TokenType.INTEGER, 'REAL': TokenType.REAL_T,
    'STRING': TokenType.STRING_T,
    'IF': TokenType.IF, 'THEN': TokenType.THEN, 'ELSE': TokenType.ELSE,
    'ENDIF': TokenType.ENDIF,
    'DO': TokenType.DO, 'LOOP': TokenType.LOOP,
    'WHILE': TokenType.WHILE, 'UNTIL': TokenType.UNTIL,
    'FOR': TokenType.FOR, 'TO': TokenType.TO, 'STEP': TokenType.STEP,
    'NEXT': TokenType.NEXT,
    'SELECT': TokenType.SELECT, 'CASE': TokenType.CASE,
    'ENDSELECT': TokenType.ENDSELECT,
    'GOTO': TokenType.GOTO, 'RETURN': TokenType.RETURN,
    'FUNCTION': TokenType.FUNCTION, 'ENDFUNCTION': TokenType.ENDFUNCTION,
    'PRINT': TokenType.PRINT, 'INPUT': TokenType.INPUT, 'CALL': TokenType.CALL,
    'AND': TokenType.AND, 'OR': TokenType.OR, 'NOT': TokenType.NOT,
    # END не ключевое слово само по себе — используется в паре с FUNCTION/SELECT
    'END': TokenType.IDENT,
}


@dataclass
class Token:
    """
    Один токен — результат работы лексера.
    Поля:
      type  — тип (TokenType)
      value — значение (число, строка, имя)
      line  — номер строки исходника (для сообщений об ошибках)
      col   — номер столбца
    """
    type: TokenType
    value: object
    line: int
    col: int

    def __repr__(self):
        # Удобное представление для отладки
        return f"Token({self.type.name}, {self.value!r}, {self.line}:{self.col})"
