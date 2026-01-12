#!/usr/bin/env python3
# SAT solver: DPLL + unit propagation + pure literals + simple heuristic
# DIMACS CNF input. Output: SAT/UNSAT and (optional) assignment.

from __future__ import annotations
from dataclasses import dataclass
from typing import List, Tuple, Optional, Dict
import sys
import time

Clause = List[int]  # literals in DIMACS form: x or -x


def parse_dimacs(path: str) -> Tuple[int, List[Clause]]:
    clauses: List[Clause] = []
    n_vars = 0
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        cur: List[int] = []
        for line in f:
            line = line.strip()
            if not line or line.startswith("c"):
                continue
            if line.startswith("%"):
                # в некоторых CNF '%' означает конец формулы/файла
                break
            if line.startswith("p"):
                parts = line.split()
                n_vars = int(parts[2])
                continue

            # clause lines: ints ending by 0; can span multiple lines
            for tok in line.split():
                lit = int(tok)
                if lit == 0:
                    if cur:
                        clauses.append(cur)
                        cur = []
                else:
                    cur.append(lit)
        if cur:
            # in case file doesn't end with 0 (rare)
            clauses.append(cur)
    if n_vars == 0:
        # try to infer
        for c in clauses:
            for lit in c:
                n_vars = max(n_vars, abs(lit))
    return n_vars, clauses


def lit_value(lit: int, assignment: List[int]) -> int:
    """Return 1 if lit is True under assignment, -1 if False, 0 if unassigned."""
    v = abs(lit)
    a = assignment[v]
    if a == 0:
        return 0
    # a: 1 means var True, -1 means var False
    return a if lit > 0 else -a


def clause_status(clause: Clause, assignment: List[int]) -> int:
    """
    1: satisfied
    0: undecided (no true literals, but at least one unassigned)
    -1: conflict (all literals false)
    """
    any_unassigned = False
    for lit in clause:
        lv = lit_value(lit, assignment)
        if lv == 1:
            return 1
        if lv == 0:
            any_unassigned = True
    return 0 if any_unassigned else -1


def find_unit_literal(clause: Clause, assignment: List[int]) -> Optional[int]:
    """
    If clause is unit under assignment, return the unit literal, else None.
    Unit means: all assigned literals are false, and exactly one literal unassigned.
    """
    unit_lit = None
    for lit in clause:
        lv = lit_value(lit, assignment)
        if lv == 1:
            return None  # clause already satisfied
        if lv == 0:
            if unit_lit is not None:
                return None  # at least two unassigned -> not unit
            unit_lit = lit
    return unit_lit  # could be None if conflict


def assign_literal(lit: int, assignment: List[int]) -> bool:
    """Assign literal; return False if contradiction with existing assignment."""
    v = abs(lit)
    val = 1 if lit > 0 else -1
    if assignment[v] == 0:
        assignment[v] = val
        return True
    return assignment[v] == val


def unit_propagation(clauses: List[Clause], assignment: List[int], stats: Dict[str, int]) -> bool:
    """
    Repeatedly apply unit propagation.
    Return False if conflict.
    """
    changed = True
    while changed:
        changed = False
        for clause in clauses:
            st = clause_status(clause, assignment)
            if st == -1:
                return False
            if st == 0:
                ulit = find_unit_literal(clause, assignment)
                if ulit is not None:
                    stats["unit_props"] += 1
                    if not assign_literal(ulit, assignment):
                        return False
                    changed = True
    return True


def pure_literal_elim(clauses: List[Clause], assignment: List[int], stats: Dict[str, int]) -> None:
    """
    Assign pure literals in the *current* formula (w.r.t. unsatisfied clauses).
    """
    pos = [0] * len(assignment)
    neg = [0] * len(assignment)

    for clause in clauses:
        if clause_status(clause, assignment) == 1:
            continue
        for lit in clause:
            v = abs(lit)
            if assignment[v] != 0:
                continue
            if lit > 0:
                pos[v] = 1
            else:
                neg[v] = 1

    for v in range(1, len(assignment)):
        if assignment[v] != 0:
            continue
        if pos[v] and not neg[v]:
            assignment[v] = 1
            stats["pure_lits"] += 1
        elif neg[v] and not pos[v]:
            assignment[v] = -1
            stats["pure_lits"] += 1


