"""
Random problem generator for the DRP Challenge.

A *problem* is a fixed (map, number of drones, start nodes, goal nodes).
Since the 4th edition (AAMAS 2027) the official evaluation uses a hidden,
fixed set of 30 problems that is NOT published before the end of the
competition.  Participants develop and test their policy on randomly
generated problems that follow exactly the same structure (same maps and
the same numbers of drones), so a policy has to generalise over start/goal
positions instead of memorising fixed routes.

Usage (participants):
    python -m problem.generator --seed 123 --out my_problems.json
    python calculate_cost.py --problems my_problems.json
or simply
    python calculate_cost.py --seed 123

Usage (organizers, keep the output file private):
    python -m problem.generator --seed <secret> --out /somewhere/private/eval_2027.json
"""
import argparse
import csv
import json
import os
import random

import networkx as nx

# (map name, number of drones, number of problems) -- 30 problems in total,
# identical to the structure of the public example set (problem/problems.py).
EVAL_SPEC = [
    ("map_3x3", 2, 3),
    ("map_3x3", 3, 4),
    ("map_3x3", 4, 3),
    ("map_aoba01", 4, 3),
    ("map_aoba01", 6, 4),
    ("map_aoba01", 8, 3),
    ("map_shibuya", 8, 3),
    ("map_shibuya", 10, 4),
    ("map_shibuya", 12, 3),
]

MAP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "drp_env", "map")


def load_graph(map_name):
    """Read drp_env/map/<map_name>/{node,edge}.csv into an undirected networkx graph."""
    map_dir = os.path.join(MAP_DIR, map_name)
    G = nx.Graph()
    with open(os.path.join(map_dir, "node.csv")) as f:
        rows = list(csv.reader(f))[1:]
    G.add_nodes_from(int(r[0]) for r in rows)
    with open(os.path.join(map_dir, "edge.csv")) as f:
        rows = list(csv.reader(f))[1:]
    G.add_edges_from((int(r[0]), int(r[1])) for r in rows)
    return G


def _sample_problem(G, drone_num, rng):
    """Draw distinct starts and distinct goals, no node used both as a start and a goal,
    and every start connected to its goal."""
    nodes = sorted(G.nodes())
    if 2 * drone_num > len(nodes):
        raise ValueError(f"{drone_num} drones need {2 * drone_num} distinct nodes, map has {len(nodes)}")
    for _ in range(10000):
        chosen = rng.sample(nodes, 2 * drone_num)
        start, goal = chosen[:drone_num], chosen[drone_num:]
        if all(nx.has_path(G, s, g) for s, g in zip(start, goal)):
            return start, goal
    raise RuntimeError("could not sample a connected problem")


def generate_problems(seed, spec=EVAL_SPEC):
    """Return a list of problem dicts (same format as problem/problems.py) for the given seed."""
    rng = random.Random(seed)
    graphs = {}
    instances = []
    pid = 1
    for map_name, drone_num, count in spec:
        if map_name not in graphs:
            graphs[map_name] = load_graph(map_name)
        for _ in range(count):
            start, goal = _sample_problem(graphs[map_name], drone_num, rng)
            instances.append({"id": pid, "map": map_name, "drone_num": drone_num,
                              "start": start, "goal": goal})
            pid += 1
    return instances


def save_problems(instances, path, seed=None):
    with open(path, "w") as f:
        json.dump({"seed": seed, "instances": instances}, f, indent=2)


def load_problems(path):
    with open(path) as f:
        data = json.load(f)
    return data["instances"] if isinstance(data, dict) else data


def validate_problems(instances):
    """Raise ValueError if a problem set is malformed (used for the hidden set as well)."""
    graphs = {}
    for ins in instances:
        n, s, g = ins["drone_num"], ins["start"], ins["goal"]
        if len(s) != n or len(g) != n:
            raise ValueError(f"problem {ins['id']}: start/goal length != drone_num")
        if len(set(s)) != n or len(set(g)) != n or set(s) & set(g):
            raise ValueError(f"problem {ins['id']}: starts/goals must be distinct and disjoint")
        if ins["map"] not in graphs:
            graphs[ins["map"]] = load_graph(ins["map"])
        G = graphs[ins["map"]]
        for a, b in zip(s, g):
            if a not in G or b not in G or not nx.has_path(G, a, b):
                raise ValueError(f"problem {ins['id']}: no path {a}->{b} on {ins['map']}")
    return True


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Generate a random DRP problem set.")
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True, help="output JSON file")
    args = ap.parse_args()
    ins = generate_problems(args.seed)
    validate_problems(ins)
    save_problems(ins, args.out, seed=args.seed)
    print(f"wrote {len(ins)} problems (seed={args.seed}) to {args.out}")
