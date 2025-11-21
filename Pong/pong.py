"""
Pong modificado 
"""

import pygame
import sys
import math
import time

# Intentar usar numpy para generar sonidos; si no está disponible, el sonido seguirá funcionando
try:
    import numpy as np
    _HAS_NUMPY = True
except Exception:
    _HAS_NUMPY = False

# ----------- Configuración general -----------
WIDTH, HEIGHT = 800, 600
PLAYER_W, PLAYER_H = 15, 90
BALL_RADIUS = 10
FPS = 60
TARGET_SCORE = 5  # goles necesarios para terminar la partida

# Colores
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (200, 200, 200)

# Inicializar pygame
pygame.init()
pygame.mixer.pre_init(44100, -16, 1, 512)
pygame.mixer.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Pong - Modificado")
clock = pygame.time.Clock()

# Fuentes
FONT_LARGE = pygame.font.SysFont(None, 72)
FONT_MED = pygame.font.SysFont(None, 36)
FONT_SMALL = pygame.font.SysFont(None, 24)

# Sonidos: generar tonos simples si numpy está disponible
def make_tone(frequency=440, duration_ms=150, volume=0.5):
    """Genera un objeto pygame.Sound con un tono sinusoidal (usa numpy)."""
    if not _HAS_NUMPY:
        return None
    sample_rate = 44100
    t = np.linspace(0, duration_ms/1000.0, int(sample_rate * duration_ms/1000.0), False)
    wave = 0.5 * np.sin(2 * np.pi * frequency * t)
    # convertir a 16-bit signed
    audio = np.int16(wave * 32767 * volume)
    audio_stereo = np.column_stack((audio, audio))
    sound = pygame.sndarray.make_sound(audio_stereo)
    return sound

# Crear sonidos (fallback: None)
SOUND_PADDLE = make_tone(880, 60, 0.4)
SOUND_WALL = make_tone(660, 60, 0.3)
SOUND_GOAL = make_tone(220, 250, 0.6)

# Si numpy no está disponible, intentar cargar sonidos usando pygame's beep (no hay archivos) -> dejar None

# ----------- Utilidades UI: botones simples -----------
class Button:
    def __init__(self, rect, text):
        self.rect = pygame.Rect(rect)
        self.text = text
    def draw(self, surf, hover=False):
        color = GRAY if hover else WHITE
        pygame.draw.rect(surf, color, self.rect)
        pygame.draw.rect(surf, BLACK, self.rect, 2)
        txt = FONT_MED.render(self.text, True, BLACK)
        txtr = txt.get_rect(center=self.rect.center)
        surf.blit(txt, txtr)
    def is_hover(self, pos):
        return self.rect.collidepoint(pos)

# ----------- Estados del juego -----------
STATE_MENU = 'menu'
STATE_PLAYING = 'playing'
STATE_GAMEOVER = 'gameover'

