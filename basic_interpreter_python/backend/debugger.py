"""
backend/debugger.py
===================
Обёртка над Interpreter: точки останова (по строкам исходника),
пошаговое выполнение, снимок состояния.
"""

from core.poliz import Op


class Debugger:
    def __init__(self, interp):
        self.interp = interp
        self.breakpoints = set()          # множество строк исходника

    # ---------- точки останова ----------

    def toggle_breakpoint_line(self, line):
        if line in self.breakpoints:
            self.breakpoints.remove(line)
        else:
            self.breakpoints.add(line)

    def is_breakpoint_line(self, line):
        return line in self.breakpoints

    def current_line(self):
        return self.interp.line_of_pc(self.interp.pc)

    # ---------- выполнение ----------

    def run_until_breakpoint(self):
        """Выполнять до точки останова (по строке) или до конца программы.

        Точка останова на цикле FOR срабатывает на каждой итерации:
        в ПОЛИЗе перед телом цикла стоит маркер Op.FOR_BP с номером
        строки заголовка FOR. При достижении этого маркера, если его
        строка отмечена как breakpoint, выполнение останавливается.

        Логика `first`: если пользователь запускает выполнение из строки,
        на которой уже стоит точка останова, эта первая позиция игнорируется,
        чтобы не «застрять» на ней мгновенно.
        """
        first = True
        while not self.interp.finished:
            pc = self.interp.pc
            line = self.interp.line_of_pc(pc)
            is_bp = (line in self.breakpoints)

            if is_bp and not first:
                # Обычная точка останова — на первой инструкции строки.
                is_entry = (self.interp.pc_of_line(line) == pc)
                # Или маркер итерации FOR — на каждой итерации.
                ins = self.interp.poliz[pc] if pc < len(
                    self.interp.poliz) else None
                is_for_bp = (ins is not None and ins[0] == Op.FOR_BP)
                if is_entry or is_for_bp:
                    return 'breakpoint'

            first = False
            self.interp.step()
        return 'finished'

    def step(self):
        return self.interp.step()

    # ---------- снимок состояния ----------

    def state(self):
        return {
            'pc': self.interp.pc,
            'line': self.interp.line_of_pc(self.interp.pc),
            'stack': list(self.interp.stack),
            'vars': {s.name: s.value for _, chain in self.interp.symtab.dump()
                     for s in chain},
            'poliz': self.interp.poliz,
        }
