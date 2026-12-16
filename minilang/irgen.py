"""IR generation: checked AST -> three-address code (TAC).

Every instruction has at most ONE operator and at most three addresses:
    x = a + b      x = -a      x = a      goto L      ifFalse x goto L
    param a        x = call f, n          return a    print a
An "operand" is a variable name, a temporary (t1, t2, ...) or a literal.

Needs the annotations made by semantic.py:
    Variable/Let/Assign .symbol, FnDecl .param_symbols, callee .symbol.ret
"""
from collections import Counter
from dataclasses import dataclass, field
from typing import Optional
from . import ast_nodes as A
from .semantic import VOID


@dataclass
class Instr:
    op: str                       # copy bin un label goto iffalse iftrue param call ret print func endfunc
    dst: Optional[str] = None     # result variable, or label name for label/goto/if*
    a: Optional[str] = None
    b: Optional[str] = None
    oper: Optional[str] = None    # operator text for bin/un
    args: list = field(default_factory=list)   # parameter names (func)

    def __str__(self):
        o = self.op
        if o == "copy":    return f"{self.dst} = {self.a}"
        if o == "bin":     return f"{self.dst} = {self.a} {self.oper} {self.b}"
        if o == "un":      return f"{self.dst} = {self.oper}{self.a}"
        if o == "label":   return f"{self.dst}:"
        if o == "goto":    return f"goto {self.dst}"
        if o == "iffalse": return f"ifFalse {self.a} goto {self.dst}"
        if o == "iftrue":  return f"ifTrue {self.a} goto {self.dst}"
        if o == "param":   return f"param {self.a}"
        if o == "call":    return (f"{self.dst} = " if self.dst else "") + f"call {self.a}, {self.b}"
        if o == "ret":     return f"return {self.a}" if self.a else "return"
        if o == "print":   return f"print {self.a}"
        if o == "func":    return f"func {self.dst}({', '.join(self.args)})"
        if o == "endfunc": return "endfunc"
        raise ValueError(o)


def format_ir(instrs) -> str:
    out = []
    for i in instrs:
        if i.op in ("func", "endfunc", "label"):
            out.append(str(i))
        else:
            out.append("    " + str(i))
    return "\n".join(out)


