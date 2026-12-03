
import argparse
import csv
import json
import math
import random
import sys

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

from world.environment import Environment

from simulation.engine import SimulationEngine
from simulation.advanced_engine import AdvancedSimulationEngine
from simulation.protector_engine import ProtectorSimulationEngine


SCENARIOS = (
    "standard_escape",
    "enemy_ambush",
    "injured_escape",
    "energy_crisis",
    "high_pressure",
    "guardian_challenge"
)


class FixedEscapeEngine(SimulationEngine):

    def choose_destination(self, agent):
        if (
            agent is self.john
            and not self.player_controlled
        ):
            if not getattr(
                self,
                "fixed_escape_logged",
                False
            ):
                self.fixed_escape_logged = True

                self.log_decision(
                    agent,
                    "FIXED_ESCAPE",
                    "Baseline: direct route to safe zone",
                    self.get_safe_zone_destination()
                )

            self.john_path_mode = "fast"
            agent.set_state("escaping")

            return self.get_safe_zone_destination()

        return super().choose_destination(agent)


VARIANTS = {
    "fixed": FixedEscapeEngine,
    "utility": SimulationEngine,
    "hunter": AdvancedSimulationEngine,
    "full": ProtectorSimulationEngine
}


TRIAL_FIELDS = [
    "trial",
    "variant",
    "scenario",
    "seed",
    "outcome",
    "success",
    "escaped",
    "resistance_victory",
    "timeout",
    "elapsed_seconds",
    "john_health",
    "john_energy",
    "t800_health",
    "t1000_health",
    "energy_orbs_collected",
    "total_log_records",
    "john_plan_changes",
    "t1000_strategy_changes",
    "t800_strategy_changes",
    "intercepted_attacks",
    "error"
]


SUMMARY_FIELDS = [
    "scenario",
    "variant",
    "trials",
    "valid_trials",
    "errors",
    "successes",
    "escape_count",
    "resistance_victories",
    "timeouts",
    "success_rate_percent",
    "escape_rate_percent",
    "mean_elapsed_seconds",
    "mean_success_time_seconds",
    "mean_escape_time_seconds",
    "mean_john_health",
    "mean_orbs_collected",
    "mean_john_plan_changes",
    "mean_t1000_strategy_changes",
    "mean_t800_strategy_changes",
    "total_bodyguard_interceptions"
]


PAIR_FIELDS = [
    "trial",
    "scenario",
    "seed",
    "variant",
    "fixed_success",
    "variant_success",
    "success_difference",
    "fixed_elapsed_seconds",
    "variant_elapsed_seconds",
    "fixed_john_health",
    "variant_john_health"
]


def save_csv(path, fieldnames, records):
    with path.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
            extrasaction="ignore"
        )

        writer.writeheader()
        writer.writerows(records)


def average(records, field):
    values = [
        float(row[field])
        for row in records
        if row.get(field) not in (None, "")
    ]

    return (
        round(mean(values), 3)
        if values
        else ""
    )


def summarise(records, scenario, variant):
    valid = [
        row
        for row in records
        if row["outcome"] != "ERROR"
    ]

    wins = [
        row
        for row in valid
        if row["success"] == 1
    ]

    escapes = [
        row
        for row in valid
        if row["escaped"] == 1
    ]

    size = len(valid)

    return {
        "scenario": scenario,
        "variant": variant,
        "trials": len(records),
        "valid_trials": size,
        "errors": len(records) - size,
        "successes": len(wins),
        "escape_count": len(escapes),

        "resistance_victories": sum(
            row["resistance_victory"]
            for row in valid
        ),

        "timeouts": sum(
            row["timeout"]
            for row in valid
        ),

        "success_rate_percent": (
            round(100 * len(wins) / size, 2)
            if size
            else ""
        ),

        "escape_rate_percent": (
            round(100 * len(escapes) / size, 2)
            if size
            else ""
        ),

        "mean_elapsed_seconds": average(
            valid,
            "elapsed_seconds"
        ),

        "mean_success_time_seconds": average(
            wins,
            "elapsed_seconds"
        ),

        "mean_escape_time_seconds": average(
            escapes,
            "elapsed_seconds"
        ),

        "mean_john_health": average(
            valid,
            "john_health"
        ),

        "mean_orbs_collected": average(
            valid,
            "energy_orbs_collected"
        ),

        "mean_john_plan_changes": average(
            valid,
            "john_plan_changes"
        ),

        "mean_t1000_strategy_changes": average(
            valid,
            "t1000_strategy_changes"
        ),

        "mean_t800_strategy_changes": average(
            valid,
            "t800_strategy_changes"
        ),

        "total_bodyguard_interceptions": sum(
            row["intercepted_attacks"]
            for row in valid
        )
    }