def choose_variable(clauses: List[Clause], assignment: List[int]) -> int:
    """
    Simple heuristic: pick unassigned variable with max occurrence
    in unsatisfied clauses.
    """
    score = [0] * len(assignment)
    for clause in clauses:
        if clause_status(clause, assignment) == 1:
            continue
        for lit in clause:
            v = abs(lit)
            if assignment[v] == 0:
                score[v] += 1
    best_v = 0
    best_s = -1
    for v in range(1, len(assignment)):
        if assignment[v] == 0 and score[v] > best_s:
            best_s = score[v]
            best_v = v
    return best_v  # 0 means no unassigned


def all_satisfied(clauses: List[Clause], assignment: List[int]) -> bool:
    for c in clauses:
        if clause_status(c, assignment) != 1:
            return False
    return True


def dpll(clauses: List[Clause], assignment: List[int], stats: Dict[str, int], deadline: Optional[float]) -> bool:
    if deadline is not None and time.perf_counter() > deadline:
        raise TimeoutError("timeout")

    if not unit_propagation(clauses, assignment, stats):
        return False

    pure_literal_elim(clauses, assignment, stats)

    if all_satisfied(clauses, assignment):
        return True

    v = choose_variable(clauses, assignment)
    if v == 0:
        # no unassigned variables but not all satisfied => conflict
        return False

    stats["decisions"] += 1

    # Try True then False
    saved = assignment[:]  # copy
    assignment[v] = 1
    if dpll(clauses, assignment, stats, deadline):
        return True

    assignment[:] = saved
    assignment[v] = -1
    if dpll(clauses, assignment, stats, deadline):
        return True

    assignment[:] = saved
    return False


@dataclass
class SolveResult:
    sat: bool
    assignment: List[int]
    elapsed_sec: float
    stats: Dict[str, int]


def solve_cnf(clauses: List[Clause], n_vars: int, time_limit_sec: Optional[float] = None) -> SolveResult:
    assignment = [0] * (n_vars + 1)
    stats = {"decisions": 0, "unit_props": 0, "pure_lits": 0}
    t0 = time.perf_counter()
    deadline = None if time_limit_sec is None else (t0 + time_limit_sec)
    try:
        sat = dpll(clauses, assignment, stats, deadline)
    except TimeoutError:
        sat = False  # treat as UNSAT/unknown; you can also mark "TIMEOUT"
    t1 = time.perf_counter()
    return SolveResult(sat=sat, assignment=assignment, elapsed_sec=(t1 - t0), stats=stats)


def main():
    if len(sys.argv) < 2:
        print("Usage: python sat_solver.py <file.cnf> [time_limit_sec]")
        sys.exit(1)
    path = sys.argv[1]
    tl = float(sys.argv[2]) if len(sys.argv) >= 3 else None

    n_vars, clauses = parse_dimacs(path)
    res = solve_cnf(clauses, n_vars, tl)

    print("RESULT:", "SAT" if res.sat else "UNSAT/UNKNOWN")
    print(f"Time: {res.elapsed_sec:.6f} sec")
    print("Stats:", res.stats)

    if res.sat:
        # Print assignment in DIMACS style: literals ending by 0
        lits = []
        for v in range(1, n_vars + 1):
            if res.assignment[v] == 0:
                # unassigned -> set False by default
                lits.append(-v)
            elif res.assignment[v] == 1:
                lits.append(v)
            else:
                lits.append(-v)
        print("v", " ".join(map(str, lits)), "0")


if __name__ == "__main__":
    main()
