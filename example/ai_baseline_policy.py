"""
AI Baseline policy for the DRP Challenge (example; written with an AI coding assistant).
To submit it, copy this file to policy/policy.py in the repository.

Idea: shortest path on the road graph + simple reservation-based collision
avoidance.  Every step, each drone that is standing on a node plans a shortest
path to its goal that avoids nodes occupied or targeted by other drones; it
enters the first edge of that path only if nobody else is on that edge and
nobody else claims the next node this step, otherwise it waits.  Drones that
are already travelling on an edge simply continue (the environment allows no
other action there).  Priority goes to drones that have waited longest.  A drone that
has waited DEADLOCK_STEPS steps in a row (typically a head-on standoff, where
each drone's next node is the other's current node) sidesteps to the free
neighbour from which the remaining path is shortest, so the standoff breaks.

Environment facts used (see drp_env/drp_env.py and drp_env/EE_map.py):
  * a collision is any pair of drones closer than 5 units; drones that reached
    their goal stay there, so their goal node is blocked for everyone else
  * a drone on an edge can only choose its current target node
  * choosing its own node makes a drone wait

How policy() works, step by step (the same numbers appear in the code below):
  Step 1  Reset the memory when a new episode starts, read positions and goals.
  Step 2  Mark what is taken: nodes with a drone on them, nodes drones are
          flying to, and edges with a drone on them.
  Step 3  Drones with no real choice (on an edge, or already at the goal)
          get their forced action.  The rest are "movers".
  Step 4  Sort the movers: the one that has waited longest decides first.
  Step 5  Each mover, in that order: plan a shortest path around the taken
          nodes and take its first edge if that edge and node are free.
  Step 6  If it is still stuck after DEADLOCK_STEPS waits, sidestep to the
          best free neighbour instead.
  Step 7  Otherwise wait.  Every move is reserved at once, so the drones
          that decide later in this step avoid it.
"""
import networkx as nx

### submission information ####
TEAM_NAME = "your_team_name"
##############################

# Memory kept between calls of policy(): the weighted map graph (built once per
# map) and, for each drone, how many steps in a row it has been waiting.
_state = {"graph": None, "map": None, "wait": None, "n": 0}

DEADLOCK_STEPS = 3   # consecutive waits before a drone sidesteps


def _graph(env):
    """Weighted copy of the map graph (edge length = Euclidean distance)."""
    # Built only the first time, or when the map changes; afterwards reused.
    if _state["graph"] is None or _state["map"] != env.map_name:
        G = nx.Graph()
        G.add_nodes_from(env.G.nodes())
        for u, v in env.G.edges():
            (x1, y1), (x2, y2) = env.pos[u], env.pos[v]
            G.add_edge(u, v, weight=((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5)
        _state["graph"], _state["map"] = G, env.map_name
    return _state["graph"]


def policy(obs, env):
    """Called once per time step; returns one action (a node number) per drone."""
    # ---- Step 1: new episode? read the current situation ----
    n = env.agent_num
    if env.step_account == 0 or _state["wait"] is None or _state["n"] != n:
        _state["wait"], _state["n"] = [0] * n, n  # new episode
    G = _graph(env)
    wait = _state["wait"]
    pos = env.get_pos_list()      # per drone: on a node ("n") or on an edge ("e")
    goals = list(env.goal_array)  # goal node of each drone

    # ---- Step 2: mark the nodes and edges that are already taken ----
    actions = [None] * n
    occupied = set()        # nodes with a drone standing on them
    targeted = set()        # nodes some drone is currently moving towards
    busy_edges = set()      # edges (frozenset) with a drone on them
    for i, p in enumerate(pos):
        if p["type"] == "n":
            occupied.add(p["pos"])
        else:
            targeted.add(p["current_goal"])
            busy_edges.add(frozenset((p["current_start"], p["current_goal"])))

    # ---- Step 3: drones on an edge, or already at their goal, have a forced action ----
    movers = []
    for i, p in enumerate(pos):
        if p["type"] == "e":
            actions[i] = p["current_goal"]   # keep flying to the end of the edge
        elif p["pos"] == goals[i]:
            actions[i] = goals[i]            # arrived: stay at the goal
        else:
            movers.append(i)                 # standing on a node: must decide


    # ---- Step 4: priority order: longest waiting first, then lower index ----
    movers.sort(key=lambda i: (-wait[i], i))
    claimed = set()         # nodes reserved by movers earlier in this step
    vacating = set()        # nodes left by a sidestepping drone this step
    for i in movers:
        # ---- Step 5: shortest path that avoids the taken nodes ----
        here = pos[i]["pos"]
        blocked = (occupied | targeted | claimed) - {here}
        H = G.copy()
        H.remove_nodes_from(b for b in blocked if b != goals[i] and b in H)
        nxt = None
        path = None
        if goals[i] in H and nx.has_path(H, here, goals[i]):
            path = nx.shortest_path(H, here, goals[i], weight="weight")
            cand = path[1]                   # first node on the path
            if cand not in blocked and frozenset((here, cand)) not in busy_edges:
                nxt = cand                   # free: move there
        # ---- Step 6: stuck for too long -> sidestep ----
        if (nxt is None and wait[i] >= DEADLOCK_STEPS
                and not (path and path[1] in vacating)):
            # standoff: move to the best free neighbour instead of waiting
            # (unless the drone blocking us is already sidestepping, in which
            # case waiting one more step is enough and avoids a ping-pong)
            best = None
            for c in G.neighbors(here):
                if c in blocked or frozenset((here, c)) in busy_edges:
                    continue
                w = G[here][c]["weight"]
                if c == goals[i]:
                    rest = 0.0
                elif c in H and goals[i] in H and nx.has_path(H, c, goals[i]):
                    rest = nx.shortest_path_length(H, c, goals[i], weight="weight")
                else:
                    rest = 1e6          # dead end for now, last resort
                if best is None or (rest + w) < best[0]:
                    best = (rest + w, c)
            if best is not None:
                nxt = best[1]
                vacating.add(here)
        # ---- Step 7: wait, or move and reserve the node and edge ----
        if nxt is None:
            actions[i] = here          # wait (choosing your own node = wait)
            wait[i] += 1
        else:
            actions[i] = nxt
            claimed.add(nxt)
            busy_edges.add(frozenset((here, nxt)))
            wait[i] = 0
    return actions
