"""Tests for main.py: runs it as a subprocess on temporary /input-style directories."""
import os, random, subprocess, sys, tempfile, unittest
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))


def oracle(rows):
    R, C = len(rows), len(rows[0]); cells = [(r, c) for r in range(R) for c in range(C)]
    s = next(p for p in cells if rows[p[0]][p[1]] == 'S'); e = next(p for p in cells if rows[p[0]][p[1]] == 'E')
    dist = {s: 0}; q = deque([s])
    while q:
        r, c = q.popleft()
        for p in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= p[0] < R and 0 <= p[1] < C and rows[p[0]][p[1]] != '#' and p not in dist:
                dist[p] = dist[(r, c)] + 1; q.append(p)
    return dist.get(e, -1)


def batch(mazes, nl='\n'):
    txt = '%d\n' % len(mazes) + ''.join('%d %d\n' % (len(m), len(m[0])) + '\n'.join(m) + '\n' for m in mazes)
    return txt.replace('\n', nl).encode()


def run_main(data, name='t1'):
    with tempfile.TemporaryDirectory() as ind, tempfile.TemporaryDirectory() as outd:
        with open(os.path.join(ind, name + '.in'), 'wb') as fh:
            fh.write(data)
        env = dict(os.environ, MAZE_INPUT_DIR=ind, MAZE_OUTPUT_DIR=outd)
        subprocess.run([sys.executable, os.path.join(HERE, 'main.py')], env=env, check=True,
                       stdin=subprocess.DEVNULL, timeout=60)
        with open(os.path.join(outd, name + '.out'), 'rb') as fh:
            return [int(x) for x in fh.read().split()]


def rand_maze(rng, R, C, p):
    g = [['#' if rng.random() < p else '.' for _ in range(C)] for _ in range(R)]
    cells = rng.sample([(r, c) for r in range(R) for c in range(C)], 2)
    g[cells[0][0]][cells[0][1]] = 'S'; g[cells[1][0]][cells[1][1]] = 'E'
    return [''.join(r) for r in g]


def serpentine(R, C):
    g = [['.'] * C for _ in range(R)]
    for r in range(1, R - 1, 2):
        g[r] = ['#'] * C; g[r][C - 1 if r % 4 == 1 else 0] = '.'
    g[0][0] = 'S'; g[R - 1][C - 1] = 'E'
    return [''.join(r) for r in g]


class TestEntry(unittest.TestCase):
    def test_brief_examples(self):
        mazes = [['S.#..', '..#..', '.#..E', '.....'], ['S#E', '###', '...']]
        self.assertEqual(run_main(batch(mazes)), [8, -1])

    def test_edges(self):
        mazes = [['SE', '..'], ['S.', '.E'], ['S#', '#E'], ['S' + '.' * 118 + 'E', '.' * 120],
                 ['S.'] + ['..'] * 118 + ['.E'], ['S' + '#' * 119, '#' * 119 + 'E'],
                 ['#S#', '.E#', '###'], ['E.', 'S.']]
        self.assertEqual(run_main(batch(mazes)), [1, 2, -1, 119, 120, -1, 1, 1])


    def test_corridors_and_pockets(self):
        rng = random.Random(5); mazes = [serpentine(101, 120), serpentine(120, 7), serpentine(9, 2)]
        pocket = [list(r) for r in rand_maze(rng, 60, 60, 0.03)]
        for r in range(9, 14):
            for c in range(9, 14):
                pocket[r][c] = '#' if r in (9, 13) or c in (9, 13) else '.'
        pocket = [''.join(r).replace('S', '.').replace('E', '.') for r in pocket]
        pocket[11] = pocket[11][:11] + 'S' + pocket[11][12:]; pocket[50] = 'E' + pocket[50][1:]
        mazes.append(pocket)
        self.assertEqual(run_main(batch(mazes)), [oracle(m) for m in mazes])


    def test_random_vs_oracle(self):
        rng = random.Random(11)
        for _ in range(4):
            mazes = [rand_maze(rng, rng.randint(2, 40), rng.randint(2, 40), rng.choice([0.1, 0.3, 0.4, 0.5]))
                     for _ in range(64)]
            self.assertEqual(run_main(batch(mazes)), [oracle(m) for m in mazes])

    def test_crlf_input(self):
        mazes = [['S.#..', '..#..', '.#..E', '.....'], ['S#E', '###', '...']]
        self.assertEqual(run_main(batch(mazes, '\r\n')), [8, -1])


if __name__ == '__main__':
    unittest.main()
