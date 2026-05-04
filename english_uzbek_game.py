"""
English-Uzbek Vocabulary Learning Game
A professional, interactive language learning game with spaced repetition,
multiple exercise modes, XP system, and progress tracking.
"""

import pygame
import sys
import json
import os
import random
import math
import time
from datetime import datetime, timedelta
from typing import Optional

# ─────────────────────────────────────────────
#  CONSTANTS & CONFIGURATION
# ─────────────────────────────────────────────
SCREEN_W, SCREEN_H = 1100, 720
FPS = 60
SAVE_FILE = "uzbek_progress.json"
FONT_PATH = None  # Uses system fonts

# Color Palette — deep teal / amber / slate
C_BG          = (15,  22,  35)
C_SURFACE     = (24,  36,  56)
C_CARD        = (32,  48,  72)
C_BORDER      = (55,  80, 115)
C_ACCENT      = (255, 180,  40)   # warm amber
C_ACCENT2     = (64,  210, 180)   # teal mint
C_TEXT        = (230, 238, 250)
C_TEXT_DIM    = (130, 155, 190)
C_GREEN       = ( 60, 210, 120)
C_RED         = (230,  75,  75)
C_PURPLE      = (160, 100, 240)
C_WHITE       = (255, 255, 255)
C_DARK        = (10,  15,  25)
C_BTN_HOVER   = (50,  70, 100)
C_PROGRESS    = (64,  210, 180)

# XP thresholds per level
LEVEL_XP = [0, 100, 250, 500, 900, 1400, 2200, 3200, 4500, 6000, 8000]
LEVEL_NAMES = ["Novice","Beginner","Elementary","Pre-Int","Intermediate",
               "Upper-Int","Advanced","Proficient","Expert","Master","Legend"]

# ─────────────────────────────────────────────
#  VOCABULARY LOADER  (vocabulary.txt dan o'qiydi)
# ─────────────────────────────────────────────
VOCAB_FILE = "vocabulary.txt"

def load_vocabulary(filepath=VOCAB_FILE):
    """
    vocabulary.txt faylini o'qiydi.
    Format (har so'z orasida bo'sh qator):
        EN: abandon
        UZ: tark etmoq
        EX: He decided to abandon his old habits.
    """
    if not os.path.exists(filepath):
        print("\n[XATO] '" + filepath + "' fayli topilmadi!")
        print("Iltimos, vocabulary.txt ni dastur papkasiga qo\'ying.")
        print("Format:\n  EN: so\'z\n  UZ: tarjima\n  EX: misol jumla\n")
        sys.exit(1)
    words = []
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            lines = [ln.rstrip() for ln in f]
        entry = {}
        for line in lines:
            line = line.strip()
            if not line:
                if "en" in entry and "uz" in entry:
                    entry.setdefault("sentence", "")
                    words.append(entry)
                entry = {}
            elif line.upper().startswith("EN:"):
                entry["en"] = line[3:].strip()
            elif line.upper().startswith("UZ:"):
                entry["uz"] = line[3:].strip()
            elif line.upper().startswith("EX:"):
                entry["sentence"] = line[3:].strip()
        if "en" in entry and "uz" in entry:
            entry.setdefault("sentence", "")
            words.append(entry)
    except Exception as e:
        print(f"\n[XATO] vocabulary.txt o\'qishda xato: {e}")
        sys.exit(1)
    if len(words) < 4:
        print(f"\n[XATO] Kamida 4 ta so\'z kerak. Topildi: {len(words)}")
        sys.exit(1)
    print(f"[OK] {len(words)} ta so\'z yuklandi ({filepath})")
    return words

# VOCABULARY — Game.__init__ ichida load_vocabulary() chaqirib to'ldiriladi
VOCABULARY = []


# ─────────────────────────────────────────────
#  UTILITY HELPERS
# ─────────────────────────────────────────────
def draw_rounded_rect(surface, color, rect, radius=12, border=0, border_color=None):
    pygame.draw.rect(surface, color, rect, border_radius=radius)
    if border and border_color:
        pygame.draw.rect(surface, border_color, rect, border, border_radius=radius)

def draw_text(surface, text, font, color, x, y, align="left", max_width=None):
    """Draw text with optional word-wrap."""
    if max_width:
        words = text.split()
        lines, line = [], ""
        for w in words:
            test = line + (" " if line else "") + w
            if font.size(test)[0] <= max_width:
                line = test
            else:
                if line:
                    lines.append(line)
                line = w
        lines.append(line)
        total_h = len(lines) * (font.get_linesize() + 2)
        for i, ln in enumerate(lines):
            surf = font.render(ln, True, color)
            rect = surf.get_rect()
            rect.y = y + i * (font.get_linesize() + 2)
            if align == "center":
                rect.centerx = x
            elif align == "right":
                rect.right = x
            else:
                rect.x = x
            surface.blit(surf, rect)
        return total_h
    else:
        surf = font.render(text, True, color)
        rect = surf.get_rect()
        if align == "center":
            rect.centerx = x
        elif align == "right":
            rect.right = x
        else:
            rect.x = x
        rect.y = y
        surface.blit(surf, rect)
        return rect.width

def lerp_color(c1, c2, t):
    return tuple(int(c1[i] + (c2[i]-c1[i])*t) for i in range(3))

def clamp(v, lo, hi):
    return max(lo, min(hi, v))


# ─────────────────────────────────────────────
#  SIMPLE SOUND ENGINE (no audio files needed)
# ─────────────────────────────────────────────
class SoundEngine:
    def __init__(self):
        self.enabled = True
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=512)
            self._make_samples()
        except Exception:
            self.enabled = False

    def _make_samples(self):
        import numpy as np
        sr = 44100

        def tone(freq, dur, env="hit"):
            t = np.linspace(0, dur, int(sr*dur), False)
            wave = np.sin(2*np.pi*freq*t)
            if env == "hit":
                fade = np.exp(-t*8)
            else:
                fade = np.exp(-t*3)
            wave = (wave * fade * 28000).astype(np.int16)
            return pygame.sndarray.make_sound(wave)

        try:
            self.correct = tone(880, 0.18)
            self.wrong   = tone(220, 0.25)
            self.flip    = tone(660, 0.10)
            self.level   = tone(1046, 0.4, "hold")
            self.click   = tone(440, 0.07)
        except Exception:
            self.enabled = False

    def play(self, name):
        if not self.enabled:
            return
        try:
            getattr(self, name, None) and getattr(self, name).play()
        except Exception:
            pass


