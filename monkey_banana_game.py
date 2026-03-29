"""
AI Monkey-Banana Game — Cinematic Edition
BFS AI Planning + Realistic Climbing Animation + Particle Effects
"""
import pygame, sys, math, time, random
from collections import deque
from enum import Enum, auto

# ── Constants ──
W, H = 1100, 700
FPS = 60
TILE = 80
COLS, ROWS = 10, 6
GX, GY = 50, 100
FLOOR_ROW = ROWS - 1
MONKEY_START, BOX_START, BANANA_COL = 0, 3, 7

# ── Colors ──
BG1 = (8, 6, 28); BG2 = (22, 18, 55); FLOOR_C = (45, 35, 75)
GRID_C = (35, 30, 60); WHITE = (255,255,255); YELLOW = (255,220,50)
BANANA_C = (255,210,40); MONKEY_C = (195,120,50); MONKEY_D = (140,75,25)
BOX_C = (160,110,50); BOX_D = (100,65,20); ACCENT = (110,70,190)
GREEN = (80,200,120); RED = (220,70,70); STEPS_C = (160,130,255)
VINE_C = (60,140,50); LEAF_C = (40,180,60); BARK_C = (90,60,30)
SKY_GLOW = (40,20,80)

class Action(Enum):
    MOVE_LEFT=auto(); MOVE_RIGHT=auto(); PUSH_LEFT=auto()
    PUSH_RIGHT=auto(); CLIMB_BOX=auto(); GRAB_BANANA=auto()

ACTION_NAMES = {
    Action.MOVE_LEFT:"Walk Left", Action.MOVE_RIGHT:"Walk Right",
    Action.PUSH_LEFT:"Push Box ←", Action.PUSH_RIGHT:"Push Box →",
    Action.CLIMB_BOX:"Climb Box", Action.GRAB_BANANA:"Grab Banana!"
}

# ── AI BFS Planner ──
def bfs_plan(state):
    queue = deque([(state, [])]); visited = {state}
    while queue:
        s, path = queue.popleft()
        if s[3]: return path
        for a, ns in successors(s):
            if ns not in visited:
                visited.add(ns); queue.append((ns, path+[a]))
    return []

def successors(state):
    m,b,on,has = state; s = []
    if has: return s
    if not on:
        if m>0: s.append((Action.MOVE_LEFT,(m-1,b,False,False)))
        if m<COLS-1: s.append((Action.MOVE_RIGHT,(m+1,b,False,False)))
        if m==b+1 and b>0: s.append((Action.PUSH_LEFT,(m-1,b-1,False,False)))
        if m==b-1 and b<COLS-1: s.append((Action.PUSH_RIGHT,(m+1,b+1,False,False)))
        if m==b: s.append((Action.CLIMB_BOX,(m,b,True,False)))
    else:
        if m==BANANA_COL: s.append((Action.GRAB_BANANA,(m,b,True,True)))
        s.append((Action.MOVE_LEFT,(m,b,False,False)))
        s.append((Action.MOVE_RIGHT,(m,b,False,False)))
    return s

# ── Easing ──
def ease_out_cubic(t): return 1-(1-t)**3
def ease_in_out(t): return 3*t*t-2*t*t*t if t<0.5 else 1-(-2*t+2)**3/2
def ease_out_bounce(t):
    if t<1/2.75: return 7.5625*t*t
    elif t<2/2.75: t-=1.5/2.75; return 7.5625*t*t+0.75
    elif t<2.5/2.75: t-=2.25/2.75; return 7.5625*t*t+0.9375
    else: t-=2.625/2.75; return 7.5625*t*t+0.984375

def col2x(c): return GX+c*TILE+TILE//2
def row2y(r): return GY+r*TILE+TILE//2
def lerp(a,b,t): return a+(b-a)*t

# ── Particle System ──
class Particle:
    def __init__(self, x, y, vx, vy, color, life, size=3, gravity=0.15):
        self.x,self.y,self.vx,self.vy = x,y,vx,vy
        self.color,self.life,self.max_life = color,life,life
        self.size,self.gravity = size,gravity
    def update(self):
        self.x+=self.vx; self.y+=self.vy; self.vy+=self.gravity; self.life-=1
    def draw(self, surf):
        a = max(0, int(255*self.life/self.max_life))
        s = max(1, int(self.size*self.life/self.max_life))
        ps = pygame.Surface((s*2,s*2), pygame.SRCALPHA)
        pygame.draw.circle(ps, (*self.color,a), (s,s), s)
        surf.blit(ps, (int(self.x)-s, int(self.y)-s))

