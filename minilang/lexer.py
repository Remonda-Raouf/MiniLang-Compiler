"""Scanner (stand-in for Lab 2). If you have your own, keep the Token fields
and TokenType names below, or adapt the parser's `TT.` references."""
from dataclasses import dataclass
from enum import Enum, auto


class TT(Enum):
    # literals / names ,(added float)
    NUMBER = auto(); FLOAT = auto(); STRING = auto(); IDENT = auto()
    # keywords , (added while, for, do-while, break, continue)
    FN = auto(); LET = auto(); IF = auto(); ELSE = auto(); WHILE = auto()
    FOR = auto(); DO = auto(); BREAK = auto(); CONTINUE = auto()
    RETURN = auto(); PRINT = auto(); TRUE = auto(); FALSE = auto()
    # punctuation , (added question mark and colon for ternary operator)
    LPAREN = auto(); RPAREN = auto(); LBRACE = auto(); RBRACE = auto()
    COMMA = auto(); SEMI = auto(); QUESTION = auto(); COLON = auto()
    # operators , (added power operator , modulo operator and assignment operators)
    PLUS = auto(); MINUS = auto(); STAR = auto(); SLASH = auto()
    POWER = auto(); MODULO = auto()
    PLUS_ASSIGN = auto(); MINUS_ASSIGN = auto()
    STAR_ASSIGN = auto(); SLASH_ASSIGN = auto()
    ASSIGN = auto(); EQ = auto(); NEQ = auto()
    LT = auto(); LE = auto(); GT = auto(); GE = auto()
    AND = auto(); OR = auto(); NOT = auto()
    EOF = auto()



# added while, for, do-while, break, continue
KEYWORDS = {
    "fn": TT.FN, "let": TT.LET, "if": TT.IF, "else": TT.ELSE,
    "while": TT.WHILE, "for": TT.FOR, "do": TT.DO,
    "break": TT.BREAK, "continue": TT.CONTINUE,
    "return": TT.RETURN, "print": TT.PRINT,
    "true": TT.TRUE, "false": TT.FALSE
}
# added question mark and colon for ternary operator and modulo operator
ONE = {
    "(": TT.LPAREN, ")": TT.RPAREN,
    "{": TT.LBRACE, "}": TT.RBRACE,
    ",": TT.COMMA, ";": TT.SEMI,
    "+": TT.PLUS, "-": TT.MINUS,
    "*": TT.STAR, "/": TT.SLASH, "%": TT.MODULO,
    "=": TT.ASSIGN, "<": TT.LT, ">": TT.GT, "!": TT.NOT,
    "?": TT.QUESTION, ":": TT.COLON
}
# added power operator and assignment operators
TWO = {
    "==": TT.EQ, "!=": TT.NEQ,
    "<=": TT.LE, ">=": TT.GE,
    "&&": TT.AND, "||": TT.OR,
    "**": TT.POWER,
    "+=": TT.PLUS_ASSIGN, "-=": TT.MINUS_ASSIGN,
    "*=": TT.STAR_ASSIGN, "/=": TT.SLASH_ASSIGN
}


@dataclass(frozen=True)
class Token:
    type: TT
    lexeme: str
    literal: object
    line: int
    col: int

    def __str__(self):
        return f"{self.line}:{self.col:<3} {self.type.name:<8} {self.lexeme!r}"


class LexError(Exception):
    pass


def scan(src: str) -> list[Token]:
    toks, i, line, col, n = [], 0, 1, 1, len(src)

    def add(tt, lex, lit=None, c=None):
        toks.append(Token(tt, lex, lit, line, c if c is not None else col))

    while i < n:
        ch = src[i]
        if ch == "\n":
            i += 1; line += 1; col = 1; continue
        if ch in " \t\r":
            i += 1; col += 1; continue
        if src.startswith("//", i):                       # comment
            while i < n and src[i] != "\n":
                i += 1
            continue
        # added float
        if ch.isdigit():
           j = i
           while j < n and src[j].isdigit():
             j += 1
           is_float = False
           if j < n and src[j] == "." and j + 1 < n and src[j + 1].isdigit():
                 is_float = True
                 j += 1
                 while j < n and src[j].isdigit():
                     j += 1
           text = src[i:j]
           if is_float:
             add(TT.FLOAT, text, float(text))
           else:
            add(TT.NUMBER, text, int(text))
           col += j - i
           i = j
           continue
        if ch.isalpha() or ch == "_":
            j = i
            while j < n and (src[j].isalnum() or src[j] == "_"):
                j += 1
            text = src[i:j]
            add(KEYWORDS.get(text, TT.IDENT), text)
            col += j - i; i = j; continue
        if ch == '"':
            j = i + 1
            while j < n and src[j] not in '"\n':
                j += 1
            if j >= n or src[j] != '"':
                raise LexError(f"{line}:{col} unterminated string")
            add(TT.STRING, src[i:j + 1], src[i + 1:j])
            col += j + 1 - i; i = j + 1; continue
        if src[i:i + 2] in TWO:
            add(TWO[src[i:i + 2]], src[i:i + 2]); i += 2; col += 2; continue
        if ch in ONE:
            add(ONE[ch], ch); i += 1; col += 1; continue
        raise LexError(f"{line}:{col} unexpected character {ch!r}")
    toks.append(Token(TT.EOF, "", None, line, col))
    return toks
