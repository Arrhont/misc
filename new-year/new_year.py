#!/usr/bin/env python3

import math
import os
import random
import shutil
import sys
import time


PALETTE = ("91", "93", "92", "96", "94", "95")
SLEIGH = (
    "    o_          Y        Y",
    "  __/|__       /o>      /o>",
    " /_*___/=======/|=======/|",
    "  \\________/   / \\      / \\ ",
)


class Scene:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.ground = height - 3
        self.random = random.Random(2027)
        self.stars = [
            (self.random.randrange(width), self.random.randrange(self.ground),
             self.random.random() * math.tau)
            for _ in range(width * height // 40)
        ]
        self.fireworks = []
        self.next_launch = 0.1
        self.launch_left = True
        sky_height = 4 if height < 20 else 7
        self.tree_height = min(23, self.ground - sky_height - 1, width // 2)
        self.tree_top = self.ground - self.tree_height - 1
        self.center = width // 2
        self.cells = []

    def put(self, x, y, char, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            self.cells[y][x] = (char, color)

    def launch(self, now):
        low, high = (0.12, 0.39) if self.launch_left else (0.61, 0.88)
        self.launch_left = not self.launch_left
        x = self.width * self.random.uniform(low, high)
        y = self.ground * self.random.uniform(0.20, 0.49)
        bursts = [
            (math.cos(angle) * speed * 1.8, math.sin(angle) * speed)
            for angle, speed in (
                (math.tau * i / 34, self.random.uniform(3.0, 7.0))
                for i in range(34)
            )
        ]
        self.fireworks.append((now, x, y, self.random.choice(PALETTE), bursts))
        self.next_launch = now + self.random.uniform(0.65, 1.15)

    def draw_fireworks(self, now):
        self.fireworks = [burst for burst in self.fireworks if now - burst[0] < 2.4]
        if now >= self.next_launch:
            self.launch(now)

        for start, x, y, color, particles in self.fireworks:
            age = now - start
            if age < 0.65:
                for trail in range(3):
                    progress = max(0, age / 0.65 - trail * 0.085)
                    row = round(y + (self.ground - 1 - y) * (1 - progress) ** 1.3)
                    self.put(round(x), row, "|" if trail == 0 else ".", "93")
                continue

            elapsed = age - 0.65
            for index, (vx, vy) in enumerate(particles):
                if elapsed > 1.0 and (index + int(now * 12)) % 4 == 0:
                    continue
                row = round(y + vy * elapsed + 1.7 * elapsed ** 2)
                col = round(x + vx * elapsed)
                spark = "*" if elapsed < 0.35 else "+" if elapsed < 0.9 else "."
                if row < self.ground:
                    self.put(col, row, spark, color if elapsed < 1.2 else "90")

    def draw_sleigh(self, now):
        length = max(map(len, SLEIGH))
        x = int((now * 15 + length / 2) % (self.width + length + 28)) - length - 14
        y = 0 if self.height < 20 else 2 + round(math.sin(now * 1.8))
        for row, line in enumerate(SLEIGH):
            for col, char in enumerate(line):
                if char != " ":
                    color = ("91" if col < 12 else "33") if char != "=" else "93"
                    self.put(x + col, y + row, char, color)

    def draw_tree(self, now):
        x = self.center
        y = self.tree_top
        self.put(x, y, "*", "97;1" if int(now * 2) % 2 else "93;1")
        for row in range(self.tree_height):
            tier, within = divmod(row * 3, self.tree_height)
            half = 1 + tier * self.tree_height // 8
            half += within * (self.tree_height // 6 + 2) // self.tree_height
            for col in range(-half, half + 1):
                char, color = "^", "32" if (col + row) % 3 else "92"
                if col in (-half, half):
                    char = "/" if col < 0 else "\\"
                elif (col * 11 + row * 7) % 17 < 3:
                    char = "o"
                    color = PALETTE[(col * 3 + row + int(now * 2)) % len(PALETTE)]
                elif (row - col // 3) % 7 == 2:
                    char, color = "~", "33"
                self.put(x + col, y + row + 1, char, color)

        for col, char in enumerate("[#]"):
            self.put(x + col - 1, self.ground, char, "33")

        for offset, gift, color in ((-9, "[+]", "91"), (-5, "[*]", "95"),
                                    (4, "[+]", "96"), (8, "[*]", "93")):
            for col, char in enumerate(gift):
                self.put(x + offset + col, self.ground, char, color)

    def frame(self, now, use_color):
        self.cells = [[(" ", "0")] * self.width for _ in range(self.height)]
        for x, y, phase in self.stars:
            self.put(x, y, "+" if math.sin(now * 1.5 + phase) > 0.87 else ".", "90")

        self.draw_fireworks(now)
        self.draw_sleigh(now)
        for x in range(self.width):
            char = "_" if (x * 7) % 19 < 15 else "."
            self.put(x, self.ground + 1, char, "37")
        self.draw_tree(now)

        greeting = "HAPPY NEW YEAR!"
        for col, char in enumerate(greeting, (self.width - len(greeting)) // 2):
            self.put(col, self.height - 1, char, "93;1")

        return "\r\n".join(render_row(row, use_color) for row in self.cells)


def render_row(row, use_color):
    if not use_color:
        return "".join(char for char, _ in row)
    current_color = "0"
    parts = []
    for char, color in row:
        if color != current_color:
            parts.append(f"\x1b[{color}m")
            current_color = color
        parts.append(char)
    parts.append("\x1b[0m")
    return "".join(parts)


def main():
    if not sys.stdout.isatty():
        print("Запустите приложение в интерактивном терминале.", file=sys.stderr)
        return 1

    use_color = "NO_COLOR" not in os.environ
    scene = None
    size = None
    started = time.monotonic()
    try:
        sys.stdout.write("\x1b[?1049h\x1b[?25l")
        while True:
            frame_started = time.monotonic()
            columns, lines = shutil.get_terminal_size()
            if size != (columns, lines):
                size = (columns, lines)
                scene = Scene(columns - 1, lines - 1) if columns >= 34 and lines >= 16 else None
                sys.stdout.write("\x1b[2J")
            if scene is None:
                frame = "Enlarge the terminal"[:max(0, columns - 1)]
            else:
                frame = scene.frame(frame_started - started, use_color)
            sys.stdout.write("\x1b[H" + frame)
            sys.stdout.flush()
            time.sleep(max(0, 1 / 24 - (time.monotonic() - frame_started)))
    except KeyboardInterrupt:
        return 0
    finally:
        sys.stdout.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()


if __name__ == "__main__":
    sys.exit(main())
