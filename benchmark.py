#!/usr/bin/env python3
import os, sys, time
from sat_solver import parse_dimacs, solve_cnf

def main():
    if len(sys.argv) < 2:
        print("Usage: python benchmark.py <folder_with_cnf> [time_limit_sec]")
        sys.exit(1)

    folder = sys.argv[1]
    tl = float(sys.argv[2]) if len(sys.argv) >= 3 else 2.0

    files = []
    for root, _, names in os.walk(folder):
        for n in names:
            if n.endswith(".cnf"):
                files.append(os.path.join(root, n))
    files.sort()

    print("file,vars,clauses,time_sec,result,decisions,unit_props,pure_lits")
    for path in files:
        n_vars, clauses = parse_dimacs(path)
        res = solve_cnf(clauses, n_vars, time_limit_sec=tl)
        result = "SAT" if res.sat else "UNSAT/UNKNOWN"
        print(f"{os.path.basename(path)},{n_vars},{len(clauses)},{res.elapsed_sec:.6f},{result},"
              f"{res.stats['decisions']},{res.stats['unit_props']},{res.stats['pure_lits']}")

if __name__ == "__main__":
    main()
