import sys
import pygame
from pygame.locals import DOUBLEBUF, OPENGL, QUIT, KEYDOWN
from OpenGL.GL import *
from OpenGL.GLU import *


# =========================
#  Helper
# =========================
def clamp_min(v, mn):
    return v if v >= mn else mn


def apply_shear_2d(shx, shy):
    """
    Shear 2D dalam matriks 4x4 (OpenGL memakai matriks kolom-major)
    [ 1  shx 0  0 ]
    [ shy 1  0  0 ]
    [ 0  0  1  0 ]
    [ 0  0  0  1 ]
    """
    m = [
        1.0,  shy,  0.0, 0.0,
        shx,  1.0,  0.0, 0.0,
        0.0,  0.0,  1.0, 0.0,
        0.0,  0.0,  0.0, 1.0
    ]
    glMultMatrixf(m)


# =========================
#  Geometry
# =========================
def draw_cube(size=1.4):
    s = size / 2.0
    v = [
        (-s, -s, -s), ( s, -s, -s), ( s,  s, -s), (-s,  s, -s),
        (-s, -s,  s), ( s, -s,  s), ( s,  s,  s), (-s,  s,  s)
    ]
    faces = [
        (0, 1, 2, 3),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (2, 3, 7, 6),
        (1, 2, 6, 5),
        (0, 3, 7, 4)
    ]

    glBegin(GL_QUADS)
    for i, f in enumerate(faces):
        glColor3f(0.2 + 0.12*i, 0.7 - 0.08*i, 0.9 - 0.1*i)
        for idx in f:
            glVertex3f(*v[idx])
    glEnd()

    edges = [
        (0,1),(1,2),(2,3),(3,0),
        (4,5),(5,6),(6,7),(7,4),
        (0,4),(1,5),(2,6),(3,7)
    ]
    glColor3f(0.05, 0.05, 0.05)
    glBegin(GL_LINES)
    for a, b in edges:
        glVertex3f(*v[a])
        glVertex3f(*v[b])
    glEnd()


def draw_grid_2d(step=0.25, extent=1.9):
    glColor3f(0.85, 0.85, 0.85)
    glBegin(GL_LINES)
    x = -extent
    while x <= extent + 1e-6:
        glVertex2f(x, -extent); glVertex2f(x, extent)
        x += step
    y = -extent
    while y <= extent + 1e-6:
        glVertex2f(-extent, y); glVertex2f(extent, y)
        y += step
    glEnd()

    # sumbu X (merah) dan Y (hijau)
    glLineWidth(2)
    glBegin(GL_LINES)
    glColor3f(1, 0, 0)
    glVertex2f(-extent, 0); glVertex2f(extent, 0)
    glColor3f(0, 1, 0)
    glVertex2f(0, -extent); glVertex2f(0, extent)
    glEnd()
    glLineWidth(1)


def draw_square_2d(size=1.2):
    s = size / 2.0
    pts = [(-s, -s), (s, -s), (s, s), (-s, s)]

    glColor3f(0.15, 0.35, 0.9)
    glBegin(GL_QUADS)
    for p in pts:
        glVertex2f(*p)
    glEnd()

    glColor3f(0.05, 0.05, 0.05)
    glBegin(GL_LINE_LOOP)
    for p in pts:
        glVertex2f(*p)
    glEnd()


# =========================
#  States
# =========================
class CubeState:
    def __init__(self):
        self.tx, self.ty, self.tz = 0.0, 0.0, -5.0
        self.rx, self.ry, self.rz = 20.0, 30.0, 0.0
        self.s = 1.0

    def reset(self):
        self.__init__()


class SquareState:
    def __init__(self):
        self.tx, self.ty = 0.0, 0.0
        self.rot = 0.0
        self.sx, self.sy = 1.0, 1.0
        self.shx, self.shy = 0.0, 0.0
        self.refx, self.refy = 1.0, 1.0  # refleksi via skala negatif

    def reset(self):
        self.__init__()


