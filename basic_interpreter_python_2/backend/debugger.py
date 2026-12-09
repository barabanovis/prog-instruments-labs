"""
backend/debugger.py
===================
Обёртка над Interpreter: точки останова (по строкам исходника),
пошаговое выполнение, снимок состояния.
"""


class Debugger:
    def __init__(self, interp):
        self.interp = interp
        self.breakpoints = set()          # <-- ИЗМЕНЕНО: множество строк исходника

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

        Логика `started`: если пользователь запускает выполнение из строки,
        на которой уже стоит точка останова, эта первая точка игнорируется,
        чтобы не «застрять» на ней мгновенно.
        """
        first = True
        while not self.interp.finished:
            line = self.interp.line_of_pc(self.interp.pc)
            if not first and line in self.breakpoints:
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
