"""MiniLang compiler driver.
Usage: python mlc.py file.mini [--opt] [--ir] [--asm] [--run]
  --opt  optimize the IR      --ir  show the IR      --asm  show the assembly (default)
  --run  run the assembly on the stack machine"""
import sys
from minilang.lexer import scan, LexError
from minilang.parser import parse, ParseError
from minilang.semantic import analyze
from minilang.irgen import generate, format_ir
from minilang.optimizer import optimize
from minilang.codegen import generate_asm, format_asm
from minilang.stackvm import run_asm
from minilang.values import VMError


def main(argv):
    if not argv:
        sys.exit(__doc__)
    try:
        program = parse(scan(open(argv[0], encoding="utf-8").read()))
    except (LexError, ParseError) as e:
        sys.exit(f"syntax error: {e}")
    errors, _ = analyze(program)
    if errors:
        print(*[f"semantic error: {e}" for e in errors], sep="\n")
        sys.exit(1)
    ir = generate(program)
    if "--opt" in argv:
        n = len(ir)
        ir = optimize(ir)
        print(f"optimizer: {n} -> {len(ir)} IR instructions\n")
    asm = generate_asm(ir)
    show_ir, show_run = "--ir" in argv, "--run" in argv
    show_asm = "--asm" in argv or not (show_ir or show_run)
    if show_ir:
        print("== IR =="); print(format_ir(ir)); print()
    if show_asm:
        print("== ASM =="); print(format_asm(asm)); print(f"\n{len(asm)} instructions\n")
    if show_run:
        print("== OUTPUT ==")
        try:
            print(*run_asm(asm), sep="\n")
        except VMError as e:
            sys.exit(f"runtime error: {e}")


if __name__ == "__main__":
    main(sys.argv[1:])