# =========================
#  Input
# =========================
def handle_input(cube: CubeState, sq: SquareState, dt):
    keys = pygame.key.get_pressed()

    # ---- Kubus 3D (WASD + QE, rotasi IJKL + UO, scale Z/X) ----
    t_speed = 2.0 * dt
    r_speed = 90.0 * dt
    s_speed = 1.0 * dt

    # Translasi
    if keys[pygame.K_w]: cube.ty += t_speed
    if keys[pygame.K_s]: cube.ty -= t_speed
    if keys[pygame.K_a]: cube.tx -= t_speed
    if keys[pygame.K_d]: cube.tx += t_speed
    if keys[pygame.K_q]: cube.tz += t_speed
    if keys[pygame.K_e]: cube.tz -= t_speed

    # Rotasi
    if keys[pygame.K_i]: cube.rx += r_speed
    if keys[pygame.K_k]: cube.rx -= r_speed
    if keys[pygame.K_j]: cube.ry += r_speed
    if keys[pygame.K_l]: cube.ry -= r_speed
    if keys[pygame.K_u]: cube.rz += r_speed
    if keys[pygame.K_o]: cube.rz -= r_speed

    # Skala
    if keys[pygame.K_z]: cube.s += s_speed
    if keys[pygame.K_x]: cube.s -= s_speed
    cube.s = clamp_min(cube.s, 0.1)

    # ---- Persegi 2D (Arrow, R/T, F/G, H/J shear, V/B refleksi) ----
    t2_speed = 2.0 * dt
    r2_speed = 120.0 * dt
    s2_speed = 1.2 * dt
    sh_speed = 1.2 * dt

    # Translasi (panah)
    if keys[pygame.K_LEFT]:  sq.tx -= t2_speed
    if keys[pygame.K_RIGHT]: sq.tx += t2_speed
    if keys[pygame.K_UP]:    sq.ty += t2_speed
    if keys[pygame.K_DOWN]:  sq.ty -= t2_speed

    # Rotasi (R/T)
    if keys[pygame.K_r]: sq.rot += r2_speed
    if keys[pygame.K_t]: sq.rot -= r2_speed

    # Skala (F/G)
    if keys[pygame.K_f]:
        sq.sx += s2_speed
        sq.sy += s2_speed
    if keys[pygame.K_g]:
        sq.sx -= s2_speed
        sq.sy -= s2_speed
    sq.sx = clamp_min(sq.sx, 0.1)
    sq.sy = clamp_min(sq.sy, 0.1)

    # Shearing (H/J, SHIFT untuk negatif)
    shift = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
    direction = -1.0 if shift else 1.0
    if keys[pygame.K_h]:
        sq.shx += direction * sh_speed
    if keys[pygame.K_j]:
        sq.shy += direction * sh_speed


# =========================
#  Rendering Split Screen
# =========================
def render_left_cube(w, h, cube: CubeState):
    glViewport(0, 0, w // 2, h)

    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    aspect = (w / 2) / h
    gluPerspective(60.0, aspect, 0.1, 100.0)

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

    glTranslatef(cube.tx, cube.ty, cube.tz)
    glRotatef(cube.rx, 1, 0, 0)
    glRotatef(cube.ry, 0, 1, 0)
    glRotatef(cube.rz, 0, 0, 1)
    glScalef(cube.s, cube.s, cube.s)

    draw_cube(1.4)


def render_right_square(w, h, sq: SquareState):
    glViewport(w // 2, 0, w // 2, h)

    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    glOrtho(-2, 2, -2, 2, -1, 1)

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

    draw_grid_2d(step=0.25, extent=1.9)

    # Urutan transformasi 2D: T -> R -> Shear -> Scale(termasuk refleksi)
    glTranslatef(sq.tx, sq.ty, 0.0)
    glRotatef(sq.rot, 0, 0, 1)
    apply_shear_2d(sq.shx, sq.shy)
    glScalef(sq.sx * sq.refx, sq.sy * sq.refy, 1.0)

    draw_square_2d(1.2)


# =========================
#  Main
# =========================
def main():
    pygame.init()
    w, h = 1000, 600
    pygame.display.set_mode((w, h), DOUBLEBUF | OPENGL)
    pygame.display.set_caption("UAS Komputer Grafik - Kubus 3D (kiri) & Persegi 2D (kanan)")

    glClearColor(1, 1, 1, 1)
    glEnable(GL_DEPTH_TEST)

    cube = CubeState()
    sq = SquareState()

    clock = pygame.time.Clock()
    running = True
    while running:
        dt = clock.tick(60) / 1000.0

        for event in pygame.event.get():
            if event.type == QUIT:
                running = False

            if event.type == KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False

                # Reset
                if event.key == pygame.K_1:  # reset kubus
                    cube.reset()
                if event.key == pygame.K_2:  # reset persegi
                    sq.reset()

                # Refleksi persegi (toggle)
                if event.key == pygame.K_v:  # reflect X (flip kiri-kanan)
                    sq.refx *= -1.0
                if event.key == pygame.K_b:  # reflect Y (flip atas-bawah)
                    sq.refy *= -1.0

                # Reset shear saja
                if event.key == pygame.K_n:
                    sq.shx, sq.shy = 0.0, 0.0

        handle_input(cube, sq, dt)

        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        render_left_cube(w, h, cube)
        render_right_square(w, h, sq)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
