import argparse
import gym
import time
import json
from datetime import datetime

import policy.policy as submitted
import problem.problems as problems
from problem.generator import generate_problems, load_problems, validate_problems

### Parameters
TEST_EPI_NUM = 10
###############


def calculate_cost(instances, policy, source="unknown", test_epi_num=TEST_EPI_NUM):
    """
    Once your policy has been developed,
    you can run this file without any edition.

    It outputs the following 6 criteria for each problem in a json file
    1. runtime: mean of the runtime per each episode
    2. distance: mean of total moving distance of every drones
    3. time_step: mean of the termination time step of each episode
    4. goal_rate: goal rate
    5. goal_count: number of steps which 'all' drones reach their goals
    6. subtotal_cost: the average of the cost at the same pattern

    However, we only take "final cost"(,which is the sum of subtotal_cost) as the final evaluation index.

    """
    cost = []
    for instance in instances:
        map_name = instance["map"]
        drone_num = instance["drone_num"]
        start_arr = instance["start"]
        goal_arr = instance["goal"]

        # make environment
        env = gym.make(
            "drp_env:drp-" + str(drone_num) + "agent_" + map_name + "-v2",
            state_repre_flag="onehot_fov",
            goal_array=goal_arr,
            start_ori_array=start_arr,
        )

        # recore runtime of each episode
        time_record = []
        goal_rate_list = []
        subtotal_cost_same_environment = []
        # run environment with submitted policy
        for epi in range(test_epi_num):
            start_time = time.time()
            n_obs = env.reset()
            goal_checker = False
            goal_step = [None] * drone_num
            while not goal_checker:
                actions = policy(n_obs, env)
                n_obs, reward, done, info = env.step(actions)
                goal_checker = all(done)
                for i in range(drone_num):
                    if reward[i] == 100:  # goal
                        goal_step[i] = info["step"]
                    elif reward[i] == -50:  # collision
                        if goal_step[i] == None:
                            goal_step[i] = 100
            for i in range(drone_num):
                if goal_step[i] == None:
                    goal_step[i] = 100
            pos = env.get_pos_list()
            goal_drone = 0
            for i in range(len(pos)):
                if (
                    pos[i]["type"] == "n" and pos[i]["pos"] == goal_arr[i]
                ):  # if drone goal
                    goal_drone += 1  # max(goal_drone)=drone_num
            goalrate = goal_drone / drone_num
            end_time = time.time()
            time_record.append(end_time - start_time)
            goal_rate_list.append(goalrate)
            subtotal_cost_same_environment.append(sum(goal_step))

        # calculate score from logs in environment
        score = {"instance_id": instance["id"]}

        mean_runtime = 0.0
        sum_runtime = 0.0

        mean_distance = 0.0
        sum_distance = 0.0

        mean_timestep = 0.0
        sum_timestep = 0.0

        goalrate = 0.0
        # goalcount = 0

        for epi in range(test_epi_num):
            log = env.get_log(epi + 1)
            sum_runtime += time_record[epi]
            sum_distance += sum(log["distance_from_start"])
            sum_timestep += log["termination_time"]
            # if log["result"] == "goal": # if goal_count  + 1 if "all" drone goal
            #     goalcount += 1
        mean_runtime = sum_runtime / test_epi_num
        mean_distance = sum_distance / test_epi_num
        mean_timestep = sum_timestep / test_epi_num
        goalrate = sum(goal_rate_list) / test_epi_num
        mean_goal_step = sum(subtotal_cost_same_environment) / test_epi_num
        score["runtime"] = mean_runtime
        score["distance"] = mean_distance
        score["time_step"] = mean_timestep
        score["goal_rate"] = goalrate
        score["goal_count"] = goal_rate_list.count(1.0)
        score["subtotal_cost"] = mean_goal_step
        cost.append(score)
        # delete env
        del env
    subtotal_costs = [score["subtotal_cost"] for score in cost]
    final_cost = sum(subtotal_costs)
    score_dict = {
        "Author": submitted.TEAM_NAME,
        "Scored time": str(datetime.now().strftime("%Y-%m-%d-%H-%M-%S")),
        "Problem source": source,
        "Episodes per problem": test_epi_num,
        "Score": cost,
        "final cost": final_cost,
    }

    json_filename = submitted.TEAM_NAME + ".json"
    with open(json_filename, "w") as f:
        json.dump(score_dict, f, indent=4)
    return cost, final_cost


def _parse_args():
    ap = argparse.ArgumentParser(
        description="Evaluate policy/policy.py on a set of 30 DRP problems and write <TEAM_NAME>.json."
    )
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--seed", type=int, default=None,
                     help="generate a random problem set from this seed (default: a fresh random seed)")
    src.add_argument("--problems", type=str, default=None,
                     help="JSON problem set written by problem/generator.py (organizers: the hidden evaluation set)")
    src.add_argument("--examples", action="store_true",
                     help="use the public example set in problem/problems.py")
    ap.add_argument("--episodes", type=int, default=TEST_EPI_NUM,
                    help=f"episodes per problem (default {TEST_EPI_NUM}; the official evaluation uses {TEST_EPI_NUM})")
    return ap.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    if args.problems:
        instances = load_problems(args.problems)
        source = f"file:{args.problems}"
    elif args.examples:
        instances = problems.instances
        source = "examples:problem/problems.py"
    else:
        seed = args.seed if args.seed is not None else int(time.time()) % 1000000
        instances = generate_problems(seed)
        source = f"random:seed={seed}"
    validate_problems(instances)
    print(f"Evaluating {len(instances)} problems ({source}), {args.episodes} episodes each")
    cost, final_score = calculate_cost(instances, submitted.policy, source=source, test_epi_num=args.episodes)
    print(f"final cost: {final_score}")