def run_trial(
    number,
    variant,
    scenario,
    seed,
    max_seconds,
    decisions_dir
):
    random.seed(seed)

    engine = VARIANTS[variant](
        Environment()
    )

    engine.load_specific_scenario(
        scenario,
        seed
    )

    engine.set_speed(1.0)

    engine.ai_logger.session_id = (
        f"trial{number:04d}_"
        f"{variant}_{scenario}_seed{seed}"
    )

    engine.export_ai_logs = (
        lambda folder="experiment_results":
        engine.ai_logger.export_csv(
            str(decisions_dir)
        )
    )

    engine.start()

    step = 0.1

    maximum_steps = math.ceil(
        max_seconds / step
    )

    for _ in range(maximum_steps):
        if engine.finished:
            break

        engine.update(step)

    if not engine.finished:
        engine.export_ai_logs()

    result = engine.result or "TIMEOUT"

    escaped = (
        result == "John Reached Safe Zone"
    )

    resistance = (
        result == "Resistance Victory"
    )

    success = (
        (escaped or resistance)
        and engine.john.alive
    )

    timed_out = not engine.finished

    stats = engine.get_statistics()

    john_ai = stats.get(
        "john_utility",
        {}
    )

    hunter_ai = stats.get(
        "t1000_intelligence",
        {}
    )

    protector_ai = stats.get(
        "t800_intelligence",
        {}
    )

    decisions = engine.ai_logger.decisions

    counts = Counter(
        (
            record["agent"],
            record["decision"]
        )
        for record in decisions
    )

    record = {
        "trial": number,
        "variant": variant,
        "scenario": scenario,
        "seed": seed,
        "outcome": result,
        "success": int(success),
        "escaped": int(escaped),
        "resistance_victory": int(resistance),
        "timeout": int(timed_out),

        "elapsed_seconds": round(
            engine.simulation_time,
            3
        ),

        "john_health": round(
            engine.john.health,
            2
        ),

        "john_energy": round(
            engine.john.energy,
            2
        ),

        "t800_health": round(
            engine.t800.health,
            2
        ),

        "t1000_health": round(
            engine.t1000.health,
            2
        ),

        "energy_orbs_collected": (
            engine.energy_orbs.total_collected
        ),

        "total_log_records": len(
            decisions
        ),

        "john_plan_changes": john_ai.get(
            "plan_changes",
            0
        ),

        "t1000_strategy_changes": hunter_ai.get(
            "strategy_changes",
            0
        ),

        "t800_strategy_changes": protector_ai.get(
            "strategy_changes",
            0
        ),

        "intercepted_attacks": protector_ai.get(
            "intercepted_attacks",
            0
        ),

        "error": ""
    }

    return record, counts


