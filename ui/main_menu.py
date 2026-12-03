
import tkinter as tk
import math


class MainMenuUI:

    def load_menu_images(self, width, height):
        if self.image_dimensions == (width, height):
            return

        self.image_dimensions = (width, height)
        self.menu_photo = None
        self.logo_photo = None

        background = self.assets_dir / "menu_background.png"
        logo = self.assets_dir / "stmarys_logo.png"

        if background.exists():
            try:
                if self.menu_source is None:
                    self.menu_source = tk.PhotoImage(
                        file=str(background),
                        master=self.root
                    )

                self.menu_photo = self.menu_source

            except tk.TclError as error:
                print("Could not load menu background:", error)

        if logo.exists():
            try:
                source = tk.PhotoImage(
                    file=str(logo),
                    master=self.root
                )

                divisor = max(
                    1,
                    math.ceil(
                        max(source.width(), source.height()) / 70
                    )
                )

                self.logo_photo = source.subsample(
                    divisor,
                    divisor
                )

            except tk.TclError as error:
                print("Could not load university logo:", error)

    def draw_menu_background(self, width, height):
        self.load_menu_images(width, height)

        self.canvas.create_rectangle(
            0, 0, width, height,
            fill="#07101c",
            outline="",
            tags="ui"
        )

        if self.menu_photo is not None:
            self.canvas.create_image(
                width / 2,
                height / 2,
                anchor="center",
                image=self.menu_photo,
                tags="ui"
            )

        else:
            for index in range(18):
                shade = 11 + index

                self.canvas.create_rectangle(
                    0,
                    height * index / 18,
                    width,
                    height * (index + 1) / 18,
                    fill=f"#{shade:02x}{shade + 5:02x}{shade + 13:02x}",
                    outline="",
                    tags="ui"
                )

    def draw_main_menu(self, width, height):
        self.draw_menu_background(width, height)

        center = width / 2
        compact = height < 680
        title_y = max(76, height * 0.15)

        self.draw_text(
            center, title_y,
            "TERMINATOR 2",
            34 if not compact else 28,
            "#f4f7fc",
            bold=True
        )

        self.draw_text(
            center, title_y + 47,
            "JUDGEMENT DAY",
            22 if not compact else 18,
            "#ff5967",
            bold=True
        )

        self.draw_text(
            center, title_y + 83,
            "AI SURVIVAL GAME",
            12, "#8acde8",
            bold=True
        )

        options = [
            ("START GAME", lambda: self.start_game("game")),
            ("AI SIMULATION", lambda: self.start_game("ai")),
            ("AI ANALYTICS", lambda: self.open_submenu("analytics")),
            ("CONTROLS", lambda: self.open_submenu("controls")),
            ("SETTINGS", lambda: self.open_submenu("settings")),
            ("EXIT", self.close_game)
        ]

        button_height = 36 if compact else 46
        button_gap = 6 if compact else 10
        first_y = title_y + (105 if compact else 135)
        button_width = min(330, width * 0.48)

        for index, (label, action) in enumerate(options):
            self.add_button(
                center - button_width / 2,
                first_y + index * (button_height + button_gap),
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

        if self.logo_photo is not None:
            self.canvas.create_image(
                16,
                height - 12,
                anchor="sw",
                image=self.logo_photo,
                tags="ui"
            )
