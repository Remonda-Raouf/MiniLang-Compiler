
"""Recursive-descent parser: Token list -> AST."""

from .lexer import TT, Token
from . import ast_nodes as A


class ParseError(Exception):
    def __init__(self, tok: Token, expected: str):
        found = "end of file" if tok.type is TT.EOF else repr(tok.lexeme)
        super().__init__(
            f"line {tok.line}, col {tok.col}: expected {expected}, found {found}"
        )
        self.token = tok


class Parser:
    def __init__(self, tokens: list[Token]):
        self.toks = tokens
        self.pos = 0

    # ---- token helpers -----------------------------------------------------

    def peek(self) -> Token:
        return self.toks[self.pos]

    def previous(self) -> Token:
        return self.toks[self.pos - 1]

    def at_end(self) -> bool:
        return self.peek().type is TT.EOF

    def check(self, *types) -> bool:
        return self.peek().type in types

    def advance(self) -> Token:
        if not self.at_end():
            self.pos += 1
        return self.previous()

    def match(self, *types) -> bool:
        if self.check(*types):
            self.advance()
            return True
        return False

    def expect(self, tt: TT, what: str) -> Token:
        if self.check(tt):
            return self.advance()
        raise ParseError(self.peek(), what)

    # ---- program / declarations -------------------------------------------

    def parse(self) -> A.Program:
        body = []
        while not self.at_end():
            body.append(self.declaration())
        return A.Program(body, line=1)

    def declaration(self):
        if self.match(TT.FN):
            return self.fn_decl()
        return self.statement()

    def fn_decl(self):
        line = self.previous().line
        name = self.expect(TT.IDENT, "function name").lexeme
        self.expect(TT.LPAREN, "'('")

        params = []
        if not self.check(TT.RPAREN):
            params.append(self.expect(TT.IDENT, "parameter name").lexeme)
            while self.match(TT.COMMA):
                params.append(self.expect(TT.IDENT, "parameter name").lexeme)

        self.expect(TT.RPAREN, "')'")
        self.expect(TT.LBRACE, "'{' before function body")

        return A.FnDecl(name, params, self.block_rest(line), line)

    # ---- statements --------------------------------------------------------

    def statement(self):
        if self.match(TT.LET):
            return self.let_stmt()

        if self.match(TT.PRINT):
            line = self.previous().line
            value = self.expression()
            self.expect(TT.SEMI, "';' after print")
            return A.Print(value, line)

        if self.match(TT.RETURN):
            line = self.previous().line
            value = None if self.check(TT.SEMI) else self.expression()
            self.expect(TT.SEMI, "';' after return")
            return A.Return(value, line)
        # added break and continue
        if self.match(TT.BREAK):
            line = self.previous().line
            self.expect(TT.SEMI, "';' after break")
            return A.Break(line)

        if self.match(TT.CONTINUE):
            line = self.previous().line
            self.expect(TT.SEMI, "';' after continue")
            return A.Continue(line)

        if self.match(TT.IF):
            return self.if_stmt()
        # added while, for, do-while
        if self.match(TT.WHILE):
            return self.while_stmt()

        if self.match(TT.FOR):
            return self.for_stmt()

        if self.match(TT.DO):
            return self.do_stmt()

        if self.match(TT.LBRACE):
            return self.block_rest(self.previous().line)

        return self.expr_stmt()

    def let_stmt(self):
        line = self.previous().line
        name = self.expect(TT.IDENT, "variable name").lexeme
        self.expect(TT.ASSIGN, "'=' in let")
        init = self.expression()
        self.expect(TT.SEMI, "';' after let")
        return A.Let(name, init, line)

    def if_stmt(self):
        line = self.previous().line
        self.expect(TT.LPAREN, "'(' after if")
        cond = self.expression()
        self.expect(TT.RPAREN, "')' after condition")
        self.expect(TT.LBRACE, "'{' to start if-body")

        then = self.block_rest(self.previous().line)
        orelse = None

        if self.match(TT.ELSE):
            if self.match(TT.IF):
                orelse = A.Block([self.if_stmt()], self.previous().line)
            else:
                self.expect(TT.LBRACE, "'{' or 'if' after else")
                orelse = self.block_rest(self.previous().line)

        return A.If(cond, then, orelse, line)
    # added while, for, do-while
    def while_stmt(self):
        line = self.previous().line
        self.expect(TT.LPAREN, "'(' after while")
        cond = self.expression()
        self.expect(TT.RPAREN, "')' after condition")
        self.expect(TT.LBRACE, "'{' to start loop body")

        body = self.block_rest(self.previous().line)
        return A.While(cond, body, line)

    def for_stmt(self):
        line = self.previous().line
        self.expect(TT.LPAREN, "'(' after for")

        # Initialization
        if self.match(TT.SEMI):
            initializer = None
        elif self.match(TT.LET):
            initializer = self.let_stmt()
        else:
            initializer = self.expr_stmt()

        # Condition
        if self.check(TT.SEMI):
            condition = A.Literal(True, line)
        else:
            condition = self.expression()

        self.expect(TT.SEMI, "';' after for condition")

        # Increment
        increment = None

        if not self.check(TT.RPAREN):
            start = self.peek()
            expr = self.expression()

            if self.match(
                TT.ASSIGN,
                TT.PLUS_ASSIGN,
                TT.MINUS_ASSIGN,
                TT.STAR_ASSIGN,
                TT.SLASH_ASSIGN
            ):
                op = self.previous()

                if not isinstance(expr, A.Variable):
                    raise ParseError(
                        start,
                        "assignable name on the left of assignment"
                    )

                value = self.expression()

                if op.type is not TT.ASSIGN:
                    operator = {
                        TT.PLUS_ASSIGN: "+",
                        TT.MINUS_ASSIGN: "-",
                        TT.STAR_ASSIGN: "*",
                        TT.SLASH_ASSIGN: "/"
                    }[op.type]

                    value = A.Binary(
                        operator,
                        A.Variable(expr.name, start.line),
                        value,
                        start.line
                    )

                increment = A.Assign(expr.name, value, start.line)

            else:
                increment = A.ExprStmt(expr, start.line)

        self.expect(TT.RPAREN, "')' after for clauses")
        self.expect(TT.LBRACE, "'{' to start for-body")

        body = self.block_rest(line)

        return A.For(initializer, condition, increment, body, line)

    def do_stmt(self):
        line = self.previous().line

        self.expect(TT.LBRACE, "'{' to start do-body")
        body = self.block_rest(line)

        self.expect(TT.WHILE, "'while' after do-body")
        self.expect(TT.LPAREN, "'(' after while")

        condition = self.expression()

        self.expect(TT.RPAREN, "')' after condition")
        self.expect(TT.SEMI, "';' after do-while")

        return A.DoWhile(body, condition, line)

    def block_rest(self, line) -> A.Block:
        body = []

        while not self.check(TT.RBRACE) and not self.at_end():
            body.append(self.declaration())

        self.expect(TT.RBRACE, "'}'")
        return A.Block(body, line)

    def expr_stmt(self):
        start = self.peek()
        expr = self.expression()

        if self.match(
            TT.ASSIGN,
            TT.PLUS_ASSIGN,
            TT.MINUS_ASSIGN,
            TT.STAR_ASSIGN,
            TT.SLASH_ASSIGN
        ):
            op = self.previous()

            if not isinstance(expr, A.Variable):
                raise ParseError(
                    start,
                    "assignable name on the left of assignment"
                )

            value = self.expression()
            self.expect(TT.SEMI, "';' after assignment")

            if op.type is not TT.ASSIGN:
                operator = {
                    TT.PLUS_ASSIGN: "+",
                    TT.MINUS_ASSIGN: "-",
                    TT.STAR_ASSIGN: "*",
                    TT.SLASH_ASSIGN: "/"
                }[op.type]

                value = A.Binary(
                    operator,
                    A.Variable(expr.name, start.line),
                    value,
                    start.line
                )

            return A.Assign(expr.name, value, start.line)

        self.expect(TT.SEMI, "';' after expression")
        return A.ExprStmt(expr, start.line)

    # ---- expressions -------------------------------------------------------

    def expression(self):
        return self.ternary()
    # added ternary operator
    def ternary(self):
        condition = self.or_expr()

        if self.match(TT.QUESTION):
            line = self.previous().line

            then_expr = self.expression()
            self.expect(TT.COLON, "':' in ternary expression")
            else_expr = self.ternary()

            return A.Ternary(
                condition,
                then_expr,
                else_expr,
                line
            )

        return condition

    def _binary(self, next_level, *op_types):
        left = next_level()

        while self.match(*op_types):
            op = self.previous()
            right = next_level()
            left = A.Binary(op.lexeme, left, right, op.line)

        return left

    def or_expr(self):
        return self._binary(self.and_expr, TT.OR)

    def and_expr(self):
        return self._binary(self.equality, TT.AND)

    def equality(self):
        return self._binary(self.comparison, TT.EQ, TT.NEQ)

    def comparison(self):
        return self._binary(
            self.term,
            TT.LT,
            TT.LE,
            TT.GT,
            TT.GE
        )

    def term(self):
        return self._binary(self.factor, TT.PLUS, TT.MINUS)

    def factor(self):
        return self._binary(
            self.power,
            TT.STAR,
            TT.SLASH,
            TT.MODULO
        )
    # added power operator
    def power(self):
        left = self.unary()

        if self.match(TT.POWER):
            op = self.previous()
            right = self.power()
            return A.Binary(op.lexeme, left, right, op.line)

        return left

    def unary(self):
        if self.match(TT.MINUS, TT.NOT):
            op = self.previous()
            return A.Unary(op.lexeme, self.unary(), op.line)

        return self.call()

    def call(self):
        expr = self.primary()

        while self.match(TT.LPAREN):
            line = self.previous().line
            args = []

            if not self.check(TT.RPAREN):
                args.append(self.expression())

                while self.match(TT.COMMA):
                    args.append(self.expression())

            self.expect(TT.RPAREN, "')' after arguments")
            expr = A.Call(expr, args, line)

        return expr

    def primary(self):
        t = self.peek()

        if self.match(TT.NUMBER, TT.FLOAT, TT.STRING):
            return A.Literal(t.literal, t.line)

        if self.match(TT.TRUE):
            return A.Literal(True, t.line)

        if self.match(TT.FALSE):
            return A.Literal(False, t.line)

        if self.match(TT.IDENT):
            return A.Variable(t.lexeme, t.line)

        if self.match(TT.LPAREN):
            inner = self.expression()
            self.expect(TT.RPAREN, "')'")
            return inner

        raise ParseError(t, "an expression")


def parse(tokens: list[Token]) -> A.Program:
    return Parser(tokens).parse()
