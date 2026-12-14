"""
core/poliz.py
=============
Строковые константы-коды операций ПОЛИЗа и функция disassemble
для текстового представления (используется в GUI).
"""


class Op:
    """
    Коды операций ПОЛИЗа.
    Базовый набор (по заданию): JMP, JZ, SET, ADD, SUB, AND, OR, CMPE, CMPL.
    Расширено: MUL, DIV, NEG, CMPG, CMPLE, CMPGE, CMPNE, IN, OUT, OUTSTR,
               CALL, RET, PUSH_CONST, PUSH_VAR, POP_VAR, FOR_BP.
    """
    JMP = 'JMP'              # безусловный переход
    JZ = 'JZ'                # переход, если на стеке 0 (ложь)
    # присваивание (для совместимости с базовым набором)
    SET = 'SET'
    ADD = 'ADD'              # сложение
    SUB = 'SUB'              # вычитание
    MUL = 'MUL'              # умножение
    DIV = 'DIV'              # деление
    AND = 'AND'              # логическое И
    OR = 'OR'                # логическое ИЛИ
    NOT = 'NOT'              # логическое НЕ
    CMPE = 'CMPE'            # сравнение =
    CMPL = 'CMPL'            # сравнение <
    CMPG = 'CMPG'            # сравнение >
    CMPLE = 'CMPLE'          # сравнение <=
    CMPGE = 'CMPGE'          # сравнение >=
    CMPNE = 'CMPNE'          # сравнение <>
    IN = 'IN'                # ввод значения (с указанием типа)
    OUT = 'OUT'              # вывод значения с вершины стека
    OUTSTR = 'OUTSTR'        # вывод строковой константы
    CALL = 'CALL'            # вызов функции (имя/адрес, число аргументов)
    RET = 'RET'              # возврат из функции
    PUSH_CONST = 'PUSH_CONST'  # положить константу на стек
    PUSH_VAR = 'PUSH_VAR'    # положить значение переменной на стек
    POP_VAR = 'POP_VAR'      # снять значение со стека и записать в переменную
    NEG = 'NEG'              # унарный минус
    FOR_BP = 'FOR_BP'        # маркер начала итерации FOR (для отладчика)


def disassemble(poliz, current_pc=None):
    """
    Текстовое представление ПОЛИЗа.
    current_pc помечается '>>' (если задан).
    Формат строки: [>>] 0000  OPNAME  args...
    """
    lines = []
    for i, ins in enumerate(poliz):
        mark = '>>' if i == current_pc else '  '
        args = ' '.join(map(str, ins[1:]))
        lines.append(f"{mark} {i:04d}  {ins[0]:<10} {args}")
    return '\n'.join(lines)
