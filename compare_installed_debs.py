#!/usr/bin/env python3
"""
compare_installed_debs.py - Compare installed Debian packages between two sosreports.

Accepts either the installed-debs file itself or the extracted sosreport directory
(it will look for installed-debs or sos_commands/dpkg/dpkg_-l).

Supported input formats:
  * `dpkg -l` output (ii  name  version  arch  description)
  * tab/space separated "name version [arch]" (dpkg-query -W style)

Version comparison follows dpkg rules (epoch, upstream, revision, '~' sorting).
No external dependencies (python-apt not required).

Usage:
  compare_installed_debs.py SOS_A SOS_B [--all] [--no-color] [--csv out.csv]
                            [--filter REGEX] [--any-state]
"""
import argparse
import csv
import os
import re
import sys

# ---------------------------------------------------------------- dpkg version compare
def _order(c):
    if c == "~":
        return -1
    if c.isdigit():
        return 0
    if c.isalpha():
        return ord(c)
    return ord(c) + 256


def _verrevcmp(a, b):
    i = j = 0
    while i < len(a) or j < len(b):
        first_diff = 0
        # non-digit part
        while (i < len(a) and not a[i].isdigit()) or (j < len(b) and not b[j].isdigit()):
            ac = _order(a[i]) if i < len(a) else 0
            bc = _order(b[j]) if j < len(b) else 0
            if ac != bc:
                return ac - bc
            i += 1
            j += 1
        # numeric part
        while i < len(a) and a[i] == "0":
            i += 1
        while j < len(b) and b[j] == "0":
            j += 1
        while i < len(a) and a[i].isdigit() and j < len(b) and b[j].isdigit():
            if not first_diff:
                first_diff = ord(a[i]) - ord(b[j])
            i += 1
            j += 1
        if i < len(a) and a[i].isdigit():
            return 1
        if j < len(b) and b[j].isdigit():
            return -1
        if first_diff:
            return first_diff
    return 0


def _split_version(v):
    epoch = 0
    if ":" in v:
        e, v = v.split(":", 1)
        epoch = int(e) if e.isdigit() else 0
    if "-" in v:
        upstream, revision = v.rsplit("-", 1)
    else:
        upstream, revision = v, ""
    return epoch, upstream, revision


def dpkg_compare(v1, v2):
    """Return <0 if v1<v2, 0 if equal, >0 if v1>v2 (dpkg semantics)."""
    e1, u1, r1 = _split_version(v1)
    e2, u2, r2 = _split_version(v2)
    if e1 != e2:
        return e1 - e2
    r = _verrevcmp(u1, u2)
    if r:
        return r
    return _verrevcmp(r1, r2)

# ---------------------------------------------------------------- parsing
CANDIDATES = ["installed-debs", "sos_commands/dpkg/dpkg_-l"]


def resolve_path(p):
    if os.path.isdir(p):
        for c in CANDIDATES:
            f = os.path.join(p, c)
            if os.path.isfile(f):
                return f
        sys.exit(f"ERROR: no installed-debs or dpkg_-l found under {p}")
    if not os.path.isfile(p):
        sys.exit(f"ERROR: {p} not found")
    return p


def parse_debs(path, any_state=False):
    """Return dict {(name, arch): version}."""
    pkgs = {}
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if not line.strip():
                continue
            # dpkg -l format: status (2-3 chars) followed by name version arch desc
            m = re.match(r"^([uirhp][ncUFWHtiRp ]?[ RH]?)\s+(\S+)\s+(\S+)\s+(\S+)", line)
            if m and m.group(1)[:2].strip() and not line.startswith(("Desired", "|", "+++")):
                status = m.group(1).strip()
                if not any_state and status not in ("ii", "hi"):
                    continue
                name, ver, arch = m.group(2), m.group(3), m.group(4)
            else:
                if line.startswith(("Desired", "|", "+++", "||/")):
                    continue
                parts = re.split(r"\t+|\s+", line.strip())
                if len(parts) < 2:
                    continue
                name, ver = parts[0], parts[1]
                arch = parts[2] if len(parts) > 2 else ""
            if ":" in name:  # multiarch suffix e.g. libc6:amd64
                name, arch_sfx = name.split(":", 1)
                arch = arch or arch_sfx
            pkgs[(name, arch)] = ver
    return pkgs

# ---------------------------------------------------------------- output
class C:
    RED = "\033[31m"; GREEN = "\033[32m"; YELLOW = "\033[33m"
    CYAN = "\033[36m"; BOLD = "\033[1m"; DIM = "\033[2m"; END = "\033[0m"


