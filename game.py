import pygame

pygame.init()
w = 1200
h = 750
screen = pygame.display.set_mode((w, h))
clock = pygame.time.Clock()
FPS = 60
running = True
sim_running = False # vai simulācija darbojas

font = pygame.font.SysFont("monospace", 20)

# bumbu veidi ar fizikālajām īpašībām
ball_type = {
    # e = atsitiena koeficients (cik daudz enerģijas saglabājas pēc atsitiena)
    # radius = reālais rādiuss metros
    "tennis":     {"e": 0.60, "color": (154, 205, 50),  "mass": "0.058", "radius": 0.033},
    "basketball": {"e": 0.75, "color": (220, 100, 30),  "mass": "0.620", "radius": 0.12},
    "floorball":  {"e": 0.62, "color": (240, 240, 240), "mass": "0.023", "radius": 0.036},
    "football":   {"e": 0.70, "color": (50, 50, 50),    "mass": "0.430", "radius": 0.11},
    "pingpong":   {"e": 0.89, "color": (220, 50, 50),   "mass": "0.0027","radius": 0.02},
}

balls = list(ball_type.keys()) # bumbu nosaukumu saraksts

# lietotāja ievades parametri
params = {
    "height": "5",    # augstums metros
    "speed": "0",     # sākuma ātrums m/s
    "mass": "0.058",  # masa kg
    "material": 0,    # bumbu veida indekss
}

# bumbas stāvoklis
current_mat = balls[params["material"]]
ball_y = float(params["height"])
ball_v = float(params["speed"])
ball_radius = int(ball_type[current_mat]["radius"] * 50 * 3)  # pikseļos (50px = 1m)
ground_y = h - 80   # zemes līnija ekrānā
ball_x = w // 2     # bumba vienmēr ekrāna centrā horizontāli

# statistika
bounce_count = 0
total_time = 0.0
stopped = False
snapshot = None # saglabātie rādījumi konkrētā brīdī

active_field = None # kurš teksta lauks ir aktīvs

# UI elementu pozīcijas
fields = {
    "height": pygame.Rect(50,  ground_y + 15, 120, 28),
    "speed": pygame.Rect(220, ground_y + 15, 120, 28),
    "mass": pygame.Rect(600, ground_y + 15, 80, 28),
}

reset_btn = pygame.Rect(w - 150, ground_y + 15, 100, 28)
start_btn = pygame.Rect(w - 260, ground_y + 15, 100, 28)

# vides pretestība
resistance = {
    "air":       1.225, # gaiss, blīvums kg/m³
    "radon": 9.73, # radons
    "water":     1000.0, # ūdens
}

resist_enabled = False
current_resist = "air"
Cd = 0.47 # aerodinamiskais pretestības koeficients bumbai

resist_check = pygame.Rect(50, ground_y + 55, 18, 18)
resist_btn_l = pygame.Rect(200, ground_y + 52, 25, 24)
resist_btn_r = pygame.Rect(320, ground_y + 52, 25, 24)


# gravitācija pēc planētas
planets = {
    "earth": 9.8,
    "moon":  1.62,
    "mars":  3.73,
    "sun":   274.0,
}
planet_names = list(planets.keys())
current_planet = "earth"

planet_btn_l = pygame.Rect(700, ground_y + 52, 25, 24)
planet_btn_r = pygame.Rect(800, ground_y + 52, 25, 24)

def reset():
    # atiestata simulāciju uz sākuma stāvokli
    global ball_y, ball_v, bounce_count, total_time, stopped, snapshot
    snapshot = None
    bounce_count = 0
    total_time = 0.0
    stopped = False
    height = float(params["height"]) if params["height"] else 5
    ball_y = ground_y - ball_radius - (height * 50) # pārvērš metrus uz pikseļiem
    ball_v = float(params["speed"]) if params["speed"] else 0
    ball_v = ball_v * 50 # pārvērš m/s uz px/s

