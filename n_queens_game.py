"""
╔══════════════════════════════════════════════════════╗
║          N-QUEENS PUZZLE  ♛  Interactive Game        ║
║   Place N queens so no two attack each other         ║
║   Manual play + AI Backtracking solver               ║
╚══════════════════════════════════════════════════════╝
"""
import pygame, sys, math, random, time
from enum import Enum, auto

# ── Window ──
W, H = 1100, 750
FPS = 60

# ── Colors ──
BG1 = (12, 8, 32); BG2 = (28, 20, 58)
TILE_LIGHT = (70, 55, 110); TILE_DARK = (45, 32, 80)
TILE_HOVER = (90, 70, 140); TILE_ATTACK = (160, 40, 50, 120)
TILE_SAFE = (40, 160, 80, 80)
WHITE = (255,255,255); YELLOW = (255,220,50); GOLD = (255,200,60)
GREEN = (80,210,120); RED = (230,70,70); ACCENT = (130,80,220)
QUEEN_C = (255,215,0); QUEEN_OUTLINE = (180,140,20)
PANEL_BG = (18,12,45,220); GRID_BORDER = (100,70,180)
STEPS_C = (160,140,255); CONFLICT_LINE = (255,60,60,150)
CROWN_C = (255,200,50); BLUE = (80,140,255)
SHADOW = (0,0,0,80)

# ── Easing ──
def ease_out_back(t):
    c1=1.70158; c3=c1+1
    return 1+c3*(t-1)**3+c1*(t-1)**2

def ease_out_elastic(t):
    if t==0 or t==1: return t
    return 2**(-10*t)*math.sin((t*10-0.75)*(2*math.pi)/3)+1

# ── Particle System ──
class Particle:
    def __init__(s, x, y, vx, vy, color, life, size=3, grav=0.12):
        s.x,s.y,s.vx,s.vy=x,y,vx,vy
        s.color,s.life,s.max_life=color,life,life
        s.size,s.grav=size,grav
    def update(s):
        s.x+=s.vx; s.y+=s.vy; s.vy+=s.grav; s.life-=1
    def draw(s, surf):
        a=max(0,int(255*s.life/s.max_life))
        sz=max(1,int(s.size*s.life/s.max_life))
        ps=pygame.Surface((sz*2,sz*2),pygame.SRCALPHA)
        pygame.draw.circle(ps,(*s.color,a),(sz,sz),sz)
        surf.blit(ps,(int(s.x)-sz,int(s.y)-sz))

class Particles:
    def __init__(s): s.p=[]
    def emit(s,x,y,n,cols,spd=3,life=40,sz=3,grav=0.12):
        for _ in range(n):
            a=random.uniform(0,math.tau); sp=random.uniform(0.5,spd)
            s.p.append(Particle(x,y,math.cos(a)*sp,math.sin(a)*sp,
                random.choice(cols),int(life*random.uniform(0.5,1)),sz,grav))
    def sparkle(s,x,y,n=15):
        s.emit(x,y,n,[(255,255,200),(255,220,100),(255,200,50)],4,50,3,-0.05)
    def confetti(s,x,y,n=80):
        s.emit(x,y,n,[(255,80,80),(80,255,80),(80,80,255),(255,220,50),(200,80,255)],7,120,5,0.25)
    def place_burst(s,x,y):
        s.emit(x,y,12,[(255,215,0),(255,180,40),(200,160,30)],3,30,4,0.05)
    def remove_puff(s,x,y):
        s.emit(x,y,10,[(200,60,60),(180,40,40),(255,100,100)],2.5,25,3,0.08)
    def update(s):
        for p in s.p: p.update()
        s.p=[p for p in s.p if p.life>0]
    def draw(s,surf):
        for p in s.p: p.draw(surf)