def disable_color():
    for k in ("RED", "GREEN", "YELLOW", "CYAN", "BOLD", "DIM", "END"):
        setattr(C, k, "")


def main():
    ap = argparse.ArgumentParser(description="Compare installed_debs from two sosreports")
    ap.add_argument("a", help="sosreport dir or installed-debs file (A)")
    ap.add_argument("b", help="sosreport dir or installed-debs file (B)")
    ap.add_argument("--all", action="store_true", help="also list identical packages")
    ap.add_argument("--no-color", action="store_true", help="disable ANSI colors")
    ap.add_argument("--csv", metavar="FILE", help="write results to CSV")
    ap.add_argument("--filter", metavar="REGEX", help="only packages matching REGEX")
    ap.add_argument("--any-state", action="store_true",
                    help="include packages not in ii/hi state (rc, iU, ...)")
    args = ap.parse_args()

    if args.no_color or not sys.stdout.isatty():
        disable_color()

    fa, fb = resolve_path(args.a), resolve_path(args.b)
    A, B = parse_debs(fa, args.any_state), parse_debs(fb, args.any_state)
    rx = re.compile(args.filter) if args.filter else None

    rows = []
    for key in sorted(set(A) | set(B)):
        name, arch = key
        if rx and not rx.search(name):
            continue
        va, vb = A.get(key), B.get(key)
        if va is None:
            result = "ONLY_IN_B"
        elif vb is None:
            result = "ONLY_IN_A"
        else:
            c = dpkg_compare(va, vb)
            result = "SAME" if c == 0 else ("A_HIGHER" if c > 0 else "B_HIGHER")
        rows.append((name, arch, va or "-", vb or "-", result))

    # column widths
    show = [r for r in rows if args.all or r[4] != "SAME"]
    w0 = max([len("PACKAGE")] + [len(r[0]) for r in show])
    w1 = max([len("ARCH")] + [len(r[1]) for r in show])
    w2 = max([len("VERSION A")] + [len(r[2]) for r in show])
    w3 = max([len("VERSION B")] + [len(r[3]) for r in show])

    print(f"{C.BOLD}A:{C.END} {fa}  ({len(A)} pkgs)")
    print(f"{C.BOLD}B:{C.END} {fb}  ({len(B)} pkgs)\n")
    print(f"{C.BOLD}{'PACKAGE':<{w0}}  {'ARCH':<{w1}}  {'VERSION A':<{w2}}  "
          f"{'VERSION B':<{w3}}  RESULT{C.END}")
    print("-" * (w0 + w1 + w2 + w3 + 20))

    for name, arch, va, vb, res in show:
        if res == "A_HIGHER":
            ca, cb, label = C.GREEN, C.RED, f"{C.GREEN}A higher{C.END} (B lower)"
        elif res == "B_HIGHER":
            ca, cb, label = C.RED, C.GREEN, f"{C.GREEN}B higher{C.END} (A lower)"
        elif res == "ONLY_IN_A":
            ca, cb, label = C.YELLOW, C.DIM, f"{C.YELLOW}only in A{C.END}"
        elif res == "ONLY_IN_B":
            ca, cb, label = C.DIM, C.YELLOW, f"{C.YELLOW}only in B{C.END}"
        else:
            ca, cb, label = C.DIM, C.DIM, f"{C.DIM}same{C.END}"
        print(f"{name:<{w0}}  {arch:<{w1}}  {ca}{va:<{w2}}{C.END}  "
              f"{cb}{vb:<{w3}}{C.END}  {label}")

    counts = {k: sum(1 for r in rows if r[4] == k)
              for k in ("A_HIGHER", "B_HIGHER", "ONLY_IN_A", "ONLY_IN_B", "SAME")}
    print(f"\n{C.BOLD}Summary:{C.END} "
          f"A higher={counts['A_HIGHER']}  B higher={counts['B_HIGHER']}  "
          f"only in A={counts['ONLY_IN_A']}  only in B={counts['ONLY_IN_B']}  "
          f"identical={counts['SAME']}")

    if args.csv:
        with open(args.csv, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["package", "arch", "version_a", "version_b", "result"])
            w.writerows(rows if args.all else show)
        print(f"CSV written to {args.csv}")

    # exit 1 if differences found (handy in scripts)
    sys.exit(1 if any(r[4] != "SAME" for r in rows) else 0)


if __name__ == "__main__":
    main()