# ─────────────────────────────────────────────
#  SPACED REPETITION SYSTEM
# ─────────────────────────────────────────────
class SpacedRepetitionSystem:
    """SM-2-inspired spaced repetition."""
    def __init__(self):
        self.data = {}  # word_en -> {correct, wrong, interval, next_review, ease}

    def get_entry(self, word_en):
        if word_en not in self.data:
            self.data[word_en] = {
                "correct": 0, "wrong": 0,
                "interval": 1, "ease": 2.5,
                "next_review": datetime.now().isoformat()
            }
        return self.data[word_en]

    def record(self, word_en, correct: bool):
        e = self.get_entry(word_en)
        if correct:
            e["correct"] += 1
            e["interval"] = int(e["interval"] * e["ease"])
            e["ease"] = min(3.0, e["ease"] + 0.1)
        else:
            e["wrong"] += 1
            e["interval"] = 1
            e["ease"] = max(1.3, e["ease"] - 0.2)
        e["next_review"] = (datetime.now() + timedelta(hours=e["interval"])).isoformat()
        self.data[word_en] = e

    def priority_score(self, word_en):
        """Lower score = higher priority (needs review sooner)."""
        e = self.get_entry(word_en)
        try:
            next_r = datetime.fromisoformat(e["next_review"])
            overdue = (datetime.now() - next_r).total_seconds()
        except Exception:
            overdue = 9999
        wrong_weight = e["wrong"] * 2
        correct_penalty = e["correct"] * 0.5
        return -overdue - wrong_weight + correct_penalty

    def get_sorted_words(self, words):
        return sorted(words, key=lambda w: self.priority_score(w["en"]))

    def to_dict(self):
        return self.data

    def from_dict(self, d):
        self.data = d


# ─────────────────────────────────────────────
#  WORD MANAGER
# ─────────────────────────────────────────────
class WordManager:
    def __init__(self, srs: SpacedRepetitionSystem):
        self.words = VOCABULARY.copy()
        self.srs = srs

    def get_next_word(self, exclude=None):
        pool = [w for w in self.words if not exclude or w["en"] not in exclude]
        if not pool:
            pool = self.words
        sorted_pool = self.srs.get_sorted_words(pool)
        # Weighted random: top-priority words chosen more often
        n = min(10, len(sorted_pool))
        candidates = sorted_pool[:n]
        return random.choice(candidates)

    def get_distractors(self, correct_word, n=3):
        others = [w for w in self.words if w["en"] != correct_word["en"]]
        return random.sample(others, min(n, len(others)))

    def get_random_batch(self, size=8):
        return random.sample(self.words, min(size, len(self.words)))

    def word_accuracy(self, word_en):
        e = self.srs.get_entry(word_en)
        total = e["correct"] + e["wrong"]
        return e["correct"] / total if total else 0.0

    def weak_words(self, n=10):
        scored = sorted(self.words, key=lambda w: self.word_accuracy(w["en"]))
        return scored[:n]


