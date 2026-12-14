"""
frontend/lexer.py
=================
Лексический анализатор — детерминированный конечный автомат.
Вход: исходный текст. Выход: список токенов + токен EOF.
Комментарий: апостроф ' до конца строки (пропускается).
"""

from core.tokens import Token, TokenType, KEYWORDS


class LexerError(Exception):
    """Ошибка лексического анализа с координатами (строка, столбец)."""

    def __init__(self, msg, line, col):
        super().__init__(f"[Lexer] {line}:{col}: {msg}")
        self.line, self.col = line, col


class Lexer:
    def __init__(self, src: str):
        self.src = src
        self.pos = 0          # текущая позиция в строке
        self.line = 1         # текущая строка (с 1)
        self.col = 1          # текущий столбец (с 1)
        self.tokens = []      # накопленные токены

    def _peek(self, k=0):
        """Посмотреть символ на k позиций вперёд (без сдвига)."""
        i = self.pos + k
        return self.src[i] if i < len(self.src) else ''

    def _advance(self):
        """Сдвинуть позицию на один символ, обновляя line/col."""
        ch = self.src[self.pos]
        self.pos += 1
        if ch == '\n':
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def tokenize(self):
        """
        Основной цикл: пока есть символы — определяем категорию и вызываем
        соответствующий метод. В конце добавляем EOF.
        """
        while self.pos < len(self.src):
            ch = self._peek()
            if ch in ' \t\r':                # пробелы/табы — пропускаем
                self._advance()
                continue
            if ch == "'":                    # комментарий до конца строки
                while self.pos < len(self.src) and self._peek() != '\n':
                    self._advance()
                continue
            if ch == '\n':                   # конец строки — отдельный токен EOL
                self.tokens.append(
                    Token(TokenType.EOL, '\n', self.line, self.col))
                self._advance()
                continue
            if ch.isalpha() or ch == '_':    # идентификатор или ключевое слово
                self._ident()
                continue
            if ch.isdigit():                 # число (INT или REAL)
                self._number()
                continue
            if ch == '"':                    # строковый литерал
                self._string()
                continue
            self._operator()                 # оператор/разделитель

        self.tokens.append(Token(TokenType.EOF, None, self.line, self.col))
        return self.tokens

    def _ident(self):
        """Накопить буквы/цифры/_ и классифицировать как ключевое слово или IDENT."""
        line, col = self.line, self.col
        buf = []
        while self._peek().isalnum() or self._peek() == '_':
            buf.append(self._advance())
        name = ''.join(buf)
        ttype = KEYWORDS.get(name.upper(), TokenType.IDENT)
        self.tokens.append(Token(ttype, name, line, col))

    def _number(self):
        """Разбор числа. Если есть '.' + цифра — REAL, иначе INT."""
        line, col = self.line, self.col
        buf = []
        while self._peek().isdigit():
            buf.append(self._advance())
        if self._peek() == '.' and self._peek(1).isdigit():
            buf.append(self._advance())
            while self._peek().isdigit():
                buf.append(self._advance())
            self.tokens.append(
                Token(TokenType.REAL, float(''.join(buf)), line, col))
        else:
            self.tokens.append(
                Token(TokenType.INT, int(''.join(buf)), line, col))

    def _string(self):
        """
        Строковый литерал в двойных кавычках.
        Удвоенная кавычка "" внутри строки — экранирование.
        Незакрытая строка — LexerError с координатами начала.
        """
        line, col = self.line, self.col
        self._advance()  # открывающая "
        buf = []
        while True:
            ch = self._peek()
            if ch == '':
                raise LexerError("незакрытая строка", line, col)
            if ch == '"':
                if self._peek(1) == '"':
                    self._advance()
                    buf.append('"')
                    self._advance()
                else:
                    self._advance()
                    break
            else:
                buf.append(self._advance())
        self.tokens.append(Token(TokenType.STRING, ''.join(buf), line, col))

    def _operator(self):
        """Двухсимвольные (>=, <=, <>, :=), затем односимвольные операторы."""
        line, col = self.line, self.col
        two = self._peek() + self._peek(1)
        two_map = {'>=': TokenType.GE, '<=': TokenType.LE,
                   '<>': TokenType.NE, ':=': TokenType.ASSIGN}
        if two in two_map:
            self._advance()
            self._advance()
            self.tokens.append(Token(two_map[two], two, line, col))
            return
        one_map = {
            '+': TokenType.PLUS, '-': TokenType.MINUS,
            '*': TokenType.MUL,  '/': TokenType.DIV,
            '>': TokenType.GT,   '<': TokenType.LT, '=': TokenType.EQ,
            '(': TokenType.LPAREN, ')': TokenType.RPAREN,
            ',': TokenType.COMMA,  ':': TokenType.COLON,
        }
        ch = self._peek()
        if ch in one_map:
            self._advance()
            self.tokens.append(Token(one_map[ch], ch, line, col))
            return
        raise LexerError(f"неизвестный символ {ch!r}", line, col)
