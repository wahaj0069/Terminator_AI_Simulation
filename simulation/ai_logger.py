
import csv
import os
from datetime import datetime


class AIDecisionLogger:
    def __init__(self):
        self.decisions = []
        self.last_decisions = {}
        self.max_records = 20000
        self.session_id = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

    def reset(self):
        self.decisions.clear()
        self.last_decisions.clear()

    def log_decision(
        self,
        simulation_time,
        agent,
        decision,
        reason,
        position=None,
        target=None
    ):
        agent_name = getattr(
            agent,
            "name",
            str(agent)
        )

        decision = str(decision).upper()
        reason = str(reason)

        previous = self.last_decisions.get(
            agent_name
        )

        current = (
            decision,
            reason,
            str(target)
        )

        if previous == current:
            return False

        record = {
            "time": round(
                float(simulation_time),
                3
            ),
            "agent": agent_name,
            "decision": decision,
            "reason": reason,
            "position": str(position),
            "target": str(target)
        }

        self.decisions.append(record)

        self.last_decisions[agent_name] = current

        if len(self.decisions) > self.max_records:
            self.decisions.pop(0)

        return True

    def log_event(
        self,
        simulation_time,
        agent,
        event,
        reason,
        position=None,
        target=None
    ):
        agent_name = getattr(
            agent,
            "name",
            str(agent)
        )

        record = {
            "time": round(
                float(simulation_time),
                3
            ),
            "agent": agent_name,
            "decision": str(event).upper(),
            "reason": str(reason),
            "position": str(position),
            "target": str(target)
        }

        self.decisions.append(record)

        if len(self.decisions) > self.max_records:
            self.decisions.pop(0)

        return True

    def get_agent_decisions(self, agent_name):
        return [
            record
            for record in self.decisions
            if record["agent"] == agent_name
        ]

    def get_recent_decisions(self, count=10):
        return self.decisions[-count:]

    def get_decision_counts(self):
        counts = {}

        for record in self.decisions:
            decision = record["decision"]

            counts[decision] = (
                counts.get(decision, 0) + 1
            )

        return counts

    def get_agent_statistics(self):
        statistics = {}

        for record in self.decisions:
            name = record["agent"]

            if name not in statistics:
                statistics[name] = {
                    "total_decisions": 0,
                    "decision_types": {}
                }

            statistics[name]["total_decisions"] += 1

            decision = record["decision"]

            types = statistics[name]["decision_types"]

            types[decision] = (
                types.get(decision, 0) + 1
            )

        return statistics

    def export_csv(self, folder="experiment_results"):
        os.makedirs(
            folder,
            exist_ok=True
        )

        filename = (
            f"ai_decisions_{self.session_id}.csv"
        )

        filepath = os.path.join(
            folder,
            filename
        )

        fields = [
            "time",
            "agent",
            "decision",
            "reason",
            "position",
            "target"
        ]

        with open(
            filepath,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=fields
            )

            writer.writeheader()
            writer.writerows(self.decisions)

        return filepath

    def get_statistics(self):
        return {
            "total_records": len(self.decisions),
            "decision_counts": (
                self.get_decision_counts()
            ),
            "agent_statistics": (
                self.get_agent_statistics()
            )
        }
