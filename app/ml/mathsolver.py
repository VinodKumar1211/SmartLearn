"""Step-by-step maths tutor built on SymPy (safe-parsed input)."""
import re
import sympy as sp
from sympy.parsing.sympy_parser import (parse_expr, standard_transformations,
                                        implicit_multiplication_application, convert_xor)

TRANS = standard_transformations + (implicit_multiplication_application, convert_xor)
ALLOWED = {"x", "y", "z", "t", "a", "b", "c", "n", "pi", "e", "sqrt", "sin", "cos", "tan", "log", "ln", "exp"}
LOCALS = {"ln": sp.log, "sqrt": sp.sqrt, "pi": sp.pi, "e": sp.E}


def _safe(expr: str):
    expr = expr.strip().replace("×", "*").replace("÷", "/").replace("−", "-")
    if len(expr) > 120 or not re.fullmatch(r"[0-9a-zA-Z+\-*/^().\s]+", expr):
        raise ValueError("unsupported characters")
    if any(w not in ALLOWED for w in re.findall(r"[A-Za-z_]+", expr)):
        raise ValueError("unsupported name")
    return parse_expr(expr, local_dict=LOCALS, transformations=TRANS)


def _fmt(v):
    v = sp.nsimplify(v) if isinstance(v, sp.Float) else v
    return str(sp.simplify(v)).replace("**", "^")


def solve_equation(text: str):
    left, right = text.split("=", 1)
    L, R = _safe(left), _safe(right)
    syms = sorted((L - R).free_symbols, key=lambda s: s.name)
    if not syms:
        return None
    x = syms[0]
    poly = sp.Poly(sp.expand(L - R), x)
    steps = [f"Equation: {str(L).replace('**', '^')} = {str(R).replace('**', '^')}"]
    deg = poly.degree()
    if deg == 1:
        a, b = poly.all_coeffs()
        steps.append(f"Bring everything to one side: {_fmt(a)}*{x} + ({_fmt(b)}) = 0")
        steps.append(f"Move the constant: {_fmt(a)}*{x} = {_fmt(-b)}")
        steps.append(f"Divide both sides by {_fmt(a)}: {x} = {_fmt(-b / a)}")
        return steps, f"{x} = {_fmt(-b / a)}"
    if deg == 2:
        a, b, c = poly.all_coeffs()
        d = sp.simplify(b ** 2 - 4 * a * c)
        steps.append(f"Standard form: {_fmt(a)}x^2 + ({_fmt(b)})x + ({_fmt(c)}) = 0, so a={_fmt(a)}, b={_fmt(b)}, c={_fmt(c)}")
        steps.append(f"Discriminant D = b^2 - 4ac = {_fmt(d)}")
        sols = sp.solve(sp.Eq(L, R), x)
        steps.append("D > 0: two distinct real roots" if d > 0 else "D = 0: one repeated real root" if d == 0 else "D < 0: complex roots")
        steps.append("Use x = (-b ± sqrt(D)) / (2a)")
        return steps, f"{x} = " + ", ".join(_fmt(s) for s in sols)
    sols = sp.solve(sp.Eq(L, R), x)
    steps.append(f"Solve using algebra (degree {deg})")
    return steps, f"{x} = " + ", ".join(_fmt(s) for s in sols)


def solve(question: str):
    """Return dict(answer, steps) or None if the text is not a maths problem."""
    q = question.lower().strip().rstrip("?.! ")
    q = re.sub(r"^(please |can you |could you )?(solve|find|calculate|compute|evaluate|simplify|what is|what's)\s+", "", q)
    try:
        m = re.fullmatch(r"([\d.]+)\s*%\s*of\s*([\d.]+)", q)
        if m:
            p, v = sp.Rational(m.group(1)), sp.Rational(m.group(2))
            return dict(answer=_fmt(p * v / 100), steps=[f"{p}% = {p}/100", f"({p}/100) x {v} = {_fmt(p * v / 100)}"])
        m = re.fullmatch(r"(?:the )?square root of\s*([\d.]+)", q)
        if m:
            v = sp.sqrt(sp.Rational(m.group(1)))
            return dict(answer=_fmt(v), steps=[f"Find a number whose square is {m.group(1)}", f"sqrt({m.group(1)}) = {_fmt(v)}"])
        m = re.fullmatch(r"([\d.]+)\s*(squared|cubed)", q)
        if m:
            n = sp.Rational(m.group(1)); p = 2 if m.group(2) == "squared" else 3
            return dict(answer=_fmt(n ** p), steps=[f"{n}^{p} = {' x '.join([str(n)] * p)} = {_fmt(n ** p)}"])
        m = re.match(r"(?:the )?(?:derivative|differentiate)(?: of)?\s+(.+)", q)
        if m:
            e = _safe(m.group(1)); x = sorted(e.free_symbols, key=lambda s: s.name)[0] if e.free_symbols else sp.Symbol("x")
            d = sp.diff(e, x)
            return dict(answer=_fmt(d), steps=[f"Differentiate {str(e).replace('**', '^')} with respect to {x}",
                                                "Apply the power rule d/dx(x^n) = n x^(n-1) term by term (and chain/product rules if needed)",
                                                f"Result: {_fmt(d)}"])
        m = re.match(r"(?:the )?(?:integral|integrate)(?: of)?\s+(.+)", q)
        if m:
            e = _safe(m.group(1)); x = sorted(e.free_symbols, key=lambda s: s.name)[0] if e.free_symbols else sp.Symbol("x")
            r = sp.integrate(e, x)
            return dict(answer=_fmt(r) + " + C", steps=[f"Integrate {str(e).replace('**', '^')} with respect to {x}", "Use the power rule: integral of x^n = x^(n+1)/(n+1)", f"Result: {_fmt(r)} + C"])
        m = re.match(r"(?:expand|factor|factorise|factorize)\s+(.+)", q)
        if m:
            e = _safe(m.group(1)); fn = sp.expand if q.startswith("expand") else sp.factor
            return dict(answer=_fmt(fn(e)), steps=[f"Apply {fn.__name__} to {str(e).replace('**', '^')}", f"Result: {_fmt(fn(e))}"])
        if "=" in q:
            res = solve_equation(re.sub(r"^(?:for \w+:?\s*|if\s+)", "", q).replace("find x if", ""))
            if res:
                return dict(answer=res[1], steps=res[0])
        if re.search(r"\d", q) and re.fullmatch(r"[0-9a-z+\-*/^().\s×÷]+", q):
            e = _safe(q)
            if not e.free_symbols:
                return dict(answer=_fmt(e), steps=[f"Evaluate using BODMAS: {q}", f"= {_fmt(e)}"])
            return dict(answer=_fmt(sp.simplify(e)), steps=[f"Simplify {q}", f"= {_fmt(sp.simplify(e))}"])
    except Exception:
        return None
    return None