# ─────────────────────────────────────────────
#  BUTTON WIDGET
# ─────────────────────────────────────────────
class Button:
    def __init__(self, rect, text, color=C_CARD, text_color=C_TEXT,
                 font=None, radius=10, border_color=C_BORDER):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.color = color
        self.hover_color = C_BTN_HOVER
        self.text_color = text_color
        self.font = font
        self.radius = radius
        self.border_color = border_color
        self._hover = False
        self._flash = 0
        self._flash_color = C_GREEN

    def draw(self, surface):
        col = self.hover_color if self._hover else self.color
        if self._flash > 0:
            t = self._flash / 15
            col = lerp_color(self._flash_color, col, 1-t)
            self._flash -= 1
        draw_rounded_rect(surface, col, self.rect, self.radius, 1, self.border_color)
        if self.font:
            draw_text(surface, self.text, self.font, self.text_color,
                      self.rect.centerx, self.rect.centery - self.font.get_height()//2, "center")

    def update(self, mouse_pos):
        self._hover = self.rect.collidepoint(mouse_pos)

    def is_clicked(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                return True
        return False

    def flash(self, color=C_GREEN):
        self._flash = 15
        self._flash_color = color


# ─────────────────────────────────────────────
#  PARTICLE SYSTEM
# ─────────────────────────────────────────────
class ParticleSystem:
    def __init__(self):
        self.particles = []

    def emit(self, x, y, color, n=20):
        for _ in range(n):
            angle = random.uniform(0, 2*math.pi)
            speed = random.uniform(1, 5)
            self.particles.append({
                "x": x, "y": y,
                "vx": math.cos(angle)*speed,
                "vy": math.sin(angle)*speed,
                "life": random.randint(20, 45),
                "max_life": 45,
                "size": random.randint(3, 8),
                "color": color
            })

    def update(self):
        alive = []
        for p in self.particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["vy"] += 0.15  # gravity
            p["life"] -= 1
            if p["life"] > 0:
                alive.append(p)
        self.particles = alive

    def draw(self, surface):
        for p in self.particles:
            alpha = p["life"] / p["max_life"]
            col = lerp_color((15,22,35), p["color"], alpha)
            size = max(1, int(p["size"] * alpha))
            pygame.draw.circle(surface, col, (int(p["x"]), int(p["y"])), size)


# ─────────────────────────────────────────────
#  FLASHCARD MODE
# ─────────────────────────────────────────────
class FlashcardMode:
    def __init__(self, word_mgr: WordManager, srs: SpacedRepetitionSystem,
                 fonts, sound: SoundEngine, particles: ParticleSystem):
        self.wm = word_mgr
        self.srs = srs
        self.fonts = fonts
        self.sound = sound
        self.particles = particles
        self.current_word = None
        self.showing_back = False
        self.feedback = None  # "correct"/"wrong"
        self.feedback_timer = 0
        self.flip_anim = 0.0   # 0.0=front, 1.0=back
        self.flipping = False
        self.direction = 1     # 1=en→uz, -1=uz→en
        self._init()

    def _init(self):
        self.current_word = self.wm.get_next_word()
        self.showing_back = False
        self.flip_anim = 0.0
        self.flipping = False
        self.feedback = None

    def handle_event(self, event):
        # Flip card on SPACE or click card area
        card_rect = pygame.Rect(SCREEN_W//2 - 280, 200, 560, 260)
        if not self.showing_back:
            if (event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE) or \
               (event.type == pygame.MOUSEBUTTONDOWN and card_rect.collidepoint(event.pos)):
                self.flipping = True
                self.sound.play("flip")

    def handle_button(self, label):
        if label == "Knew it" and self.showing_back:
            self.srs.record(self.current_word["en"], True)
            self.particles.emit(SCREEN_W//2, 350, C_GREEN, 25)
            self.sound.play("correct")
            self.feedback = "correct"
            self.feedback_timer = 40
            self._next()
            return 10
        elif label == "Didn't know" and self.showing_back:
            self.srs.record(self.current_word["en"], False)
            self.sound.play("wrong")
            self.feedback = "wrong"
            self.feedback_timer = 40
            self._next()
        return 0

    def _next(self):
        self.current_word = self.wm.get_next_word()
        self.showing_back = False
        self.flip_anim = 0.0
        self.flipping = False

    def update(self):
        if self.flipping:
            self.flip_anim = min(1.0, self.flip_anim + 0.08)
            if self.flip_anim >= 1.0:
                self.showing_back = True
                self.flipping = False
        if self.feedback_timer > 0:
            self.feedback_timer -= 1

    def draw(self, surface):
        fonts = self.fonts
        w = self.current_word

        # Title
        draw_text(surface, "FLASHCARDS", fonts["heading"], C_ACCENT,
                  SCREEN_W//2, 140, "center")

        # Flip animation (scale X)
        scale = abs(math.cos(self.flip_anim * math.pi * 0.5))
        scale = max(0.01, scale)

        card_w = int(560 * scale)
        card_h = 260
        cx, cy = SCREEN_W//2, 330
        card_rect = pygame.Rect(cx - card_w//2, cy - card_h//2, card_w, card_h)

        # Card color feedback
        if self.feedback == "correct" and self.feedback_timer > 0:
            card_col = lerp_color(C_CARD, C_GREEN, self.feedback_timer/40)
        elif self.feedback == "wrong" and self.feedback_timer > 0:
            card_col = lerp_color(C_CARD, C_RED, self.feedback_timer/40)
        else:
            card_col = C_CARD

        draw_rounded_rect(surface, card_col, card_rect, 18, 2, C_BORDER)

        if scale > 0.5:
            if not self.showing_back:
                # Old tomoni: Inglizcha so'z + O'zbekcha tarjima + misol jumla
                draw_text(surface, w["en"], fonts["word"], C_ACCENT,
                          cx, cy - 85, "center")
                # O'zbekcha tarjima — asosiy ko'rsatma
                draw_text(surface, w["uz"], fonts["heading"], C_ACCENT2,
                          cx, cy - 20, "center")
                # Ajratuvchi chiziq
                pygame.draw.line(surface, C_BORDER,
                                 (cx - 200, cy + 18), (cx + 200, cy + 18), 1)
                # Misol jumla
                draw_text(surface, '"' + w['sentence'] + '"', fonts["small"], C_TEXT_DIM,
                          cx, cy + 30, "center", max_width=500)
                draw_text(surface, "SPACE yoki kartani bosing", fonts["tiny"], C_TEXT_DIM,
                          cx, cy + 100, "center")
            else:
                # Orqa tomoni: O'zbekcha katta + inglizcha eslatma
                draw_text(surface, w["uz"], fonts["word"], C_ACCENT2,
                          cx, cy - fonts["word"].get_height()//2 - 16, "center")
                draw_text(surface, w["en"], fonts["body"], C_TEXT_DIM,
                          cx, cy + 32, "center")

        # Buttons
        if self.showing_back:
            btn_y = 510
            draw_rounded_rect(surface, C_GREEN, pygame.Rect(cx-280, btn_y, 260, 52), 12, 1, C_BORDER)
            draw_text(surface, "✓  Knew it", fonts["body"], C_DARK, cx-150, btn_y+12, "center")
            draw_rounded_rect(surface, C_RED, pygame.Rect(cx+20, btn_y, 260, 52), 12, 1, C_BORDER)
            draw_text(surface, "✗  Didn't know", fonts["body"], C_DARK, cx+150, btn_y+12, "center")
        else:
            draw_text(surface, "Press SPACE or click the card to flip", fonts["small"], C_TEXT_DIM,
                      cx, 520, "center")

        # Accuracy info
        acc = self.wm.word_accuracy(w["en"])
        e = self.srs.get_entry(w["en"])
        info = f"Correct: {e['correct']}  Wrong: {e['wrong']}  Accuracy: {acc*100:.0f}%"
        draw_text(surface, info, fonts["tiny"], C_TEXT_DIM, cx, 590, "center")


# ─────────────────────────────────────────────
#  MULTIPLE CHOICE QUIZ MODE
# ─────────────────────────────────────────────
class QuizMode:
    def __init__(self, word_mgr: WordManager, srs: SpacedRepetitionSystem,
                 fonts, sound: SoundEngine, particles: ParticleSystem):
        self.wm = word_mgr
        self.srs = srs
        self.fonts = fonts
        self.sound = sound
        self.particles = particles
        self.score = 0
        self.total = 0
        self._new_question()

    def _new_question(self):
        self.word = self.wm.get_next_word()
        distractors = self.wm.get_distractors(self.word, 3)
        options = [self.word] + distractors
        random.shuffle(options)
        self.options = options
        self.selected = None
        self.revealed = False
        self.feedback_timer = 0

    def handle_event(self, event):
        if self.revealed:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                self._new_question()
            return 0
        for i, opt in enumerate(self.options):
            btn_rect = self._option_rect(i)
            if event.type == pygame.MOUSEBUTTONDOWN and btn_rect.collidepoint(event.pos):
                return self._select(i)
            if event.type == pygame.KEYDOWN and event.key in [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4]:
                idx = event.key - pygame.K_1
                if idx < len(self.options):
                    return self._select(idx)
        return 0

    def _select(self, i):
        self.selected = i
        self.revealed = True
        self.total += 1
        correct = self.options[i]["en"] == self.word["en"]
        self.srs.record(self.word["en"], correct)
        if correct:
            self.score += 1
            self.particles.emit(SCREEN_W//2, 400, C_GREEN, 30)
            self.sound.play("correct")
            self.feedback_timer = 60
            return 15
        else:
            self.sound.play("wrong")
            self.feedback_timer = 60
        return 0

    def _option_rect(self, i):
        cols = 2
        row, col = divmod(i, cols)
        x = SCREEN_W//2 - 300 + col * 320
        y = 360 + row * 90
        return pygame.Rect(x, y, 290, 70)

    def update(self):
        if self.feedback_timer > 0:
            self.feedback_timer -= 1
            if self.feedback_timer == 0 and self.revealed:
                self._new_question()

    def draw(self, surface):
        fonts = self.fonts
        draw_text(surface, "MULTIPLE CHOICE QUIZ", fonts["heading"], C_ACCENT,
                  SCREEN_W//2, 140, "center")

        # Score
        acc = f"{self.score}/{self.total}" if self.total else "0/0"
        draw_text(surface, f"Score: {acc}", fonts["body"], C_ACCENT2,
                  SCREEN_W - 40, 140, "right")

        # Question card
        card_rect = pygame.Rect(SCREEN_W//2 - 300, 190, 600, 140)
        draw_rounded_rect(surface, C_CARD, card_rect, 16, 1, C_BORDER)
        draw_text(surface, self.word["en"], fonts["word"], C_TEXT,
                  SCREEN_W//2, 230, "center")
        draw_text(surface, "Choose the correct Uzbek translation:", fonts["small"], C_TEXT_DIM,
                  SCREEN_W//2, 295, "center")

        # Options
        for i, opt in enumerate(self.options):
            rect = self._option_rect(i)
            correct = opt["en"] == self.word["en"]
            is_selected = self.selected == i
            if self.revealed:
                if correct:
                    col = C_GREEN
                elif is_selected:
                    col = C_RED
                else:
                    col = C_CARD
            else:
                col = C_SURFACE
            draw_rounded_rect(surface, col, rect, 10, 1, C_BORDER)
            key_label = ["1", "2", "3", "4"][i]
            draw_text(surface, f"{key_label}.", fonts["small"], C_ACCENT, rect.x+14, rect.y+22)
            draw_text(surface, opt["uz"], fonts["body"], C_TEXT, rect.x+42, rect.y+22)

        if self.revealed:
            draw_text(surface, "Press ENTER for next →", fonts["small"], C_TEXT_DIM,
                      SCREEN_W//2, 565, "center")


# ─────────────────────────────────────────────
#  TYPING MODE
# ─────────────────────────────────────────────
class TypingMode:
    def __init__(self, word_mgr: WordManager, srs: SpacedRepetitionSystem,
                 fonts, sound: SoundEngine, particles: ParticleSystem):
        self.wm = word_mgr
        self.srs = srs
        self.fonts = fonts
        self.sound = sound
        self.particles = particles
        self.score = 0
        self.total = 0
        self.input_text = ""
        self.feedback = None  # None / "correct" / "wrong"
        self.feedback_timer = 0
        self.cursor_blink = 0
        self._new_word()

    def _new_word(self):
        self.word = self.wm.get_next_word()
        self.input_text = ""
        self.feedback = None

    def handle_event(self, event):
        if self.feedback:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                self._new_word()
            return 0

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN:
                return self._submit()
            elif event.key == pygame.K_BACKSPACE:
                self.input_text = self.input_text[:-1]
            elif event.unicode and event.unicode.isprintable():
                self.input_text += event.unicode
        return 0

    def _submit(self):
        guess = self.input_text.strip().lower()
        correct = guess == self.word["en"].lower()
        self.total += 1
        self.srs.record(self.word["en"], correct)
        if correct:
            self.score += 1
            self.feedback = "correct"
            self.particles.emit(SCREEN_W//2, 350, C_GREEN, 30)
            self.sound.play("correct")
            self.feedback_timer = 60
            return 20
        else:
            self.feedback = "wrong"
            self.sound.play("wrong")
            self.feedback_timer = 80
        return 0

    def update(self):
        self.cursor_blink = (self.cursor_blink + 1) % 60
        if self.feedback_timer > 0:
            self.feedback_timer -= 1
            if self.feedback_timer == 0:
                self._new_word()

    def draw(self, surface):
        fonts = self.fonts
        draw_text(surface, "TYPE THE ENGLISH WORD", fonts["heading"], C_ACCENT,
                  SCREEN_W//2, 140, "center")

        # Hint
        acc = f"{self.score}/{self.total}" if self.total else "0/0"
        draw_text(surface, f"Score: {acc}", fonts["body"], C_ACCENT2, SCREEN_W-40, 140, "right")

        # Uzbek word to translate
        card_rect = pygame.Rect(SCREEN_W//2 - 300, 200, 600, 130)
        draw_rounded_rect(surface, C_CARD, card_rect, 16, 1, C_BORDER)
        draw_text(surface, self.word["uz"], fonts["word"], C_ACCENT2,
                  SCREEN_W//2, 235, "center")
        draw_text(surface, "Type the English translation:", fonts["small"], C_TEXT_DIM,
                  SCREEN_W//2, 300, "center")

        # Input box
        inp_rect = pygame.Rect(SCREEN_W//2 - 260, 360, 520, 60)
        border_col = C_GREEN if self.feedback == "correct" else \
                     C_RED if self.feedback == "wrong" else C_BORDER
        draw_rounded_rect(surface, C_SURFACE, inp_rect, 10, 2, border_col)

        display_text = self.input_text
        if not self.feedback and self.cursor_blink < 30:
            display_text += "|"
        draw_text(surface, display_text, fonts["body"], C_TEXT,
                  inp_rect.x + 18, inp_rect.y + 15)

        # Feedback
        if self.feedback == "correct":
            draw_text(surface, "✓  Correct!", fonts["body"], C_GREEN, SCREEN_W//2, 445, "center")
        elif self.feedback == "wrong":
            draw_text(surface, f"✗  Answer: {self.word['en']}", fonts["body"], C_RED,
                      SCREEN_W//2, 445, "center")

        draw_text(surface, "Press ENTER to submit / next", fonts["small"], C_TEXT_DIM,
                  SCREEN_W//2, 520, "center")

        # Sentence hint
        draw_text(surface, 'Hint: "' + self.word['sentence'] + '"', fonts["tiny"], C_TEXT_DIM,
                  SCREEN_W//2, 570, "center", max_width=680)


# ─────────────────────────────────────────────
#  SPEED CHALLENGE MODE
# ─────────────────────────────────────────────
class SpeedMode:
    TIME_LIMIT = 60

    def __init__(self, word_mgr: WordManager, srs: SpacedRepetitionSystem,
                 fonts, sound: SoundEngine, particles: ParticleSystem):
        self.wm = word_mgr
        self.srs = srs
        self.fonts = fonts
        self.sound = sound
        self.particles = particles
        self._reset()

    def _reset(self):
        self.started = False
        self.finished = False
        self.time_left = self.TIME_LIMIT
        self.last_tick = None
        self.score = 0
        self.total = 0
        self.input_text = ""
        self.feedback = None
        self.feedback_timer = 0
        self.word = self.wm.get_next_word()

    def handle_event(self, event):
        if self.finished:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                self._reset()
            return 0

        if not self.started:
            if event.type == pygame.KEYDOWN:
                self.started = True
                self.last_tick = time.time()
            return 0

        if self.feedback:
            return 0

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RETURN:
                return self._submit()
            elif event.key == pygame.K_BACKSPACE:
                self.input_text = self.input_text[:-1]
            elif event.unicode and event.unicode.isprintable():
                self.input_text += event.unicode
        return 0

    def _submit(self):
        guess = self.input_text.strip().lower()
        correct = guess == self.word["en"].lower()
        self.total += 1
        self.srs.record(self.word["en"], correct)
        xp = 0
        if correct:
            self.score += 1
            self.feedback = "correct"
            self.particles.emit(SCREEN_W//2, 380, C_ACCENT, 20)
            self.sound.play("correct")
            xp = 8
        else:
            self.feedback = "wrong"
            self.sound.play("wrong")
        self.feedback_timer = 25
        self.input_text = ""
        self.word = self.wm.get_next_word()
        return xp

    def update(self):
        if not self.started or self.finished:
            return
        now = time.time()
        if self.last_tick:
            self.time_left -= now - self.last_tick
        self.last_tick = now
        if self.time_left <= 0:
            self.time_left = 0
            self.finished = True
            self.sound.play("level")

        if self.feedback_timer > 0:
            self.feedback_timer -= 1
            if self.feedback_timer == 0:
                self.feedback = None

    def draw(self, surface):
        fonts = self.fonts
        draw_text(surface, "SPEED CHALLENGE", fonts["heading"], C_ACCENT,
                  SCREEN_W//2, 140, "center")

        if not self.started:
            draw_text(surface, "Press any key to start!", fonts["word"], C_TEXT,
                      SCREEN_W//2, 360, "center")
            draw_text(surface, f"Answer as many as possible in {self.TIME_LIMIT} seconds.",
                      fonts["body"], C_TEXT_DIM, SCREEN_W//2, 420, "center")
            return

        if self.finished:
            draw_text(surface, "Time's up!", fonts["word"], C_ACCENT, SCREEN_W//2, 280, "center")
            draw_text(surface, f"Score: {self.score} / {self.total}", fonts["heading"],
                      C_ACCENT2, SCREEN_W//2, 360, "center")
            acc = f"{self.score/self.total*100:.0f}%" if self.total else "0%"
            draw_text(surface, f"Accuracy: {acc}", fonts["body"], C_TEXT, SCREEN_W//2, 430, "center")
            draw_text(surface, "Press R to restart", fonts["small"], C_TEXT_DIM,
                      SCREEN_W//2, 490, "center")
            return

        # Timer bar
        frac = self.time_left / self.TIME_LIMIT
        bar_w = 700
        bar_rect = pygame.Rect(SCREEN_W//2 - bar_w//2, 175, bar_w, 14)
        pygame.draw.rect(surface, C_SURFACE, bar_rect, border_radius=7)
        fill_col = lerp_color(C_RED, C_GREEN, frac)
        fill_rect = pygame.Rect(bar_rect.x, bar_rect.y, int(bar_w*frac), 14)
        pygame.draw.rect(surface, fill_col, fill_rect, border_radius=7)
        draw_text(surface, f"{self.time_left:.1f}s", fonts["small"], C_TEXT,
                  SCREEN_W//2, 192, "center")

        draw_text(surface, f"✓ {self.score}  /  {self.total}", fonts["body"], C_ACCENT2,
                  SCREEN_W//2, 215, "center")

        # Word card
        card_rect = pygame.Rect(SCREEN_W//2 - 280, 240, 560, 120)
        draw_rounded_rect(surface, C_CARD, card_rect, 16, 1, C_BORDER)
        draw_text(surface, self.word["uz"], fonts["word"], C_ACCENT2,
                  SCREEN_W//2, 270, "center")
        draw_text(surface, "→ Type English", fonts["tiny"], C_TEXT_DIM,
                  SCREEN_W//2, 336, "center")

        # Input
        inp_rect = pygame.Rect(SCREEN_W//2 - 230, 385, 460, 55)
        border_col = C_GREEN if self.feedback == "correct" else \
                     C_RED if self.feedback == "wrong" else C_BORDER
        draw_rounded_rect(surface, C_SURFACE, inp_rect, 10, 2, border_col)
        draw_text(surface, self.input_text + "|", fonts["body"], C_TEXT,
                  inp_rect.x + 16, inp_rect.y + 13)

        if self.feedback == "correct":
            draw_text(surface, "✓", fonts["body"], C_GREEN, SCREEN_W//2, 458, "center")
        elif self.feedback == "wrong":
            draw_text(surface, "✗", fonts["body"], C_RED, SCREEN_W//2, 458, "center")


# ─────────────────────────────────────────────
#  MEMORY MATCH GAME
# ─────────────────────────────────────────────
class MemoryGame:
    GRID_COLS = 4
    GRID_ROWS = 4  # 8 pairs = 16 cards

    def __init__(self, word_mgr: WordManager, srs: SpacedRepetitionSystem,
                 fonts, sound: SoundEngine, particles: ParticleSystem):
        self.wm = word_mgr
        self.srs = srs
        self.fonts = fonts
        self.sound = sound
        self.particles = particles
        self.score = 0
        self._new_board()

    def _new_board(self):
        pairs = self.wm.get_random_batch(8)
        cards = []
        for w in pairs:
            cards.append({"word": w, "side": "en", "matched": False, "flipped": False, "anim": 0.0})
            cards.append({"word": w, "side": "uz", "matched": False, "flipped": False, "anim": 0.0})
        random.shuffle(cards)
        self.cards = cards
        self.selected = []
        self.wait_timer = 0
        self.matches = 0
        self.attempts = 0
        self.won = False

    def _card_rect(self, idx):
        col = idx % self.GRID_COLS
        row = idx // self.GRID_COLS
        card_w, card_h = 230, 80
        gap_x, gap_y = 14, 12
        total_w = self.GRID_COLS * card_w + (self.GRID_COLS-1) * gap_x
        total_h = self.GRID_ROWS * card_h + (self.GRID_ROWS-1) * gap_y
        ox = SCREEN_W//2 - total_w//2
        oy = 175
        x = ox + col * (card_w + gap_x)
        y = oy + row * (card_h + gap_y)
        return pygame.Rect(x, y, card_w, card_h)

    def handle_event(self, event):
        if self.won:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                self._new_board()
            return 0
        if self.wait_timer > 0:
            return 0
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, card in enumerate(self.cards):
                if card["matched"] or card["flipped"]:
                    continue
                if self._card_rect(i).collidepoint(event.pos):
                    card["flipped"] = True
                    self.selected.append(i)
                    self.sound.play("flip")
                    if len(self.selected) == 2:
                        self.attempts += 1
                        a, b = self.cards[self.selected[0]], self.cards[self.selected[1]]
                        if a["word"]["en"] == b["word"]["en"] and a["side"] != b["side"]:
                            a["matched"] = b["matched"] = True
                            self.matches += 1
                            self.score += 1
                            self.srs.record(a["word"]["en"], True)
                            cx = (self._card_rect(self.selected[0]).centerx +
                                  self._card_rect(self.selected[1]).centerx) // 2
                            cy = (self._card_rect(self.selected[0]).centery +
                                  self._card_rect(self.selected[1]).centery) // 2
                            self.particles.emit(cx, cy, C_ACCENT, 30)
                            self.sound.play("correct")
                            self.selected = []
                            if self.matches == 8:
                                self.won = True
                                self.sound.play("level")
                        else:
                            self.wait_timer = 55
                    return 12 if self.matches > 0 else 0
        return 0

    def update(self):
        if self.wait_timer > 0:
            self.wait_timer -= 1
            if self.wait_timer == 0:
                for i in self.selected:
                    self.cards[i]["flipped"] = False
                self.selected = []

    def draw(self, surface):
        fonts = self.fonts
        draw_text(surface, "MEMORY MATCH", fonts["heading"], C_ACCENT,
                  SCREEN_W//2, 140, "center")
        draw_text(surface, f"Pairs: {self.matches}/8  |  Attempts: {self.attempts}",
                  fonts["body"], C_ACCENT2, SCREEN_W-40, 140, "right")

        for i, card in enumerate(self.cards):
            rect = self._card_rect(i)
            if card["matched"]:
                draw_rounded_rect(surface, C_GREEN, rect, 8, 1, C_BORDER)
                text = card["word"]["en"] if card["side"]=="en" else card["word"]["uz"]
                draw_text(surface, text, fonts["small"], C_DARK,
                          rect.centerx, rect.centery - fonts["small"].get_height()//2, "center")
            elif card["flipped"]:
                draw_rounded_rect(surface, C_SURFACE, rect, 8, 2,
                                  C_ACCENT if card["side"]=="en" else C_ACCENT2)
                text = card["word"]["en"] if card["side"]=="en" else card["word"]["uz"]
                col = C_ACCENT if card["side"]=="en" else C_ACCENT2
                draw_text(surface, text, fonts["small"], col,
                          rect.centerx, rect.centery - fonts["small"].get_height()//2, "center")
            else:
                draw_rounded_rect(surface, C_CARD, rect, 8, 1, C_BORDER)
                draw_text(surface, "?", fonts["body"], C_TEXT_DIM,
                          rect.centerx, rect.centery - fonts["body"].get_height()//2, "center")

        if self.won:
            overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            overlay.fill((0,0,0,150))
            surface.blit(overlay, (0,0))
            draw_text(surface, "🎉  Board Cleared!", fonts["word"], C_ACCENT,
                      SCREEN_W//2, 300, "center")
            draw_text(surface, f"Attempts: {self.attempts}", fonts["body"], C_TEXT,
                      SCREEN_W//2, 380, "center")
            draw_text(surface, "Press R to play again", fonts["small"], C_TEXT_DIM,
                      SCREEN_W//2, 430, "center")


# ─────────────────────────────────────────────
#  PROGRESS / STATS SCREEN
# ─────────────────────────────────────────────
class StatsScreen:
    def __init__(self, word_mgr: WordManager, fonts):
        self.wm = word_mgr
        self.fonts = fonts

    def draw(self, surface):
        fonts = self.fonts
        draw_text(surface, "PROGRESS & STATS", fonts["heading"], C_ACCENT,
                  SCREEN_W//2, 140, "center")

        words = self.wm.words
        total = len(words)
        learned = sum(1 for w in words if self.wm.word_accuracy(w["en"]) >= 0.7)
        struggling = sum(1 for w in words
                         if self.wm.srs.get_entry(w["en"])["wrong"] > 2)

        stats = [
            ("Total Words", str(total), C_TEXT),
            ("Mastered (≥70% acc)", str(learned), C_GREEN),
            ("Need Practice", str(struggling), C_RED),
        ]
        for i, (label, val, col) in enumerate(stats):
            x = 120 + i * 300
            card = pygame.Rect(x, 195, 260, 90)
            draw_rounded_rect(surface, C_CARD, card, 12, 1, C_BORDER)
            draw_text(surface, val, fonts["word"], col, x+130, 215, "center")
            draw_text(surface, label, fonts["small"], C_TEXT_DIM, x+130, 262, "center")

        # Weak words list
        draw_text(surface, "Words Needing Practice:", fonts["body"], C_TEXT_DIM,
                  60, 315)
        weak = self.wm.weak_words(12)
        for j, w in enumerate(weak):
            col_idx = j // 6
            row_idx = j % 6
            x = 60 + col_idx * 480
            y = 345 + row_idx * 46
            e = self.wm.srs.get_entry(w["en"])
            acc = self.wm.word_accuracy(w["en"])
            col = lerp_color(C_RED, C_GREEN, acc)
            card = pygame.Rect(x, y, 460, 38)
            draw_rounded_rect(surface, C_CARD, card, 8)
            draw_text(surface, w["en"], fonts["small"], C_TEXT, x+12, y+10)
            draw_text(surface, w["uz"], fonts["small"], C_ACCENT2, x+180, y+10)
            draw_text(surface, f"{acc*100:.0f}%", fonts["small"], col, x+400, y+10)


# ─────────────────────────────────────────────
#  MAIN GAME CLASS
# ─────────────────────────────────────────────
class Game:
    MODES = ["Flashcards", "Quiz", "Typing", "Speed", "Memory", "Stats"]
    MODE_ICONS = ["🃏", "📝", "⌨️", "⚡", "🔗", "📊"]

    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        pygame.display.set_caption("English–Uzbek Vocabulary Game")
        self.clock = pygame.time.Clock()

        # vocabulary.txt dan so'zlarni yukla (global VOCABULARY ni to'ldiradi)
        global VOCABULARY
        VOCABULARY = load_vocabulary()

        # Fonts
        self.fonts = self._load_fonts()

        # Core systems
        self.sound = SoundEngine()
        self.particles = ParticleSystem()
        self.srs = SpacedRepetitionSystem()
        self.word_mgr = WordManager(self.srs)

        # Player state
        self.xp = 0
        self.level = 0

        # Load save
        self._load_progress()

        # Build game modes
        self.mode_index = 0
        self._build_modes()

        # UI state
        self.nav_buttons = self._build_nav()
        self.xp_flash = 0
        self.xp_flash_amount = 0
        self.bg_offset = 0  # for animated background

    def _load_fonts(self):
        def f(size, bold=False):
            try:
                return pygame.font.SysFont("segoeui", size, bold=bold)
            except Exception:
                return pygame.font.Font(None, size)
        return {
            "heading": f(34, True),
            "word":    f(48, True),
            "body":    f(26),
            "small":   f(21),
            "tiny":    f(17),
            "nav":     f(19, True),
            "xp":      f(22, True),
        }

    def _build_modes(self):
        args = (self.word_mgr, self.srs, self.fonts, self.sound, self.particles)
        self.modes = {
            "Flashcards": FlashcardMode(*args),
            "Quiz":       QuizMode(*args),
            "Typing":     TypingMode(*args),
            "Speed":      SpeedMode(*args),
            "Memory":     MemoryGame(*args),
            "Stats":      StatsScreen(self.word_mgr, self.fonts),
        }

    def _build_nav(self):
        buttons = []
        total = len(self.MODES)
        nav_w = SCREEN_W - 40
        btn_w = nav_w // total - 8
        for i, name in enumerate(self.MODES):
            x = 20 + i * (btn_w + 8)
            btn = Button((x, 62, btn_w, 46), f"{self.MODE_ICONS[i]} {name}",
                         font=self.fonts["nav"])
            buttons.append(btn)
        return buttons

    def _get_level(self):
        for i in range(len(LEVEL_XP)-1, -1, -1):
            if self.xp >= LEVEL_XP[i]:
                return i
        return 0

    def _add_xp(self, amount):
        if amount <= 0:
            return
        old_level = self._get_level()
        self.xp += amount
        new_level = self._get_level()
        self.xp_flash = 45
        self.xp_flash_amount = amount
        if new_level > old_level:
            self.level = new_level
            self.particles.emit(SCREEN_W//2, 80, C_ACCENT, 50)
            self.sound.play("level")

    def _save_progress(self):
        data = {
            "xp": self.xp,
            "level": self._get_level(),
            "srs": self.srs.to_dict(),
            "saved_at": datetime.now().isoformat()
        }
        try:
            with open(SAVE_FILE, "w") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def _load_progress(self):
        if not os.path.exists(SAVE_FILE):
            return
        try:
            with open(SAVE_FILE) as f:
                data = json.load(f)
            self.xp = data.get("xp", 0)
            self.srs.from_dict(data.get("srs", {}))
        except Exception:
            pass

    def _draw_background(self):
        self.screen.fill(C_BG)
        # Subtle dot grid
        self.bg_offset = (self.bg_offset + 0.3) % 40
        for gx in range(-1, SCREEN_W//40 + 2):
            for gy in range(SCREEN_H//40 + 2):
                px = int(gx * 40 + self.bg_offset)
                py = int(gy * 40)
                pygame.draw.circle(self.screen, (25,38,58), (px, py), 1)

    def _draw_header(self):
        # Top bar
        bar = pygame.Rect(0, 0, SCREEN_W, 58)
        pygame.draw.rect(self.screen, C_DARK, bar)
        pygame.draw.line(self.screen, C_BORDER, (0, 58), (SCREEN_W, 58), 1)

        # Logo
        draw_text(self.screen, "🌏  EN–UZ", self.fonts["heading"], C_ACCENT, 20, 12)

        # Level & XP
        lv = self._get_level()
        lv_name = LEVEL_NAMES[min(lv, len(LEVEL_NAMES)-1)]
        draw_text(self.screen, f"Lv.{lv}  {lv_name}", self.fonts["small"], C_TEXT_DIM,
                  SCREEN_W//2, 18, "center")

        # XP bar
        xp_bar_w = 260
        xp_lo = LEVEL_XP[lv]
        xp_hi = LEVEL_XP[min(lv+1, len(LEVEL_XP)-1)]
        frac = clamp((self.xp - xp_lo) / max(1, xp_hi - xp_lo), 0, 1)
        bar_rect = pygame.Rect(SCREEN_W//2 - xp_bar_w//2, 38, xp_bar_w, 10)
        pygame.draw.rect(self.screen, C_SURFACE, bar_rect, border_radius=5)
        fill = pygame.Rect(bar_rect.x, bar_rect.y, int(xp_bar_w*frac), 10)
        pygame.draw.rect(self.screen, C_PROGRESS, fill, border_radius=5)
        draw_text(self.screen, f"{self.xp} XP", self.fonts["tiny"], C_TEXT_DIM,
                  SCREEN_W//2, 40, "center")

        # XP flash
        if self.xp_flash > 0:
            alpha = self.xp_flash / 45
            col = lerp_color(C_BG, C_ACCENT, alpha)
            draw_text(self.screen, f"+{self.xp_flash_amount} XP", self.fonts["xp"], col,
                      SCREEN_W - 120, 18)
            self.xp_flash -= 1

    def _draw_nav(self):
        # Nav background
        nav_bar = pygame.Rect(0, 58, SCREEN_W, 54)
        pygame.draw.rect(self.screen, C_SURFACE, nav_bar)
        pygame.draw.line(self.screen, C_BORDER, (0, 112), (SCREEN_W, 112), 1)
        mp = pygame.mouse.get_pos()
        for i, btn in enumerate(self.nav_buttons):
            btn.update(mp)
            if i == self.mode_index:
                sel_rect = pygame.Rect(btn.rect.x-2, btn.rect.y-2, btn.rect.w+4, btn.rect.h+4)
                draw_rounded_rect(self.screen, C_ACCENT, sel_rect, 10)
                draw_text(self.screen, btn.text, self.fonts["nav"], C_DARK,
                          btn.rect.centerx, btn.rect.y + 12, "center")
            else:
                btn.draw(self.screen)

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(FPS)
            events = pygame.event.get()
            for event in events:
                if event.type == pygame.QUIT:
                    running = False
                    break
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    running = False
                    break

                # Nav clicks
                for i, btn in enumerate(self.nav_buttons):
                    if btn.is_clicked(event):
                        self.mode_index = i
                        self.sound.play("click")

                # Flashcard button clicks (special)
                current_name = self.MODES[self.mode_index]
                if current_name == "Flashcards":
                    mode = self.modes["Flashcards"]
                    if event.type == pygame.MOUSEBUTTONDOWN:
                        cx = SCREEN_W // 2
                        btn_y = 510
                        knew_rect = pygame.Rect(cx-280, btn_y, 260, 52)
                        didnt_rect = pygame.Rect(cx+20, btn_y, 260, 52)
                        if knew_rect.collidepoint(event.pos):
                            xp = mode.handle_button("Knew it")
                            self._add_xp(xp)
                        elif didnt_rect.collidepoint(event.pos):
                            mode.handle_button("Didn't know")
                    mode.handle_event(event)
                else:
                    mode = self.modes.get(current_name)
                    if mode and hasattr(mode, "handle_event"):
                        xp = mode.handle_event(event)
                        if xp:
                            self._add_xp(xp)

            # Updates
            current_name = self.MODES[self.mode_index]
            mode = self.modes.get(current_name)
            if mode and hasattr(mode, "update"):
                mode.update()
            self.particles.update()

            # Auto-save every ~5 seconds
            if pygame.time.get_ticks() % 300 == 0:
                self._save_progress()

            # Draw
            self._draw_background()
            self._draw_header()
            self._draw_nav()

            if mode and hasattr(mode, "draw"):
                mode.draw(self.screen)

            self.particles.draw(self.screen)

            pygame.display.flip()

        self._save_progress()
        pygame.quit()
        sys.exit()


# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────
if __name__ == "__main__":
    try:
        import numpy  # optional – enables sound
    except ImportError:
        pass  # sound disabled gracefully

    game = Game()
    game.run()
