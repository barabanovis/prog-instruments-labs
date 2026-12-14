"""
core/symbol_table.py
====================
Типы данных языка, структура Symbol (описание переменной/функции)
и хеш-таблица с разрешением коллизий методом цепочек.
"""

from enum import Enum
from dataclasses import dataclass, field


class VarType(Enum):
    """
    Типы данных языка.
    Значение — строковое имя типа (используется и в сообщениях, и в качестве метки типа в ПОЛИЗе).
    """
    INT = 'INTEGER'
    REAL = 'REAL'
    STRING = 'STRING'


@dataclass
class Symbol:
    """
    Описание одного идентификатора в таблице символов.
    Для переменной: name, vtype, value.
    Для функции:    name, vtype (тип возвращаемого значения), is_function=True,
                    params (список (имя, тип)), return_type, func_index (адрес входа в ПОЛИЗ).
    """
    name: str
    vtype: VarType
    value: object = None
    is_function: bool = False
    params: list = field(default_factory=list)     # [(name, VarType), ...]
    return_type: VarType = None
    func_index: int = None                          # PC начала функции в ПОЛИЗе
    # зарезервировано под области видимости
    scope: str = 'global'


class SymbolTable:
    """
    Хеш-таблица с разрешением коллизий методом цепочек.
    Размер 211 — простое число (уменьшает вероятность коллизий при полиномиальном хеше).
    """

    def __init__(self, size=211):
        self.size = size
        # каждая корзина — список символов
        self.buckets = [[] for _ in range(size)]
        self.count = 0

    def _hash(self, key: str) -> int:
        """
        Полиномиальный хеш (алгоритм djb2):
        h = h * 33 + ord(ch), начиная с 5381.
        Ключ приводится к нижнему регистру — идентификаторы регистронезависимы.
        """
        h = 5381
        for ch in key.lower():
            h = ((h << 5) + h) + ord(ch)
        return h % self.size

    def add(self, sym: Symbol) -> Symbol:
        """
        Добавляет символ в таблицу.
        Если в той же корзине уже есть символ с таким же (без учёта регистра) именем,
        возбуждает ValueError (повторное объявление).
        """
        idx = self._hash(sym.name)
        if any(s.name.lower() == sym.name.lower() for s in self.buckets[idx]):
            raise ValueError(f"идентификатор {sym.name!r} уже объявлен")
        self.buckets[idx].append(sym)
        self.count += 1
        return sym

    def lookup(self, name: str):
        """
        Ищет символ по имени.
        Возвращает Symbol или None (если не найден).
        """
        idx = self._hash(name)
        for s in self.buckets[idx]:
            if s.name.lower() == name.lower():
                return s
        return None

    def get(self, name: str) -> Symbol:
        """
        Возвращает символ по имени или возбуждает KeyError,
        если идентификатор не объявлен.
        """
        s = self.lookup(name)
        if s is None:
            raise KeyError(f"необъявленный идентификатор {name!r}")
        return s

    def dump(self):
        """
        Возвращает список непустых корзин [(index, chain), ...].
        Нужен GUI для отображения таблицы переменных и обхода функций в интерпретаторе.
        """
        return [(i, b) for i, b in enumerate(self.buckets) if b]
