
from pathlib import Path
from experiments.analytics import SimulationAnalytics


class AnalyticsScreenUI:
    """
    AI Analytics interface.

    Uses the existing SimulationAnalytics backend.
    This class will be connected to main.py after all
    UI files have been created.
    """

    def analytics_setup(self):
        self.advanced_analytics = SimulationAnalytics(self.engine)

        self.analytics_page = "OVERVIEW"
        self.analytics_source = "LIVE"
        self.analytics_filter = "ALL"
        self.analytics_scroll = 0
        self.analytics_notice = ""

    def analytics_get_backend(self):
        if not hasattr(self, "advanced_analytics"):
            self.analytics_setup()

        return self.advanced_analytics

    def analytics_live(self):
        backend = self.analytics_get_backend()

        backend.load_live_data()

        self.analytics_source = "LIVE"
        self.analytics_scroll = 0
        self.analytics_notice = "Current simulation selected"

    def analytics_saved(self):
        backend = self.analytics_get_backend()

        folder = (
            Path(__file__).resolve().parent.parent
            / "experiment_results"
        )

        try:
            loaded = backend.load_latest_csv(folder)

            if loaded:
                self.analytics_source = "SAVED"
                self.analytics_scroll = 0
                self.analytics_notice = (
                    "Loaded: " + backend.source
                )
            else:
                self.analytics_notice = (
                    "No saved AI decision logs found"
                )

        except (OSError, ValueError) as error:
            self.analytics_notice = str(error)

    def analytics_export(self):
        backend = self.analytics_get_backend()

        live = self.analytics_source == "LIVE"

        folder = (
            Path(__file__).resolve().parent.parent
            / "experiment_results"
        )

        try:
            json_path = backend.export_json(
                output_directory=folder,
                live=live
            )

            csv_path = backend.export_summary_csv(
                output_directory=folder,
                live=live
            )

            self.analytics_notice = (
                "Exported: "
                + Path(json_path).name
                + " and "
                + Path(csv_path).name
            )

        except (OSError, ValueError, TypeError) as error:
            self.analytics_notice = (
                "Export failed: " + str(error)
            )

    def analytics_select_page(self, page):
        self.analytics_page = page
        self.analytics_scroll = 0

    def analytics_set_filter(self, value):
        self.analytics_filter = value
        self.analytics_scroll = 0

    def analytics_scroll_records(self, amount):
        self.analytics_scroll = max(
            0,
            self.analytics_scroll + amount
        )

    def analytics_metric(
        self, x, y, width, label, value, color
    ):
        self.canvas.create_rectangle(
            x, y, x + width, y + 64,
            fill="#14273a",
            outline="#37546b",
            width=1,
            tags="ui"
        )

        self.draw_text(
            x + 12, y + 10,
            label, 9, "#9cb7c9", "nw"
        )

        self.draw_text(
            x + 12, y + 33,
            str(value), 18, color, "nw", True
        )

    def analytics_bar(
        self, x, y, width, label, value, maximum, color
    ):
        maximum = max(1, maximum)

        fraction = max(
            0,
            min(1, value / maximum)
        )

        self.draw_text(
            x, y,
            str(label)[:23],
            9, "#d5e5f0", "nw"
        )

        self.canvas.create_rectangle(
            x, y + 19,
            x + width, y + 31,
            fill="#253647",
            outline="",
            tags="ui"
        )

        if fraction > 0:
            self.canvas.create_rectangle(
                x, y + 19,
                x + width * fraction, y + 31,
                fill=color,
                outline="",
                tags="ui"
            )

        self.draw_text(
            x + width, y + 2,
            str(value), 9,
            "#ffffff", "ne", True
        )

    def analytics_draw_overview(
        self, x1, x2, height, report
    ):
        activity = report["activity"]
        agent_counts = report["agents"]
        action_counts = report["actions"]

        usable_width = x2 - x1 - 44

        metric_y = 174
        gap = 9
        metric_width = (usable_width - gap * 3) / 4

        metrics = [
            (
                "RECORDED ACTIONS",
                activity["total_records"],
                "#73e8fa"
            ),
            (
                "ACTIVE AGENTS",
                activity["unique_agents"],
                "#9dffad"
            ),
            (
                "ATTACK RECORDS",
                activity["recorded_attack_actions"],
                "#ff8c98"
            ),
            (
                "ROUTE RECOVERIES",
                activity["recorded_route_recovery_actions"],
                "#ffd47c"
            )
        ]

        for index, (label, value, color) in enumerate(metrics):
            self.analytics_metric(
                x1 + 22 + index * (metric_width + gap),
                metric_y,
                metric_width,
                label,
                value,
                color
            )

        charts_top = 257
        column_gap = 22
        column_width = (usable_width - column_gap) / 2

        agent_x = x1 + 22
        action_x = agent_x + column_width + column_gap

        self.draw_text(
            agent_x, charts_top,
            "AGENT ACTIVITY",
            12, "#7be6ff", "nw", True
        )

        self.draw_text(
            action_x, charts_top,
            "MOST COMMON AI ACTIONS",
            12, "#ffb5bd", "nw", True
        )

        agent_items = list(agent_counts.items())[:5]
        action_items = list(action_counts.items())[:5]

        maximum_agent = max(
            (count for _, count in agent_items),
            default=1
        )

        maximum_action = max(
            (count for _, count in action_items),
            default=1
        )

        bar_width = max(90, column_width - 24)
        row_spacing = 43

        for index, (name, count) in enumerate(agent_items):
            self.analytics_bar(
                agent_x,
                charts_top + 31 + index * row_spacing,
                bar_width,
                str(name).upper(),
                count,
                maximum_agent,
                "#29b5dc"
            )

        for index, (action, count) in enumerate(action_items):
            self.analytics_bar(
                action_x,
                charts_top + 31 + index * row_spacing,
                bar_width,
                str(action).upper(),
                count,
                maximum_action,
                "#d86c82"
            )

        if not agent_items:
            self.draw_text(
                agent_x, charts_top + 53,
                "Run AI Simulation to collect data.",
                10, "#c5d7e5", "nw"
            )

        if not action_items:
            self.draw_text(
                action_x, charts_top + 53,
                "No recorded decisions yet.",
                10, "#c5d7e5", "nw"
            )

        details_y = charts_top + 255

        if details_y + 85 < height - 30:
            self.canvas.create_line(
                x1 + 22, details_y,
                x2 - 22, details_y,
                fill="#3e6079",
                tags="ui"
            )

            self.draw_text(
                x1 + 22, details_y + 13,
                "SIMULATION PERFORMANCE",
                11, "#98e3b7", "nw", True
            )

            if self.analytics_source == "LIVE":
                backend = self.analytics_get_backend()
                engine_metrics = backend.get_engine_metrics()

                result = engine_metrics.get(
                    "result", "IN PROGRESS"
                )

                sim_time = engine_metrics.get(
                    "simulation_time", 0
                )

                tick_count = engine_metrics.get(
                    "tick_count", 0
                )

                summary = (
                    f"TIME: {sim_time:.1f}s    "
                    f"TICKS: {tick_count}    "
                    f"RESULT: {result}"
                )

            else:
                summary = (
                    "Viewing previously saved decision logs"
                )

            self.draw_text(
                x1 + 22,
                details_y + 39,
                summary,
                10, "#e1eaf2", "nw"
            )

            insights = report.get("insights", [])

            if insights:
                self.draw_text(
                    x1 + 22,
                    details_y + 62,
                    str(insights[0])[:100],
                    9, "#c2cfdb", "nw"
                )

    def analytics_draw_logs(
        self, x1, x2, height, records
    ):
        filters = [
            ("ALL", "ALL"),
            ("JOHN", "john"),
            ("T-800", "t800"),
            ("T-1000", "t1000"),
            ("SARAH", "sarah"),
            ("POLICE", "police")
        ]

        panel_width = x2 - x1
        gap = 6
        available = panel_width - 44

        filter_width = (
            available - gap * (len(filters) - 1)
        ) / len(filters)

        filter_y = 171

        for index, (label, value) in enumerate(filters):
            self.add_button(
                x1 + 22 + index * (filter_width + gap),
                filter_y,
                filter_width,
                31,
                label,
                lambda selected=value:
                    self.analytics_set_filter(selected),
                fill=(
                    "#23526a"
                    if self.analytics_filter == value
                    else "#172b40"
                )
            )

        filtered = []

        for record in records:
            name = str(
                record.get("agent", "")
            ).lower()

            normalized = name.replace("-", "").replace(" ", "")

            if (
                self.analytics_filter == "ALL"
                or self.analytics_filter in normalized
            ):
                filtered.append(record)

        header_y = 217
        row_top = 245
        bottom = height - 110

        visible = max(
            1,
            int((bottom - row_top) // 29)
        )

        max_scroll = max(
            0,
            len(filtered) - visible
        )

        self.analytics_scroll = min(
            self.analytics_scroll,
            max_scroll
        )

        end = len(filtered) - self.analytics_scroll
        start = max(0, end - visible)

        self.draw_text(
            x1 + 22,
            header_y,
            "TIME      AGENT                 ACTION                 REASON",
            9, "#9fc7db", "nw", True
        )

        for index, record in enumerate(filtered[start:end]):
            y = row_top + index * 29

            if index % 2 == 0:
                self.canvas.create_rectangle(
                    x1 + 15, y - 2,
                    x2 - 15, y + 25,
                    fill="#142638",
                    outline="",
                    tags="ui"
                )

            try:
                record_time = float(
                    record.get("time", 0)
                )
            except (ValueError, TypeError):
                record_time = 0.0

            agent_name = str(
                record.get("agent", "")
            )[:19]

            action = str(
                record.get("decision", "")
            )[:20]

            reason = str(
                record.get("reason", "")
            )[:48]

            self.draw_text(
                x1 + 23, y + 5,
                f"{record_time:6.1f}s",
                9, "#8daec5", "nw"
            )

            self.draw_text(
                x1 + 100, y + 5,
                agent_name,
                9, "#d9e8f6", "nw"
            )

            self.draw_text(
                x1 + 305, y + 5,
                action,
                9, "#75e5d6", "nw", True
            )

            self.draw_text(
                x1 + 510, y + 5,
                reason,
                9, "#d5e2ef", "nw"
            )

        if not filtered:
            self.draw_text(
                (x1 + x2) / 2,
                (row_top + bottom) / 2,
                "No matching records. Run an AI simulation first.",
                11, "#c5d7e5"
            )

        button_y = height - 88

        self.add_button(
            x1 + 22, button_y,
            92, 35,
            "OLDER",
            lambda: self.analytics_scroll_records(visible)
        )

        self.add_button(
            x1 + 122, button_y,
            92, 35,
            "NEWER",
            lambda: self.analytics_scroll_records(-visible)
        )

        self.draw_text(
            x1 + 228,
            button_y + 17,
            f"{len(filtered)} matching records",
            9, "#9fc7db", "w"
        )

    def draw_analytics(self, width, height):
        backend = self.analytics_get_backend()

        if self.analytics_source == "LIVE":
            backend.load_live_data()

        report = backend.generate_report(live=False)
        records = backend.records

        self.draw_menu_background(width, height)

        cx = width / 2
        panel_width = min(width - 36, 1100)

        x1 = cx - panel_width / 2
        x2 = cx + panel_width / 2

        self.canvas.create_rectangle(
            x1, 14,
            x2, height - 14,
            fill="#0c1727",
            outline="#426782",
            width=2,
            tags="ui"
        )

        self.draw_text(
            x1 + 22, 29,
            "SKYNET / AI PERFORMANCE ANALYTICS",
            18, "#e8f6ff", "nw", True
        )

        self.draw_text(
            x1 + 22, 60,
            "AUTONOMOUS AGENTS  /  DECISIONS  /  EXPERIMENT DATA",
            9, "#7cc6db", "nw"
        )

        button_y = 87

        self.add_button(
            x1 + 22, button_y,
            116, 33,
            "OVERVIEW",
            lambda: self.analytics_select_page("OVERVIEW"),
            fill=(
                "#23526a"
                if self.analytics_page == "OVERVIEW"
                else "#172b40"
            )
        )

        self.add_button(
            x1 + 146, button_y,
            135, 33,
            "DECISION LOGS",
            lambda: self.analytics_select_page("LOGS"),
            fill=(
                "#23526a"
                if self.analytics_page == "LOGS"
                else "#172b40"
            )
        )

        self.add_button(
            x2 - 116, button_y,
            94, 33,
            "BACK",
            self.back_from_submenu
        )

        self.add_button(
            x1 + 22, 131,
            105, 31,
            "LIVE DATA",
            self.analytics_live,
            fill=(
                "#1c5265"
                if self.analytics_source == "LIVE"
                else "#172b40"
            )
        )

        self.add_button(
            x1 + 135, 131,
            135, 31,
            "LATEST SAVED",
            self.analytics_saved,
            fill=(
                "#1c5265"
                if self.analytics_source == "SAVED"
                else "#172b40"
            )
        )

        self.add_button(
            x1 + 278, 131,
            150, 31,
            "EXPORT REPORT",
            self.analytics_export
        )

        if self.analytics_page == "LOGS":
            self.analytics_draw_logs(
                x1, x2, height, records
            )
        else:
            self.analytics_draw_overview(
                x1, x2, height, report
            )

        footer_y = height - 30

        self.canvas.create_line(
            x1 + 22,
            footer_y - 10,
            x2 - 22,
            footer_y - 10,
            fill="#3e6079",
            tags="ui"
        )

        activity = report["activity"]

        status = self.analytics_notice or (
            f"SOURCE: {self.analytics_source}   |   "
            f"RECORDS: {activity['total_records']}   |   "
            f"{activity['records_per_second']:.2f} "
            "recorded actions/sec"
        )

        self.draw_text(
            x1 + 22,
            footer_y,
            status[:110],
            9, "#94b8c9", "nw"
        )
