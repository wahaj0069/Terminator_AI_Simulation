
import tkinter as tk
import time
import math
from pathlib import Path

from config import WINDOW_TITLE, WINDOW_WIDTH, WINDOW_HEIGHT

from world.environment import Environment
from graphics.renderer import CityRenderer
from graphics.combat_effects import CombatEffectsManager
from graphics.atmosphere import CityAtmosphere

from simulation.protector_engine import ProtectorSimulationEngine as SimulationEngine
from simulation.mission_system import MissionSystem

from ui.main_menu import MainMenuUI
from ui.analytics_screen import AnalyticsScreenUI
from ui.experiments_screen import ExperimentsScreenUI
from ui.settings_screen import SettingsScreenUI
from ui.controls_screen import ControlsScreenUI
from ui.pause_screen import PauseScreenUI
from ui.end_screen import EndScreenUI
from ui.hud import HUDUI
from ui.ui_helpers import UIHelpers
from ui.gameplay_renderer import GameplayRendererUI
from ui.health_zone import HealthZoneUI


class TerminatorSimulation(
    MainMenuUI,
    AnalyticsScreenUI,
    ExperimentsScreenUI,
    SettingsScreenUI,
    ControlsScreenUI,
    PauseScreenUI,
    EndScreenUI,
    HUDUI,
    GameplayRendererUI,
    HealthZoneUI,
    UIHelpers
):
#created windows func
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(WINDOW_TITLE)

        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()

        w = min(
            WINDOW_WIDTH,
            max(960, sw - 120)
        )

        h = min(
            WINDOW_HEIGHT,
            max(600, sh - 150)
        )

        self.root.geometry(f"{w}x{h}")
        self.root.minsize(900, 550)
        self.root.configure(bg="#0b111b")

        self.fullscreen = False
        self.mode = "game"
        self.screen = "menu"
        self.submenu_return = "menu"

        self.keys = set()
        self.buttons = []

        self.show_ai_panel = True

        self.assets_dir = (
            Path(__file__).resolve().parent / "assets"
        )

        self.menu_photo = None
        self.menu_source = None
        self.logo_photo = None
        self.image_dimensions = None

        self.environment = Environment()
        self.engine = SimulationEngine(self.environment)

        self.analytics_setup()
        self.experiments_setup()

        self.mission = MissionSystem(self.engine)
        self.atmosphere = CityAtmosphere(self.environment)

        self.combat_effects = CombatEffectsManager()
        self.combat_effects.register_agents(self.engine.agents)

        self.canvas = tk.Canvas(
            self.root,
            bg="#0b111b",
            highlightthickness=0,
            bd=0
        )

        self.canvas.pack(
            fill="both",
            expand=True
        )

        self.renderer = CityRenderer(
            self.canvas,
            self.environment
        )

        self.city_ready = False
        self.city_width = 0
        self.city_height = 0

        self.world_scale = 1.0
        self.world_offset_x = 0.0
        self.world_offset_y = 0.0

        self.minimap_image = None
        self.create_minimap_image()

        self.animation_time = 0.0
        self.pickup_effects = []
        self.last_collected = 0

        self.last_time = time.perf_counter()

        self.canvas.bind(
            "<Button-1>",
            self.handle_click
        )

        self.root.bind(
            "<KeyPress>",
            self.key_down
        )

        self.root.bind(
            "<KeyRelease>",
            self.key_up
        )

        self.root.bind(
            "<FocusOut>",
            self.clear_keys
        )

        self.root.bind(
            "<F11>",
            self.toggle_fullscreen
        )

        self.root.bind(
            "<Escape>",
            self.escape_key
        )

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.close_game
        )

        self.root.after(33, self.update_loop)

    def draw_main_menu(self, width, height):
        self.draw_menu_background(width, height)

        center = width / 2
        compact = height < 720

        if compact:
            title_y = max(48, height * 0.10)
            title_size = 27
            subtitle_size = 17
            button_height = 34
            button_gap = 5
            button_start = title_y + 112

        else:
            title_y = max(76, height * 0.13)
            title_size = 34
            subtitle_size = 22
            button_height = 42
            button_gap = 8
            button_start = title_y + 130

        button_width = min(330, width * 0.48)

        self.draw_text(
            center,
            title_y,
            "TERMINATOR 2",
            title_size,
            "#f4f7fc",
            bold=True
        )

        self.draw_text(
            center,
            title_y + (38 if compact else 47),
            "JUDGEMENT DAY",
            subtitle_size,
            "#ff5967",
            bold=True
        )

        self.draw_text(
            center,
            title_y + (70 if compact else 83),
            "AI SURVIVAL GAME",
            12,
            "#8acde8",
            bold=True
        )

        options = [
            (
                "START GAME",
                lambda: self.start_game("game")
            ),
            (
                "AI SIMULATION",
                lambda: self.start_game("ai")
            ),
            (
                "AI ANALYTICS",
                lambda: self.open_submenu("analytics")
            ),
            (
                "AI EXPERIMENTS",
                lambda: self.open_submenu("experiments")
            ),
            (
                "CONTROLS",
                lambda: self.open_submenu("controls")
            ),
            (
                "SETTINGS",
                lambda: self.open_submenu("settings")
            ),
            (
                "EXIT",
                self.close_game
            )
        ]

        available_bottom = height - 98

        required_height = (
            len(options) * button_height
            + (len(options) - 1) * button_gap
        )

        if button_start + required_height > available_bottom:
            button_start = max(
                title_y + 90,
                available_bottom - required_height
            )

        for index, (label, action) in enumerate(options):
            button_y = (
                button_start
                + index * (button_height + button_gap)
            )

            self.add_button(
                center - button_width / 2,
                button_y,
                button_width,
                button_height,
                label,
                action,
                fill="#12253a",
                outline="#5b99bd"
            )

        self.canvas.create_rectangle(
            0,
            height - 94,
            width,
            height,
            fill="#08111e",
            outline="",
            tags="ui"
        )

        self.draw_text(
            center,
            height - 69,
            "DEVELOPED BY WAHAJ IBN E ZAHID (2511698)",
            11,
            "#e8f3ff",
            bold=True
        )

        self.draw_text(
            center,
            height - 47,
            "ST MARY'S UNIVERSITY  |  CPS5002 ARTIFICIAL INTELLIGENCE",
            9,
            "#a5c0d1"
        )

        self.draw_text(
            center,
            height - 20,
            "I didn't fix the bug. The bug felt sorry for me and left.",
            9,
            "#8a9cac"
        )

    def close_game(self):
        if self.engine.ai_logger.decisions:
            try:
                self.engine.export_ai_logs()
            except OSError as error:
                print("Could not save AI logs:", error)

        self.root.destroy()

    def toggle_fullscreen(self, event=None):
        self.fullscreen = not self.fullscreen

        self.root.attributes(
            "-fullscreen",
            self.fullscreen
        )

    def escape_key(self, event=None):
        if self.fullscreen:
            self.fullscreen = False

            self.root.attributes(
                "-fullscreen",
                False
            )

        elif self.screen == "playing":
            self.open_pause_menu()

        elif self.screen == "pause":
            self.resume_game()

        elif self.screen in (
            "settings",
            "controls",
            "analytics",
            "experiments"
        ):
            self.back_from_submenu()

    def clear_keys(self, event=None):
        self.keys.clear()

    def key_down(self, event):
        key = event.keysym.lower()

        if key in self.keys:
            return

        self.keys.add(key)

        if self.screen == "playing":
            if key in ("m", "space"):
                self.open_pause_menu()

            elif key == "r":
                self.restart_game()

            elif self.mode != "game" and key == "p":
                self.toggle_simulation_pause()

            elif self.mode != "game" and key == "f":
                self.cycle_simulation_speed()

            elif self.mode != "game" and key == "i":
                self.toggle_ai_panel()

    def key_up(self, event):
        self.keys.discard(event.keysym.lower())

    def start_game(self, mode):
        self.mode = mode

        self.engine.reset()

        self.engine.set_player_controlled(
            mode == "game"
        )

        self.engine.start()
        self.reset_visual_systems()

    def reset_visual_systems(self):
        self.mission.reset()
        self.atmosphere.reset()

        self.combat_effects.reset()
        self.combat_effects.register_agents(
            self.engine.agents
        )

        self.keys.clear()
        self.screen = "playing"

        self.animation_time = 0.0
        self.pickup_effects = []
        self.last_collected = 0

        self.last_time = time.perf_counter()

    def restart_game(self):
        self.start_game(self.mode)

    def replay_simulation_seed(self):
        if self.mode == "game":
            self.restart_game()
            return

        status = self.engine.get_scenario_status()

        scenario_id = status.get("scenario_id")
        seed = status.get("seed")

        if scenario_id is None:
            self.restart_game()
            return

        self.engine.load_specific_scenario(
            scenario_id,
            seed
        )

        self.engine.start()
        self.reset_visual_systems()

    def toggle_simulation_pause(self):
        if (
            self.mode == "game"
            or self.screen != "playing"
            or self.engine.finished
        ):
            return

        if self.engine.paused:
            self.engine.resume()
            self.last_time = time.perf_counter()
        else:
            self.engine.pause()

        self.keys.clear()

    def cycle_simulation_speed(self):
        if self.mode == "game":
            return

        speeds = [0.5, 1.0, 2.0, 3.0]
        current = self.engine.speed_multiplier

        index = min(
            range(len(speeds)),
            key=lambda i: abs(speeds[i] - current)
        )

        self.engine.set_speed(
            speeds[(index + 1) % len(speeds)]
        )

    def toggle_ai_panel(self):
        self.show_ai_panel = not self.show_ai_panel

    def change_speed(self, amount):
        self.engine.set_speed(
            self.engine.speed_multiplier + amount
        )

    def open_pause_menu(self):
        if self.screen != "playing":
            return

        self.engine.pause()
        self.screen = "pause"
        self.keys.clear()

    def resume_game(self):
        self.engine.resume()
        self.screen = "playing"
        self.keys.clear()

        self.last_time = time.perf_counter()

    def main_menu(self):
        if self.engine.running:
            self.engine.pause()

        self.screen = "menu"
        self.keys.clear()
        self.city_ready = False

    def open_submenu(self, name):
        self.submenu_return = (
            "pause"
            if self.screen == "pause"
            else "menu"
        )

        self.screen = name
        self.keys.clear()

        if name == "analytics":
            self.analytics_scroll = 0
            self.analytics_notice = ""

        elif name == "experiments":
            self.experiments_refresh()

    def back_from_submenu(self):
        self.screen = self.submenu_return

    def draw_simulation_controls(self, width, height):
        if (
            self.mode == "game"
            or self.screen != "playing"
        ):
            return

        status = self.engine.get_scenario_status()

        scenario_name = status.get(
            "scenario",
            "UNKNOWN SCENARIO"
        )

        run_number = status.get("run_number", 0)
        seed = status.get("seed", "-")
        profile = status.get("strategy", "-")

        self.canvas.create_rectangle(
            width / 2 - 275,
            49,
            width / 2 + 275,
            82,
            fill="#0b1928",
            outline="#3b7791",
            width=1,
            tags="ui"
        )

        self.canvas.create_text(
            width / 2,
            59,
            text=f"AI SIMULATION  |  {scenario_name}",
            fill="#7deaff",
            font=("Consolas", 10, "bold"),
            tags="ui"
        )

        self.canvas.create_text(
            width / 2,
            74,
            text=(
                f"RUN {run_number}  |  "
                f"SEED {seed}  |  "
                f"PROFILE {str(profile).upper()}"
            ),
            fill="#a8c7d9",
            font=("Consolas", 8),
            tags="ui"
        )

        panel_width = 646
        left = (width - panel_width) / 2
        top = height - 53

        self.canvas.create_rectangle(
            left,
            top,
            left + panel_width,
            top + 46,
            fill="#071523",
            outline="#477a98",
            width=2,
            tags="ui"
        )

        pause_label = (
            "RESUME" if self.engine.paused else "PAUSE"
        )

        pause_fill = (
            "#174a40" if self.engine.paused else "#153750"
        )

        buttons = [
            (
                pause_label,
                94,
                self.toggle_simulation_pause,
                pause_fill,
                "#65cafa"
            ),
            (
                "NEW RUN",
                112,
                self.restart_game,
                "#183249",
                "#63b7e7"
            ),
            (
                "REPLAY SEED",
                128,
                self.replay_simulation_seed,
                "#1c3449",
                "#6da8d4"
            ),
            (
                f"SPEED {self.engine.speed_multiplier:g}X",
                112,
                self.cycle_simulation_speed,
                "#20394a",
                "#6ddddd"
            ),
            (
                "MAIN MENU",
                126,
                self.main_menu,
                "#352435",
                "#df779e"
            )
        ]

        gap = 8

        total = (
            sum(item[1] for item in buttons)
            + gap * (len(buttons) - 1)
        )

        button_x = (width - total) / 2

        for (
            label,
            button_width,
            action,
            fill,
            outline
        ) in buttons:
            self.add_button(
                button_x,
                top + 7,
                button_width,
                32,
                label,
                action,
                fill=fill,
                outline=outline
            )

            button_x += button_width + gap

        if self.engine.paused:
            self.canvas.create_rectangle(
                width / 2 - 112,
                height / 2 - 28,
                width / 2 + 112,
                height / 2 + 28,
                fill="#0a1929",
                outline="#74d8f2",
                width=2,
                tags="ui"
            )

            self.canvas.create_text(
                width / 2,
                height / 2,
                text="SIMULATION PAUSED",
                fill="#a8f2ff",
                font=("Consolas", 13, "bold"),
                tags="ui"
            )

    def draw_ai_decision_panel(self, width, height):
        if (
            self.mode == "game"
            or self.screen != "playing"
        ):
            return

        panel_width = 284
        x = width - panel_width - 12
        y = 117

        if not self.show_ai_panel:
            self.add_button(
                width - 125,
                117,
                113,
                28,
                "SHOW AI [I]",
                self.toggle_ai_panel,
                fill="#102b3b",
                outline="#5abbd4"
            )
            return

        stats = self.engine.get_statistics()
        data = stats.get("john_utility", {})

        perception = getattr(
            self.engine,
            "john_perception",
            {}
        )

        scores = data.get(
            "candidate_scores",
            {}
        )

        current_action = (
            data.get("action") or "ANALYSING"
        )

        current_score = data.get("score")
        plan_changes = data.get("plan_changes", 0)

        john = self.engine.john

        enemy_distance = perception.get(
            "enemy_distance"
        )

        if (
            enemy_distance is None
            or not math.isfinite(enemy_distance)
        ):
            enemy_text = "NOT DETECTED"
            enemy_color = "#6cdaaa"
        else:
            enemy_text = f"{enemy_distance:.1f} CELLS"

            if enemy_distance <= 5:
                enemy_color = "#ff777d"
            elif enemy_distance <= 10:
                enemy_color = "#ffd17e"
            else:
                enemy_color = "#79eac3"

        entries = sorted(
            scores.items(),
            key=lambda item: item[1],
            reverse=True
        )[:7]

        panel_height = min(
            219 + len(entries) * 27,
            max(225, height - y - 76)
        )

        x2 = x + panel_width
        y2 = y + panel_height

        self.canvas.create_rectangle(
            x + 4,
            y + 5,
            x2 + 4,
            y2 + 5,
            fill="#030b13",
            outline="",
            tags="ui"
        )

        self.canvas.create_rectangle(
            x,
            y,
            x2,
            y2,
            fill="#0a1726",
            outline="#347f9c",
            width=2,
            tags="ui"
        )

        self.canvas.create_rectangle(
            x,
            y,
            x2,
            y + 34,
            fill="#133046",
            outline="",
            tags="ui"
        )

        self.canvas.create_text(
            x + 12,
            y + 11,
            text="JOHN // AI REASONING",
            anchor="nw",
            fill="#87ecff",
            font=("Consolas", 11, "bold"),
            tags="ui"
        )

        self.add_button(
            x2 - 63,
            y + 5,
            56,
            25,
            "HIDE",
            self.toggle_ai_panel,
            fill="#1a394e",
            outline="#5388a4"
        )

        self.canvas.create_text(
            x + 12,
            y + 49,
            text="CURRENT DECISION",
            anchor="nw",
            fill="#8faabd",
            font=("Consolas", 8, "bold"),
            tags="ui"
        )

        self.canvas.create_text(
            x + 12,
            y + 67,
            text=current_action.replace("_", " ")[:26],
            anchor="nw",
            fill="#68ffab",
            font=("Consolas", 13, "bold"),
            tags="ui"
        )

        score_text = (
            "--"
            if current_score is None
            else f"{current_score:.1f}"
        )

        self.canvas.create_text(
            x2 - 13,
            y + 67,
            text=score_text,
            anchor="ne",
            fill="#e8f7ff",
            font=("Consolas", 11, "bold"),
            tags="ui"
        )

        self.canvas.create_line(
            x + 12,
            y + 96,
            x2 - 12,
            y + 96,
            fill="#2e5267",
            tags="ui"
        )

        observations = [
            (
                "HEALTH",
                f"{john.health:.0f}/{john.max_health:.0f}",
                "#6af3a6"
            ),
            (
                "ENERGY",
                f"{john.energy:.0f}/{john.max_energy:.0f}",
                "#65ceff"
            ),
            (
                "T-1000 DISTANCE",
                enemy_text,
                enemy_color
            ),
            (
                "STRATEGY CHANGES",
                str(plan_changes),
                "#f2d38d"
            )
        ]

        for index, (label, value, color) in enumerate(
            observations
        ):
            oy = y + 107 + index * 20

            self.canvas.create_text(
                x + 12,
                oy,
                text=label,
                anchor="nw",
                fill="#99adbc",
                font=("Consolas", 8),
                tags="ui"
            )

            self.canvas.create_text(
                x2 - 12,
                oy,
                text=value,
                anchor="ne",
                fill=color,
                font=("Consolas", 8, "bold"),
                tags="ui"
            )

        divider_y = y + 190

        self.canvas.create_line(
            x + 12,
            divider_y,
            x2 - 12,
            divider_y,
            fill="#2e5267",
            tags="ui"
        )

        self.canvas.create_text(
            x + 12,
            divider_y + 10,
            text="UTILITY SCORE COMPARISON",
            anchor="nw",
            fill="#8ae3fb",
            font=("Consolas", 9, "bold"),
            tags="ui"
        )

        if not entries:
            self.canvas.create_text(
                x + 12,
                divider_y + 36,
                text="WAITING FOR FIRST AI DECISION",
                anchor="nw",
                fill="#9ab0c1",
                font=("Consolas", 8),
                tags="ui"
            )
        else:
            values = [
                float(value)
                for _, value in entries
            ]

            lower = min(values + [0.0])
            upper = max(values + [0.0])
            span = max(1.0, upper - lower)

            for index, (action, score) in enumerate(
                entries
            ):
                sy = divider_y + 33 + index * 27

                if sy + 25 > y2 - 7:
                    break

                selected = (
                    action == current_action
                )

                name_color = (
                    "#83ffb4" if selected else "#c4d5e0"
                )

                bar_color = (
                    "#47df94" if selected else "#388dbb"
                )

                self.canvas.create_text(
                    x + 12,
                    sy,
                    text=action.replace("_", " ")[:22],
                    anchor="nw",
                    fill=name_color,
                    font=(
                        "Consolas",
                        8,
                        "bold" if selected else "normal"
                    ),
                    tags="ui"
                )

                self.canvas.create_text(
                    x2 - 12,
                    sy,
                    text=f"{score:.1f}",
                    anchor="ne",
                    fill=name_color,
                    font=("Consolas", 8, "bold"),
                    tags="ui"
                )

                bar_x = x + 12
                bar_y = sy + 16
                bar_width = panel_width - 24

                fraction = max(
                    0.0,
                    min(
                        1.0,
                        (float(score) - lower) / span
                    )
                )

                self.canvas.create_rectangle(
                    bar_x,
                    bar_y,
                    bar_x + bar_width,
                    bar_y + 4,
                    fill="#1b3140",
                    outline="",
                    tags="ui"
                )

                self.canvas.create_rectangle(
                    bar_x,
                    bar_y,
                    bar_x + bar_width * fraction,
                    bar_y + 4,
                    fill=bar_color,
                    outline="",
                    tags="ui"
                )

        self.canvas.create_text(
            x + 12,
            y2 - 9,
            text="LIVE DATA  |  PRESS I TO HIDE",
            anchor="sw",
            fill="#668da5",
            font=("Consolas", 8),
            tags="ui"
        )

    def render(self):
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()

        if width <= 1 or height <= 1:
            return

        if self.screen in (
            "menu",
            "settings",
            "controls",
            "analytics",
            "experiments"
        ):
            self.canvas.delete("all")
            self.buttons = []
            self.city_ready = False

            if self.screen == "menu":
                self.draw_main_menu(
                    width,
                    height
                )

            elif self.screen == "settings":
                self.draw_settings(
                    width,
                    height
                )

            elif self.screen == "analytics":
                self.draw_analytics(
                    width,
                    height
                )

            elif self.screen == "experiments":
                self.draw_experiments(
                    width,
                    height
                )

            elif self.screen == "controls":
                self.draw_controls(
                    width,
                    height
                )

            return

        self.prepare_city(
            width,
            height
        )

        self.canvas.delete("dynamic")
        self.canvas.delete("ui")
        self.buttons = []

        self.atmosphere.draw(
            self.canvas,
            self.world_to_screen,
            self.world_scale
        )

        self.draw_energy_orbs()
        self.draw_health_zone()
        self.draw_sarah_shield()

        for agent in self.engine.agents:
            self.draw_agent(agent)

        self.combat_effects.draw(
            self.canvas,
            self.world_to_screen,
            self.world_scale
        )

        self.draw_pickup_effects()
        self.draw_hud(width, height)

        self.combat_effects.draw_screen_flash(
            self.canvas,
            width,
            height
        )

        if self.screen == "pause":
            self.draw_pause_menu(
                width,
                height
            )

        elif self.screen == "finished":
            self.draw_end_screen(
                width,
                height
            )

        else:
            self.draw_simulation_controls(
                width,
                height
            )

            self.draw_ai_decision_panel(
                width,
                height
            )

    def update_loop(self):
        now = time.perf_counter()

        delta_time = min(
            now - self.last_time,
            0.05
        )

        self.last_time = now

        if (
            self.screen == "playing"
            and not self.engine.paused
        ):
            self.animation_time += delta_time

            self.atmosphere.update(
                delta_time
            )

            if self.mode == "game":
                self.engine.move_player(
                    self.keys,
                    delta_time
                )

            self.engine.update(delta_time)
            self.mission.update(delta_time)

            self.combat_effects.detect_damage(
                self.engine
            )

            self.combat_effects.update(
                delta_time
            )

            self.update_pickup_effects(
                delta_time
            )

            if self.engine.finished:
                self.screen = "finished"
                self.keys.clear()

        self.render()

        self.root.after(
            33,
            self.update_loop
        )

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = TerminatorSimulation()
    app.run()
