<link href="assets\css\markdown.css"></link>

# Codes of [DRP Challenge](https://drp-challenge.com/#/overview)

> [!Note]
>
> ### News
>
> 2026.12.xx (4th edition, AAMAS 2027) The official evaluation now uses a **hidden** problem set; the 30 problems in `problem/problems.py` are examples only. Use `calculate_cost.py --seed N` to test on random start/goal positions. See [Evaluation](#evaluation).
>
> 2024.05.09 DRP Challenge at AAMAS2024 was successfully held. Thank you to all participants!
>
> 2024.04.25 We extended the Submission Deadline to April 28th, 23:59 AoE. We are looking forward to your submission!!
>
> 2024.03.22 [Some date](https://drp-challenge.com/#/guidelines#important-date) has been changed and [Frequently Asked Questions](assets/markdown/FAQ.md) page open.
>
> 2024.03.14 A reinforcement learning [example code](example/) has been provided.
>
> 2024.03.10 A brief illustration [video](https://youtu.be/GvozDxtEDTs) has been uploaded.

## Outline

- [Installation](#installation)
- [Development](#development)
- [Evaluation](#evaluation)
- [Technical report](#technical-report)
- [How to cite](#how-to-cite)
- [Appendix](#appendix)

## Click [here!](https://youtu.be/GvozDxtEDTs) for introduction video.

## Installation

This environment works in `python==3.11.4`.(For more details, please refer to [this Q&A](https://github.com/DrpChallenge/main/blob/main/assets/markdown/FAQ.md#installation) )
We recommend you create an exclusive environment like

```
conda create -n drpdev python=3.11.4
conda activate drpdev
```

before executing the following code.

```
git clone https://github.com/DrpChallenge/main.git
pip3 install -e ./main
pip3 install -r ./main/requirements.txt
```

Then it will show the following GUI if you run `policy_tester.py` (since the 4th edition the viewer shows the road network as city streets, each drone as a coloured quadcopter with its goal flag, and a side panel with per-drone status and step counts).

<img src="assets/img/drpexample.png" width="70%">

Success :tada::tada: Let's start to develop algorithms for DRP challenge!

<a id="development"></a>

## Development

<!-- #### ``policy/policy.py`` -->

In this competition, participants are expected to develop `policy/policy.py`, which is essentially a mapping from input(`observation`) to output (`joint action`) at each step.

- `observation (obs)`: The obs $s^i$ for each drone consists of two parts: `current location` and `goal position`. They are in soft-hot representation: the length of this vector $s^i=\left[s_1^i, \ldots, s_j^i, \ldots s_{|V|}^i, s_{|V|+1}^i, \ldots, s_{|V|+j}^i, \ldots s_{|V|*2}^i\right]$ equates to the double of number $|V|$ of the nodes on a map.

  - It marks a node $s_j^i$ with 1 if the drone occupies it, while the rest remain zero.
  - For drones located on the edges, vector values are defined by: $s_j^i=1-\frac{len\left(l o c^i-v_j^i\right)}{len\left(v_j, v_k\right)}, s_k^i=1-s_j^i$ when drone $i$ traverses edge $\left(v_j, v_k\right)$, and 0 otherwise. Here, $loc^i=\left(l^{x^i}, l^{y^i}\right)$ represents drone $i$ 's current coordinates and len(,) represents the distance. As drone i approaches node $v_j^i$, the value of $s_j^i$ increases.
  - Also, it has Field of View information, which marks a node $s_j^i$ in onehot with -1 if another drone occupies it.
  <p align="center">
   <img src="assets/img/obs.png" width="35%" >
    <img src="assets/img/framework.png" width="50%" >
  </p>

- `joint action`: At each step, drones can choose a node to move. Consequently, we represent the action set $A$ using the node set $V$. It will wait at the current node if a drone choose an non-adjacent nodes. The joint action includes all individual actions from all drones.
<!--
<p align="center">
 <img src="assets/img/policy.png" width="65%" >
</p>
-->

#### Step and Episode

Every time each drone takes action, increases step count.
In other words, every time the `step` function is excused, the number of steps increases by one.

The episode ends upon conflict, exceeding 100 steps, or all drones reaching goals and restarting with a new environment ( If not specified indications, only the positions of the start and goal change.).

#### Goal for Contribution

The goal for contribution in this competition is to minimize [cost](#cost) without collision happens.
You can test your developed (`policy/policy.py`) by loading it in `policy_tester.py`.

> [!NOTE]
> Since drp is a gym-standard environment, you can develop it as an usual gym-standard environment without relying on `policy_tester.py` we provided. There is an [example code](example/) by using [pfrl](https://github.com/pfnet/pfrl).

<a id="evaluation"></a>

## Evaluation

We use three maps for evaluations: `map_3x3`, `map_aoba01`, `map_shibuya`.

<p align="center">
  <img src="assets/img/map3_3.png" width="30%" >
  <img src="assets/img/map_aoba01.png" width="30%" >
  <img src="assets/img/map_shibuya.png" width="30%" >
</p>

Each map is evaluated with several numbers of drones and several start-goal pairs.
We call one pattern (fixed map, number of drones, and start-goal pair) a *problem*. The official evaluation consists of 30 problems with the following structure:

| map | number of drones | number of problems |
|---|---|---|
| `map_3x3` | 2 / 3 / 4 | 3 / 4 / 3 |
| `map_aoba01` | 4 / 6 / 8 | 3 / 4 / 3 |
| `map_shibuya` | 8 / 10 / 12 | 3 / 4 / 3 |

> [!IMPORTANT]
> **The start and goal nodes of the official 30 problems are not public.** They are fixed by the organizers, kept hidden during the competition, and released after the winners are announced so that the results can be reproduced. The 30 problems in `problem/problems.py` are *examples* with the same structure for local testing. Your policy therefore has to work for arbitrary start/goal positions on the three maps; hard-coding routes for the example problems will not help on the official evaluation.

To test your policy on freshly generated problems (same maps and numbers of drones, random start/goal):

```
python calculate_cost.py --seed 123          # random problem set from seed 123 (any integer)
python calculate_cost.py                     # a fresh random seed every run
python calculate_cost.py --examples          # the public example set in problem/problems.py
python -m problem.generator --seed 123 --out my_problems.json   # save a set, then
python calculate_cost.py --problems my_problems.json
```

<a id="cost"></a>

#### Cost for each problem 　

$$
cost_p = \frac{1}{10} \sum_{i=1}^{10} \sum_{j \in drones} cost_{ij}
$$

Where:
$i$ is the iteration number. For each problem, we take average of 10 iterations as the final result.
$drones$ is the set of drones at that problem.

$$
cost_{ij} = \begin{cases}
step_{ij} & \text{if drone $j$ reached its goal without collision at iteration $i$, $cost_{ij}$ is the steps costed until reaching its goal } \\
100 & \text{if collision happened or drone $j$ doesn't reach the goal } \\
\end{cases}
$$

There are three classic patterns to calculate costs as follows.

<p align="center">
<img src="assets/img/score_1.png" width="30%" >
<img src="assets/img/score_2.png" width="30%" >
<img src="assets/img/score_3.png" width="30%" >
</p>

#### Final cost of all problems

$$
Final~Cost = \sum_{p \in problems}cost_p
$$

where:
$cost_p$ is the cost of the problem $p$.

The final cost is the sum of the costs of the 30 problems. The objective is to **minimize** this final cost $Final~Cost$. The organizers compute it on the hidden problem set with `calculate_cost.py --problems <hidden set>`; the structure of the set is identical to `problem/problems.py`.

Once your `policy/policy.py` has been developed, run `calculate_cost.py` (see above), which outputs a json file (`your_team_name.json`) including the cost (named `final cost`) and the problem source (seed or file) it was computed on.

<a id ="appendix"></a>

## Technical report

Finalists submit a 2–4 page technical report describing their approach, written with the LaTeX template in [`report_template/`](report_template/). All participants are encouraged to write one: the reports are collected in a compiled competition report posted on arXiv, with every contributing author listed as a co-author. See [report_template/README.md](report_template/README.md) for the requirements.

## How to cite

If you use this environment in a paper, thesis or competition report, please cite the competition paper and the two papers that describe the environment (GitHub's **Cite this repository** button gives the same entries, from [`CITATION.cff`](CITATION.cff)):

```bibtex
@inproceedings{ding2026drpchallenge,
  author    = {Ding, Shiyao and Uwano, Fumito and Aoyama, Hideki and Lin, Donghui},
  title     = {Drone Routing Problems Challenge},
  booktitle = {Proceedings of the 25th International Conference on Autonomous Agents and Multiagent Systems ({AAMAS} 2026), Demonstration Track},
  address   = {Paphos, Cyprus},
  publisher = {IFAAMAS},
  pages     = {4080--4082},
  year      = {2026},
  doi       = {10.65109/HXAJ9978}
}

@inproceedings{ding2022combining,
  author    = {Ding, Shiyao and Aoyama, Hideki and Lin, Donghui},
  title     = {Combining Multiagent Reinforcement Learning and Search Method for Drone Delivery on a Non-grid Graph},
  booktitle = {Advances in Practical Applications of Agents, Multi-Agent Systems, and Complex Systems Simulation. The {PAAMS} Collection},
  series    = {Lecture Notes in Computer Science},
  volume    = {13616},
  pages     = {112--126},
  publisher = {Springer},
  year      = {2022},
  doi       = {10.1007/978-3-031-18192-4_10}
}

@inproceedings{ding2023marl4drp,
  author    = {Ding, Shiyao and Aoyama, Hideki and Lin, Donghui},
  title     = {{MARL4DRP}: Benchmarking Cooperative Multi-agent Reinforcement Learning Algorithms for Drone Routing Problems},
  booktitle = {{PRICAI} 2023: Trends in Artificial Intelligence},
  series    = {Lecture Notes in Computer Science},
  volume    = {14327},
  pages     = {459--465},
  publisher = {Springer},
  year      = {2023},
  doi       = {10.1007/978-981-99-7025-4_40}
}
```

## Appendix

Please refer to [this page](assets/markdown/appendix.md) to get more detailed information about the DRP environment.

## [FAQ](assets/markdown/FAQ.md)
