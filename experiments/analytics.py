
import csv
import json
import math
from pathlib import Path
from collections import Counter, defaultdict
from datetime import datetime


class SimulationAnalytics:

    def __init__(self, engine=None):
        self.engine = engine
        self.records = []
        self.source = "No data"
        self.latest_report = {}

    def set_engine(self, engine):
        self.engine = engine

    def load_live_data(self):
        if self.engine is None:
            self.records = []
            self.source = "No engine connected"
            return 0

        logger = getattr(self.engine, "ai_logger", None)

        if logger is None:
            self.records = []
            self.source = "No AI logger available"
            return 0

        self.records = [
            dict(record)
            for record in logger.decisions
        ]

        self.source = "Live simulation"
        return len(self.records)

    def load_csv(self, file_path):
        file_path = Path(file_path)

        with file_path.open(
            "r",
            newline="",
            encoding="utf-8-sig"
        ) as file:
            reader = csv.DictReader(file)
            self.records = list(reader)

        self.source = file_path.name
        return len(self.records)

    def load_latest_csv(self, directory="experiment_results"):
        folder = Path(directory)

        if not folder.exists():
            return False

        files = sorted(
            folder.glob("ai_decisions_*.csv"),
            key=lambda file: file.stat().st_mtime,
            reverse=True
        )

        if not files:
            return False

        self.load_csv(files[0])
        return True

    def normalize_action(self, record):
        return str(
            record.get("decision", "UNKNOWN")
        ).strip().upper() or "UNKNOWN"

    def normalize_agent(self, record):
        return str(
            record.get("agent", "UNKNOWN")
        ).strip() or "UNKNOWN"

    def get_record_time(self, record):
        try:
            value = float(record.get("time", 0))
            return value if math.isfinite(value) else 0.0
        except (TypeError, ValueError):
            return 0.0

    def count_actions(self):
        counts = Counter()

        for record in self.records:
            counts[self.normalize_action(record)] += 1

        return dict(
            sorted(
                counts.items(),
                key=lambda item: (-item[1], item[0])
            )
        )

    def count_agents(self):
        counts = Counter()

        for record in self.records:
            counts[self.normalize_agent(record)] += 1

        return dict(
            sorted(
                counts.items(),
                key=lambda item: (-item[1], item[0])
            )
        )

    def get_agent_analysis(self):
        agents = defaultdict(list)

        for record in self.records:
            agent = self.normalize_agent(record)
            agents[agent].append(record)

        results = {}

        for agent, records in agents.items():
            actions = Counter(
                self.normalize_action(record)
                for record in records
            )

            times = [
                self.get_record_time(record)
                for record in records
            ]

            results[agent] = {
                "total_records": len(records),
                "first_record_time": min(times),
                "last_record_time": max(times),
                "unique_actions": len(actions),
                "most_common_action": (
                    actions.most_common(1)[0][0]
                    if actions else "NONE"
                ),
                "actions": dict(actions)
            }

        return results

    def get_decision_timeline(self, interval=10):
        if interval <= 0:
            raise ValueError("Interval must be positive")

        buckets = defaultdict(int)

        for record in self.records:
            timestamp = self.get_record_time(record)
            bucket = int(timestamp // interval) * interval
            buckets[bucket] += 1

        return [
            {
                "start_seconds": start,
                "end_seconds": start + interval,
                "decisions": buckets[start]
            }
            for start in sorted(buckets)
        ]

    def get_activity_metrics(self):
        actions = Counter(
            self.normalize_action(record)
            for record in self.records
        )

        attack_actions = {
            "ATTACK",
            "ATTACK_SUCCESS",
            "ATTACK_HIT",
            "ATTACK_MISS"
        }

        recovery_actions = {
            "REPLAN",
            "REPLAN_ATTEMPT",
            "RECOVER",
            "RECOVERY",
            "STUCK_RECOVERY"
        }

        attacks = sum(
            actions[action]
            for action in attack_actions
        )

        recoveries = sum(
            actions[action]
            for action in recovery_actions
        )

        total = len(self.records)

        timestamps = [
            self.get_record_time(record)
            for record in self.records
        ]

        duration = max(timestamps, default=0.0)

        return {
            "total_records": total,
            "unique_agents": len(self.count_agents()),
            "unique_actions": len(actions),
            "recorded_attack_actions": attacks,
            "recorded_route_recovery_actions": recoveries,
            "last_record_time_seconds": round(duration, 2),
            "records_per_second": round(
                total / duration, 3
            ) if duration > 0 else 0.0
        }

    def get_engine_metrics(self):
        if self.engine is None:
            return {
                "available": False
            }

        engine = self.engine

        metrics = {
            "available": True,
            "simulation_time": round(
                float(
                    getattr(engine, "simulation_time", 0)
                ),
                2
            ),
            "tick_count": getattr(
                engine, "tick_count", 0
            ),
            "finished": bool(
                getattr(engine, "finished", False)
            ),
            "result": str(
                getattr(engine, "result", "")
                or "IN PROGRESS"
            ),
            "player_controlled": bool(
                getattr(engine, "player_controlled", False)
            )
        }

        if hasattr(engine, "get_statistics"):
            statistics = engine.get_statistics()

            if isinstance(statistics, dict):
                metrics["engine_statistics"] = statistics

        agent_results = {}

        for agent in getattr(engine, "agents", []):
            name = str(
                getattr(agent, "name", "Unknown")
            )

            max_health = getattr(
                agent, "max_health", 0
            )

            health = getattr(
                agent, "health", 0
            )

            agent_results[name] = {
                "alive": bool(
                    getattr(agent, "alive", False)
                ),
                "health": health,
                "maximum_health": max_health,
                "health_percentage": round(
                    100 * health / max_health, 2
                ) if max_health else 0,
                "distance_travelled": getattr(
                    agent, "total_distance", 0
                ),
                "state": str(
                    getattr(agent, "state", "UNKNOWN")
                )
            }

        metrics["agents"] = agent_results

        orbs = getattr(
            engine, "energy_orbs", None
        )

        if orbs is not None:
            metrics["energy_orbs_collected"] = getattr(
                orbs, "total_collected", 0
            )

        john = getattr(
            engine, "john", None
        )

        if john is not None:
            metrics["john_reached_safe_zone"] = bool(
                getattr(
                    john, "safe_zone_reached", False
                )
            )

        return metrics

    def get_insights(self):
        insights = []
        activity = self.get_activity_metrics()
        agent_counts = self.count_agents()
        action_counts = self.count_actions()

        if activity["total_records"] == 0:
            return [
                "No decisions recorded. Run a simulation first."
            ]

        if agent_counts:
            busiest_agent = next(
                iter(agent_counts)
            )

            insights.append(
                f"{busiest_agent} generated the most "
                f"recorded activity "
                f"({agent_counts[busiest_agent]} records)."
            )

        if action_counts:
            most_common = next(
                iter(action_counts)
            )

            insights.append(
                f"The most frequent recorded action was "
                f"{most_common} "
                f"({action_counts[most_common]} records)."
            )

        recoveries = activity[
            "recorded_route_recovery_actions"
        ]

        if recoveries > 0:
            insights.append(
                f"{recoveries} route recovery or replanning "
                f"actions were recorded. Review the paths "
                f"for possible obstacles or stuck agents."
            )
        else:
            insights.append(
                "No route recovery actions were found "
                "under the configured logger action names."
            )

        insights.append(
            "Decision counts represent logged activity, "
            "not a direct measurement of AI intelligence "
            "or pathfinding efficiency."
        )

        return insights

    def generate_report(self, live=True):
        if live:
            self.load_live_data()

        report = {
            "report_type": "Terminator 2 AI Simulation Analytics",
            "generated_at": datetime.now().isoformat(
                timespec="seconds"
            ),
            "data_source": self.source,
            "activity": self.get_activity_metrics(),
            "actions": self.count_actions(),
            "agents": self.count_agents(),
            "agent_analysis": self.get_agent_analysis(),
            "decision_timeline": self.get_decision_timeline(),
            "insights": self.get_insights()
        }

        if live:
            report["simulation"] = self.get_engine_metrics()

        self.latest_report = report
        return report

    def export_json(
        self,
        output_directory="experiment_results",
        live=True
    ):
        report = self.generate_report(live=live)

        folder = Path(output_directory)
        folder.mkdir(
            parents=True,
            exist_ok=True
        )

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        filename = (
            folder
            / f"ai_analytics_{timestamp}.json"
        )

        with filename.open(
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(
                report,
                file,
                indent=4,
                ensure_ascii=False,
                default=str
            )

        return str(filename)

    def export_summary_csv(
        self,
        output_directory="experiment_results",
        live=True
    ):
        report = self.generate_report(live=live)

        folder = Path(output_directory)
        folder.mkdir(
            parents=True,
            exist_ok=True
        )

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        filename = (
            folder
            / f"ai_summary_{timestamp}.csv"
        )

        with filename.open(
            "w",
            newline="",
            encoding="utf-8"
        ) as file:
            writer = csv.writer(file)

            writer.writerow([
                "Category",
                "Metric",
                "Value"
            ])

            for key, value in report["activity"].items():
                writer.writerow([
                    "Activity",
                    key,
                    value
                ])

            for agent, count in report["agents"].items():
                writer.writerow([
                    "Agent activity",
                    agent,
                    count
                ])

            for action, count in report["actions"].items():
                writer.writerow([
                    "Recorded action",
                    action,
                    count
                ])

            simulation = report.get("simulation", {})

            if simulation.get("available"):
                for key in (
                    "simulation_time",
                    "tick_count",
                    "finished",
                    "result",
                    "player_controlled",
                    "energy_orbs_collected",
                    "john_reached_safe_zone"
                ):
                    if key in simulation:
                        writer.writerow([
                            "Simulation",
                            key,
                            simulation[key]
                        ])

        return str(filename)
