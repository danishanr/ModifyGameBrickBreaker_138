import tkinter as tk
import random

# ============================================================
#  GAME OBJECT (BASE)
# ============================================================
class GameObject(object):
    def __init__(self, canvas, item):
        self.canvas = canvas
        self.item = item

    def get_position(self):
        return self.canvas.coords(self.item)

    def move(self, x, y):
        self.canvas.move(self.item, x, y)

    def delete(self):
        self.canvas.delete(self.item)


# ============================================================
#  BALL (RETRO NEON BALL)
# ============================================================
class Ball(GameObject):
    def __init__(self, canvas, x, y):
        self.radius = 10
        self.direction = [1, -1]
        self.speed = 6

        # Ball with neon outer glow (fake using outline)
        item = canvas.create_oval(
            x - self.radius, y - self.radius,
            x + self.radius, y + self.radius,
            fill="white", outline="#00FFFF", width=3
        )
        super().__init__(canvas, item)

    def update(self):
        coords = self.get_position()
        width = self.canvas.winfo_width()

        if coords[0] <= 0 or coords[2] >= width:
            self.direction[0] *= -1

        if coords[1] <= 0:
            self.direction[1] *= -1

        x = self.direction[0] * self.speed
        y = self.direction[1] * self.speed
        self.move(x, y)

    def collide(self, objects):
        coords = self.get_position()
        xmid = (coords[0] + coords[2]) / 2

        if len(objects) > 1:
            self.direction[1] *= -1

        elif len(objects) == 1:
            obj = objects[0]
            ocoords = obj.get_position()

            if xmid > ocoords[2]:
                self.direction[0] = 1
            elif xmid < ocoords[0]:
                self.direction[0] = -1
            else:
                self.direction[1] *= -1

        for obj in objects:
            if isinstance(obj, Brick):
                obj.hit()


# ============================================================
#  PADDLE (RETRO 3D)
# ============================================================
class Paddle(GameObject):
    def __init__(self, canvas, x, y):
        self.width = 90
        self.height = 15

        # Shadow (3D effect)
        self.shadow = canvas.create_rectangle(
            x - self.width/2 + 4, y - self.height/2 + 4,
            x + self.width/2 + 4, y + self.height/2 + 4,
            fill="#222222", outline=""
        )

        # Main paddle
        item = canvas.create_rectangle(
            x - self.width/2, y - self.height/2,
            x + self.width/2, y + self.height/2,
            fill="#FFB300", outline="#FFEA00", width=3
        )

        self.ball = None
        super().__init__(canvas, item)

    def move(self, offset):
        coords = self.get_position()
        width = self.canvas.winfo_width()

        if coords[0] + offset >= 0 and coords[2] + offset <= width:
            self.canvas.move(self.shadow, offset, 0)  # move shadow
            super().move(offset, 0)

            if self.ball:
                self.ball.move(offset, 0)

    def set_ball(self, ball):
        self.ball = ball


# ============================================================
#  BRICK (RETRO 3D BLOCK)
# ============================================================
class Brick(GameObject):
    COLORS = {1:"#3F51B5", 2:"#E91E63", 3:"#4CAF50"}

    def __init__(self, canvas, x, y, hits, game):
        self.width = 75
        self.height = 20
        self.hits = hits
        self.game = game

        color = Brick.COLORS[hits]

        # SHADOW (Arcade 3D)
        self.shadow = canvas.create_rectangle(
            x - self.width/2 + 4, y - self.height/2 + 4,
            x + self.width/2 + 4, y + self.height/2 + 4,
            fill="#111111", outline=""
        )

        # Main brick
        item = canvas.create_rectangle(
            x - self.width/2, y - self.height/2,
            x + self.width/2, y + self.height/2,
            fill=color, outline="#FFFFFF", width=2,
            tags="brick"
        )

        super().__init__(canvas, item)

    def hit(self):
        self.hits -= 1
        self.game.score += 10
        self.game.update_score_text()

        if self.hits == 0:
            self.canvas.delete(self.shadow)
            self.explode_effect()
            self.delete()
        else:
            self.canvas.itemconfig(self.item, fill=Brick.COLORS[self.hits])

    def explode_effect(self):
        x1, y1, x2, y2 = self.get_position()
        for _ in range(8):
            sz = random.randint(3, 6)
            px = random.randint(int(x1), int(x2))
            py = random.randint(int(y1), int(y2))

            part = self.canvas.create_rectangle(
                px, py, px+sz, py+sz,
                fill="#FFFF00", outline=""
            )
            self.canvas.after(120, lambda p=part: self.canvas.delete(p))


