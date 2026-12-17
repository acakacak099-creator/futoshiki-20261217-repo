import os
import sys

sys.setrecursionlimit(10000)

# Per-size tables, built once and reused across every puzzle in the batch.
_TABLES = {}


def tables(n):
    t = _TABLES.get(n)
    if t is not None:
        return t
    cells = n * n
    peers = []
    for r in range(n):
        for c in range(n):
            ps = [r * n + cc for cc in range(n) if cc != c]
            ps += [rr * n + c for rr in range(n) if rr != r]
            peers.append(tuple(ps))
    units = []
    for r in range(n):
        units.append(tuple(r * n + c for c in range(n)))
    for c in range(n):
        units.append(tuple(r * n + c for r in range(n)))
    full = (1 << (n + 1)) - 2  # bits 1..n
    t = (tuple(peers), tuple(units), full)
    _TABLES[n] = t
    return t


def solve(n, givens, ineqs):
    """givens: list of ints length n*n (0 = empty).
    ineqs: list of (smaller_cell, larger_cell). Returns list of values."""
    peers, units, full = tables(n)
    cells = n * n
    greater = [[] for _ in range(cells)]  # cells that must exceed this one
    smaller = [[] for _ in range(cells)]  # cells that must be below this one
    for a, b in ineqs:
        greater[a].append(b)
        smaller[b].append(a)
    greater = [tuple(g) for g in greater]
    smaller = [tuple(s) for s in smaller]
    degree = [len(greater[i]) + len(smaller[i]) for i in range(cells)]

    dom0 = [full] * cells
    for i, g in enumerate(givens):
        if g:
            dom0[i] = 1 << g
    # Static chain bounds: a cell sitting atop a chain of k smaller cells
    # cannot hold a value below k + 1, and dually for chains above it.
    depth_below = [0] * cells
    depth_above = [0] * cells

    def measure(cell, links, memo, seen):
        if memo[cell] or not links[cell]:
            return memo[cell]
        if cell in seen:
            return 0
        seen.add(cell)
        best = 0
        for nxt in links[cell]:
            cand = measure(nxt, links, memo, seen) + 1
            if cand > best:
                best = cand
        seen.discard(cell)
        memo[cell] = best
        return best

    for i in range(cells):
        low = measure(i, smaller, depth_below, set()) + 1
        high = n - measure(i, greater, depth_above, set())
        if low > 1 or high < n:
            dom0[i] &= ((1 << (high + 1)) - 1) & ~((1 << low) - 1)

    row_id = [i // n for i in range(cells)]
    col_id = [n + i % n for i in range(cells)]

    def propagate(dom, stack, root=False):
        """Queue-driven arc consistency. Mutates dom; False on contradiction."""
        inq = bytearray(cells)
        # Units (rows then columns) whose domains changed since the last
        # hidden-single scan; only those can hold a new hidden single.
        dirty = bytearray(2 * n)
        if root:
            for u in range(2 * n):
                dirty[u] = 1
        for c in stack:
            inq[c] = 1
            dirty[row_id[c]] = 1
            dirty[col_id[c]] = 1
        while True:
            while stack:
                c = stack.pop()
                inq[c] = 0
                d = dom[c]
                if d == 0:
                    return False
                if d & (d - 1) == 0:
                    # Singleton: its value leaves the row and column.
                    for p in peers[c]:
                        pd = dom[p]
                        if pd & d:
                            nd = pd ^ d
                            if nd == 0:
                                return False
                            dom[p] = nd
                            dirty[row_id[p]] = 1
                            dirty[col_id[p]] = 1
                            if not inq[p]:
                                inq[p] = 1
                                stack.append(p)
                # Inequality bounds through this cell, filled or not.
                lo = (d & -d).bit_length() - 1  # smallest possible value
                hi = d.bit_length() - 1         # largest possible value
                # Cells that must exceed c lose every value <= lo.
                cut = (1 << (lo + 1)) - 1
                for o in greater[c]:
                    od = dom[o]
                    nd = od & ~cut
                    if nd != od:
                        if nd == 0:
                            return False
                        dom[o] = nd
                        dirty[row_id[o]] = 1
                        dirty[col_id[o]] = 1
                        if not inq[o]:
                            inq[o] = 1
                            stack.append(o)
                # Cells that must stay below c lose every value >= hi.
                keep = (1 << hi) - 1
                for o in smaller[c]:
                    od = dom[o]
                    nd = od & keep
                    if nd != od:
                        if nd == 0:
                            return False
                        dom[o] = nd
                        dirty[row_id[o]] = 1
                        dirty[col_id[o]] = 1
                        if not inq[o]:
                            inq[o] = 1
                            stack.append(o)
            # Hidden singles: a value that fits in one cell of a row or
            # column belongs there, even if that cell still lists others.
            assigned = False
            for ui in range(2 * n):
                if not dirty[ui]:
                    continue
                dirty[ui] = 0
                unit = units[ui]
                once = 0
                twice = 0
                for c in unit:
                    d = dom[c]
                    twice |= once & d
                    once |= d
                if once != full:
                    return False  # some value has nowhere to go
                hidden = once & ~twice
                while hidden:
                    bit = hidden & -hidden
                    hidden ^= bit
                    for c in unit:
                        if dom[c] & bit:
                            if dom[c] != bit:
                                dom[c] = bit
                                dirty[row_id[c]] = 1
                                dirty[col_id[c]] = 1
                                if not inq[c]:
                                    inq[c] = 1
                                    stack.append(c)
                                assigned = True
                            break
            if not assigned:
                return True

    def search(dom):
        # Branch on the open cell with fewest values; ties go to the cell
        # tangled in the most inequalities.
        best = -1
        best_key = None
        for i in range(cells):
            d = dom[i]
            pc = d.bit_count()
            if pc > 1:
                key = (pc, -degree[i])
                if best_key is None or key < best_key:
                    best_key = key
                    best = i
                    if pc == 2 and degree[i] >= 3:
                        break
        if best < 0:
            return dom
        d = dom[best]
        bits = []
        while d:
            bit = d & -d
            d ^= bit
            bits.append(bit)
        if len(bits) > 1:
            # Least-constraining value first: the one fewest neighbours
            # still list is the likeliest to leave the grid solvable.
            def score(bit):
                s = 0
                for p in peers[best]:
                    if dom[p] & bit:
                        s += 1
                return s
            bits.sort(key=score)
        for bit in bits:
            nd = dom[:]
            nd[best] = bit
            if propagate(nd, [best]):
                got = search(nd)
                if got is not None:
                    return got
        return None

    if not propagate(dom0, list(range(cells)), root=True):
        return None
    solved = search(dom0)
    return [d.bit_length() - 1 for d in solved]


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = None
    for entry in sorted(os.listdir(in_dir)):
        if entry.endswith(".in"):
            name = entry
            break
    if name is None:
        return
    with open(os.path.join(in_dir, name), "rb") as fh:
        nums = list(map(int, fh.read().split()))
    pos = 0
    total = nums[pos]
    pos += 1
    lines = []
    for _ in range(total):
        n = nums[pos]
        k = nums[pos + 1]
        pos += 2
        givens = nums[pos:pos + n * n]
        pos += n * n
        ineqs = []
        for _ in range(k):
            r1, c1, r2, c2 = nums[pos:pos + 4]
            pos += 4
            ineqs.append((r1 * n + c1, r2 * n + c2))
        vals = solve(n, givens, ineqs)
        for r in range(n):
            lines.append(" ".join(map(str, vals[r * n:(r + 1) * n])))
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, name[:-3] + ".out")
    with open(out_path, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    os.chmod(out_path, 0o644)


if __name__ == "__main__":
    main()