reset()

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.MOUSEBUTTONDOWN:
            active_field = None
            for key, rect in fields.items():
                if rect.collidepoint(event.pos):
                    active_field = key
            # -----------------------------------------
            if not sim_running:
                # bumbu veida maiņa
                if pygame.Rect(380, ground_y, 30, 28).collidepoint(event.pos):
                    params["material"] = (params["material"] - 1) % len(ball_type)
                    params["mass"] = ball_type[balls[params["material"]]]["mass"]
                    reset()
                if pygame.Rect(520, ground_y, 30, 28).collidepoint(event.pos):
                    params["material"] = (params["material"] + 1) % len(ball_type)
                    params["mass"] = ball_type[balls[params["material"]]]["mass"]
                    reset()
                # pretestības ieslēgšana/izslēgšana
                if resist_check.collidepoint(event.pos):
                    resist_enabled = not resist_enabled
                # vides maiņa
                if resist_btn_l.collidepoint(event.pos) and resist_enabled:
                    keys = list(resistance.keys())
                    current_resist = keys[(keys.index(current_resist) - 1) % len(keys)]
                if resist_btn_r.collidepoint(event.pos) and resist_enabled:
                    keys = list(resistance.keys())
                    current_resist = keys[(keys.index(current_resist) + 1) % len(keys)]
                # planētas/gravitācijas maiņa
                if planet_btn_l.collidepoint(event.pos):
                    idx = planet_names.index(current_planet)
                    current_planet = planet_names[(idx - 1) % len(planet_names)]
                if planet_btn_r.collidepoint(event.pos):
                    idx = planet_names.index(current_planet)
                    current_planet = planet_names[(idx + 1) % len(planet_names)]

            # sākt
            if start_btn.collidepoint(event.pos):
                sim_running = True
            # resetot
            if reset_btn.collidepoint(event.pos):
                reset()
                sim_running = False

        if event.type == pygame.KEYDOWN:
            if active_field:
                # teksta lauku ievade
                if event.key == pygame.K_BACKSPACE:
                    params[active_field] = params[active_field][:-1]
                elif event.key == pygame.K_RETURN:
                    active_field = None
                elif event.unicode.isdigit() or event.unicode == '.':
                    params[active_field] += event.unicode

            if event.key == pygame.K_SPACE and sim_running:
                # saglabā konkrēto momentu ar pašreizējiem rādījumiem un aptur simulāciju
                v_ms_snap = ball_v / 50
                h_m_snap = (ground_y - ball_y - ball_radius) / 50
                m_snap = float(params["mass"]) if params["mass"] else 1
                g_snap = planets[current_planet]
                ke_snap = 0.5 * m_snap * v_ms_snap ** 2
                pe_snap = m_snap * g_snap * h_m_snap
                snapshot = {
                    "time": total_time,
                    "bounces": bounce_count,
                    "KE": ke_snap,
                    "PE": pe_snap,
                    "total": ke_snap + pe_snap,
                    "v": v_ms_snap,
                }
                sim_running = False

    # atjauno pašreizējo bumbu veidu un izmēru
    current_mat = balls[params["material"]]
    ball_radius = int(ball_type[current_mat]["radius"] * 50 * 3)
    r = ball_type[current_mat]["radius"]
    ball_area = 3.14159 * (r ** 2) # šķērsgriezuma laukums pretestības aprēķinam

    # zīmēšana
    screen.fill((255, 255, 255))
    pygame.draw.line(screen, (0,0,0), (0, ground_y), (w, ground_y))
    pygame.draw.rect(screen, (210, 210, 210), pygame.Rect(0, ground_y, w, h - ground_y))

    # teksta lauki
    for key, rect in fields.items():
        color = (0, 120, 255) if active_field == key else (100, 100, 100)
        pygame.draw.rect(screen, (255, 255, 255), rect)
        pygame.draw.rect(screen, color, rect, 2)
        screen.blit(font.render(params[key], True, (0, 0, 0)), (rect.x + 5, rect.y + 5))
        labels = {"height": "height (m)", "speed": "speed (m/s)", "mass": "mass (kg)"}
        screen.blit(font.render(labels[key], True, (80, 80, 80)), (rect.x, rect.y - 20))

    # bumbu veida izvēle
    screen.blit(font.render("type", True, (80, 80, 80)), (380, ground_y - 5))
    pygame.draw.rect(screen, (180, 180, 180), pygame.Rect(380, ground_y + 15, 30, 28))
    pygame.draw.rect(screen, (180, 180, 180), pygame.Rect(520, ground_y + 15, 30, 28))
    screen.blit(font.render("<", True, (0, 0, 0)), (390, ground_y + 19))
    screen.blit(font.render(">", True, (0, 0, 0)), (530, ground_y + 19))
    screen.blit(font.render(current_mat, True, (0, 0, 0)), (415, ground_y + 19))

    # pogas
    pygame.draw.rect(screen, (200, 60, 60), reset_btn)
    screen.blit(font.render("Reset", True, (255, 255, 255)), (reset_btn.x + 12, reset_btn.y + 4))
    pygame.draw.rect(screen, (60, 180, 60), start_btn)
    screen.blit(font.render("Start", True, (255, 255, 255)), (start_btn.x + 12, start_btn.y + 4))

    # pretestības izvēles
    pygame.draw.rect(screen, (255, 255, 255), resist_check)
    pygame.draw.rect(screen, (100, 100, 100), resist_check, 2)
    if resist_enabled:
        pygame.draw.line(screen, (0, 180, 0), (resist_check.x + 2, resist_check.y + 9),
                    (resist_check.x + 7, resist_check.y + 15), 2)
        pygame.draw.line(screen, (0, 180, 0), (resist_check.x + 7, resist_check.y + 15),
                    (resist_check.x + 16, resist_check.y + 3), 2)
    screen.blit(font.render("resistance", True, (80, 80, 80)), (74, ground_y + 55))

    # pretestības izvēles
    if resist_enabled:
        pygame.draw.rect(screen, (180, 180, 180), resist_btn_l)
        pygame.draw.rect(screen, (180, 180, 180), resist_btn_r)
        screen.blit(font.render("<", True, (0, 0, 0)), (resist_btn_l.x + 7, resist_btn_l.y + 2))
        screen.blit(font.render(">", True, (0, 0, 0)), (resist_btn_r.x + 7, resist_btn_r.y + 2))
        screen.blit(font.render(current_resist, True, (0, 0, 0)), (resist_btn_l.x + 30, resist_btn_l.y + 2))

    # Gravitācijas izvēle
    screen.blit(font.render("gravity", True, (80, 80, 80)), (700, ground_y + 25))
    pygame.draw.rect(screen, (180, 180, 180), planet_btn_l)
    pygame.draw.rect(screen, (180, 180, 180), planet_btn_r)
    screen.blit(font.render("<", True, (0, 0, 0)), (planet_btn_l.x + 7, planet_btn_l.y + 2))
    screen.blit(font.render(">", True, (0, 0, 0)), (planet_btn_r.x + 7, planet_btn_r.y + 2))
    screen.blit(font.render(current_planet, True, (0, 0, 0)), (planet_btn_l.x + 30, planet_btn_l.y + 2))

    dt = clock.tick(FPS) / 1000.0  # laiks sekundēs kopš iepriekšējā kadra

    # bumba vienmēr tiek zīmēta
    pygame.draw.circle(screen, ball_type[current_mat]["color"], (ball_x, int(ball_y)), ball_radius)

    # fizikas aprēķini
    m = float(params["mass"]) if params["mass"] else 1
    g = planets[current_planet]

    if sim_running and not stopped:
        total_time += dt
        # pārvērš pikseļus reālās vienībās
        v_ms = ball_v / 50  # px/s → m/s
        y_m  = ball_y / 50  # px  → m
        g = planets[current_planet]

        W = m * g  # svara spēks (N)
        if resist_enabled:
            rho = resistance[current_resist]
            D = Cd * rho * (v_ms ** 2) * ball_area / 2  # pretestības spēks (N)
            D = D if ball_v > 0 else -D  # pretestība darbojas pretēji kustībai
            a = (W - D) / m  # paātrinājums pēc Ņūtona 2. likuma: F = ma

        else:
            a = g  # bez pretestības, tikai gravitācija

        # integrācija: v = v + a*t, y = y + v*t
        v_ms += a * dt
        y_m  += v_ms * dt

        # pārvērš atpakaļ pikseļos
        ball_v = v_ms * 50
        ball_y = y_m * 50

        # atsitiena pārbaude
        if ball_y + ball_radius >= ground_y:
            ball_y = ground_y - ball_radius
            e = ball_type[current_mat]["e"]
            ball_v = -ball_v * e # apgriež ātrumu un samazina par atsitiena koeficientu
            bounce_count += 1
            if abs(ball_v) < 50 * 0.5:  # ja ātrums < 0.5 m/s — apstājas
                stopped = True

    # enerģijas aprēķini (vienmēr, ne tikai simulācijas laikā, lai varētu attēlot tos)
    v_ms = ball_v / 50
    h_m = (ground_y - ball_y - ball_radius) / 50  # augstums virs zemes metros
    KE = 0.5 * m * v_ms ** 2  # kinētiskā enerģija (J)
    PE = m * g * h_m  # potenciālā enerģija (J)

    # info displejs
    screen.blit(font.render(f"Bounces: {bounce_count}", True, (0, 0, 0)), (20, 20))
    screen.blit(font.render(f"Time: {total_time:.2f}s", True, (0, 0, 0)), (20, 50))
    if stopped:
        screen.blit(font.render("Stopped!", True, (200, 60, 60)), (20, 80))
    screen.blit(font.render(f"KE: {KE:.3f} J", True, (0, 0, 180)), (20, 110))
    screen.blit(font.render(f"PE: {PE:.3f} J", True, (0, 150, 0)), (20, 140))
    screen.blit(font.render(f"Total: {KE + PE:.3f} J", True, (100, 0, 100)), (20, 170))

    if snapshot:
        sx = 20
        sy = 220
        screen.blit(font.render("-- Snapshot --", True, (0, 0, 0)), (sx, sy))
        screen.blit(font.render(f"at t={snapshot['time']:.2f}s", True, (0, 0, 0)), (sx, sy + 25))
        screen.blit(font.render(f"v:  {snapshot['v']:.3f} m/s", True, (0, 0, 0)), (sx, sy + 50))
        screen.blit(font.render(f"KE: {snapshot['KE']:.3f} J", True, (0, 0, 180)), (sx, sy + 75))
        screen.blit(font.render(f"PE: {snapshot['PE']:.3f} J", True, (0, 150, 0)), (sx, sy + 100))
        screen.blit(font.render(f"Total: {snapshot['total']:.3f} J", True, (100, 0, 100)), (sx, sy + 125))

    pygame.display.flip()
pygame.quit()