# ============================================================
#  GAME (RETRO ARCADE STYLE)
# ============================================================
class Game(tk.Frame):
    def __init__(self, master):
        super().__init__(master)

        self.lives = 3
        self.width = 610
        self.height = 400
        self.score = 0
        self.level = 1

        # Retro arcade background
        self.canvas = tk.Canvas(
            self, bg="#0A0A0A",
            width=self.width, height=self.height
        )
        self.canvas.pack()
        self.pack()

        self.items = {}

        # Paddle
        self.paddle = Paddle(self.canvas, self.width/2, 350)
        self.items[self.paddle.item] = self.paddle

        # Load level 1
        self.load_level(1)

        self.hud = None
        self.score_text = None
        self.level_text = None

        self.setup_game()

        self.canvas.focus_set()
        self.canvas.bind("<Left>", lambda _: self.paddle.move(-15))
        self.canvas.bind("<Right>", lambda _: self.paddle.move(15))

    # ======================================================
    # LEVEL BUILDER (1–3)
    # ======================================================
    def load_level(self, level):
        for item in self.canvas.find_withtag("brick"):
            self.canvas.delete(item)

        pattern = {
            1: [3,2,1],
            2: [1,2,3,2,1],
            3: [3,3,2,2,1,1]
        }

        y = 60
        for row_hits in pattern[level]:
            for x in range(5, self.width - 5, 75):
                self.add_brick(x + 37, y, row_hits)
            y += 25

    # ======================================================
    def setup_game(self):
        self.add_ball()
        self.update_lives_text()
        self.update_score_text()
        self.update_level_text()

        self.text = self.draw_text(300, 200, "Press SPACE to start")
        self.canvas.bind("<space>", lambda _: self.start_game())

    def add_ball(self):
        if hasattr(self, "ball") and self.ball:
            self.ball.delete()

        px1, py1, px2, py2 = self.paddle.get_position()
        mid = (px1 + px2)/2
        self.ball = Ball(self.canvas, mid, 330)
        self.paddle.set_ball(self.ball)

    def add_brick(self, x, y, hits):
        brick = Brick(self.canvas, x, y, hits, self)
        self.items[brick.item] = brick

    # HUD -------------------------------------------------
    def draw_text(self, x, y, text, size="24"):
        return self.canvas.create_text(
            x, y, text=text, fill="#00E5FF",
            font=("Press Start 2P", size)
        )

    def update_lives_text(self):
        text = f"LIVES: {self.lives}"
        if not self.hud:
            self.hud = self.draw_text(70, 20, text, 12)
        else:
            self.canvas.itemconfig(self.hud, text=text)

    def update_score_text(self):
        text = f"SCORE: {self.score}"
        if not self.score_text:
            self.score_text = self.draw_text(500, 20, text, 12)
        else:
            self.canvas.itemconfig(self.score_text, text=text)

    def update_level_text(self):
        text = f"LEVEL {self.level}"
        if not self.level_text:
            self.level_text = self.draw_text(300, 20, text, 12)
        else:
            self.canvas.itemconfig(self.level_text, text=text)

    # ------------------------------------------------------
    def start_game(self):
        self.canvas.unbind("<space>")
        self.canvas.delete(self.text)
        self.paddle.ball = None
        self.game_loop()

    def game_loop(self):
        self.check_collisions()
        brick_count = len(self.canvas.find_withtag("brick"))

        if brick_count == 0:  # next level
            self.level += 1
            if self.level > 3:
                self.draw_text(300, 200, "GAME COMPLETED!")
                return

            self.load_level(self.level)
            self.update_level_text()
            self.after(800, self.setup_game)

        elif self.ball.get_position()[3] >= self.height:
            self.lives -= 1
            self.update_lives_text()

            if self.lives < 0:
                self.draw_text(300, 200, "GAME OVER")
            else:
                self.after(800, self.setup_game)
        else:
            self.ball.update()
            self.after(40, self.game_loop)

    def check_collisions(self):
        coords = self.ball.get_position()
        touching = self.canvas.find_overlapping(*coords)

        objects = [self.items[x] for x in touching if x in self.items]
        self.ball.collide(objects)


# ============================================================
#  RUN GAME
# ============================================================
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Retro Arcade Brick Breaker")
    game = Game(root)
    game.mainloop()