# ----------- Lógica del juego -----------
class PongGame:
    def __init__(self):
        self.reset_match()

    def reset_match(self):
        # Posi. jugadores
        self.p1_x = 50
        self.p1_y = HEIGHT//2 - PLAYER_H//2
        self.p2_x = WIDTH - 50 - PLAYER_W
        self.p2_y = HEIGHT//2 - PLAYER_H//2
        self.p1_vel = 0
        self.p2_vel = 0
        # Pelota
        self.ball_x = WIDTH // 2
        self.ball_y = HEIGHT // 2
        self.ball_vel_x = 4 * (1 if (time.time() % 2 > 1) else -1)
        self.ball_vel_y = 3
        # Marcador
        self.score1 = 0
        self.score2 = 0

    def reset_ball(self, direction=1):
        self.ball_x = WIDTH // 2
        self.ball_y = HEIGHT // 2
        self.ball_vel_x = 4 * direction
        self.ball_vel_y = 3 * (1 if (time.time() % 2 > 1) else -1)

    def update(self):
        # Movimiento jugadores
        self.p1_y += self.p1_vel
        self.p2_y += self.p2_vel
        # Limitar dentro de la pantalla
        self.p1_y = max(0, min(HEIGHT - PLAYER_H, self.p1_y))
        self.p2_y = max(0, min(HEIGHT - PLAYER_H, self.p2_y))
        # Movimiento pelota
        self.ball_x += self.ball_vel_x
        self.ball_y += self.ball_vel_y
        # Rebote superior/inferior
        if self.ball_y - BALL_RADIUS <= 0 or self.ball_y + BALL_RADIUS >= HEIGHT:
            self.ball_vel_y *= -1
            if SOUND_WALL:
                SOUND_WALL.play()
        # Colisiones con paletas
        ball_rect = pygame.Rect(self.ball_x - BALL_RADIUS, self.ball_y - BALL_RADIUS, BALL_RADIUS*2, BALL_RADIUS*2)
        p1_rect = pygame.Rect(self.p1_x, self.p1_y, PLAYER_W, PLAYER_H)
        p2_rect = pygame.Rect(self.p2_x, self.p2_y, PLAYER_W, PLAYER_H)
        if ball_rect.colliderect(p1_rect):
            self.ball_vel_x = abs(self.ball_vel_x) + 0.3  # asegurar que va a la derecha + slight speedup
            # ajustar ángulo según dónde golpeó
            offset = (self.ball_y - (self.p1_y + PLAYER_H/2)) / (PLAYER_H/2)
            self.ball_vel_y = 5 * offset
            if SOUND_PADDLE:
                SOUND_PADDLE.play()
        if ball_rect.colliderect(p2_rect):
            self.ball_vel_x = -abs(self.ball_vel_x) - 0.3
            offset = (self.ball_y - (self.p2_y + PLAYER_H/2)) / (PLAYER_H/2)
            self.ball_vel_y = 5 * offset
            if SOUND_PADDLE:
                SOUND_PADDLE.play()
        # Revisar goles
        if self.ball_x - BALL_RADIUS <= 0:
            # gol para jugador 2
            self.score2 += 1
            if SOUND_GOAL:
                SOUND_GOAL.play()
            self.reset_ball(direction=1)
        if self.ball_x + BALL_RADIUS >= WIDTH:
            # gol para jugador 1
            self.score1 += 1
            if SOUND_GOAL:
                SOUND_GOAL.play()
            self.reset_ball(direction=-1)

# ----------- Pantallas / Menú -----------