class ParticleSystem:
    def __init__(self): self.particles = []
    def emit(self, x, y, count, colors, speed=3, life=40, size=3, gravity=0.15):
        for _ in range(count):
            a = random.uniform(0, math.tau)
            sp = random.uniform(0.5, speed)
            self.particles.append(Particle(x,y, math.cos(a)*sp, math.sin(a)*sp,
                random.choice(colors), int(life*random.uniform(0.5,1)), size, gravity))
    def dust(self, x, y, count=8):
        self.emit(x,y,count,[(180,160,130),(200,180,150),(160,140,110)], 2, 25, 4, 0.08)
    def sparkle(self, x, y, count=15):
        self.emit(x,y,count,[(255,255,200),(255,220,100),(255,200,50)], 4, 50, 3, -0.05)
    def confetti(self, x, y, count=80):
        self.emit(x,y,count,[(255,80,80),(80,255,80),(80,80,255),(255,220,50),(200,80,255)], 7, 120, 5, 0.3)
    def update(self):
        for p in self.particles: p.update()
        self.particles = [p for p in self.particles if p.life>0]
    def draw(self, surf):
        for p in self.particles: p.draw(surf)

# ── Cinematic Animation State ──
class AnimState:
    IDLE=0; WALKING=1; PUSHING=2; CLIMBING=3; GRABBING=4; CELEBRATING=5

