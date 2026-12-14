"""
backend/debugger.py
===================
Обёртка над Interpreter: точки останова по строкам исходника,
пошаговое выполнение, снимок состояния.
"""

from core.poliz import Op


class Debugger:
    def __init__(self, interp):
        self.interp = interp
        self.breakpoints = set()          # множество номеров строк с точками останова

    # ---------- точки останова ----------
    def toggle_breakpoint_line(self, line):
        """Переключить точку останова на строке."""
        if line in self.breakpoints:
            self.breakpoints.remove(line)
        else:
            self.breakpoints.add(line)

    def is_breakpoint_line(self, line):
        return line in self.breakpoints

    def current_line(self):
        """Текущая строка исходника (по PC)."""
        return self.interp.line_of_pc(self.interp.pc)

    # ---------- выполнение ----------
    def run_until_breakpoint(self):
        """
        Выполнять инструкции до первой точки останова (или до конца).
        Особенности:
          - Для обычной точки останова останавливаемся на первой инструкции строки
            (is_entry).
          - Для цикла FOR останавливаемся на маркере FOR_BP на каждой итерации.
          - Флаг first: первая позиция игнорируется, чтобы не «застрять» на старте.
        """
        first = True
        while not self.interp.finished:
            pc = self.interp.pc
            line = self.interp.line_of_pc(pc)
            is_bp = (line in self.breakpoints)

            if is_bp and not first:
                is_entry = (self.interp.pc_of_line(line) == pc)
                ins = self.interp.poliz[pc] if pc < len(
                    self.interp.poliz) else None
                is_for_bp = (ins is not None and ins[0] == Op.FOR_BP)
                if is_entry or is_for_bp:
                    return 'breakpoint'

            first = False
            self.interp.step()
        return 'finished'

    def step(self):
        """Один шаг."""
        return self.interp.step()

    # ---------- снимок состояния ----------
    def state(self):
        """Словарь с текущим состоянием для отладки/логирования."""
        return {
            'pc': self.interp.pc,
            'line': self.interp.line_of_pc(self.interp.pc),
            'stack': list(self.interp.stack),
            'vars': {s.name: s.value for _, chain in self.interp.symtab.dump()
                     for s in chain},
            'poliz': self.interp.poliz,
        }
