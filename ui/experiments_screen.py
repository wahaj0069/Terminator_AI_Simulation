
import csv
from pathlib import Path


class ExperimentsScreenUI:

    def experiments_setup(self):
        self.exp_root = (
            Path(__file__).resolve().parents[1]
            / "experiment_results"
        )

        self.exp_batches = []
        self.exp_batch_index = 0
        self.exp_tab = "OVERVIEW"
        self.exp_page = 0
        self.exp_log_index = 0
        self.exp_log_page = 0
        self.exp_data = {}
        self.exp_log_files = []
        self.exp_log_rows = []

        self.experiments_refresh()

    def experiments_read_csv(self, path):
        if not path.exists():
            return []

        try:
            with path.open(
                "r",
                newline="",
                encoding="utf-8-sig"
            ) as file:
                return list(csv.DictReader(file))
        except (OSError, UnicodeError, csv.Error):
            return []

    def experiments_refresh(self):
        if not self.exp_root.exists():
            self.exp_batches = []
            self.exp_data = {}
            self.exp_log_files = []
            self.exp_log_rows = []
            return

        self.exp_batches = sorted(
            [
                item
                for item in self.exp_root.glob("batch_*")
                if item.is_dir()
            ],
            key=lambda item: item.name,
            reverse=True
        )

        self.exp_batch_index = 0
        self.experiments_load_batch()

    def experiments_load_batch(self):
        self.exp_data = {}
        self.exp_log_files = []
        self.exp_log_rows = []
        self.exp_page = 0
        self.exp_log_index = 0
        self.exp_log_page = 0

        if not self.exp_batches:
            return

        folder = self.exp_batches[
            self.exp_batch_index
        ]

        for key, filename in (
            ("summary", "summary.csv"),
            ("trials", "trials.csv"),
            ("pairs", "paired_comparisons.csv"),
            ("frequencies", "decision_frequencies.csv")
        ):
            self.exp_data[key] = (
                self.experiments_read_csv(
                    folder / filename
                )
            )

        decisions_folder = folder / "decisions"

        if decisions_folder.exists():
            self.exp_log_files = sorted(
                decisions_folder.glob("*.csv")
            )

        self.experiments_load_log()

    def experiments_load_log(self):
        self.exp_log_rows = []
        self.exp_log_page = 0

        if not self.exp_log_files:
            return

        path = self.exp_log_files[
            self.exp_log_index
        ]

        self.exp_log_rows = (
            self.experiments_read_csv(path)
        )

    def experiments_change_batch(self, amount):
        if not self.exp_batches:
            return

        self.exp_batch_index = max(
            0,
            min(
                len(self.exp_batches) - 1,
                self.exp_batch_index + amount
            )
        )

        self.experiments_load_batch()

    def experiments_change_tab(self, name):
        self.exp_tab = name
        self.exp_page = 0

    def experiments_change_page(self, amount):
        self.exp_page = max(
            0,
            self.exp_page + amount
        )

    def experiments_change_log(self, amount):
        if not self.exp_log_files:
            return

        self.exp_log_index = max(
            0,
            min(
                len(self.exp_log_files) - 1,
                self.exp_log_index + amount
            )
        )

        self.experiments_load_log()

    def experiments_change_log_page(self, amount):
        self.exp_log_page = max(
            0,
            self.exp_log_page + amount
        )

    def experiments_value(self, value, limit=24):
        result = str(
            value if value is not None else "-"
        )

        if len(result) > limit:
            return result[:limit - 3] + "..."

        return result

    def experiments_button(
        self,
        x,
        y,
        w,
        label,
        action,
        selected=False
    ):
        self.add_button(
            x,
            y,
            w,
            34,
            label,
            action,
            fill=(
                "#205671"
                if selected
                else "#142a40"
            ),
            outline="#5b9dbe"
        )

    def experiments_table(
        self,
        rows,
        columns,
        width,
        height,
        top=246,
        log_mode=False
    ):
        left = 54
        available = width - 108
        page_size = max(
            4,
            min(
                12,
                int(
                    (height - top - 100)
                    / 29
                )
            )
        )

        current_page = (
            self.exp_log_page
            if log_mode
            else self.exp_page
        )

        max_page = max(
            0,
            (len(rows) - 1) // page_size
        )

        current_page = min(
            current_page,
            max_page
        )

        if log_mode:
            self.exp_log_page = current_page
        else:
            self.exp_page = current_page

        self.canvas.create_rectangle(
            left - 8,
            top - 5,
            width - 46,
            top + 30,
            fill="#18334b",
            outline="",
            tags="ui"
        )

        position = left
        for label, key, fraction, limit in columns:
            self.draw_text(
                position,
                top + 3,
                label,
                9,
                "#80daf5",
                "nw",
                True
            )

            position += available * fraction

        start = current_page * page_size
        visible = rows[
            start:start + page_size
        ]

        for index, row in enumerate(visible):
            y = top + 37 + index * 29

            if index % 2 == 0:
                self.canvas.create_rectangle(
                    left - 8,
                    y - 5,
                    width - 46,
                    y + 22,
                    fill="#132439",
                    outline="",
                    tags="ui"
                )

            position = left

            for label, key, fraction, limit in columns:
                value = self.experiments_value(
                    row.get(key, ""),
                    limit
                )

                self.draw_text(
                    position,
                    y,
                    value,
                    9,
                    "#d9e9f3",
                    "nw"
                )

                position += available * fraction

        bottom = height - 72

        self.draw_text(
            left,
            bottom + 8,
            (
                f"{len(rows)} RECORDS  |  "
                f"PAGE {current_page + 1}/{max_page + 1}"
            ),
            9,
            "#8eb9ce",
            "nw"
        )

        if log_mode:
            previous = (
                lambda:
                self.experiments_change_log_page(-1)
            )

            following = (
                lambda:
                self.experiments_change_log_page(1)
            )

        else:
            previous = (
                lambda:
                self.experiments_change_page(-1)
            )

            following = (
                lambda:
                self.experiments_change_page(1)
            )

        self.experiments_button(
            width - 300,
            bottom,
            115,
            "PREVIOUS",
            previous
        )

        self.experiments_button(
            width - 174,
            bottom,
            115,
            "NEXT PAGE",
            following
        )

    def experiments_overview(self, width, height):
        summary = self.exp_data.get(
            "summary",
            []
        )

        all_rows = [
            row
            for row in summary
            if row.get("scenario") == "ALL"
        ]

        if not all_rows:
            self.draw_text(
                54,
                260,
                "NO SUMMARY DATA FOUND",
                14,
                "#ffbd88",
                "nw",
                True
            )
            return

        self.draw_text(
            54,
            240,
            "AI SUCCESS RATE COMPARISON",
            14,
            "#72e7ff",
            "nw",
            True
        )

        colors = {
            "fixed": "#eb868c",
            "utility": "#f3c578",
            "hunter": "#4fc7ee",
            "full": "#65e5a2"
        }

        graph_width = max(
            200,
            width - 355
        )

        for index, row in enumerate(all_rows):
            y = 288 + index * 51
            variant = row.get(
                "variant",
                "UNKNOWN"
            ).upper()

            try:
                percent = float(
                    row.get(
                        "success_rate_percent",
                        0
                    )
                )
            except ValueError:
                percent = 0.0

            percent = max(
                0,
                min(100, percent)
            )

            self.draw_text(
                54,
                y,
                variant,
                11,
                "#dceaf5",
                "nw",
                True
            )

            self.canvas.create_rectangle(
                208,
                y + 2,
                208 + graph_width,
                y + 18,
                fill="#20344a",
                outline="",
                tags="ui"
            )

            self.canvas.create_rectangle(
                208,
                y + 2,
                208 + graph_width * percent / 100,
                y + 18,
                fill=colors.get(
                    variant.lower(),
                    "#4baed0"
                ),
                outline="",
                tags="ui"
            )

            self.draw_text(
                220 + graph_width,
                y,
                f"{percent:.2f}%",
                11,
                "#ffffff",
                "nw",
                True
            )

        if height > 650:
            frequencies = sorted(
                self.exp_data.get(
                    "frequencies",
                    []
                ),
                key=lambda row: int(
                    row.get("count", "0") or 0
                ),
                reverse=True
            )

            self.draw_text(
                54,
                510,
                "MOST FREQUENT AI DECISIONS",
                12,
                "#ff9eab",
                "nw",
                True
            )

            for index, row in enumerate(
                frequencies[:4]
            ):
                y = 540 + index * 23

                self.draw_text(
                    54,
                    y,
                    (
                        f"{row.get('variant', '').upper()}  |  "
                        f"{row.get('agent', '')}  |  "
                        f"{row.get('decision', '')}"
                    )[:64],
                    9,
                    "#cbdbea",
                    "nw"
                )

                self.draw_text(
                    width - 85,
                    y,
                    row.get("count", "0"),
                    9,
                    "#7ee7ff",
                    "ne",
                    True
                )

    def experiments_decisions(self, width, height):
        if not self.exp_log_files:
            self.draw_text(
                54,
                250,
                "NO INDIVIDUAL DECISION LOGS FOUND",
                13,
                "#ffbd88",
                "nw",
                True
            )
            return

        path = self.exp_log_files[
            self.exp_log_index
        ]

        self.experiments_button(
            54,
            231,
            130,
            "PREV FILE",
            lambda:
            self.experiments_change_log(-1)
        )

        self.experiments_button(
            195,
            231,
            130,
            "NEXT FILE",
            lambda:
            self.experiments_change_log(1)
        )

        self.draw_text(
            345,
            239,
            (
                f"FILE {self.exp_log_index + 1}/"
                f"{len(self.exp_log_files)}"
            ),
            10,
            "#8de8ff",
            "nw",
            True
        )

        self.draw_text(
            54,
            276,
            self.experiments_value(
                path.name,
                100
            ),
            9,
            "#9ec1d5",
            "nw"
        )

        rows = []

        for item in self.exp_log_rows:
            time_value = (
                item.get("timestamp")
                or item.get("time")
                or item.get("simulation_time")
                or ""
            )

            agent = (
                item.get("agent")
                or item.get("agent_name")
                or ""
            )

            action = (
                item.get("decision")
                or item.get("action")
                or item.get("event")
                or ""
            )

            reason = (
                item.get("reason")
                or item.get("details")
                or item.get("description")
                or ""
            )

            if not any(
                (
                    time_value,
                    agent,
                    action,
                    reason
                )
            ):
                values = list(item.values())
                time_value = (
                    values[0]
                    if len(values) > 0
                    else ""
                )
                agent = (
                    values[1]
                    if len(values) > 1
                    else ""
                )
                action = (
                    values[2]
                    if len(values) > 2
                    else ""
                )
                reason = (
                    values[3]
                    if len(values) > 3
                    else ""
                )

            rows.append({
                "time": time_value,
                "agent": agent,
                "action": action,
                "reason": reason
            })

        self.experiments_table(
            rows,
            [
                ("TIME", "time", 0.12, 12),
                ("AGENT", "agent", 0.18, 18),
                ("ACTION", "action", 0.22, 23),
                ("REASON", "reason", 0.48, 48)
            ],
            width,
            height,
            top=313,
            log_mode=True
        )

    def draw_experiments(self, width, height):
        self.canvas.create_rectangle(
            0,
            0,
            width,
            height,
            fill="#07101c",
            outline="",
            tags="ui"
        )

        self.draw_panel(
            24,
            20,
            width - 24,
            height - 20
        )

        self.draw_text(
            52,
            42,
            "SKYNET / AI EXPERIMENT DATABASE",
            20,
            "#f0f6ff",
            "nw",
            True
        )

        self.draw_text(
            54,
            79,
            "BATCH RESULTS / STRATEGY COMPARISONS / CSV RECORDS",
            10,
            "#75bbda",
            "nw"
        )

        self.experiments_button(
            width - 175,
            45,
            125,
            "BACK",
            self.back_from_submenu
        )

        if not self.exp_batches:
            self.draw_text(
                54,
                167,
                "NO EXPERIMENT BATCHES FOUND",
                15,
                "#ffbd88",
                "nw",
                True
            )

            self.draw_text(
                54,
                205,
                (
                    "Run run_experiments.py first. "
                    "Results will appear here automatically."
                ),
                10,
                "#bad2df",
                "nw"
            )

            self.experiments_button(
                54,
                260,
                160,
                "REFRESH",
                self.experiments_refresh
            )

            return

        batch = self.exp_batches[
            self.exp_batch_index
        ]

        self.draw_text(
            54,
            127,
            (
                f"BATCH {self.exp_batch_index + 1}/"
                f"{len(self.exp_batches)}"
            ),
            10,
            "#8deaff",
            "nw",
            True
        )

        self.draw_text(
            54,
            148,
            batch.name,
            9,
            "#b8cede",
            "nw"
        )

        button_x = max(
            490,
            width - 470
        )

        self.experiments_button(
            button_x,
            120,
            104,
            "OLDER",
            lambda:
            self.experiments_change_batch(1)
        )

        self.experiments_button(
            button_x + 113,
            120,
            104,
            "NEWER",
            lambda:
            self.experiments_change_batch(-1)
        )

        self.experiments_button(
            button_x + 226,
            120,
            104,
            "REFRESH",
            self.experiments_refresh
        )

        tabs = [
            "OVERVIEW",
            "SCENARIOS",
            "TRIALS",
            "PAIRS",
            "DECISIONS"
        ]

        tab_width = min(
            164,
            (width - 120) / len(tabs) - 8
        )

        for index, name in enumerate(tabs):
            self.experiments_button(
                54 + index * (tab_width + 8),
                188,
                tab_width,
                name,
                lambda selected=name:
                self.experiments_change_tab(
                    selected
                ),
                selected=(
                    self.exp_tab == name
                )
            )

        if self.exp_tab == "OVERVIEW":
            self.experiments_overview(
                width,
                height
            )

        elif self.exp_tab == "SCENARIOS":
            rows = [
                item
                for item in self.exp_data.get(
                    "summary",
                    []
                )
                if item.get("scenario") != "ALL"
            ]

            self.experiments_table(
                rows,
                [
                    ("SCENARIO", "scenario", 0.25, 25),
                    ("AI", "variant", 0.14, 13),
                    ("RUNS", "valid_trials", 0.12, 10),
                    ("WINS", "successes", 0.12, 10),
                    ("SUCCESS %", "success_rate_percent", 0.17, 14),
                    ("AVG TIME", "mean_elapsed_seconds", 0.20, 15)
                ],
                width,
                height
            )

        elif self.exp_tab == "TRIALS":
            self.experiments_table(
                self.exp_data.get(
                    "trials",
                    []
                ),
                [
                    ("RUN", "trial", 0.08, 7),
                    ("AI", "variant", 0.12, 12),
                    ("SCENARIO", "scenario", 0.24, 24),
                    ("SEED", "seed", 0.12, 11),
                    ("OUTCOME", "outcome", 0.29, 29),
                    ("TIME", "elapsed_seconds", 0.15, 13)
                ],
                width,
                height
            )

        elif self.exp_tab == "PAIRS":
            self.experiments_table(
                self.exp_data.get(
                    "pairs",
                    []
                ),
                [
                    ("RUN", "trial", 0.08, 8),
                    ("SCENARIO", "scenario", 0.24, 24),
                    ("AI", "variant", 0.13, 13),
                    ("FIXED WIN", "fixed_success", 0.14, 10),
                    ("AI WIN", "variant_success", 0.13, 10),
                    ("DIFFERENCE", "success_difference", 0.14, 12),
                    ("AI TIME", "variant_elapsed_seconds", 0.14, 13)
                ],
                width,
                height
            )

        elif self.exp_tab == "DECISIONS":
            self.experiments_decisions(
                width,
                height
            )