# ── N-Queens Solver (Backtracking) ──
def solve_nqueens(n):
    """Returns one valid solution as list of (row,col) or [] if none."""
    cols,d1,d2 = set(),set(),set()
    result = []
    def bt(r):
        if r==n: return True
        for c in range(n):
            if c in cols or (r-c) in d1 or (r+c) in d2: continue
            cols.add(c); d1.add(r-c); d2.add(r+c)
            result.append((r,c))
            if bt(r+1): return True
            result.pop(); cols.remove(c); d1.remove(r-c); d2.remove(r+c)
        return False
    bt(0)
    return result

def solve_all_nqueens(n, limit=100):
    """Returns up to `limit` solutions."""
    cols,d1,d2 = set(),set(),set()
    solutions = []; current = []
    def bt(r):
        if len(solutions)>=limit: return
        if r==n: solutions.append(list(current)); return
        for c in range(n):
            if c in cols or (r-c) in d1 or (r+c) in d2: continue
            cols.add(c); d1.add(r-c); d2.add(r+c)
            current.append((r,c)); bt(r+1); current.pop()
            cols.remove(c); d1.remove(r-c); d2.remove(r+c)
    bt(0)
    return solutions

# ── Game ──
class NQueensGame:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("♛ N-Queens Puzzle — Interactive AI Game")
        self.scr = pygame.display.set_mode((W, H))
        self.clk = pygame.time.Clock()
        self.tick = 0
        self.fonts = {
            'big': pygame.font.SysFont("monospace",30,True),
            'med': pygame.font.SysFont("monospace",20,True),
            'sm': pygame.font.SysFont("monospace",16),
            'xs': pygame.font.SysFont("monospace",13),
            'queen': pygame.font.SysFont("serif",36,True),
        }
        self.particles = Particles()
        self.stars = [(random.randint(0,W),random.randint(0,100),random.uniform(0.4,1.4),random.randint(1,2)) for _ in range(35)]
        self.set_n(8)

    def set_n(self, n):
        self.n = n
        self.queens = []  # list of (row, col)
        self.tile_size = min(60, (H-200)//n, 500//n)
        self.grid_x = 50
        self.grid_y = 110
        self.grid_w = self.tile_size * n
        self.grid_h = self.tile_size * n
        self.hover = None  # (row,col) under mouse
        self.conflicts = []  # list of ((r1,c1),(r2,c2))
        self.solved = False
        self.win_timer = 0
        self.msg = f"{n}-Queens: Click cells to place/remove queens"
        self.msg_col = STEPS_C
        self.ai_solving = False
        self.ai_solution = []
        self.ai_step = 0
        self.ai_timer = 0
        self.queen_anims = {}  # (r,c) -> anim_t (0..1)
        self.attack_lines_alpha = 0
        self.total_solutions = None
        self.log = []

    def cell_at(self, mx, my):
        if mx<self.grid_x or my<self.grid_y: return None
        c = (mx-self.grid_x)//self.tile_size
        r = (my-self.grid_y)//self.tile_size
        if 0<=r<self.n and 0<=c<self.n: return (r,c)
        return None

    def cell_center(self, r, c):
        return (self.grid_x+c*self.tile_size+self.tile_size//2,
                self.grid_y+r*self.tile_size+self.tile_size//2)

    def toggle_queen(self, r, c):
        if self.solved or self.ai_solving: return
        pos = (r,c)
        if pos in self.queens:
            self.queens.remove(pos)
            cx,cy = self.cell_center(r,c)
            self.particles.remove_puff(cx,cy)
            if pos in self.queen_anims: del self.queen_anims[pos]
            self.log.append(f"Removed ({r},{c})")
        else:
            if len(self.queens) >= self.n:
                self.msg = f"Max {self.n} queens! Remove one first."; self.msg_col = RED; return
            self.queens.append(pos)
            self.queen_anims[pos] = 0.0
            cx,cy = self.cell_center(r,c)
            self.particles.place_burst(cx,cy)
            self.log.append(f"Placed ({r},{c})")
        if len(self.log)>8: self.log.pop(0)
        self.update_conflicts()
        self.check_win()

    def update_conflicts(self):
        self.conflicts = []
        qs = self.queens
        for i in range(len(qs)):
            for j in range(i+1,len(qs)):
                r1,c1 = qs[i]; r2,c2 = qs[j]
                if r1==r2 or c1==c2 or abs(r1-r2)==abs(c1-c2):
                    self.conflicts.append((qs[i],qs[j]))
        if self.conflicts:
            self.msg = f"⚠ {len(self.conflicts)} conflict(s) found!"; self.msg_col = RED
        elif len(self.queens)==self.n:
            pass  # win handled in check_win
        else:
            left = self.n - len(self.queens)
            self.msg = f"Place {left} more queen{'s' if left>1 else ''}"; self.msg_col = STEPS_C

    def check_win(self):
        if len(self.queens)==self.n and not self.conflicts:
            self.solved = True; self.win_timer = 300
            self.msg = "🎉 Solved! All queens are safe! Press [R] to replay"; self.msg_col = YELLOW
            cx = self.grid_x + self.grid_w//2
            cy = self.grid_y + self.grid_h//2
            self.particles.confetti(cx, cy)
            self.particles.sparkle(cx, cy-50, 25)

    def run_ai_solve(self):
        self.queens = []; self.queen_anims = {}; self.conflicts = []
        self.solved = False; self.ai_solving = True
        self.ai_solution = solve_nqueens(self.n)
        self.ai_step = 0; self.ai_timer = time.time()
        self.msg = f"AI Solving {self.n}-Queens with backtracking…"; self.msg_col = GREEN
        self.log.append("AI Solver started")

    def ai_tick(self):
        if not self.ai_solving or self.ai_step >= len(self.ai_solution): return
        if time.time()-self.ai_timer < 0.35: return
        r,c = self.ai_solution[self.ai_step]
        self.queens.append((r,c))
        self.queen_anims[(r,c)] = 0.0
        cx,cy = self.cell_center(r,c)
        self.particles.place_burst(cx,cy)
        self.log.append(f"AI: ({r},{c})")
        if len(self.log)>8: self.log.pop(0)
        self.ai_step += 1; self.ai_timer = time.time()
        self.update_conflicts()
        if self.ai_step >= len(self.ai_solution):
            self.ai_solving = False
            self.check_win()

    def count_solutions(self):
        sols = solve_all_nqueens(self.n, 100)
        self.total_solutions = len(sols)
        self.msg = f"Found {'100+' if self.total_solutions>=100 else self.total_solutions} solutions for {self.n}-Queens"
        self.msg_col = BLUE

    def get_attacked_cells(self):
        """Return set of cells attacked by any queen."""
        attacked = set()
        for r,c in self.queens:
            for i in range(self.n):
                attacked.add((r,i)); attacked.add((i,c))
                if 0<=r+i<self.n and 0<=c+i<self.n: attacked.add((r+i,c+i))
                if 0<=r-i<self.n and 0<=c-i<self.n: attacked.add((r-i,c-i))
                if 0<=r+i<self.n and 0<=c-i<self.n: attacked.add((r+i,c-i))
                if 0<=r-i<self.n and 0<=c+i<self.n: attacked.add((r-i,c+i))
        return attacked

    # ── Drawing ──
    def draw_bg(self):
        for y in range(H):
            t=y/H
            r=int(BG1[0]*(1-t)+BG2[0]*t); g=int(BG1[1]*(1-t)+BG2[1]*t); b=int(BG1[2]*(1-t)+BG2[2]*t)
            pygame.draw.line(self.scr,(r,g,b),(0,y),(W,y))
        # Stars
        for x,y,spd,sz in self.stars:
            a=int(130+100*math.sin(self.tick*0.02*spd))
            pygame.draw.circle(self.scr,(a,a,int(a*0.9)),(x,y),sz)

    def draw_title(self):
        txt = f"♛  {self.n}-Queens Puzzle  ♛"
        t = self.fonts['big'].render(txt, True, GOLD)
        self.scr.blit(t, (W//2 - t.get_width()//2, 20))
        sub = self.fonts['xs'].render("Place queens so none attack each other — rows, columns & diagonals",True,(160,140,200))
        self.scr.blit(sub, (W//2-sub.get_width()//2, 60))

    def draw_board(self):
        ts = self.tile_size; gx,gy = self.grid_x, self.grid_y
        attacked = self.get_attacked_cells() if self.queens else set()

        for r in range(self.n):
            for c in range(self.n):
                x,y = gx+c*ts, gy+r*ts
                # Base tile
                base = TILE_LIGHT if (r+c)%2==0 else TILE_DARK
                pygame.draw.rect(self.scr, base, (x,y,ts,ts))

                # Hover highlight
                if self.hover==(r,c) and (r,c) not in self.queens:
                    hs = pygame.Surface((ts,ts),pygame.SRCALPHA)
                    hs.fill((*TILE_HOVER,60))
                    self.scr.blit(hs,(x,y))

                # Attack zone shading (red tint for attacked, green for safe)
                if self.queens and (r,c) not in self.queens:
                    overlay = pygame.Surface((ts,ts),pygame.SRCALPHA)
                    if (r,c) in attacked:
                        alpha = int(30 + 15*math.sin(self.tick*0.06))
                        overlay.fill((200,40,40,alpha))
                    else:
                        overlay.fill((40,200,80,20))
                    self.scr.blit(overlay,(x,y))

        # Grid border
        pygame.draw.rect(self.scr, GRID_BORDER, (gx-2,gy-2,self.grid_w+4,self.grid_h+4), 3, border_radius=4)
        # Row/col labels
        for i in range(self.n):
            t = self.fonts['xs'].render(str(i),True,(100,80,150))
            self.scr.blit(t,(gx+i*ts+ts//2-4, gy+self.grid_h+6))
            self.scr.blit(t,(gx-18, gy+i*ts+ts//2-6))

    def draw_conflict_lines(self):
        for (r1,c1),(r2,c2) in self.conflicts:
            x1,y1 = self.cell_center(r1,c1)
            x2,y2 = self.cell_center(r2,c2)
            # Animated pulsing red line
            alpha = int(120+80*math.sin(self.tick*0.1))
            ls = pygame.Surface((W,H),pygame.SRCALPHA)
            pygame.draw.line(ls,(255,50,50,alpha),(x1,y1),(x2,y2),3)
            self.scr.blit(ls,(0,0))
            # X marks at midpoint
            mx,my = (x1+x2)//2, (y1+y2)//2
            sz = 8
            pygame.draw.line(self.scr,RED,(mx-sz,my-sz),(mx+sz,my+sz),3)
            pygame.draw.line(self.scr,RED,(mx+sz,my-sz),(mx-sz,my+sz),3)

    def draw_queen(self, r, c):
        cx,cy = self.cell_center(r,c)
        ts = self.tile_size

        # Animate placement
        anim = self.queen_anims.get((r,c), 1.0)
        if anim < 1.0:
            anim = min(1.0, anim + 0.04)
            self.queen_anims[(r,c)] = anim
        scale = ease_out_back(anim)

        # Glow
        glow_r = int(ts*0.45*scale)
        gs = pygame.Surface((glow_r*2,glow_r*2),pygame.SRCALPHA)
        in_conflict = any((r,c) in pair for pair in self.conflicts)
        glow_col = (255,60,60,40) if in_conflict else (255,215,0,35)
        pygame.draw.circle(gs, glow_col, (glow_r,glow_r), glow_r)
        self.scr.blit(gs,(cx-glow_r,cy-glow_r))

        # Shadow
        sh = pygame.Surface((int(ts*0.6),10),pygame.SRCALPHA)
        pygame.draw.ellipse(sh,(0,0,0,60),sh.get_rect())
        self.scr.blit(sh,(cx-int(ts*0.3),cy+int(ts*0.3*scale)))

        # Queen body — elegant chess piece
        sz = int(ts*0.35*scale)
        qy = cy + int((1-scale)*20)
        # Base
        pygame.draw.ellipse(self.scr, QUEEN_C, (cx-sz,qy+sz-6,sz*2,12))
        pygame.draw.ellipse(self.scr, QUEEN_OUTLINE, (cx-sz,qy+sz-6,sz*2,12),2)
        # Body (trapezoid via polygon)
        bw_top = int(sz*0.5); bw_bot = int(sz*0.9)
        pts = [(cx-bw_bot,qy+sz-6),(cx+bw_bot,qy+sz-6),
               (cx+bw_top,qy-sz+8),(cx-bw_top,qy-sz+8)]
        pygame.draw.polygon(self.scr, QUEEN_C, pts)
        pygame.draw.polygon(self.scr, QUEEN_OUTLINE, pts, 2)
        # Crown spikes
        crown_y = qy - sz + 8
        spikes = 5
        for i in range(spikes):
            sx = cx - bw_top + int(bw_top*2*i/(spikes-1))
            pygame.draw.polygon(self.scr, QUEEN_C,
                [(sx-4,crown_y),(sx,crown_y-10),(sx+4,crown_y)])
            pygame.draw.circle(self.scr, (255,100,100), (sx,crown_y-12), 3)
        # Jewel center
        pygame.draw.circle(self.scr, (200,50,50), (cx,qy), 4)
        pygame.draw.circle(self.scr, (255,100,100), (cx,qy), 4, 1)
        # Outline shimmer
        shimmer = int(20*math.sin(self.tick*0.08 + r*2 + c))
        col = (min(255,QUEEN_C[0]+shimmer), min(255,QUEEN_C[1]+shimmer), QUEEN_C[2])
        pygame.draw.polygon(self.scr, col, pts, 1)

    def draw_hud(self):
        px = self.grid_x+self.grid_w+30; pw = W-px-15
        panel_h = self.grid_h + 30
        ps = pygame.Surface((pw, panel_h),pygame.SRCALPHA); ps.fill((15,10,40,210))
        self.scr.blit(ps,(px,self.grid_y-10))
        pygame.draw.rect(self.scr, ACCENT, (px,self.grid_y-10,pw,panel_h), 2, border_radius=8)
        y = self.grid_y
        def lbl(txt, col=WHITE, font='sm'):
            nonlocal y
            s=self.fonts[font].render(txt,True,col); self.scr.blit(s,(px+12,y)); y+=s.get_height()+3
        lbl("GAME STATE",ACCENT,'med')
        lbl(f"Board     : {self.n}×{self.n}")
        lbl(f"Queens    : {len(self.queens)}/{self.n}")
        lbl(f"Conflicts : {len(self.conflicts)}", RED if self.conflicts else GREEN)
        lbl(f"Status    : {'SOLVED!' if self.solved else 'Playing…'}", YELLOW if self.solved else WHITE)
        if self.total_solutions is not None:
            lbl(f"Solutions : {'100+' if self.total_solutions>=100 else self.total_solutions}", BLUE)
        y+=6; lbl("─"*18, (50,40,80))
        lbl("QUEEN POSITIONS",ACCENT,'med')
        if self.queens:
            for i,(r,c) in enumerate(self.queens):
                in_c = any((r,c) in pair for pair in self.conflicts)
                lbl(f"  ♛ Q{i+1}: row {r}, col {c}", RED if in_c else GREEN, 'xs')
        else:
            lbl("  (none placed)", (120,100,160), 'xs')
        y+=6; lbl("─"*18, (50,40,80))
        lbl("ACTION LOG",ACCENT,'med')
        for e in self.log[-4:]: lbl(f"• {e}", STEPS_C, 'xs')
        y+=6; lbl("─"*18, (50,40,80))
        lbl("CONTROLS",ACCENT,'med')
        ctrls = ["Click : Place/Remove","[A] AI Auto-Solve","[R] Reset Board",
                 "[S] Count Solutions","[4-12] Change N","[C] Clear All"]
        for c in ctrls: lbl(c, WHITE, 'xs')

    def draw_msg(self):
        ms = pygame.Surface((W,34),pygame.SRCALPHA); ms.fill((15,10,40,200))
        self.scr.blit(ms,(0,H-40))
        t = self.fonts['med'].render(self.msg,True,self.msg_col)
        self.scr.blit(t,(W//2-t.get_width()//2, H-38))

    def draw_n_selector(self):
        y = self.grid_y + self.grid_h + 40
        lbl = self.fonts['sm'].render("Board Size:  ",True,ACCENT)
        self.scr.blit(lbl,(self.grid_x, y))
        ox = self.grid_x + lbl.get_width()
        for n in range(4,13):
            bx = ox + (n-4)*42; bw = 38
            active = n==self.n
            col = GOLD if active else (80,60,130)
            pygame.draw.rect(self.scr, col, (bx,y-2,bw,24), border_radius=5)
            if active: pygame.draw.rect(self.scr, WHITE, (bx,y-2,bw,24), 2, border_radius=5)
            t = self.fonts['xs'].render(str(n),True, (30,20,50) if active else (160,140,200))
            self.scr.blit(t,(bx+bw//2-t.get_width()//2, y+2))

    def draw_win(self):
        if self.win_timer <= 0: return
        self.win_timer -= 1
        sc = 1+0.04*math.sin(self.tick*0.15)
        texts = [("🎉 PUZZLE SOLVED! 🎉",YELLOW,38),
                 (f"All {self.n} Queens Are Safe!",GREEN,26),
                 ("Press [R] to Play Again",WHITE,18)]
        for i,(txt,col,sz) in enumerate(texts):
            f=pygame.font.SysFont("monospace",int(sz*sc),True)
            t=f.render(txt,True,col)
            self.scr.blit(t,(W//2-t.get_width()//2, H//3+i*48))

    # ── Events ──
    def events(self):
        mx, my = pygame.mouse.get_pos()
        self.hover = self.cell_at(mx, my)

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                cell = self.cell_at(*ev.pos)
                if cell: self.toggle_queen(*cell)
                # Check N selector click
                y = self.grid_y + self.grid_h + 40
                lbl_w = self.fonts['sm'].size("Board Size:  ")[0]
                ox = self.grid_x + lbl_w
                for n in range(4,13):
                    bx = ox+(n-4)*42
                    if bx<=ev.pos[0]<=bx+38 and y-2<=ev.pos[1]<=y+22:
                        self.set_n(n); break
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_r: self.set_n(self.n)
                elif ev.key == pygame.K_a: self.run_ai_solve()
                elif ev.key == pygame.K_s: self.count_solutions()
                elif ev.key == pygame.K_c:
                    self.queens=[]; self.queen_anims={}; self.conflicts=[]
                    self.solved=False; self.msg=f"Board cleared"; self.msg_col=STEPS_C
                    self.log.append("Cleared all")
                elif pygame.K_4 <= ev.key <= pygame.K_9:
                    self.set_n(ev.key - pygame.K_0)
                elif ev.key == pygame.K_0: self.set_n(10)
                elif ev.key == pygame.K_1: # 1 = 11 if shift
                    pass  # handled by number keys above

    # ── Main Loop ──
    def run(self):
        while True:
            self.clk.tick(FPS); self.tick += 1
            self.events()
            if self.ai_solving: self.ai_tick()
            self.particles.update()
            # Draw
            self.draw_bg()
            self.draw_title()
            self.draw_board()
            self.draw_conflict_lines()
            for r,c in self.queens: self.draw_queen(r,c)
            self.particles.draw(self.scr)
            self.draw_hud()
            self.draw_n_selector()
            self.draw_msg()
            self.draw_win()
            pygame.display.flip()

if __name__ == "__main__":
    NQueensGame().run()
