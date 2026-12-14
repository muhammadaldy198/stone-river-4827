"""64-Maze Blitz solver: hybrid scalar / bit-parallel layered BFS with corridor jumps.

Each maze block is turned into a '0'/'1' byte string (newlines become wall separators) with one
row of wall padding above and below. Small frontiers run a scalar BFS over that byte grid, and
straight 1-wide corridors are skipped with a C-level find. Large frontiers switch to a
bit-parallel BFS on one big int. The grid is bipartite, so next = dilate(f) & open & ~prev.
"""
import os

TB = bytes.maketrans(b'.SE#\n', b'11100')
K_BIT = 4      # frontier size above which the bit-parallel mode is used
K_BACK = 2     # bit-mode frontier size at or below which we drop back to scalar mode
_C = {}


def _straight(g, N, W):
    """Bytes marking open cells walled on both sides: H (up/down walls), V (left/right walls)."""
    A = int.from_bytes(g, 'big'); c = _C.get(N)
    if c is None:
        c = _C[N] = (int.from_bytes(b'\x01' * N, 'big'), int.from_bytes(b'0' * N, 'big'))
    return (((A & ~(A << 8 * W) & ~(A >> 8 * W) & c[0]) | c[1]).to_bytes(N, 'big'),
            ((A & ~(A << 8) & ~(A >> 8) & c[0]) | c[1]).to_bytes(N, 'big'))


def bfs(g, W, a, z):
    """Fewest steps from position a to z in padded byte grid g (row stride W), or -1."""
    N = len(g); G = bytearray(g); G[a] = 48
    cur = [a]; d = 0; HS = VS = None; m = 0
    while cur:  # scalar mode; G marks visited cells as '0'
        d += 1; nf = []; ap = nf.append
        for p in cur:
            q = p + 1
            if G[q] == 49: G[q] = 48; ap(q)
            q = p - 1
            if G[q] == 49: G[q] = 48; ap(q)
            q = p + W
            if G[q] == 49: G[q] = 48; ap(q)
            q = p - W
            if G[q] == 49: G[q] = 48; ap(q)
        if G[z] == 48: return d
        n = len(nf)
        if n > K_BIT:
            if not m: m = int(g, 2); dst = 1 << (N - 1 - z)   # position p is bit N-1-p
            f = pv = 0
            for q in nf: f |= 1 << (N - 1 - q)
            for q in cur: pv |= 1 << (N - 1 - q)
            while True:  # bit-parallel mode
                d += 1
                x = ((f << 1) | (f >> 1) | (f << W) | (f >> W)) & m
                if x & dst: return d
                f, pv = x ^ (x & pv), f
                if not f: return -1
                if not d & 7 and f.bit_count() <= K_BACK: break
            cur = []
            while f: lo = f & -f; q = N - lo.bit_length(); cur.append(q); G[q] = 48; f ^= lo
            while pv: lo = pv & -pv; G[N - lo.bit_length()] = 48; pv ^= lo
            continue
        # Corridor jump: every frontier cell is in a straight corridor, moving away from cur.
        J = N; runs = []
        for q in nf:
            if g[q - W] == 48 and g[q + W] == 48: u = q - 1; v = q + 1
            elif g[q - 1] == 48 and g[q + 1] == 48: u = q - W; v = q + W
            else: J = 0; break
            if u in cur:
                if v in cur: J = 0; break
                st = q - u
            elif v in cur: st = q - v
            else: J = 0; break
            runs.append((q, st))
        if J:
            if HS is None: HS, VS = _straight(g, N, W)
            for q, st in runs:  # j = straight cells ahead of q (q included, minus one)
                if st == 1: j = HS.find(b'0', q) - q - 1
                elif st == -1: j = q - HS.rfind(b'0', 0, q) - 1
                else: j = VS[q::st].find(b'0') - 1
                if j < J:
                    J = j
                    if not j: break
            if J and n > 1:  # two cells closing in on each other along one line: stop before meeting
                for q, st in runs:
                    for q2, st2 in runs:
                        if st2 == -st:
                            k = (q2 - q) // st
                            if 0 < k <= 2 * J: J = min(J, (k - 1) // 2)
            if J:
                for q, st in runs:
                    k = (z - q) // st
                    if 0 < k <= J and q + k * st == z: return d + k
                d += J; nf = []
                for q, st in runs:
                    e = q + J * st; G[e] = G[e - st] = 48; nf.append(e)
        cur = nf
    return -1


def _normalize(data):
    """Rebuild a canonical batch from whitespace tokens (handles CRLF, blank lines, stray spaces)."""
    tk = data.split(); T = int(tk[0]); i = 1; parts = [b'%d\n' % T]
    for _ in range(T):
        R = int(tk[i]); C = int(tk[i + 1])
        parts.append(b'%d %d\n' % (R, C) + b'\n'.join(tk[i + 2:i + 2 + R]) + b'\n'); i += 2 + R
    return b''.join(parts)


def _spans(data):
    """(C, s, t) per maze: rows occupy data[s:t] separated by single newlines. ValueError if not."""
    nl = data.index(b'\n'); T = int(data[:nl]); pos = nl + 1; out = []; n = len(data)
    for _ in range(T):
        e = data.index(b'\n', pos); R, C = data[pos:e].split(); R = int(R); C = int(C)
        s = e + 1; t = s + R * (C + 1) - 1
        if t > n or (t < n and data[t] != 10) or data.count(b'\n', s, t) != R - 1:
            raise ValueError('irregular layout')
        out.append((C, s, t)); pos = t + 1
    return out


def solve(data):
    try:
        spans = _spans(data)
    except (ValueError, IndexError):
        data = _normalize(data); spans = _spans(data)
    tr = data.translate(TB); find = data.find; out = []; pads = {}
    for C, s, t in spans:
        W = C + 1; L = t - s; Z = pads.get(W) or pads.setdefault(W, b'0' * W)
        ps = find(b'S', s, t) - s; pe = find(b'E', s, t) - s
        # Start from the endpoint nearest a string end, oriented so it becomes a low bit:
        # bit-mode ints then stay short while the frontier is near the source.
        o = min(L - 1 - ps, L - 1 - pe, ps, pe)
        if o == ps or o == pe:
            g = Z + tr[t - 1:s - 1:-1] + Z; ps = L - 1 - ps; pe = L - 1 - pe
        else:
            g = Z + tr[s:t] + Z
        out.append(bfs(g, W, W + max(ps, pe), W + min(ps, pe)))
    return ('\n'.join(map(str, out)) + '\n').encode()


def main():
    ind = os.environ.get('MAZE_INPUT_DIR', '/input')
    outd = os.environ.get('MAZE_OUTPUT_DIR', '/output')
    os.makedirs(outd, exist_ok=True)
    for name in os.listdir(ind):
        if name.endswith('.in'):
            with open(os.path.join(ind, name), 'rb') as fh:
                res = solve(fh.read())
            with open(os.path.join(outd, name[:-3] + '.out'), 'wb') as fh:
                fh.write(res)


if __name__ == '__main__':
    main()
