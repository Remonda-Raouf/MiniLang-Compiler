# MiniLang-Compiler

A Python-based compiler for **MiniLang**, a small programming language. The project implements the main stages of a compiler, from lexical analysis and parsing to semantic analysis, intermediate representation, optimization, code generation, and execution on a stack-based virtual machine.

## Features

### 1. Lexical Analysis
- Tokenizes MiniLang source code.
- Supports identifiers, keywords, operators, literals, and punctuation.
- Handles integer and floating-point numbers.
- Supports arithmetic operators, including `**` and `%`.

### 2. Syntax Analysis
- Parses tokens and builds an Abstract Syntax Tree (AST).
- Supports expressions, statements, functions, and control-flow structures.
- Supports `if`, `while`, `for`, and `do-while` loops.
- Supports `break` and `continue`.
- Supports ternary expressions (`?:`).
- Supports compound assignment operators.

### 3. Semantic Analysis
- Performs type checking.
- Detects undefined variables and duplicate declarations.
- Checks function calls and argument counts.
- Validates loop control statements.
- Manages variable scopes and symbol tables.
- Reports semantic errors and unused-variable warnings.

### 4. Intermediate Representation (IR)
- Generates three-address intermediate code.
- Represents expressions, assignments, function calls, and control flow.

### 5. Optimization
- Applies optimization passes to the intermediate representation.
- Reduces unnecessary IR instructions.
- Supports constant evaluation and other implemented optimization rules.

### 6. Code Generation
- Translates optimized IR into stack-machine assembly instructions.
- Generates instructions such as `PUSH`, `LOAD`, `STORE`, `ADD`, `MUL`, `JMP`, and `PRINT`.

### 7. Stack-Based Virtual Machine
- Executes the generated assembly code.
- Supports arithmetic operations, comparisons, function calls, and control flow.

## Project Structure

```text
minilang_lab7_opt/
│
├── minilang/
│   ├── ast_nodes.py
│   ├── lexer.py
│   ├── parser.py
│   ├── semantic.py
│   ├── irgen.py
│   ├── irvm.py
│   ├── optimizer.py
│   ├── codegen.py
│   ├── stackvm.py
│   └── values.py
│
├── mlc.py
├── main.py
├── check.py
├── genir.py
│
├── fib.mini
├── loop_test.mini
├── bad.mini
├── opt_demo.mini
├── unused.mini
│
└── Optimization_Codegen_edit.pptx
```

## Requirements

- Python 3.x
- No external Python packages are required for the tested compiler workflow.

## Usage

Run the following commands from the project root directory.

### Run a MiniLang Program

```bash
python mlc.py fib.mini --run
```

### Display the AST and Semantic Information

```bash
python check.py loop_test.mini --tree
```

### Display Intermediate Representation

```bash
python mlc.py loop_test.mini --ir
```

### Run Optimization

```bash
python mlc.py loop_test.mini --opt --ir
```

### Generate Stack-Machine Assembly

```bash
python mlc.py loop_test.mini --opt --asm
```

### Run the Complete Optimized Pipeline

```bash
python mlc.py loop_test.mini --opt --run
```

### Test Semantic Errors

```bash
python mlc.py bad.mini --run
```

## Testing

The project was tested with sample programs covering:

- Arithmetic and comparison operations.
- Integer and floating-point expressions.
- Power and modulo operators.
- Ternary expressions.
- `for`, `while`, and `do-while` loops.
- Nested loops.
- `break` and `continue`.
- Semantic error detection.
- Symbol tables and variable scopes.
- Intermediate code optimization.
- Assembly generation and execution.

### Optimization Example

For the comprehensive loop test:

| Metric | Result |
|---|---:|
| IR instructions before optimization | 139 |
| IR instructions after optimization | 119 |
| Instructions reduced | 20 |

The optimized and non-optimized executions produced identical output in the tested program.

## Technologies Used

- Python
- Compiler Design Concepts
- Lexical Analysis
- Parsing and AST
- Semantic Analysis
- Intermediate Representation
- Code Optimization
- Stack-Based Virtual Machines

## Purpose

This project was developed as a compiler-design lab project to practice implementing compiler phases and understanding how source code is transformed into executable instructions.