class IRGen:
    def __init__(self):
        self.code = []            # buffer being filled
        self.funcs = []           # finished functions (lists of Instr)
        self.names, self.taken = {}, set()
        self.ntemp = self.nlabel = 0
        self.loop_stack = [] # added

    # ---- helpers -------------------------------------------------------------
    def emit(self, op, **kw):
        self.code.append(Instr(op, **kw))

    def temp(self):
        self.ntemp += 1
        return f"t{self.ntemp}"

    def label(self):
        self.nlabel += 1
        return f"L{self.nlabel}"

    def name_of(self, sym):
        """Unique IR name per symbol: a shadowing `a` becomes a.1 (not a MiniLang identifier)."""
        if id(sym) not in self.names:
            name, k = sym.name, 0
            while name in self.taken:
                k += 1
                name = f"{sym.name}.{k}"
            self.taken.add(name)
            self.names[id(sym)] = name
        return self.names[id(sym)]

    def finish(self, operand, dest):
        """If the caller wants the value in `dest`, copy it there."""
        if dest is None or operand == dest:
            return operand
        self.emit("copy", dst=dest, a=operand)
        return dest

    # ---- program / functions -------------------------------------------------
    def program(self, prog):
        main = []
        for d in prog.body:
            if isinstance(d, A.FnDecl):
                self.function(d)
            else:
                self.code = main
                self.stmt(d)
        main = [Instr("func", dst="main")] + main + [Instr("ret"), Instr("endfunc")]
        return [i for f in self.funcs for i in f] + main

    def function(self, fn):
        saved, self.code = self.code, []
        self.emit("func", dst=fn.name, args=[self.name_of(s) for s in fn.param_symbols])
        for st in fn.body.body:
            self.stmt(st)
        if self.code[-1].op != "ret":
            self.emit("ret")                       # implicit return at the end
        self.emit("endfunc")
        self.funcs.append(self.code)
        self.code = saved

    # ---- statements ----------------------------------------------------------
    def stmt(self, n):
        getattr(self, "stmt_" + type(n).__name__)(n)

    def stmt_FnDecl(self, n):
        raise NotImplementedError("nested functions are not supported by this IR generator")

    def stmt_Block(self, n):
        for s in n.body:
            self.stmt(s)

    def stmt_Let(self, n):
        self.expr(n.init, dest=self.name_of(n.symbol))     # dest avoids  t1 = ...; x = t1

    def stmt_Assign(self, n):
        self.expr(n.value, dest=self.name_of(n.symbol))

    def stmt_Print(self, n):
        self.emit("print", a=self.expr(n.value))

    def stmt_ExprStmt(self, n):
        if isinstance(n.expr, A.Call):
            self.call(n.expr, None, want_value=False)      # result is thrown away
        else:
            self.expr(n.expr)

    def stmt_Return(self, n):
        self.emit("ret", a=None if n.value is None else self.expr(n.value))

    def stmt_If(self, n):
        c = self.expr(n.cond)
        l_else = self.label()
        self.emit("iffalse", a=c, dst=l_else)
        self.stmt(n.then)
        if n.orelse:
            l_end = self.label()
            self.emit("goto", dst=l_end)
            self.emit("label", dst=l_else)
            self.stmt(n.orelse)
            self.emit("label", dst=l_end)
        else:
            self.emit("label", dst=l_else)
    # added while, for, do-while, break, continue
    def stmt_While(self, n):
     start = self.label()
     end = self.label()
     self.emit("label", dst=start)
     cond = self.expr(n.cond)
     self.emit("iffalse", a=cond, dst=end)
     self.loop_stack.append({
        "break": end,
        "continue": start
      })
     self.stmt(n.body)
     self.loop_stack.pop()
     self.emit("goto", dst=start)
     self.emit("label", dst=end)
    
    def stmt_For(self, n):
     if n.initializer is not None:
        self.stmt(n.initializer)
     start = self.label()
     increment_label = self.label()
     end = self.label()
     self.emit("label", dst=start)
     cond = self.expr(n.cond)
     self.emit("iffalse", a=cond, dst=end)
     self.loop_stack.append({
        "break": end,
        "continue": increment_label
    })
     self.stmt(n.body)
     self.loop_stack.pop()
     self.emit("label", dst=increment_label)
     if n.increment is not None:
        self.stmt(n.increment)
     self.emit("goto", dst=start)
     self.emit("label", dst=end)

    def stmt_DoWhile(self, n):
     body_label = self.label()
     condition_label = self.label()
     end = self.label()
     self.emit("label", dst=body_label)
     self.loop_stack.append({
        "break": end,
        "continue": condition_label
      })
     self.stmt(n.body)
     self.loop_stack.pop()
     self.emit("label", dst=condition_label)
     cond = self.expr(n.cond)
     self.emit("iffalse", a=cond, dst=end)
     self.emit("goto", dst=body_label)
     self.emit("label", dst=end)

    def stmt_Break(self, n):
     self.emit("goto", dst=self.loop_stack[-1]["break"])

    def stmt_Continue(self, n):
     self.emit("goto", dst=self.loop_stack[-1]["continue"])
    
    # ---- expressions: return an operand (name, temp or literal) -------------------
    def expr(self, n, dest=None):
        return getattr(self, "expr_" + type(n).__name__)(n, dest)

    def expr_Literal(self, n, dest):
        v = n.value
        text = ("true" if v else "false") if isinstance(v, bool) else f'"{v}"' if isinstance(v, str) else str(v)
        return self.finish(text, dest)

    def expr_Variable(self, n, dest):
        return self.finish(self.name_of(n.symbol), dest)

    def expr_Unary(self, n, dest):
        a = self.expr(n.operand)
        t = dest or self.temp()
        self.emit("un", dst=t, a=a, oper=n.op)
        return t

    def expr_Binary(self, n, dest):
        if n.op in ("&&", "||"):
            return self.logical(n, dest)
        a, b = self.expr(n.left), self.expr(n.right)
        t = dest or self.temp()
        self.emit("bin", dst=t, a=a, b=b, oper=n.op)
        return t
    # added ternary operator
    def expr_Ternary(self, n, dest):
      result = dest or self.temp()
      l_else = self.label()
      l_end = self.label()
      condition = self.expr(n.cond)
      self.emit("iffalse", a=condition, dst=l_else)
      self.expr(n.then_expr, dest=result)
      self.emit("goto", dst=l_end)
      self.emit("label", dst=l_else)
      self.expr(n.else_expr, dest=result)
      self.emit("label", dst=l_end)
      return result

    def logical(self, n, dest):
        """Short-circuit: the right side runs only if the left side does not decide the result.
        Always uses a fresh temp: with `a = b && a`, writing into a early would clobber the right side."""
        t, l_end = self.temp(), self.label()
        self.expr(n.left, dest=t)                          # t is fresh, so dest= is safe here
        self.emit("iffalse" if n.op == "&&" else "iftrue", a=t, dst=l_end)
        self.expr(n.right, dest=t)
        self.emit("label", dst=l_end)
        return self.finish(t, dest)

    def expr_Call(self, n, dest):
        return self.call(n, dest, want_value=True)

    def call(self, n, dest, want_value):
        args = [self.expr(a) for a in n.args]              # evaluate ALL arguments first,
        for a in args:                                      # then push them (nested calls stay tidy)
            self.emit("param", a=a)
        result = None
        if want_value and n.callee.symbol.ret != VOID:
            result = dest or self.temp()
        self.emit("call", dst=result, a=n.callee.name, b=str(len(args)))
        return result


def generate(program: A.Program) -> list:
    """Checked AST -> flat list of Instr (functions first, then `func main`)."""
    return IRGen().program(program)


def instruction_stats(instrs) -> Counter:
    """How many instructions of each kind: Counter({'copy': 8, 'bin': 6, ...})."""
    return Counter(i.op for i in instrs)
