"""
backend/interpreter.py
======================
Стековая машина, исполняющая ПОЛИЗ.

Ключевые моменты:
  * CALL сохраняет старые значения параметров и состояние стека — это нужно
    для рекурсии (например, fact(n-1)).
  * RET восстанавливает параметры и стек, кладёт возвращаемое значение.
  * IN использует self.input_func (GUI передаёт диалоговое окно).
"""

from core.poliz import Op
from core.symbol_table import VarType


class InterpreterError(Exception):
    """Ошибка выполнения с указанием PC и (если известно) строки исходника."""

    def __init__(self, msg, pc, line=None):
        super().__init__(f"[Interpreter] pc={pc}: {msg}")
        self.pc = pc
        self.line = line


class Interpreter:
    def __init__(self, poliz, symtab, line_map=None, input_func=None):
        self.poliz = poliz
        self.symtab = symtab
        self.line_map = line_map or {}
        self.pc = 0
        self.stack = []              # стек данных
        # стек вызовов: (ret_pc, saved_stack, argc, saved_params)
        self.call_stack = []
        self.output = []             # вывод (для панели «Вывод»)
        self.finished = False
        self.input_func = input_func or input

    # ---------- сопоставление PC и строки исходника ----------
    def line_of_pc(self, pc):
        """Ближайшая строка, чей start_pc <= pc и максимальный."""
        best_line, best_pc = None, -1
        for line, start_pc in self.line_map.items():
            if start_pc <= pc and start_pc > best_pc:
                best_line, best_pc = line, start_pc
        return best_line

    def pc_of_line(self, line):
        return self.line_map.get(line)

    def _err(self, msg):
        return InterpreterError(msg, self.pc, self.line_of_pc(self.pc))

    def _push(self, v):
        self.stack.append(v)

    def _pop(self):
        if not self.stack:
            raise self._err("стек пуст")
        return self.stack.pop()

    def _coerce(self, v, vtype):
        """Приведение значения к типу переменной (строгая типизация)."""
        if vtype == VarType.INT:
            return int(v)
        if vtype == VarType.REAL:
            return float(v)
        if vtype == VarType.STRING and not isinstance(v, str):
            raise self._err(f"ожидалась строка, получено {type(v).__name__}")
        return v

    def step(self):
        """Выполнить одну инструкцию; вернуть True, если программа завершена."""
        if self.finished or self.pc >= len(self.poliz):
            self.finished = True
            return True

        ins = self.poliz[self.pc]
        op = ins[0]

        # --- стековые операции ---
        if op == Op.PUSH_CONST:
            self._push(ins[1])
            self.pc += 1
        elif op == Op.PUSH_VAR:
            sym = self.symtab.get(ins[1])
            self._push(sym.value if sym.value is not None else 0)
            self.pc += 1
        elif op == Op.POP_VAR:
            sym = self.symtab.get(ins[1])
            v = self._pop()
            sym.value = self._coerce(v, sym.vtype)
            self.pc += 1
        elif op == Op.SET:
            # Альтернатива POP_VAR (по заданию); не используется парсером
            v = self._pop()
            sym = self.symtab.get(ins[1])
            sym.value = self._coerce(v, sym.vtype)
            self.pc += 1

        # --- арифметика ---
        elif op == Op.ADD:
            b = self._pop()
            a = self._pop()
            self._push(a + b)
            self.pc += 1
        elif op == Op.SUB:
            b = self._pop()
            a = self._pop()
            self._push(a - b)
            self.pc += 1
        elif op == Op.MUL:
            b = self._pop()
            a = self._pop()
            self._push(a * b)
            self.pc += 1
        elif op == Op.DIV:
            b = self._pop()
            a = self._pop()
            if b == 0:
                raise self._err("деление на ноль")
            self._push(a / b)
            self.pc += 1
        elif op == Op.NEG:
            a = self._pop()
            self._push(-a)
            self.pc += 1

        # --- логика ---
        elif op == Op.AND:
            b = self._pop()
            a = self._pop()
            self._push(int(bool(a) and bool(b)))
            self.pc += 1
        elif op == Op.OR:
            b = self._pop()
            a = self._pop()
            self._push(int(bool(a) or bool(b)))
            self.pc += 1
        elif op == Op.NOT:
            a = self._pop()
            self._push(int(not bool(a)))
            self.pc += 1

        # --- сравнения ---
        elif op == Op.CMPE:
            b = self._pop()
            a = self._pop()
            self._push(int(a == b))
            self.pc += 1
        elif op == Op.CMPL:
            b = self._pop()
            a = self._pop()
            self._push(int(a < b))
            self.pc += 1
        elif op == Op.CMPG:
            b = self._pop()
            a = self._pop()
            self._push(int(a > b))
            self.pc += 1
        elif op == Op.CMPLE:
            b = self._pop()
            a = self._pop()
            self._push(int(a <= b))
            self.pc += 1
        elif op == Op.CMPGE:
            b = self._pop()
            a = self._pop()
            self._push(int(a >= b))
            self.pc += 1
        elif op == Op.CMPNE:
            b = self._pop()
            a = self._pop()
            self._push(int(a != b))
            self.pc += 1

        # --- переходы ---
        elif op == Op.JMP:
            self.pc = ins[1]
        elif op == Op.JZ:
            v = self._pop()
            self.pc = ins[1] if not v else self.pc + 1

        # --- ввод/вывод ---
        elif op == Op.IN:
            prompt = f"INPUT ({ins[1]}): "
            try:
                raw = self.input_func(prompt)
                if raw is None:
                    raise self._err("Ввод отменен пользователем")
                if ins[1] == VarType.INT.value:
                    v = int(raw)
                elif ins[1] == VarType.REAL.value:
                    v = float(raw)
                else:
                    v = raw
            except ValueError:
                raise self._err(f"неверный ввод для {ins[1]}")
            self._push(v)
            self.pc += 1
        elif op == Op.OUT:
            v = self._pop()
            self.output.append(str(v))
            self.pc += 1
        elif op == Op.OUTSTR:
            self.output.append(ins[1])
            self.pc += 1

        # --- вызов функции ---
        elif op == Op.CALL:
            target, argc = ins[1], ins[2]
            func_sym = None

            if isinstance(target, str):
                # Парсер кладёт имя функции; адрес ищем в таблице
                func_sym = self.symtab.get(target)
                entry = func_sym.func_index
            else:
                # На случай, если в ПОЛИЗе окажется прямой адрес
                entry = target
                for _, chain in self.symtab.dump():
                    for s in chain:
                        if s.is_function and s.func_index == entry:
                            func_sym = s
                            break
                    if func_sym:
                        break

            if entry is None:
                raise self._err(f"не задан адрес входа для функции {target!r}")

            # Снимаем аргументы со стека в правильном порядке
            args = [self._pop() for _ in range(argc)][::-1]

            # Сохраняем старые значения параметров (нужно для рекурсии)
            saved_params = {}
            if func_sym:
                for i, arg_val in enumerate(args):
                    if i < len(func_sym.params):
                        param_name = func_sym.params[i][0]
                        param_sym = self.symtab.get(param_name)
                        saved_params[param_name] = param_sym.value
                        param_sym.value = arg_val

            # Сохраняем точку возврата и текущий стек
            self.call_stack.append(
                (self.pc + 1, self.stack.copy(), argc, saved_params))
            self.pc = entry

        # --- возврат из функции ---
        elif op == Op.RET:
            ret_val = self.stack[-1] if self.stack else 0

            if self.call_stack:
                ret_pc, saved_stack, argc, saved_params = self.call_stack.pop()
                # Восстанавливаем параметры (выход из рекурсии)
                for pname, pval in saved_params.items():
                    self.symtab.get(pname).value = pval
                self.stack = saved_stack
                self._push(ret_val)
                self.pc = ret_pc
            else:
                self.finished = True

        # --- служебный маркер для отладчика ---
        elif op == Op.FOR_BP:
            self.pc += 1
        else:
            raise self._err(f"неизвестная операция {op}")
        return self.finished

    def run(self):
        """Выполнить программу до конца (без отладчика)."""
        while not self.finished:
            self.step()
        return self.output