def draw_centered_text(surf, text, font, y):
    txt = font.render(text, True, WHITE)
    rect = txt.get_rect(center=(WIDTH//2, y))
    surf.blit(txt, rect)

# Botones
btn_start = Button((WIDTH//2 - 120, 260, 240, 56), "Iniciar juego")
btn_options = Button((WIDTH//2 - 120, 330, 240, 56), "Objetivo: 5 goles")
btn_quit = Button((WIDTH//2 - 120, 400, 240, 56), "Salir")

# Estado inicial
state = STATE_MENU
game = PongGame()
selected_target = TARGET_SCORE

# Mensaje de fin (se usará para indicar ganador)
end_message = ""
end_timer = 0

# Loop principal
running = True
while running:
    mouse_pos = pygame.mouse.get_pos()
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        # Eventos de teclado y mouse según estado
        if state == STATE_MENU:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if btn_start.is_hover(mouse_pos):
                    # iniciar partida
                    game.reset_match()
                    state = STATE_PLAYING
                elif btn_options.is_hover(mouse_pos):
                    # cambiar objetivo (ejemplo simple: rotar 3,5,7)
                    if selected_target == 3:
                        selected_target = 5
                    elif selected_target == 5:
                        selected_target = 7
                    else:
                        selected_target = 3
                    TARGET_SCORE = selected_target
                    btn_options.text = f"Objetivo: {selected_target} goles"
                elif btn_quit.is_hover(mouse_pos):
                    running = False
        elif state == STATE_PLAYING:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_w:
                    game.p1_vel = -5
                if event.key == pygame.K_s:
                    game.p1_vel = 5
                if event.key == pygame.K_UP:
                    game.p2_vel = -5
                if event.key == pygame.K_DOWN:
                    game.p2_vel = 5
                if event.key == pygame.K_ESCAPE:
                    # volver al menú
                    state = STATE_MENU
            if event.type == pygame.KEYUP:
                if event.key in (pygame.K_w, pygame.K_s):
                    game.p1_vel = 0
                if event.key in (pygame.K_UP, pygame.K_DOWN):
                    game.p2_vel = 0
        elif state == STATE_GAMEOVER:
            if event.type == pygame.KEYDOWN or (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1):
                # volver al menú
                state = STATE_MENU

    # Actualizaciones según estado
    if state == STATE_MENU:
        screen.fill(BLACK)
        draw_centered_text(screen, "PONG - MODIFICADO", FONT_LARGE, 140)
        draw_centered_text(screen, "Proyecto - Controles: W/S | Flechas", FONT_SMALL, 200)
        # Dibujar botones
        btn_start.draw(screen, btn_start.is_hover(mouse_pos))
        btn_options.draw(screen, btn_options.is_hover(mouse_pos))
        btn_quit.draw(screen, btn_quit.is_hover(mouse_pos))
        pygame.display.flip()

    elif state == STATE_PLAYING:
        game.update()
        # Verificar si alguien alcanzó el objetivo
        if game.score1 >= TARGET_SCORE or game.score2 >= TARGET_SCORE:
            winner = "Jugador 1" if game.score1 >= TARGET_SCORE else "Jugador 2"
            end_message = f"{winner} gana! Pulsa cualquier tecla o clic para volver al menú"
            state = STATE_GAMEOVER
            end_timer = pygame.time.get_ticks()
        # Dibujar juego
        screen.fill(BLACK)
        # Centro
        pygame.draw.line(screen, WHITE, (WIDTH//2, 0), (WIDTH//2, HEIGHT), 1)
        # Jugadores
        p1_rect = pygame.Rect(game.p1_x, int(game.p1_y), PLAYER_W, PLAYER_H)
        p2_rect = pygame.Rect(game.p2_x, int(game.p2_y), PLAYER_W, PLAYER_H)
        pygame.draw.rect(screen, WHITE, p1_rect)
        pygame.draw.rect(screen, WHITE, p2_rect)
        # Pelota
        pygame.draw.circle(screen, WHITE, (int(game.ball_x), int(game.ball_y)), BALL_RADIUS)
        # Marcador
        score_txt = FONT_MED.render(f"{game.score1}", True, WHITE)
        score2_txt = FONT_MED.render(f"{game.score2}", True, WHITE)
        screen.blit(score_txt, (WIDTH//2 - 60, 20))
        screen.blit(score2_txt, (WIDTH//2 + 40, 20))
        # Indicador objetivo
        target_txt = FONT_SMALL.render(f"Objetivo: {TARGET_SCORE}", True, WHITE)
        screen.blit(target_txt, (10, 10))
        pygame.display.flip()

    elif state == STATE_GAMEOVER:
        # Mostrar mensaje de ganador y volver al menú cuando el jugador haga click o presione tecla
        screen.fill(BLACK)
        draw_centered_text(screen, "PARTIDA TERMINADA", FONT_LARGE, 180)
        draw_centered_text(screen, end_message, FONT_MED, 260)
        # Mostrar marcador final
        draw_centered_text(screen, f"{game.score1}  -  {game.score2}", FONT_LARGE, 340)
        draw_centered_text(screen, "Volviendo al menú... (o pulsa tecla)", FONT_SMALL, 420)
        pygame.display.flip()
        # opcional: volver automáticamente al menú después de 4 segundos
        if pygame.time.get_ticks() - end_timer > 4000:
            state = STATE_MENU

    clock.tick(FPS)

pygame.quit()
sys.exit()