# ── Main Game ──
class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("🐒 AI Monkey-Banana — Cinematic Edition")
        self.scr = pygame.display.set_mode((W, H))
        self.clk = pygame.time.Clock()
        self.tick = 0
        self.fonts = {
            'big': pygame.font.SysFont("monospace",28,True),
            'med': pygame.font.SysFont("monospace",20,True),
            'sm': pygame.font.SysFont("monospace",16),
            'xs': pygame.font.SysFont("monospace",13),
        }
        self.particles = ParticleSystem()
        self.shake_x = self.shake_y = 0
        self.shake_t = 0
        # Parallax stars
        self.stars = [(random.randint(0,W), random.randint(0,90), random.uniform(0.5,1.5), random.randint(1,3)) for _ in range(40)]
        # Jungle vines
        self.vines = [(random.randint(GX, GX+COLS*TILE), random.randint(30,80)) for _ in range(6)]
        self.reset()

    def reset(self):
        self.mcol = MONKEY_START; self.bcol = BOX_START
        self.on_box = False; self.has_banana = False
        self.ai_plan = []; self.ai_idx = 0; self.ai_running = False
        self.ai_mode = True; self.step_delay = 0.8; self.last_step = 0
        self.log = []; self.msg = "Press [A] AI Auto  | [M] Manual  | [R] Reset"
        self.msg_col = STEPS_C
        # Animation
        self.anim_state = AnimState.IDLE
        self.mx = float(col2x(self.mcol)); self.my = float(self.floor_y())
        self.tx = self.mx; self.ty = self.my
        self.anim_t = 1.0; self.anim_dur = 0.4
        self.climb_phase = 0.0  # 0-1 for climb animation
        self.walk_cycle = 0.0
        self.arm_reach = 0.0  # for grab animation
        self.win_timer = 0
        self.facing = 1  # 1=right, -1=left

    def floor_y(self):
        if self.on_box: return row2y(FLOOR_ROW) - TILE*0.75 - 20
        return row2y(FLOOR_ROW) - TILE//4

    def state(self): return (self.mcol, self.bcol, self.on_box, self.has_banana)

    def set_target(self):
        self.tx = col2x(self.mcol); self.ty = self.floor_y()
        self.anim_t = 0.0

    def apply(self, action):
        m,b,on,has = self.state(); ok = False
        if action == Action.MOVE_LEFT:
            if on: self.on_box = False; self.facing = -1
            elif m>0: self.mcol-=1; self.facing=-1; ok=True
            self.anim_state = AnimState.WALKING
        elif action == Action.MOVE_RIGHT:
            if on: self.on_box = False; self.facing = 1
            elif m<COLS-1: self.mcol+=1; self.facing=1; ok=True
            self.anim_state = AnimState.WALKING
        elif action == Action.PUSH_LEFT:
            if not on and m==b+1 and b>0:
                self.mcol-=1; self.bcol-=1; self.facing=-1; ok=True
                self.anim_state = AnimState.PUSHING
                self.particles.dust(col2x(self.bcol), row2y(FLOOR_ROW)+20, 12)
        elif action == Action.PUSH_RIGHT:
            if not on and m==b-1 and b<COLS-1:
                self.mcol+=1; self.bcol+=1; self.facing=1; ok=True
                self.anim_state = AnimState.PUSHING
                self.particles.dust(col2x(self.bcol), row2y(FLOOR_ROW)+20, 12)
        elif action == Action.CLIMB_BOX:
            if not on and m==b:
                self.on_box=True; ok=True
                self.anim_state = AnimState.CLIMBING
                self.climb_phase = 0.0
                self.anim_dur = 0.8  # slower climb
                self.particles.dust(col2x(self.bcol), row2y(FLOOR_ROW)+10, 6)
        elif action == Action.GRAB_BANANA:
            if on and m==BANANA_COL:
                self.has_banana=True; ok=True
                self.anim_state = AnimState.GRABBING
                self.arm_reach = 0.0
        if ok:
            self.log.append(ACTION_NAMES.get(action, str(action)))
            if len(self.log)>8: self.log.pop(0)
            self.set_target()
        return ok

    def run_ai(self):
        self.ai_plan = bfs_plan(self.state())
        self.ai_idx = 0; self.ai_running = True; self.last_step = time.time()
        n = len(self.ai_plan)
        self.msg = f"✅ AI found {n}-step plan — executing…" if n else "⚠ Already at goal!"
        self.msg_col = GREEN if n else RED

    def ai_tick(self):
        if not self.ai_running or self.ai_idx >= len(self.ai_plan): self.ai_running=False; return
        if self.anim_t < 0.95: return  # wait for animation to finish
        if time.time()-self.last_step < self.step_delay: return
        action = self.ai_plan[self.ai_idx]
        self.apply(action); self.ai_idx+=1; self.last_step=time.time()
        if self.has_banana: self.ai_running=False; self.trigger_win()

    def trigger_win(self):
        self.win_timer = 300; self.anim_state = AnimState.CELEBRATING
        self.msg = "🎉 Monkey Got the Banana! Press [R] to Replay 🐒🍌"; self.msg_col = YELLOW
        cx, cy = int(self.mx), int(self.my)
        self.particles.confetti(cx, cy-40)
        self.particles.sparkle(cx, cy-60, 30)
        self.shake_t = 15

    def shake(self):
        if self.shake_t > 0:
            self.shake_t -= 1
            self.shake_x = random.randint(-3,3) * (self.shake_t/15)
            self.shake_y = random.randint(-3,3) * (self.shake_t/15)
        else: self.shake_x = self.shake_y = 0

    # ── Drawing ──
    def draw_bg(self):
        for y in range(H):
            t = y/H
            r=int(BG1[0]*(1-t)+BG2[0]*t); g=int(BG1[1]*(1-t)+BG2[1]*t); b=int(BG1[2]*(1-t)+BG2[2]*t)
            pygame.draw.line(self.scr, (r,g,b), (0,y), (W,y))
        # Moon glow
        mx, my = W-120, 60
        for r in range(80, 0, -2):
            a = int(15*(r/80))
            s = pygame.Surface((r*2,r*2), pygame.SRCALPHA)
            pygame.draw.circle(s, (60,50,120,a), (r,r), r)
            self.scr.blit(s, (mx-r, my-r))
        pygame.draw.circle(self.scr, (220,210,240), (mx,my), 25)
        # Stars
        for x,y,spd,sz in self.stars:
            a = int(140+100*math.sin(self.tick*0.02*spd))
            pygame.draw.circle(self.scr, (a,a,int(a*0.9)), (x,y), sz)

    def draw_jungle(self):
        # Vines hanging from top
        for vx, vlen in self.vines:
            swing = math.sin(self.tick*0.015 + vx*0.1) * 8
            pts = [(vx, 0)]
            for i in range(1, vlen//10+1):
                py = i*10
                px = vx + int(swing * math.sin(py*0.05))
                pts.append((px, py))
            if len(pts)>1:
                pygame.draw.lines(self.scr, VINE_C, False, pts, 3)
                for px,py in pts[1::3]:
                    pygame.draw.ellipse(self.scr, LEAF_C, (px-6,py-3,12,6))

    def draw_grid(self):
        # Floor with texture
        for c in range(COLS):
            fx = GX+c*TILE; fy = GY+FLOOR_ROW*TILE
            shade = (50+(c%2)*12, 38+(c%2)*8, 75+(c%2)*12)
            pygame.draw.rect(self.scr, shade, (fx,fy,TILE,TILE))
            # Floor texture dots
            for _ in range(3):
                dx,dy = random.randint(5,TILE-5), random.randint(5,TILE-5)
                pygame.draw.circle(self.scr, (shade[0]-10,shade[1]-8,shade[2]-10), (fx+dx,fy+dy), 1)
            pygame.draw.rect(self.scr, GRID_C, (fx,fy,TILE,TILE), 1)
        # Grid lines
        for r in range(ROWS+1):
            y=GY+r*TILE; pygame.draw.line(self.scr, GRID_C, (GX,y),(GX+COLS*TILE,y),1)
        for c in range(COLS+1):
            x=GX+c*TILE; pygame.draw.line(self.scr, GRID_C, (x,GY),(x,GY+ROWS*TILE),1)
        # Column labels
        for c in range(COLS):
            t = self.fonts['xs'].render(str(c), True, (90,70,130))
            self.scr.blit(t, (GX+c*TILE+TILE//2-4, GY+ROWS*TILE+4))
        # Banana rope
        bx = col2x(BANANA_COL)
        pygame.draw.line(self.scr, (100,80,40), (bx,GY), (bx,GY+45), 3)

    def draw_box(self, cx, cy):
        s = int(TILE*0.72); x,y = cx-s//2, cy-s//2
        # Shadow
        sh = pygame.Surface((s+10,8), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0,0,0,60), sh.get_rect())
        self.scr.blit(sh, (x-5, cy+s//2))
        # Box body
        pygame.draw.rect(self.scr, BOX_C, (x,y,s,s), border_radius=6)
        # Wood grain
        for i in range(1,4):
            lx = x+i*s//4
            pygame.draw.line(self.scr, BOX_D, (lx,y+3),(lx,y+s-3), 2)
        # Cross planks
        pygame.draw.line(self.scr, BOX_D, (x+3,y+s//2),(x+s-3,y+s//2), 2)
        # Nails (corners)
        for nx,ny in [(x+6,y+6),(x+s-6,y+6),(x+6,y+s-6),(x+s-6,y+s-6)]:
            pygame.draw.circle(self.scr, (80,80,80), (nx,ny), 2)
        pygame.draw.rect(self.scr, BOX_D, (x,y,s,s), 3, border_radius=6)

    def draw_banana(self, cx, cy):
        if self.has_banana: return
        angle = math.sin(self.tick*0.03)*15
        rad = math.radians(angle)
        # Stem
        ex = cx+int(18*math.sin(rad)); ey = cy+12
        pygame.draw.line(self.scr, (100,80,20), (cx,cy-10),(ex,ey), 3)
        # Glow
        gs = pygame.Surface((50,50), pygame.SRCALPHA)
        pygame.draw.circle(gs, (255,220,50,30), (25,25), 25)
        self.scr.blit(gs, (ex-25, ey-15))
        # Banana
        pygame.draw.ellipse(self.scr, BANANA_C, (ex-18,ey-6,36,16))
        pygame.draw.ellipse(self.scr, (200,160,0), (ex-18,ey-6,36,16), 2)
        pygame.draw.circle(self.scr, (170,130,0), (ex+12,ey+2), 4)

    def draw_monkey(self, cx, cy):
        f = self.facing
        # Walk cycle
        if self.anim_state == AnimState.WALKING and self.anim_t < 1:
            self.walk_cycle += 0.25
        else:
            self.walk_cycle *= 0.9

        walk_bob = math.sin(self.walk_cycle)*4
        # Climbing phase animation
        climb_off = 0
        if self.anim_state == AnimState.CLIMBING and self.climb_phase < 1:
            self.climb_phase = min(1, self.climb_phase + 0.02)
            # Crouch then spring up
            if self.climb_phase < 0.3:
                climb_off = int(ease_out_cubic(self.climb_phase/0.3) * 10)  # crouch down
            else:
                climb_off = int(10 - ease_out_bounce((self.climb_phase-0.3)/0.7) * 10)
            # Arm grab motion
            self.arm_reach = ease_in_out(min(1, self.climb_phase*1.5))

        # Grab animation
        if self.anim_state == AnimState.GRABBING:
            self.arm_reach = min(1, self.arm_reach + 0.03)

        cy = cy + int(walk_bob) + climb_off
        body_r = 22

        # Shadow
        sh = pygame.Surface((50,12), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0,0,0,50), sh.get_rect())
        self.scr.blit(sh, (cx-25, cy+body_r+8))

        # Tail with physics curl
        curl = math.sin(self.tick*0.04)*20
        pts = []
        for i in range(15):
            t = i/14
            tx = cx - f*(body_r + 25*t + 8*math.sin(t*3+curl*0.1))
            ty = cy + int(5*t - 15*t*t + 10*math.sin(self.tick*0.05+t*2))
            pts.append((int(tx),int(ty)))
        if len(pts)>1: pygame.draw.lines(self.scr, MONKEY_D, False, pts, 4)

        # Legs with walk animation
        leg_phase = math.sin(self.walk_cycle)
        for side in [-1, 1]:
            hip_x, hip_y = cx + side*8, cy + body_r - 2
            knee_y = hip_y + 14 + int(leg_phase*side*5)
            foot_x = hip_x + int(leg_phase*side*8)
            foot_y = knee_y + 10
            pygame.draw.line(self.scr, MONKEY_C, (hip_x,hip_y), (foot_x,knee_y), 7)
            pygame.draw.line(self.scr, MONKEY_D, (foot_x,knee_y), (foot_x+side*2,foot_y), 6)
            pygame.draw.ellipse(self.scr, MONKEY_D, (foot_x-5,foot_y-2,10,6))

        # Body
        pygame.draw.circle(self.scr, MONKEY_C, (cx,cy), body_r)
        pygame.draw.circle(self.scr, MONKEY_D, (cx,cy), body_r, 2)
        # Belly
        pygame.draw.ellipse(self.scr, (220,170,90), (cx-14,cy-10,28,24))

        # Arms
        arm_swing = math.sin(self.walk_cycle)*15 if self.anim_state==AnimState.WALKING else 0
        # Left arm
        la_x = cx - body_r + 3
        la_end_x = la_x - 18 + int(arm_swing)
        la_end_y = cy + 12 + int(math.sin(self.walk_cycle+1)*5)
        pygame.draw.line(self.scr, MONKEY_C, (la_x, cy-3), (la_end_x, la_end_y), 7)
        pygame.draw.circle(self.scr, MONKEY_D, (la_end_x, la_end_y), 5)

        # Right arm (banana grab)
        ra_x = cx + body_r - 3
        if self.has_banana or self.arm_reach > 0.3:
            reach_y = cy - 15 - int(self.arm_reach*35)
            reach_x = ra_x + int(self.arm_reach*10)
            pygame.draw.line(self.scr, MONKEY_C, (ra_x,cy-3), (reach_x,reach_y), 7)
            pygame.draw.circle(self.scr, MONKEY_D, (reach_x,reach_y), 5)
            if self.has_banana:
                pygame.draw.ellipse(self.scr, BANANA_C, (reach_x-4,reach_y-14,26,14))
                pygame.draw.ellipse(self.scr, (200,160,0), (reach_x-4,reach_y-14,26,14), 2)
        else:
            ra_end_x = ra_x + 18 - int(arm_swing)
            ra_end_y = cy + 12 - int(math.sin(self.walk_cycle+1)*5)
            pygame.draw.line(self.scr, MONKEY_C, (ra_x,cy-3), (ra_end_x,ra_end_y), 7)
            pygame.draw.circle(self.scr, MONKEY_D, (ra_end_x,ra_end_y), 5)

        # Head
        hx, hy = cx, cy - body_r - 14
        pygame.draw.circle(self.scr, MONKEY_C, (hx,hy), 19)
        pygame.draw.circle(self.scr, MONKEY_D, (hx,hy), 19, 2)

        # Ears
        for side in [-1,1]:
            ex = hx + side*(19-2)
            pygame.draw.circle(self.scr, MONKEY_C, (ex,hy-6), 10)
            pygame.draw.circle(self.scr, (200,130,70), (ex,hy-6), 6)

        # Muzzle
        pygame.draw.ellipse(self.scr, (220,175,100), (hx-11,hy+1,22,16))

        # Eyes with tracking
        blink = (self.tick%150 < 5)
        for side in [-1,1]:
            ex = hx + side*8
            pygame.draw.circle(self.scr, WHITE, (ex,hy-4), 6)
            if blink:
                pygame.draw.line(self.scr, (30,30,30), (ex-4,hy-4),(ex+4,hy-4), 2)
            else:
                # Pupils track banana
                bdir = 1 if BANANA_COL > self.mcol else (-1 if BANANA_COL < self.mcol else 0)
                px = ex + bdir*2; py = hy - 4 + (1 if self.on_box else 0)
                pygame.draw.circle(self.scr, (25,25,25), (px,py), 3)
                pygame.draw.circle(self.scr, WHITE, (px+1,py-1), 1)

        # Mouth
        if self.anim_state == AnimState.CELEBRATING:
            pygame.draw.ellipse(self.scr, (60,30,10), (hx-6,hy+10,12,8))
        else:
            pygame.draw.arc(self.scr, (60,30,10), pygame.Rect(hx-6,hy+7,12,8), math.pi, 2*math.pi, 2)

        # Crown/celebration
        if self.anim_state == AnimState.CELEBRATING:
            t = self.tick * 0.1
            for i in range(3):
                sx = hx-10+i*10; sy = hy-28+int(math.sin(t+i)*3)
                pygame.draw.polygon(self.scr, YELLOW, [(sx,sy+8),(sx+5,sy),(sx+10,sy+8)])

    def draw_hud(self):
        px = GX+COLS*TILE+20; pw = W-px-10
        panel = pygame.Rect(px,GY,pw,ROWS*TILE)
        ps = pygame.Surface((pw,ROWS*TILE), pygame.SRCALPHA); ps.fill((15,10,40,210))
        self.scr.blit(ps, panel.topleft)
        pygame.draw.rect(self.scr, ACCENT, panel, 2, border_radius=8)
        y = panel.y+10
        def lbl(txt, col=WHITE, font='sm'):
            nonlocal y
            s = self.fonts[font].render(txt, True, col); self.scr.blit(s, (px+10,y)); y+=s.get_height()+3
        lbl("STATE", ACCENT, 'med')
        lbl(f"Monkey  : col {self.mcol}")
        lbl(f"Box     : col {self.bcol}")
        lbl(f"On Box  : {'YES' if self.on_box else 'no'}", GREEN if self.on_box else WHITE)
        lbl(f"Banana  : {'GOT IT!' if self.has_banana else f'col {BANANA_COL}'}", YELLOW if self.has_banana else BANANA_C)
        y+=4; lbl("─"*16, GRID_C)
        lbl("AI PLANNER", ACCENT, 'med')
        lbl(f"Mode: {'AUTO-AI' if self.ai_mode else 'MANUAL'}", GREEN if self.ai_mode else STEPS_C)
        if self.ai_plan:
            lbl(f"Steps: {self.ai_idx}/{len(self.ai_plan)}", STEPS_C)
        lbl(f"Speed: {self.step_delay:.1f}s")
        y+=4; lbl("─"*16, GRID_C)
        lbl("LOG", ACCENT, 'med')
        for e in self.log[-5:]: lbl(f"• {e}", STEPS_C, 'xs')
        y+=4; lbl("─"*16, GRID_C)
        lbl("CONTROLS", ACCENT, 'med')
        for c in ["[A] AI Auto","[M] Manual","[R] Reset","[+/-] Speed","←→ Move","[Z/X] Push","[C] Climb","[G] Grab"]:
            lbl(c, WHITE, 'xs')

    def draw_plan_strip(self):
        if not self.ai_plan: return
        sy = GY+ROWS*TILE+30
        t = self.fonts['sm'].render("Plan:", True, ACCENT)
        self.scr.blit(t, (GX, sy))
        ox = GX+t.get_width()+8
        for i,act in enumerate(self.ai_plan):
            done = i<self.ai_idx; curr = i==self.ai_idx and self.ai_running
            col = GREEN if done else (YELLOW if curr else STEPS_C)
            bw = 84; br = pygame.Rect(ox+i*(bw+4), sy-2, bw, 22)
            if br.right > GX+COLS*TILE: break
            pygame.draw.rect(self.scr, (25,20,55), br, border_radius=5)
            pygame.draw.rect(self.scr, col, br, 2 if curr else 1, border_radius=5)
            s = self.fonts['xs'].render(ACTION_NAMES[act][:9], True, col)
            self.scr.blit(s, (br.x+4, br.y+4))

    def draw_msg(self):
        ms = pygame.Surface((W,34), pygame.SRCALPHA); ms.fill((15,10,40,200))
        self.scr.blit(ms, (0,H-38))
        t = self.fonts['med'].render(self.msg, True, self.msg_col)
        self.scr.blit(t, (W//2-t.get_width()//2, H-36))

    def events(self):
        for ev in pygame.event.get():
            if ev.type==pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type==pygame.KEYDOWN:
                if ev.key==pygame.K_r: self.reset()
                elif ev.key==pygame.K_a: self.ai_mode=True; self.run_ai()
                elif ev.key==pygame.K_m:
                    self.ai_mode=False; self.ai_running=False
                    self.msg="Manual: ←→ Move | Z/X Push | C Climb | G Grab"; self.msg_col=STEPS_C
                elif ev.key in (pygame.K_PLUS,pygame.K_EQUALS): self.step_delay=max(0.1,self.step_delay-0.1)
                elif ev.key==pygame.K_MINUS: self.step_delay=min(2,self.step_delay+0.1)
                if not self.ai_mode:
                    acts = {pygame.K_LEFT:Action.MOVE_LEFT, pygame.K_RIGHT:Action.MOVE_RIGHT,
                            pygame.K_z:Action.PUSH_LEFT, pygame.K_x:Action.PUSH_RIGHT,
                            pygame.K_c:Action.CLIMB_BOX, pygame.K_g:Action.GRAB_BANANA}
                    if ev.key in acts:
                        if self.apply(acts[ev.key]) and self.has_banana: self.trigger_win()

    def run(self):
        while True:
            self.clk.tick(FPS); self.tick+=1
            self.events()
            if self.ai_running: self.ai_tick()
            # Smooth animation
            if self.anim_t < 1:
                self.anim_t = min(1, self.anim_t+0.04)
                et = ease_out_cubic(self.anim_t)
                self.mx = lerp(self.mx, self.tx, et)
                self.my = lerp(self.my, self.ty, et)
            else:
                self.mx = self.tx; self.my = self.ty
                if self.anim_state in (AnimState.WALKING, AnimState.PUSHING):
                    self.anim_state = AnimState.IDLE
            self.shake(); self.particles.update()
            # Draw
            ox, oy = int(self.shake_x), int(self.shake_y)
            self.draw_bg(); self.draw_jungle(); self.draw_grid()
            # Box
            bx = col2x(self.bcol); by = row2y(FLOOR_ROW)-4
            self.draw_box(bx+ox, by+oy)
            # Banana
            self.draw_banana(col2x(BANANA_COL)+ox, GY+48+oy)
            # Monkey
            self.draw_monkey(int(self.mx)+ox, int(self.my)+oy)
            self.particles.draw(self.scr)
            self.draw_hud(); self.draw_plan_strip(); self.draw_msg()
            # Win overlay
            if self.win_timer>0:
                self.win_timer-=1
                sc = 1+0.04*math.sin(self.tick*0.15)
                for i,(txt,col,sz) in enumerate([("🎉 GOAL REACHED! 🎉",YELLOW,40),("Monkey Got the Banana!",GREEN,28),("Press [R] to Replay",WHITE,18)]):
                    f = pygame.font.SysFont("monospace",int(sz*sc),True)
                    t = f.render(txt,True,col)
                    self.scr.blit(t, (W//2-t.get_width()//2, H//3+i*50))
            pygame.display.flip()

if __name__ == "__main__":
    Game().run()
