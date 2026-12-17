import os
import sys

# Precomputed 8-bit domain lookup tables (values 1..8 mapped to bits 0..7)
POPCOUNT = tuple(i.bit_count() for i in range(256))
BELOW_MAX = tuple(((1 << (i.bit_length() - 1)) - 1) if i else 0 for i in range(256))
ABOVE_MIN = tuple((0xFF ^ (((i & -i) << 1) - 1)) if i else 0 for i in range(256))
BELOW_MAX2 = tuple(BELOW_MAX[BELOW_MAX[i]] for i in range(256))
ABOVE_MIN2 = tuple(ABOVE_MIN[ABOVE_MIN[i]] for i in range(256))
SINGLE_STR = tuple(
    str(i.bit_length()) if i and (i & (i - 1)) == 0 else "" for i in range(256)
)

_GRID_CACHE = {}


def _get_grid_struct(n):
    cached = _GRID_CACHE.get(n)
    if cached is not None:
        return cached
    rows = tuple(tuple(r * n + c for c in range(n)) for r in range(n))
    cols = tuple(tuple(r * n + c for r in range(n)) for c in range(n))
    units = rows + cols
    peers = []
    peer_mask = []
    unit_mask = []
    for r in range(n):
        base = r * n
        rbit = 1 << r
        for c in range(n):
            p = [base + cc for cc in range(n) if cc != c]
            p.extend(rr * n + c for rr in range(n) if rr != r)
            pt = tuple(p)
            peers.append(pt)
            pm = 0
            for idx in pt:
                pm |= 1 << idx
            peer_mask.append(pm)
            unit_mask.append(rbit | (1 << (n + c)))
    res = (units, tuple(peers), tuple(peer_mask), tuple(unit_mask), (1 << (2 * n)) - 1)
    _GRID_CACHE[n] = res
    return res


def solve_puzzle(n, initial_grid, tokens, edge_start, edge_end):
    nn = n * n
    full = (1 << n) - 1
    units, peers, peer_mask, unit_mask, all_units_mask = _get_grid_struct(n)

    lt = [[] for _ in range(nn)]
    gt = [[] for _ in range(nn)]
    gt_mask = [0] * nn

    pos = edge_start
    while pos < edge_end:
        a = tokens[pos] * n + tokens[pos + 1]
        b = tokens[pos + 2] * n + tokens[pos + 3]
        pos += 4
        if a == b:
            return None
        bbit = 1 << b
        if not (gt_mask[a] & bbit):
            gt_mask[a] |= bbit
            gt[a].append(b)
            lt[b].append(a)

    # Precompute same-unit valley (b > a < c) and peak (b < a > c) mate pairs
    valley_mates = [[] for _ in range(nn)]
    peak_mates = [[] for _ in range(nn)]
    for i in range(nn):
        g = gt[i]
        gl = len(g)
        if gl >= 2:
            for x in range(gl):
                b = g[x]
                pmb = peer_mask[b]
                for y in range(x + 1, gl):
                    c = g[y]
                    if pmb & (1 << c):
                        valley_mates[b].append((i, c))
                        valley_mates[c].append((i, b))
        l = lt[i]
        ll = len(l)
        if ll >= 2:
            for x in range(ll):
                a = l[x]
                pma = peer_mask[a]
                for y in range(x + 1, ll):
                    d = l[y]
                    if pma & (1 << d):
                        peak_mates[a].append((i, d))
                        peak_mates[d].append((i, a))

    deg = [len(lt[i]) + len(gt[i]) for i in range(nn)]
    dom = [1 << (v - 1) if v else full for v in initial_grid]

    popcount = POPCOUNT
    below_max = BELOW_MAX
    above_min = ABOVE_MIN
    below_max2 = BELOW_MAX2
    above_min2 = ABOVE_MIN2

    def propagate(d_arr, stack, in_q, dirty):
        stack_pop = stack.pop
        stack_append = stack.append
        while True:
            while stack:
                i = stack_pop()
                in_q ^= 1 << i
                d = d_arr[i]
                if not d:
                    return False

                if not (d & (d - 1)):
                    for p in peers[i]:
                        dp = d_arr[p]
                        if dp & d:
                            ndp = dp ^ d
                            if not ndp:
                                return False
                            d_arr[p] = ndp
                            dirty |= unit_mask[p]
                            if not (ndp & (ndp - 1)) or (
                                deg[p]
                                and (
                                    above_min[ndp] != above_min[dp]
                                    or below_max[ndp] != below_max[dp]
                                )
                            ):
                                bp = 1 << p
                                if not (in_q & bp):
                                    in_q |= bp
                                    stack_append(p)

                g_nbrs = gt[i]
                if g_nbrs:
                    am = above_min[d]
                    for b in g_nbrs:
                        db = d_arr[b]
                        ndb = db & am
                        if ndb != db:
                            if not ndb:
                                return False
                            d_arr[b] = ndb
                            dirty |= unit_mask[b]
                            if not (ndb & (ndb - 1)) or (
                                deg[b]
                                and (
                                    above_min[ndb] != above_min[db]
                                    or below_max[ndb] != below_max[db]
                                )
                            ):
                                bb = 1 << b
                                if not (in_q & bb):
                                    in_q |= bb
                                    stack_append(b)

                l_nbrs = lt[i]
                if l_nbrs:
                    bm = below_max[d]
                    for a in l_nbrs:
                        da = d_arr[a]
                        nda = da & bm
                        if nda != da:
                            if not nda:
                                return False
                            d_arr[a] = nda
                            dirty |= unit_mask[a]
                            if not (nda & (nda - 1)) or (
                                deg[a]
                                and (
                                    above_min[nda] != above_min[da]
                                    or below_max[nda] != below_max[da]
                                )
                            ):
                                ba = 1 << a
                                if not (in_q & ba):
                                    in_q |= ba
                                    stack_append(a)

                vm = valley_mates[i]
                if vm:
                    bm = below_max[d]
                    bm2 = below_max2[d]
                    for a, c in vm:
                        if below_max[d_arr[c]] == bm:
                            da = d_arr[a]
                            nda = da & bm2
                            if nda != da:
                                if not nda:
                                    return False
                                d_arr[a] = nda
                                dirty |= unit_mask[a]
                                ba = 1 << a
                                if not (in_q & ba):
                                    in_q |= ba
                                    stack_append(a)

                pm = peak_mates[i]
                if pm:
                    am = above_min[d]
                    am2 = above_min2[d]
                    for b, c in pm:
                        if above_min[d_arr[c]] == am:
                            db = d_arr[b]
                            ndb = db & am2
                            if ndb != db:
                                if not ndb:
                                    return False
                                d_arr[b] = ndb
                                dirty |= unit_mask[b]
                                bb = 1 << b
                                if not (in_q & bb):
                                    in_q |= bb
                                    stack_append(b)

            if not dirty:
                return True

            cur_dirty = dirty
            dirty = 0
            while cur_dirty:
                ubit = cur_dirty & -cur_dirty
                cur_dirty ^= ubit
                unit = units[ubit.bit_length() - 1]
                seen_once = 0
                seen_twice = 0
                fixed = 0
                for idx in unit:
                    di = d_arr[idx]
                    seen_twice |= seen_once & di
                    seen_once |= di
                    if not (di & (di - 1)):
                        fixed |= di
                if seen_once != full:
                    return False
                forced = (seen_once ^ seen_twice) & ~fixed
                if forced:
                    for idx in unit:
                        di = d_arr[idx]
                        hit = di & forced
                        if hit:
                            if hit & (hit - 1):
                                return False
                            d_arr[idx] = hit
                            dirty |= unit_mask[idx]
                            bi = 1 << idx
                            if not (in_q & bi):
                                in_q |= bi
                                stack_append(idx)

            if not stack:
                return True

    init_stack = []
    init_in_q = 0
    for i in range(nn):
        if not (dom[i] & (dom[i] - 1)) or deg[i]:
            init_stack.append(i)
            init_in_q |= 1 << i

    if not propagate(dom, init_stack, init_in_q, all_units_mask):
        return None

    def dfs(d_arr):
        best_i = -1
        best_cnt = 9
        best_deg = -1
        for i in range(nn):
            di = d_arr[i]
            if di & (di - 1):
                cnt = popcount[di]
                if cnt < best_cnt or (cnt == best_cnt and deg[i] > best_deg):
                    best_cnt = cnt
                    best_deg = deg[i]
                    best_i = i

        if best_i == -1:
            return d_arr

        mask = d_arr[best_i]
        b_bit = 1 << best_i
        b_dirty = unit_mask[best_i]
        while mask:
            bit = mask & -mask
            mask ^= bit
            ndom = d_arr.copy()
            ndom[best_i] = bit
            if propagate(ndom, [best_i], b_bit, b_dirty):
                res = dfs(ndom)
                if res is not None:
                    return res
        return None

    return dfs(dom)