def make_comparisons(rows):
    fixed = {
        row["trial"]: row
        for row in rows
        if (
            row["variant"] == "fixed"
            and row["outcome"] != "ERROR"
        )
    }

    output = []

    for row in rows:
        if (
            row["variant"] == "fixed"
            or row["outcome"] == "ERROR"
        ):
            continue

        baseline = fixed.get(
            row["trial"]
        )

        if baseline is None:
            continue

        output.append({
            "trial": row["trial"],
            "scenario": row["scenario"],
            "seed": row["seed"],
            "variant": row["variant"],

            "fixed_success": baseline[
                "success"
            ],

            "variant_success": row[
                "success"
            ],

            "success_difference": (
                row["success"]
                - baseline["success"]
            ),

            "fixed_elapsed_seconds": baseline[
                "elapsed_seconds"
            ],

            "variant_elapsed_seconds": row[
                "elapsed_seconds"
            ],

            "fixed_john_health": baseline[
                "john_health"
            ],

            "variant_john_health": row[
                "john_health"
            ]
        })

    return output


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Run Terminator AI experiments "
            "without opening Tkinter."
        )
    )

    parser.add_argument(
        "--trials",
        type=int,
        default=3
    )

    parser.add_argument(
        "--max-time",
        type=float,
        default=120.0
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=6000
    )

    parser.add_argument(
        "--scenarios",
        nargs="+",
        default=list(SCENARIOS)
    )

    parser.add_argument(
        "--variants",
        nargs="+",
        choices=list(VARIANTS),
        default=list(VARIANTS)
    )

    args = parser.parse_args()

    if (
        args.trials < 1
        or not math.isfinite(args.max_time)
        or args.max_time <= 0
    ):
        parser.error(
            "--trials and --max-time must be positive"
        )

    if (
        len(set(args.variants))
        != len(args.variants)
    ):
        parser.error(
            "Duplicate variants are not allowed"
        )

    timestamp = datetime.now(
        timezone.utc
    ).strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    output_dir = (
        Path(__file__).resolve().parent
        / "experiment_results"
        / f"batch_{timestamp}"
    )

    decisions_dir = (
        output_dir / "decisions"
    )

    decisions_dir.mkdir(
        parents=True,
        exist_ok=False
    )

    manifest = {
        "created_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "python": sys.version,

        "trials_per_variant": args.trials,
        "variants": args.variants,
        "scenarios": args.scenarios,
        "first_seed": args.seed,

        "max_simulated_seconds": (
            args.max_time
        ),

        "timestep_seconds": 0.1,

        "design": (
            "Paired comparisons using "
            "identical scenario IDs and seeds"
        ),

        "success_definition": (
            "John reaches the safe zone "
            "or T-1000 is defeated while "
            "John remains alive"
        ),

        "timeout_definition": (
            "No terminal result before "
            "the simulation time limit"
        ),

        "fixed": (
            "Direct escape, original protectors "
            "and original pursuer"
        ),

        "utility": (
            "Utility John, original protectors "
            "and original pursuer"
        ),

        "hunter": (
            "Utility John plus advanced T-1000"
        ),

        "full": (
            "Utility John plus advanced "
            "T-1000 and T-800"
        )
    }

    (
        output_dir / "manifest.json"
    ).write_text(
        json.dumps(
            manifest,
            indent=2
        ),
        encoding="utf-8"
    )

    rows = []
    frequency = Counter()

    total = (
        args.trials
        * len(args.variants)
    )

    completed = 0

    for trial in range(
        1,
        args.trials + 1
    ):
        scenario = args.scenarios[
            (trial - 1)
            % len(args.scenarios)
        ]

        seed = (
            args.seed + trial - 1
        )

        for variant in args.variants:
            completed += 1

            print(
                f"[{completed}/{total}] "
                f"{scenario} | "
                f"seed={seed} | "
                f"{variant}",
                flush=True
            )

            try:
                record, counts = run_trial(
                    trial,
                    variant,
                    scenario,
                    seed,
                    args.max_time,
                    decisions_dir
                )

                for (
                    agent,
                    decision
                ), count in counts.items():

                    frequency[
                        (
                            variant,
                            agent,
                            decision
                        )
                    ] += count

                print(
                    f"    {record['outcome']} "
                    f"at {record['elapsed_seconds']}s"
                )

            except Exception as exc:
                record = dict.fromkeys(
                    TRIAL_FIELDS,
                    ""
                )

                record.update({
                    "trial": trial,
                    "variant": variant,
                    "scenario": scenario,
                    "seed": seed,
                    "outcome": "ERROR",
                    "success": 0,
                    "error": (
                        f"{type(exc).__name__}: "
                        f"{exc}"
                    )
                })

                print(
                    f"    ERROR: {record['error']}",
                    flush=True
                )

            rows.append(record)

            save_csv(
                output_dir / "trials.csv",
                TRIAL_FIELDS,
                rows
            )

    summaries = []

    for variant in args.variants:
        subset = [
            row
            for row in rows
            if row["variant"] == variant
        ]

        summaries.append(
            summarise(
                subset,
                "ALL",
                variant
            )
        )

        for scenario in args.scenarios:
            cases = [
                row
                for row in subset
                if row["scenario"] == scenario
            ]

            if cases:
                summaries.append(
                    summarise(
                        cases,
                        scenario,
                        variant
                    )
                )

    save_csv(
        output_dir / "summary.csv",
        SUMMARY_FIELDS,
        summaries
    )

    comparisons = make_comparisons(
        rows
    )

    save_csv(
        output_dir / "paired_comparisons.csv",
        PAIR_FIELDS,
        comparisons
    )

    frequency_rows = [
        {
            "variant": variant,
            "agent": agent,
            "decision": decision,
            "count": count
        }

        for (
            variant,
            agent,
            decision
        ), count in sorted(
            frequency.items()
        )
    ]

    save_csv(
        output_dir / "decision_frequencies.csv",
        [
            "variant",
            "agent",
            "decision",
            "count"
        ],
        frequency_rows
    )

    print("\nFINISHED")

    for row in summaries:
        if row["scenario"] == "ALL":
            print(
                f"{row['variant']:>8}: "
                f"{row['successes']}/"
                f"{row['valid_trials']} wins "
                f"({row['success_rate_percent']}%), "
                f"errors={row['errors']}"
            )

    print(
        f"\nResults saved in: {output_dir}"
    )

    if any(
        row["outcome"] == "ERROR"
        for row in rows
    ):
        print(
            "Some trials failed. "
            "Check the error column "
            "in trials.csv."
        )


if __name__ == "__main__":
    main()
