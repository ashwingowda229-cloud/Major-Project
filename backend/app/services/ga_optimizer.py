"""
Machine Learning-Based Traffic Flow Optimization in Smart Cities
Module 9: Genetic Algorithm-Based Adaptive Traffic Signal Optimization
Optimizes 4-phase traffic signal green splits using an authentic Genetic Algorithm
evaluating Webster's traffic delay formula, queue lengths, and throughput.
"""

import copy
import random
import numpy as np
from typing import List, Dict, Any, Tuple


class TrafficSignalGA:
    """
    Genetic Algorithm for 4-Phase Isolated Traffic Signal Timing Optimization.
    Chromosome: [g1, g2, g3, g4] in seconds.
    - Phase 1: North-South Through
    - Phase 2: North-South Left Turn
    - Phase 3: East-West Through
    - Phase 4: East-West Left Turn
    """

    def __init__(
        self,
        cycle_length: int = 120,
        yellow_time: int = 3,
        all_red_time: int = 1,
        min_green: int = 10,
        max_green: int = 60,
        population_size: int = 50,
        generations: int = 40,
        crossover_rate: float = 0.85,
        mutation_rate: float = 0.20,
        tournament_size: int = 3,
        elitism_count: int = 3,
        saturation_flow_rate: int = 1800,  # vehicles / hour / lane
    ):
        self.cycle_length = cycle_length
        self.yellow_time = yellow_time
        self.all_red_time = all_red_time
        self.min_green = min_green
        self.max_green = max_green
        self.population_size = population_size
        self.generations = generations
        self.crossover_rate = crossover_rate
        self.mutation_rate = mutation_rate
        self.tournament_size = tournament_size
        self.elitism_count = elitism_count
        self.saturation_flow_rate = saturation_flow_rate

        # Total clearance lost time: 4 phases * (yellow + all-red)
        self.lost_time = 4 * (self.yellow_time + self.all_red_time)
        self.green_budget = self.cycle_length - self.lost_time

        # Validate feasibility
        if self.green_budget < 4 * self.min_green:
            raise ValueError(
                f"Cycle length {cycle_length}s too short for 4 phases with min_green={min_green}s"
            )

    def _repair_chromosome(self, chrom: List[int]) -> List[int]:
        """
        Enforces boundary constraints and guarantees that sum(chrom) == green_budget.
        """
        chrom = [int(np.clip(g, self.min_green, self.max_green)) for g in chrom]
        diff = self.green_budget - sum(chrom)

        # Iteratively distribute surplus or deficit
        max_iters = 100
        iteration = 0
        while diff != 0 and iteration < max_iters:
            iteration += 1
            idx = random.randint(0, 3)
            if diff > 0 and chrom[idx] < self.max_green:
                chrom[idx] += 1
                diff -= 1
            elif diff < 0 and chrom[idx] > self.min_green:
                chrom[idx] -= 1
                diff += 1

        return chrom

    def _create_random_chromosome(self) -> List[int]:
        """Initializes a random valid chromosome satisfying all constraints."""
        # Dirichlet / simplex random sampling
        raw_weights = np.random.dirichlet(np.ones(4))
        raw_greens = (raw_weights * self.green_budget).astype(int)
        return self._repair_chromosome(raw_greens.tolist())

    def evaluate_fitness(
        self,
        chromosome: List[int],
        demands_vph: List[float],
    ) -> Tuple[float, Dict[str, float]]:
        """
        Calculates fitness using Webster's two-term delay equation and queue accumulation.
        demands_vph: [q1, q2, q3, q4] in vehicles / hour for each phase.
        Returns: (fitness_score, detailed_metrics)
        """
        C = float(self.cycle_length)
        S = float(self.saturation_flow_rate)

        total_delay_per_veh = 0.0
        total_queue_vehicles = 0.0
        phase_delays = []
        phase_queues = []

        for i in range(4):
            g = float(chromosome[i])
            q = max(demands_vph[i], 1.0)  # avoid zero division
            lambda_i = g / C
            capacity_i = S * lambda_i
            x_i = q / capacity_i  # degree of saturation

            # Webster's delay model
            if x_i < 0.95:
                d1 = (C * (1.0 - lambda_i) ** 2) / (2.0 * (1.0 - lambda_i * x_i))
                d2 = (x_i ** 2) / (2.0 * (q / 3600.0) * (1.0 - x_i))
                delay_i = d1 + d2
            else:
                # Oversaturated overflow formulation (Akcelik / HCM model)
                d1 = (C * (1.0 - lambda_i) ** 2) / 2.0
                T_analysis = 0.25  # 15 minutes
                overflow = 900.0 * T_analysis * (
                    (x_i - 1.0) + np.sqrt((x_i - 1.0) ** 2 + (8.0 * 0.5 * x_i) / (capacity_i * T_analysis))
                )
                delay_i = d1 + overflow

            delay_i = max(5.0, min(delay_i, 200.0))  # bounded

            # Average queue in vehicles at red onset
            queue_i = (q / 3600.0) * (C - g) * max(1.0, x_i)

            phase_delays.append(round(delay_i, 2))
            phase_queues.append(round(queue_i, 2))
            total_delay_per_veh += delay_i * (q / sum(demands_vph))
            total_queue_vehicles += queue_i

        # Performance index: lower is better
        # Weighted combination of delay and queue length
        performance_index = 0.70 * total_delay_per_veh + 0.30 * total_queue_vehicles

        # Fitness: higher is better (strictly positive)
        fitness = 1000.0 / (1.0 + performance_index)

        metrics = {
            "avg_delay_sec": round(float(total_delay_per_veh), 2),
            "avg_queue_veh": round(float(total_queue_vehicles), 2),
            "phase_delays": phase_delays,
            "phase_queues": phase_queues,
            "performance_index": round(float(performance_index), 2),
        }
        return fitness, metrics

    def optimize(
        self,
        demands_vph: List[float] = None,
        baseline_splits: List[int] = None,
    ) -> Dict[str, Any]:
        """
        Executes the Genetic Algorithm loop.
        Tracks fitness progression over all generations.
        """
        if demands_vph is None:
            # Typical peak-hour urban demand: North-South arterial heavy, East-West minor
            demands_vph = [750.0, 240.0, 480.0, 180.0]

        if baseline_splits is None:
            # Baseline: equal green splits across all 4 phases
            equal_g = self.green_budget // 4
            baseline_splits = self._repair_chromosome([equal_g] * 4)

        # Evaluate baseline
        baseline_fitness, baseline_metrics = self.evaluate_fitness(baseline_splits, demands_vph)

        # 1. Initialize Population
        population = [self._create_random_chromosome() for _ in range(self.population_size)]
        # Seed one baseline individual
        population[0] = copy.deepcopy(baseline_splits)

        history_fitness = []
        best_overall_chrom = None
        best_overall_fitness = -1.0
        best_overall_metrics = None

        for gen in range(self.generations):
            # Evaluate all
            scores = []
            metrics_list = []
            for ind in population:
                fit, met = self.evaluate_fitness(ind, demands_vph)
                scores.append(fit)
                metrics_list.append(met)

            # Find generation best
            best_idx = int(np.argmax(scores))
            gen_best_fitness = scores[best_idx]
            gen_avg_fitness = float(np.mean(scores))

            if gen_best_fitness > best_overall_fitness:
                best_overall_fitness = gen_best_fitness
                best_overall_chrom = copy.deepcopy(population[best_idx])
                best_overall_metrics = metrics_list[best_idx]

            history_fitness.append({
                "generation": gen + 1,
                "best_fitness": round(gen_best_fitness, 4),
                "avg_fitness": round(gen_avg_fitness, 4),
                "best_delay_sec": metrics_list[best_idx]["avg_delay_sec"],
            })

            # Elitism: retain top N individuals
            sorted_indices = np.argsort(scores)[::-1]
            new_population = [copy.deepcopy(population[idx]) for idx in sorted_indices[: self.elitism_count]]

            # Breed remaining
            while len(new_population) < self.population_size:
                # Tournament Selection
                p1 = self._tournament_select(population, scores)
                p2 = self._tournament_select(population, scores)

                # Crossover
                if random.random() < self.crossover_rate:
                    c1, c2 = self._crossover(p1, p2)
                else:
                    c1, c2 = copy.deepcopy(p1), copy.deepcopy(p2)

                # Mutation
                c1 = self._mutate(c1)
                c2 = self._mutate(c2)

                new_population.append(self._repair_chromosome(c1))
                if len(new_population) < self.population_size:
                    new_population.append(self._repair_chromosome(c2))

            population = new_population

        # Calculate improvement percentage
        base_delay = baseline_metrics["avg_delay_sec"]
        opt_delay = best_overall_metrics["avg_delay_sec"]
        delay_reduction_pct = 0.0
        if base_delay > 0:
            delay_reduction_pct = round(((base_delay - opt_delay) / base_delay) * 100.0, 2)

        base_queue = baseline_metrics["avg_queue_veh"]
        opt_queue = best_overall_metrics["avg_queue_veh"]
        queue_reduction_pct = 0.0
        if base_queue > 0:
            queue_reduction_pct = round(((base_queue - opt_queue) / base_queue) * 100.0, 2)

        phase_names = [
            "Phase 1: North-South Through",
            "Phase 2: North-South Left Turn",
            "Phase 3: East-West Through",
            "Phase 4: East-West Left Turn",
        ]

        phase_comparison = []
        for i in range(4):
            phase_comparison.append({
                "phase_index": i + 1,
                "phase_name": phase_names[i],
                "demand_vph": demands_vph[i],
                "baseline_green_sec": baseline_splits[i],
                "optimized_green_sec": best_overall_chrom[i],
                "baseline_delay_sec": baseline_metrics["phase_delays"][i],
                "optimized_delay_sec": best_overall_metrics["phase_delays"][i],
            })

        return {
            "parameters": {
                "cycle_length_sec": self.cycle_length,
                "lost_time_sec": self.lost_time,
                "green_budget_sec": self.green_budget,
                "generations": self.generations,
                "population_size": self.population_size,
                "mutation_rate": self.mutation_rate,
                "crossover_rate": self.crossover_rate,
            },
            "baseline": {
                "splits": baseline_splits,
                "fitness": round(baseline_fitness, 4),
                "metrics": baseline_metrics,
            },
            "optimized": {
                "splits": best_overall_chrom,
                "fitness": round(best_overall_fitness, 4),
                "metrics": best_overall_metrics,
            },
            "improvements": {
                "delay_reduction_percent": delay_reduction_pct,
                "queue_reduction_percent": queue_reduction_pct,
            },
            "phase_comparison": phase_comparison,
            "convergence_history": history_fitness,
        }

    def _tournament_select(self, population: List[List[int]], scores: List[float]) -> List[int]:
        """Picks the individual with the highest fitness among random tournament participants."""
        candidates = random.sample(range(len(population)), self.tournament_size)
        best_cand = max(candidates, key=lambda idx: scores[idx])
        return population[best_cand]

    def _crossover(self, p1: List[int], p2: List[int]) -> Tuple[List[int], List[int]]:
        """Arithmetic blend crossover preserving chromosome dimension."""
        alpha = random.uniform(0.2, 0.8)
        c1 = [int(alpha * a + (1 - alpha) * b) for a, b in zip(p1, p2)]
        c2 = [int((1 - alpha) * a + alpha * b) for a, b in zip(p1, p2)]
        return self._repair_chromosome(c1), self._repair_chromosome(c2)

    def _mutate(self, chrom: List[int]) -> List[int]:
        """Perturbs green splits while conserving total green budget."""
        if random.random() < self.mutation_rate:
            idx1, idx2 = random.sample(range(4), 2)
            delta = random.randint(1, 4)
            chrom[idx1] += delta
            chrom[idx2] -= delta
        return self._repair_chromosome(chrom)


if __name__ == "__main__":
    ga = TrafficSignalGA()
    res = ga.optimize()
    print("Baseline Splits:", res["baseline"]["splits"], "Delay:", res["baseline"]["metrics"]["avg_delay_sec"])
    print("Optimized Splits:", res["optimized"]["splits"], "Delay:", res["optimized"]["metrics"]["avg_delay_sec"])
    print("Delay Improvement:", res["improvements"]["delay_reduction_percent"], "%")