def solve_bytes(data):
    tokens = list(map(int, data.split()))
    if not tokens:
        return b""
    t_count = tokens[0]
    pos = 1
    out_lines = []
    single_str = SINGLE_STR

    for _ in range(t_count):
        n = tokens[pos]
        k = tokens[pos + 1]
        pos += 2
        nn = n * n
        grid = tokens[pos : pos + nn]
        pos += nn
        end_edges = pos + 4 * k

        sol = solve_puzzle(n, grid, tokens, pos, end_edges)
        pos = end_edges
        if sol is None:
            raise ValueError("Puzzle has no valid solution")

        for r in range(n):
            base = r * n
            out_lines.append(" ".join(single_str[sol[base + c]] for c in range(n)))

    return ("\n".join(out_lines) + "\n").encode("ascii")


def _find_grader_input():
    env_in = os.environ.get("MAKEFUN_INPUT_DIR")
    if env_in and os.path.isdir(env_in):
        in_dir = env_in
    elif os.path.isdir("/input"):
        in_dir = "/input"
    else:
        return None, []

    files = sorted(
        f
        for f in os.listdir(in_dir)
        if f.endswith(".in") and os.path.isfile(os.path.join(in_dir, f))
    )
    return in_dir, files


def main():
    in_dir, in_files = _find_grader_input()
    if in_files:
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
        os.makedirs(out_dir, exist_ok=True)
        for fname in in_files:
            in_path = os.path.join(in_dir, fname)
            out_path = os.path.join(out_dir, fname[:-3] + ".out")
            with open(in_path, "rb") as f:
                data = f.read()
            result = solve_bytes(data)
            with open(out_path, "wb") as f:
                f.write(result)
    else:
        data = sys.stdin.buffer.read()
        if data.strip():
            sys.stdout.buffer.write(solve_bytes(data))


if __name__ == "__main__":
    main()
