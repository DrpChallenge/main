"""
Visualizer for the DRP environment (used by MapMake.plot_map_dynamic / DrpEnv.render).

Draws the road network as city streets (nodes = intersections, edges = roads,
decorative building blocks in between), each drone as a coloured quadcopter
icon with its goal flag and heading arrow, and a side panel with the step
counter, per-drone status / step counts and the running cost.

The static layer (city, roads, intersections, panel skeleton) is drawn once per
figure; every frame only the drones, flags and panel texts are redrawn.
"""
import math
import random

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle

BLUE = "#1A6AB0"
PALETTE = ["#E4572E", "#17BEBB", "#76B041", "#F3A712", "#8E44AD", "#2E86DE",
           "#E84393", "#00B894", "#D35400", "#6C5CE7", "#A3CB38", "#C0392B"]
COLLISION_RADIUS = 5  # drp_env collision rule: two drones closer than 5 units collide


class DrpVisualizer:
    def __init__(self, fig, G, pos, map_name, time_limit=100):
        self.G, self.pos, self.map_name, self.time_limit = G, pos, map_name, time_limit
        self.fig = fig
        self.fig.clf()
        self.fig.set_size_inches(12.5, 7.4, forward=True)
        gs = self.fig.add_gridspec(1, 2, width_ratios=[2.6, 1], wspace=0.03, left=0.015, right=0.99, top=0.95, bottom=0.03)
        self.ax = self.fig.add_subplot(gs[0])
        self.panel = self.fig.add_subplot(gs[1])
        xs = [p[0] for p in pos.values()]
        ys = [p[1] for p in pos.values()]
        extent = max(max(xs) - min(xs), max(ys) - min(ys)) or 1.0
        self.u = 0.012 * extent          # one "unit" of icon size, scales with the map
        pad = 6 * self.u
        self.x0, self.x1 = min(xs) - pad, max(xs) + pad * 1.3
        self.y0, self.y1 = min(ys) - pad, max(ys) + pad * 1.3
        self.dynamic = []                # artists removed every frame
        self.rows = []                   # panel row widgets per drone
        self.n = 0
        self.arrival_step = {}
        self.arrival_wait = {}
        self.episode_seen = None
        self._draw_static_map()
        self._draw_panel_skeleton()

    # ------------------------------------------------------------------ static
    def _seg_dist(self, p, a, b):
        (px, py), (ax_, ay), (bx, by) = p, a, b
        dx, dy = bx - ax_, by - ay
        l2 = dx * dx + dy * dy
        t = max(0, min(1, ((px - ax_) * dx + (py - ay) * dy) / l2)) if l2 else 0
        return math.hypot(px - (ax_ + t * dx), py - (ay + t * dy))

    def _city(self):
        ax, u = self.ax, self.u
        rng = random.Random(self.map_name)
        ax.add_patch(Rectangle((self.x0, self.y0), self.x1 - self.x0, self.y1 - self.y0,
                               fc="#EEF1EA", ec="none", zorder=0))
        grid = 6 * u
        g = self.x0
        while g < self.x1:
            ax.plot([g, g], [self.y0, self.y1], color="#E2E6DE", lw=0.8, zorder=0.3)
            g += grid
        g = self.y0
        while g < self.y1:
            ax.plot([self.x0, self.x1], [g, g], color="#E2E6DE", lw=0.8, zorder=0.3)
            g += grid
        greys = ["#D9DCE1", "#CFD3DA", "#E3E6EA", "#D2D6DD"]
        edges = list(self.G.edges())
        placed = []
        for _ in range(900):
            w, h = rng.uniform(1.3, 2.9) * u, rng.uniform(1.2, 2.6) * u
            cx = rng.uniform(self.x0 + 1.5 * u, self.x1 - 1.5 * u)
            cy = rng.uniform(self.y0 + 1.5 * u, self.y1 - 1.5 * u)
            corners = [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2),
                       (cx - w / 2, cy + h / 2), (cx + w / 2, cy + h / 2), (cx, cy)]
            if any(self._seg_dist(c, self.pos[a], self.pos[b]) < 1.3 * u for c in corners for a, b in edges):
                continue
            if any(math.dist((cx, cy), p) < 2.3 * u for p in self.pos.values()):
                continue
            if any(abs(cx - px) < (w + pw) / 2 + 0.4 * u and abs(cy - py) < (h + ph) / 2 + 0.4 * u
                   for px, py, pw, ph in placed):
                continue
            placed.append((cx, cy, w, h))
            park = rng.random() < 0.12
            ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h,
                                        boxstyle=f"round,pad=0,rounding_size={0.17 * u}",
                                        fc="#CFE3C3" if park else rng.choice(greys),
                                        ec="#B5CFA6" if park else "#B9BFC8", lw=0.6, zorder=0.8))
            if not park and rng.random() < 0.5:
                ax.add_patch(Rectangle((cx - w * 0.3, cy - h * 0.3), w * 0.6, h * 0.6,
                                       fc="none", ec="#C3C8D0", lw=0.5, zorder=0.9))

    def _draw_static_map(self):
        ax, u = self.ax, self.u
        self._city()
        for a, b in self.G.edges():
            (x1, y1), (x2, y2) = self.pos[a], self.pos[b]
            ax.plot([x1, x2], [y1, y2], color="#9AA3B2", lw=9, solid_capstyle="round", zorder=1)
            ax.plot([x1, x2], [y1, y2], color="#C9D0DB", lw=7, solid_capstyle="round", zorder=1.2)
            ax.plot([x1, x2], [y1, y2], color="white", lw=1.0, ls=(0, (5, 5)), zorder=1.4)
            ax.text((x1 + x2) / 2, (y1 + y2) / 2, f"{math.dist(self.pos[a], self.pos[b]):.0f}",
                    fontsize=6, color="#6B7A90", ha="center", va="center", style="italic",
                    bbox=dict(boxstyle="round,pad=0.2", fc="#EEF1EA", ec="#C9D0DB", lw=0.5), zorder=3)
        for n, (x, y) in self.pos.items():
            ax.add_patch(Circle((x, y), 1.35 * u, fc="white", ec=BLUE, lw=1.6, zorder=4))
            ax.text(x, y, str(n), fontsize=8.5, ha="center", va="center", color=BLUE,
                    fontweight="bold", zorder=5)
        ax.set_xlim(self.x0, self.x1)
        ax.set_ylim(self.y0, self.y1)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_edgecolor("#C9D0DB")
        self.title = ax.set_title("", loc="left", fontsize=11, color="#2B3A55", fontweight="bold")
        ax.set_xlabel("flag = goal     dotted ring = collision radius (5)     arrow = heading     bold blue = intersection id     grey italic = road length",
                      fontsize=7, color="#6B7A90", loc="left")

    def _draw_panel_skeleton(self):
        p = self.panel
        p.axis("off")
        p.set_xlim(0, 100)
        p.set_ylim(0, 100)
        p.add_patch(FancyBboxPatch((2, 2), 96, 96, boxstyle="round,pad=0.5,rounding_size=2",
                                   fc="white", ec="#D5DCE8"))
        p.text(8, 93, "DRP Challenge", fontsize=12, fontweight="bold", color=BLUE)
        self.t_sub = p.text(8, 88.5, "", fontsize=9, color="#6B7A90")
        p.text(8, 81, "Step", fontsize=9, color="#6B7A90")
        self.t_step = p.text(92, 81, "", fontsize=11, ha="right", fontweight="bold", color="#2B3A55")
        p.add_patch(Rectangle((8, 77.5), 84, 1.8, fc="#E6EBF3", ec="none"))
        self.bar = p.add_patch(Rectangle((8, 77.5), 0, 1.8, fc=BLUE, ec="none"))
        p.text(8, 71, "Arrived", fontsize=9, color="#6B7A90")
        self.t_arrived = p.text(92, 71, "", fontsize=11, ha="right", fontweight="bold", color="#2B3A55")
        self.t_total_l = p.text(8, 0, "Total steps", fontsize=9, color="#6B7A90", visible=False)
        self.t_total = p.text(92, 0, "", fontsize=11, ha="right", fontweight="bold", color="#2B3A55")
        self.t_total_sub = p.text(8, 0, "", fontsize=8, color="#6B7A90")
        self.t_cost_l = p.text(8, 0, "Episode", fontsize=9, color="#6B7A90", visible=False)
        self.t_cost = p.text(92, 0, "", fontsize=11, ha="right", fontweight="bold", color="#2B3A55")
        self.sep = p.add_patch(Rectangle((8, 0), 84, 0.3, fc="#D5DCE8", ec="none", visible=False))

    # ------------------------------------------------------------------ drones
    def _drone(self, ax, x, y, c, label, size, zo=9, fs=7):
        s = 1.0 * size
        arts = []
        for ddx, ddy in [(-s, -s), (s, -s), (-s, s), (s, s)]:
            arts += ax.plot([x, x + ddx], [y, y + ddy], color=c, lw=1.8, zorder=zo, solid_capstyle="round")
            arts.append(ax.add_patch(Circle((x + ddx, y + ddy), 0.72 * size, fc=c, ec="white", lw=0.8, zorder=zo + 1)))
            arts.append(ax.add_patch(Circle((x + ddx, y + ddy), 0.2 * size, fc="white", zorder=zo + 2)))
        arts.append(ax.add_patch(FancyBboxPatch((x - 0.8 * size, y - 0.8 * size), 1.6 * size, 1.6 * size,
                                                boxstyle=f"round,pad=0,rounding_size={0.4 * size}",
                                                fc=c, ec="white", lw=1.2, zorder=zo + 3)))
        arts.append(ax.text(x, y, label, fontsize=fs, color="white", ha="center", va="center",
                            fontweight="bold", zorder=zo + 4))
        return arts

    def _build_rows(self, n):
        for r in self.rows:
            for a in r["arts"]:
                a.remove()
        self.rows = []
        self.n = n
        top, bottom = 67, 13
        row_h = (top - bottom) / max(n, 1)
        self.lines = 3 if row_h >= 11 else (2 if row_h >= 6.2 else 1)
        row_h = min(row_h, 14.5)
        fs = {3: 9, 2: 8, 1: 6.8}[self.lines]
        y = top
        for i in range(n):
            c = PALETTE[i % len(PALETTE)]
            arts = []
            arts.append(self.panel.add_patch(FancyBboxPatch((8, y - row_h + 0.8), 84, row_h - 0.8,
                                                            boxstyle="round,pad=0.3,rounding_size=1",
                                                            fc="#F7F9FC", ec="none")))
            ins = self.panel.inset_axes([0.07, (y - row_h + 0.6) / 100, 0.12, (row_h - 0.6) / 100])
            ins.set_aspect("equal")
            ins.axis("off")
            ins.set_xlim(-10, 10)
            ins.set_ylim(-10, 10)
            self._drone(ins, 0, 0, c, str(i + 1), size=6.5 if self.lines == 3 else 6.0, fs=8 if self.lines == 3 else 6.5)
            arts.append(ins)
            if self.lines == 3:
                ys = [y - 0.3 * row_h, y - 0.6 * row_h, y - 0.87 * row_h]
            elif self.lines == 2:
                ys = [y - 0.36 * row_h, y - 0.78 * row_h, None]
            else:
                ys = [y - 0.55 * row_h, None, None]
            t1 = self.panel.text(22, ys[0], "", fontsize=fs, color="#2B3A55", fontweight="bold", va="center")
            t2 = self.panel.text(22, ys[1] if ys[1] is not None else 0, "", fontsize=fs - 1, color="#6B7A90", va="center", visible=ys[1] is not None)
            t3 = self.panel.text(22, ys[2] if ys[2] is not None else 0, "", fontsize=fs - 1.5, color="#4C5A70", va="center", visible=ys[2] is not None)
            arts += [t1, t2, t3]
            self.rows.append({"arts": arts, "t": (t1, t2, t3), "c": c})
            y -= row_h
        yb = y - 1
        self.sep.set_y(yb + 2)
        self.sep.set_visible(True)
        self.t_total_l.set_position((8, yb - 2)); self.t_total_l.set_visible(True)
        self.t_total.set_position((92, yb - 2))
        self.t_total_sub.set_position((8, yb - 5.5))
        self.t_cost_l.set_position((8, yb - 9.5)); self.t_cost_l.set_visible(True)
        self.t_cost.set_position((92, yb - 9.5))

    # ------------------------------------------------------------------ frame
    def draw(self, obs, obs_old, goal_array, current_start, current_goal, wait_count,
             terminated, step, episode, delay, collided=False):
        n = len(obs)
        if n != self.n:
            self._build_rows(n)
        if episode != self.episode_seen:
            self.episode_seen = episode
            self.arrival_step = {}
            self.arrival_wait = {}
        for a in self.dynamic:
            a.remove()
        self.dynamic = []
        waited_list = []
        ax, u = self.ax, self.u
        for i in range(n):
            c = PALETTE[i % len(PALETTE)]
            x, y = float(obs[i][0]), float(obs[i][1])
            goal = int(goal_array[i])
            at_goal = [x, y] == list(self.pos[goal])
            if at_goal and i not in self.arrival_step:
                self.arrival_step[i] = step
                self.arrival_wait[i] = int(wait_count[i]) if wait_count is not None else 0
            gx, gy = self.pos[goal]
            # goal flag + ring
            self.dynamic.append(ax.add_patch(Circle((gx, gy), 1.7 * u, fc="none", ec=c, lw=2, ls="--", zorder=6)))
            self.dynamic += ax.plot([gx + 0.7 * u, gx + 0.7 * u], [gy + 0.7 * u, gy + 3.2 * u], color=c, lw=1.5, zorder=7)
            self.dynamic.append(ax.add_patch(Polygon([[gx + 0.7 * u, gy + 3.2 * u], [gx + 2.7 * u, gy + 2.5 * u],
                                                      [gx + 0.7 * u, gy + 1.8 * u]], fc=c, ec="none", zorder=7)))
            # collision ring + drone
            self.dynamic.append(ax.add_patch(Circle((x, y), COLLISION_RADIUS, fc=c, alpha=0.10, ec=c, lw=0.8, ls=":", zorder=8)))
            self.dynamic += self._drone(ax, x, y, c, str(i + 1), size=u)
            # heading arrow while on an edge
            cg = current_goal[i] if current_goal is not None else None
            if cg is not None and not at_goal:
                tx, ty = self.pos[int(cg)]
                dx, dy = tx - x, ty - y
                d = math.hypot(dx, dy)
                if d > 1e-6:
                    dx, dy = dx / d * 1.3 * u, dy / d * 1.3 * u
                    self.dynamic.append(ax.annotate("", xy=(x + dx * 2.1, y + dy * 2.1), xytext=(x + dx * 1.2, y + dy * 1.2),
                                                    arrowprops=dict(arrowstyle="-|>", color=c, lw=2), zorder=12))
            # panel row
            t1, t2, t3 = self.rows[i]["t"]
            waited = self.arrival_wait.get(i, int(wait_count[i]) if wait_count is not None else 0)
            steps_i = self.arrival_step.get(i, step)
            moved = max(steps_i - waited, 0)
            waited_list.append(waited)
            src = current_start[i] if current_start is not None else "?"
            if at_goal:
                head, status, col = f"at {goal}    goal {goal}", f"arrived at step {self.arrival_step[i]}", "#1E8449"
                short = f"at {goal}  goal {goal}  \u00b7 arrived@{self.arrival_step[i]}"
            elif cg is not None:
                head, status, col = f"{src} \u2192 {int(cg)}    goal {goal}", "moving", "#6B7A90"
                short = f"{src}\u2192{int(cg)}  goal {goal}  \u00b7 moving"
            else:
                moved_now = [x, y] != [float(obs_old[i][0]), float(obs_old[i][1])] if obs_old is not None else True
                head, status, col = f"at {src}    goal {goal}", ("moving" if moved_now else "waiting"), ("#6B7A90" if moved_now else "#C0392B")
                short = f"at {src}  goal {goal}  \u00b7 {status}"
            detail = f"steps {steps_i}   (moved {moved} \u00b7 waited {waited})"
            if self.lines == 3:
                t1.set_text(head); t2.set_text(status); t2.set_color(col); t3.set_text(detail)
            elif self.lines == 2:
                t1.set_text(f"{head}    \u00b7  {status}"); t1.set_color(col if col == "#C0392B" else "#2B3A55"); t2.set_text(detail)
            else:
                t1.set_text(f"{short}  \u00b7 {steps_i} ({moved}/{waited})")
                t1.set_color(col if col == "#C0392B" else "#2B3A55")
        arrived = sum(1 for i in range(n) if i in self.arrival_step)
        total = sum(self.arrival_step.get(i, step) for i in range(n))
        tot_w = int(sum(waited_list))
        self.t_sub.set_text(f"{self.map_name}   ·   {n} drones   ·   episode {episode}")
        self.t_step.set_text(f"{step} / {self.time_limit}")
        self.bar.set_width(84 * min(step / max(self.time_limit, 1), 1.0))
        self.t_arrived.set_text(f"{arrived} / {n}")
        self.t_total.set_text(str(total))
        self.t_total_sub.set_text(f"moved {max(total - tot_w, 0)} · waited {tot_w}")
        if collided:
            ep = "collision"
        elif arrived == n:
            ep = "all arrived"
        elif step >= self.time_limit:
            ep = "time up"
        else:
            ep = "running"
        self.t_cost.set_text(ep)
        self.title.set_text(f"DRP Challenge — {self.map_name}")
        plt.pause(delay)
