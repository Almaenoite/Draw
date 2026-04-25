# -*- coding: utf-8 -*-
"""DRAW v2 — 3 joueurs, sons, mains visibles, plateau 3 cotes"""
import sys, os, random, math, shutil, array as _arr

try:
    import pygame, pygame.gfxdraw
except ImportError:
    try:
        import pygame_ce as pygame; import pygame.gfxdraw
    except ImportError:
        print("py -m pip install pygame-ce"); sys.exit(1)

pygame.mixer.pre_init(44100, -16, 1, 512)
pygame.init()

# DPI Awareness fix for Windows
if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except: pass

# Resource path resolution for PyInstaller
def get_res_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

HERE   = os.path.dirname(os.path.abspath(__file__))
ASSETS = get_res_path("assets")
# If running from a subdirectory (like 'py'), look one level up for assets
if not hasattr(sys, '_MEIPASS') and not os.path.exists(ASSETS):
    ASSETS = os.path.join(HERE, "..", "assets")
os.makedirs(ASSETS, exist_ok=True)
_BR = os.path.join(os.path.expanduser("~"),".gemini","antigravity","brain","05045159-870f-4b6e-9e1b-d3d9c3c4a5c9")
for _s,_d in [("menu_bg_1777065836799.png","menu_bg.png"),("game_bg_1777065851720.png","game_bg.png"),
               ("characters_1777065865070.png","characters.png"),("card_back_1777065878359.png","card_back.png"),
               ("card_bg_1777071193155.png","card_bg.png")]:
    _sp=os.path.join(_BR,_s); _dp=os.path.join(ASSETS,_d)
    if os.path.exists(_sp) and not os.path.exists(_dp): shutil.copy(_sp,_dp)

W,H=1280,720; IS_FULL=False
# Use SCALED for automatic letterboxing/scaling in fullscreen
def reset_screen(win_w, win_h, fullscreen=False):
    global screen, IS_FULL
    IS_FULL = fullscreen
    flags = pygame.DOUBLEBUF | pygame.HWSURFACE | pygame.SCALED
    if IS_FULL: flags |= pygame.FULLSCREEN
    return pygame.display.set_mode((win_w, win_h), flags)

screen = reset_screen(W, H)
pygame.display.set_caption("DRAW  ✦  Les Ombres Jouent")
clock=pygame.time.Clock(); FPS=60; MAX_PL=2

BG=(8,5,14); PANEL=(18,11,30); PANEL2=(30,18,48)
BORDER=(78,52,108); BORDER2=(125,88,165); GOLD=(218,168,72); GOLD2=(255,212,105)
GREEN=(62,162,87); GREEN2=(92,208,122); WHITE=(235,225,245); GRAY=(115,100,135)
DIM=(65,55,80); BLACK=(4,2,9); BUST_C=(208,28,40)
# Atmospheric dark tints for card symbols (desaturated, dark)
CARD_SYM=[(90,110,160),(80,140,160),(75,150,125),(85,145,90),(140,150,80),
           (160,135,75),(160,110,75),(155,85,80),(140,85,135),(120,80,165)]
ANIMALS=[{"name":"Chat Maudit","color":(150,50,180),"key":"cat"},
         {"name":"Lapin Spectral","color":(200,180,220),"key":"rabbit"},
         {"name":"Renard Obscur","color":(220,100,50),"key":"fox"},
         {"name":"Raton Hanté","color":(120,120,165),"key":"raccoon"},
         {"name":"Corbeau","color":(80,80,125),"key":"crow"},
         {"name":"Grenouille","color":(55,160,80),"key":"frog"}]

# ── Pixel-art font (upscale trick: render small, scale up 3x, no AA) ──────────
def _make_pf(base_size, scale=3):
    """Returns a pseudo pixel-art font renderer. Returns (render_fn, size_fn)."""
    import urllib.request as _ur
    fpath=os.path.join(ASSETS,"PressStart2P.ttf")
    if not os.path.exists(fpath):
        try:
            _ur.urlretrieve("https://github.com/google/fonts/raw/main/ofl/pressstart2p/PressStart2P-Regular.ttf",fpath)
        except: fpath=None
    try:
        f=pygame.font.Font(fpath,base_size) if fpath else pygame.font.Font(None,base_size)
    except: f=pygame.font.Font(None,base_size)
    return f

RES_LIST = [(1280, 720), (1600, 900), (1920, 1080)]
res_idx = 0
US = 1.0  # UI Scale factor

def update_global_scales():
    global US, F_TITLE, F_BIG, F_MED, F_SML, PZONE
    US = W / 1280.0
    F_TITLE = _make_pf(int(32 * US))
    F_BIG = _make_pf(int(20 * US))
    F_MED = _make_pf(int(14 * US))
    F_SML = _make_pf(int(10 * US))
    PZONE=[(W//4,  H//2+40*US, W//4-20*US,  H//2-130*US,'left'),
           (3*W//4,H//2+40*US, 3*W//4+20*US,H//2-130*US,'right')]

update_global_scales()



def dtxt(surf,text,font,color,cx,cy,anchor="center"):
    # Outline (Black for maximum contrast)
    out_c = (4,2,8)
    off = max(1, int(1.2 * US))
    txt_str = str(text)
    # Draw outline in 8 directions
    for dx,dy in [(-off,-off),(0,-off),(off,-off),(-off,0),(off,0),(-off,off),(0,off),(off,off)]:
        sh_s=font.render(txt_str,True,out_c); sh_r=sh_s.get_rect()
        if anchor=="center": sh_r.center=(cx+dx,cy+dy)
        elif anchor=="midleft": sh_r.midleft=(cx+dx,cy+dy)
        elif anchor=="midright": sh_r.midright=(cx+dx,cy+dy)
        surf.blit(sh_s,sh_r)
    # Main text
    s=font.render(txt_str,True,color); r=s.get_rect()
    if anchor=="center": r.center=(cx,cy)
    elif anchor=="midleft": r.midleft=(cx,cy)
    elif anchor=="midright": r.midright=(cx,cy)
    surf.blit(s,r); return r

# ── Sound engine ──────────────────────────────────────────────────────────────
class SFX:
    SR=44100; _s={}
    @classmethod
    def _tone(cls,freq,dur,vol=0.3,fade=True):
        n=int(cls.SR*dur); b=_arr.array('h')
        for i in range(n):
            t=i/cls.SR; env=max(0.0,1.0-i/n) if fade else 1.0
            b.append(max(-32767,min(32767,int(vol*32767*math.sin(2*math.pi*freq*t)*env))))
        return pygame.mixer.Sound(buffer=b)
    @classmethod
    def _chord(cls,freqs,dur,vol=0.25):
        n=int(cls.SR*dur); b=_arr.array('h')
        for i in range(n):
            t=i/cls.SR; env=max(0.0,1.0-i/n)
            v=sum(math.sin(2*math.pi*f*t) for f in freqs)/len(freqs)
            b.append(max(-32767,min(32767,int(vol*32767*v*env))))
        return pygame.mixer.Sound(buffer=b)
    @classmethod
    def _bgm(cls,dur=20.0):
        n=int(cls.SR*dur); b=_arr.array('h')
        # Horror atmosphere: 4 layers
        for i in range(n):
            t=i/cls.SR
            # 1. Heartbeat pulse (60 BPM)
            pulse = math.sin(2*math.pi*55*t) * max(0, math.sin(2*math.pi*1.0*t)**8)
            # 2. Dissonant Drone (40Hz + 41.5Hz for unsettling 'beating' effect)
            drone = 0.4 * (math.sin(2*math.pi*40*t) + math.sin(2*math.pi*41.5*t))
            # 3. Ghostly Highs (random-ish shifting harmonics)
            ghost = 0.06 * math.sin(2*math.pi*330*t + 2*math.sin(2*math.pi*0.15*t))
            ghost += 0.04 * math.sin(2*math.pi*440*t + 3*math.sin(2*math.pi*0.11*t))
            # 4. Low frequency rumble (LFO noise-like)
            rumble = 0.1 * math.sin(2*math.pi*30*t + math.sin(2*math.pi*0.05*t))
            
            v = (pulse*0.3 + drone*0.5 + ghost*0.2 + rumble*0.4)
            b.append(max(-32767,min(32767,int(v*14000))))
        return pygame.mixer.Sound(buffer=b)
    @classmethod
    def init(cls):
        try:
            cls._s={'draw':cls._tone(880,0.12,0.28),'draw3':cls._chord([660,784,988],0.2,0.28),
                    'bust':cls._chord([110,131,165],0.7,0.4),'pass':cls._tone(550,0.08,0.15),
                    'win':cls._chord([523,659,784,1047],0.9,0.32),'select':cls._tone(660,0.09,0.2),
                    'bgm':cls._bgm()}
            cls._s['bgm'].set_volume(0.28); cls._s['bgm'].play(-1)
        except Exception as e: print(f"[audio] {e}")
    @classmethod
    def play(cls,name):
        try: cls._s.get(name) and cls._s[name].play()
        except: pass

# ── Assets ────────────────────────────────────────────────────────────────────
def aspect_scale(img, target_w, target_h):
    """Scales an image to fill the target area while maintaining aspect ratio."""
    sw, sh = img.get_size()
    ratio = max(target_w / sw, target_h / sh)
    new_w, new_h = int(sw * ratio), int(sh * ratio)
    # Use scale (nearest) for pixel art, smoothscale only if it's a high-res photo-like bg
    scaled = pygame.transform.scale(img, (new_w, new_h))
    surf = pygame.Surface((target_w, target_h), pygame.SRCALPHA)
    surf.blit(scaled, ((target_w - new_w) // 2, (target_h - new_h) // 2))
    return surf

_cache={}
def load_img(name, size=None, fill=False):
    k = (name, size, fill)
    if k not in _cache:
        p = os.path.join(ASSETS, name)
        if not os.path.exists(p): return None
        img = pygame.image.load(p).convert_alpha()
        if size:
            if fill:
                img = aspect_scale(img, size[0], size[1])
            else:
                img = pygame.transform.scale(img, size)
        _cache[k] = img
    return _cache[k]

_bg_cache={}
def get_bg(name):
    if name not in _bg_cache:
        # Fill screen while keeping aspect ratio
        img = load_img(f"{name}.png", (W, H), fill=True)
        if img: _bg_cache[name] = img
        else:
            s = pygame.Surface((W, H)); s.fill(BG); _bg_cache[name] = s
    return _bg_cache[name]

_portraits={}
def get_portrait(key):
    global _portraits
    if not _portraits:
        sheet=load_img("characters.png")
        sz = int(130 * US)
        for i,a in enumerate(ANIMALS):
            if sheet:
                sw,sh=sheet.get_size(); pw,ph=sw//3,sh//2
                sub=sheet.subsurface((i%3*pw,i//3*ph,pw,ph))
                _portraits[a["key"]]=pygame.transform.scale(sub,(sz,sz))
            else:
                s=pygame.Surface((sz,sz),pygame.SRCALPHA)
                pygame.draw.circle(s,a["color"],(sz//2,sz//2+int(5*US)),int(48*US))
                _portraits[a["key"]]=s
    return _portraits.get(key)

# ── Draw helpers ──────────────────────────────────────────────────────────────
def dpanel(surf,rect,col=PANEL,bdr=BORDER,r=8,bw=2):
    pygame.draw.rect(surf,col,rect,border_radius=r)
    pygame.draw.rect(surf,bdr,rect,bw,border_radius=r)
def lerp(a,b,t): return a+(b-a)*t
def ease_out(t): return 1-(1-t)**3

CW,CH=85,119
_card_bg_cache={}
def _card_base(w,h):
    k=(w,h)
    if k not in _card_bg_cache:
        img=load_img("card_bg.png",(w,h),fill=True)
        s=img.copy() if img else None
        if s is None:
            s=pygame.Surface((w,h),pygame.SRCALPHA)
            pygame.draw.rect(s,(12,8,20),(0,0,w,h),border_radius=int(5*US))
            pygame.draw.rect(s,(55,40,75),(0,0,w,h),max(1,int(2*US)),border_radius=int(5*US))
        _card_bg_cache[k]=s
    return _card_bg_cache[k].copy()

def draw_card(surf,value,x,y,scale=1.0,alpha=255,glow=False):
    scl = scale * US
    w,h=int(CW*scl),int(CH*scl)
    if w<4 or h<4: return
    if value==0:
        img=load_img("card_back.png",(w,h))
        s=img.copy() if img else pygame.Surface((w,h),pygame.SRCALPHA)
        if not img:
            pygame.draw.rect(s,(12,8,20),(0,0,w,h),border_radius=5)
            pygame.draw.rect(s,(80,55,110),(0,0,w,h),2,border_radius=5)
        s.set_alpha(alpha); surf.blit(s,(x-w//2,y-h//2)); return
    s=_card_base(w,h)
    sym=CARD_SYM[value-1]; dim_sym=tuple(max(0,c-30) for c in sym)
    if glow:
        gs=pygame.Surface((w+14,h+14),pygame.SRCALPHA)
        pygame.draw.rect(gs,(*sym,60),(0,0,w+14,h+14),border_radius=10)
        surf.blit(gs,(x-w//2-7,y-h//2-7))
    cx2,cy2=w//2,h//2; r2=int(min(w,h)*0.22)
    lt=(*sym,210); dk=(*dim_sym,180)
    if value==1:
        pygame.draw.ellipse(s,lt,(cx2-r2,cy2-r2//2,r2*2,r2),2)
        pygame.draw.circle(s,(220,210,180,200),(cx2,cy2),r2//2)
        pygame.draw.circle(s,dk,(cx2,cy2),r2//4)
    elif value==2:
        for dx,dy in [(-r2,-r2),(r2,r2)]: pygame.draw.circle(s,lt,(cx2+dx,cy2+dy),r2//3,2)
        pygame.draw.line(s,lt,(cx2-r2,cy2-r2),(cx2+r2,cy2+r2),2)
        pygame.draw.line(s,lt,(cx2-r2,cy2+r2),(cx2+r2,cy2-r2),2)
    elif value==3:
        pts3=[(cx2,cy2-r2),(cx2-r2,cy2+r2//2),(cx2+r2,cy2+r2//2)]
        pygame.draw.polygon(s,lt,pts3,2)
        for px3,py3 in pts3: pygame.draw.circle(s,lt,(px3,py3),3)
    elif value==4:
        pts4=[(cx2,cy2-r2),(cx2+r2,cy2),(cx2,cy2+r2),(cx2-r2,cy2)]
        pygame.draw.polygon(s,lt,pts4,2); pygame.draw.circle(s,lt,(cx2,cy2),3)
    elif value==5:
        ang=[math.pi*2*i/5-math.pi/2 for i in range(5)]
        sp5=[(cx2+int(r2*math.cos(a)),cy2+int(r2*math.sin(a))) for a in ang]
        pygame.draw.polygon(s,lt,[sp5[i] for i in [0,2,4,1,3]],2)
    elif value==6:
        ang6=[math.pi*2*i/6 for i in range(6)]
        h6=[(cx2+int(r2*math.cos(a)),cy2+int(r2*math.sin(a))) for a in ang6]
        pygame.draw.polygon(s,lt,h6,2); pygame.draw.circle(s,lt,(cx2,cy2),3)
    elif value==7:
        for i in range(7):
            a=math.pi*2*i/7-math.pi/2; rr=r2 if i%2==0 else r2//2
            pygame.draw.circle(s,lt,(cx2+int(rr*math.cos(a)),cy2+int(rr*math.sin(a))),2)
    elif value==8:
        for i in range(4): pygame.draw.line(s,lt,(cx2-r2,cy2-r2+i*(r2//2)*2+r2//2),(cx2+r2,cy2-r2+i*(r2//2)*2+r2//2),1)
        for rad in [r2//3,r2*2//3,r2]: pygame.draw.circle(s,(*sym,80),(cx2,cy2),rad,1)
    elif value==9:
        for di in range(3):
            for dj in range(3): pygame.draw.circle(s,lt,(cx2-r2+di*r2,cy2-r2+dj*r2),2 if (di+dj)%2==0 else 3)
    elif value==10:
        pts10=[(cx2-r2,cy2+r2//2),(cx2-r2,cy2-r2//3),(cx2-r2//2,cy2),(cx2,cy2-r2),(cx2+r2//2,cy2),(cx2+r2,cy2-r2//3),(cx2+r2,cy2+r2//2)]
        pygame.draw.lines(s,lt,False,pts10,2)
        for px3,py3 in [(cx2-r2,cy2-r2//3),(cx2,cy2-r2),(cx2+r2,cy2-r2//3)]: pygame.draw.circle(s,lt,(px3,py3),3)
    # Card numbers (Top-left and Bottom-right)
    f_card = F_MED if scl < 1.5 else F_BIG
    t_val = str(value)
    # Top Left
    dtxt(s, t_val, f_card, WHITE, 18*scl, 22*scl)
    # Bottom Right (inverted-ish)
    dtxt(s, t_val, f_card, WHITE, w-18*scl, h-22*scl)

    s.set_alpha(alpha); surf.blit(s,(x-w//2,y-h//2))

def draw_hand(surf,hand,cx,cy,scale=1.0,highlight=[]):
    if not hand: dtxt(surf,"(vide)",F_SML,DIM,cx,cy); return
    sp=min(int((CW+8)*scale),(W-80)//max(len(hand),1))
    total=sp*(len(hand)-1)
    for i,v in enumerate(sorted(hand)):
        draw_card(surf,v,cx-total//2+i*sp,cy,scale,glow=(v in highlight))

# ── Particles ─────────────────────────────────────────────────────────────────
class Pt:
    def __init__(self,x,y,c):
        self.x,self.y=float(x),float(y); a=random.uniform(0,math.tau); sp=random.uniform(2,9)
        self.vx,self.vy=math.cos(a)*sp,math.sin(a)*sp-random.uniform(1,4)
        self.life=1.0; self.dec=random.uniform(0.016,0.04); self.sz=random.randint(3,8); self.c=c
    def upd(self):
        self.x+=self.vx; self.y+=self.vy; self.vy+=0.2; self.life-=self.dec; return self.life>0
    def draw(self,surf):
        s=pygame.Surface((self.sz*2,self.sz*2),pygame.SRCALPHA)
        pygame.draw.circle(s,(*self.c,int(self.life*255)),(self.sz,self.sz),self.sz)
        surf.blit(s,(int(self.x)-self.sz,int(self.y)-self.sz))
class Particles:
    def __init__(self): self.ps=[]
    def burst(self,x,y,c,n=40): [self.ps.append(Pt(x,y,c)) for _ in range(n)]
    def upd_draw(self,surf):
        self.ps=[p for p in self.ps if p.upd()]
        for p in self.ps: p.draw(surf)

# ── Widgets ───────────────────────────────────────────────────────────────────
class Btn:
    def __init__(self,text,cx,cy,w=200,h=48,c=BORDER,hc=BORDER2):
        self.text=text; self.rect=pygame.Rect(cx-w//2,cy-h//2,w,h)
        self.c=c; self.hc=hc; self.hov=False; self.t=0.0
    def upd(self,dt):
        self.t=(self.t+dt*3)%math.tau; self.hov=self.rect.collidepoint(pygame.mouse.get_pos())
    def hit(self,ev):
        return ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1 and self.hov
    def draw(self,surf):
        c=self.hc if self.hov else self.c
        if self.hov:
            g=pygame.Surface((self.rect.w+20,self.rect.h+20),pygame.SRCALPHA)
            pygame.draw.rect(g,(*c,int(math.sin(self.t)*25+25)),(0,0,self.rect.w+20,self.rect.h+20),border_radius=12)
            surf.blit(g,(self.rect.x-10,self.rect.y-10))
        dpanel(surf,self.rect,PANEL2,c,r=10)
        dtxt(surf,self.text,F_MED,WHITE if self.hov else GRAY,self.rect.centerx,self.rect.centery)

class TxtIn:
    def __init__(self,cx,cy,w=280,h=44,ph=""):
        self.rect=pygame.Rect(cx-w//2,cy-h//2,w,h); self.text=""; self.ph=ph; self.act=False; self.t=0.0
    def hit(self,ev):
        if ev.type==pygame.MOUSEBUTTONDOWN: self.act=self.rect.collidepoint(ev.pos)
        if ev.type==pygame.KEYDOWN and self.act:
            if ev.key==pygame.K_BACKSPACE: self.text=self.text[:-1]
            elif ev.key not in (pygame.K_RETURN,pygame.K_TAB):
                if len(self.text)<14: self.text+=ev.unicode
            return ev.key==pygame.K_RETURN
        return False
    def upd(self,dt): self.t=(self.t+dt*2)%math.tau
    def draw(self,surf):
        dpanel(surf,self.rect,PANEL2,BORDER2 if self.act else BORDER, r=10)
        s=F_MED.render(self.text or self.ph,True,WHITE if self.text else DIM)
        surf.blit(s,(self.rect.x+15,self.rect.centery-s.get_height()//2))
        if self.act and math.sin(self.t)>0:
            cx2=self.rect.x+15+F_MED.size(self.text)[0]
            pygame.draw.line(surf,WHITE,(cx2,self.rect.y+8),(cx2,self.rect.bottom-8),2)

# ── Game logic ────────────────────────────────────────────────────────────────
def build_deck():
    d=[]
    for n in range(1,11): d.extend([n]*n)
    random.shuffle(d); return d
def draw1(deck,hand):
    if not deck: return None,False
    c=deck.pop(); return c,(c in hand)
def draw3(deck,hand):
    drawn=[deck.pop() for _ in range(min(3,len(deck)))]
    seen=set(hand); ds=set(); kept=[]; disc=[]
    for c in drawn:
        if c in seen or c in ds: disc.append(c)
        else: ds.add(c); kept.append(c)
    return kept,disc
def score(hand): return sum(hand)

# ── Title ─────────────────────────────────────────────────────────────────────
class TitleScene:
    def __init__(self):
        self.t=0.0; self.next=None
        self.b1=Btn("JOUER",W//2,H//2+20*US,320*US,68*US,GOLD,GOLD2)
        self.bR=Btn("RÈGLES",W//2,H//2+95*US,320*US,60*US,BORDER,BORDER2)
        res_txt = f"Résolution: {W}x{H}"
        self.bRes=Btn(res_txt,W//2,H//2+165*US,320*US,52*US,DIM,GRAY)
        self.b2=Btn("QUITTER",W//2,H//2+225*US,320*US,48*US)
    def handle(self,ev):
        if self.b1.hit(ev): self.next="setup"; SFX.play('select')
        if self.bR.hit(ev): self.next="rules"; SFX.play('select')
        if self.b2.hit(ev): self.next="quit"
        if self.bRes.hit(ev):
            global res_idx, W, H, screen, _cache, _bg_cache, _portraits, _card_bg_cache
            res_idx = (res_idx + 1) % len(RES_LIST)
            W, H = RES_LIST[res_idx]
            screen = reset_screen(W, H, IS_FULL)
            _cache.clear(); _bg_cache.clear(); _portraits.clear(); _card_bg_cache.clear()
            update_global_scales()
            self.__init__() # Refresh buttons for new res
            SFX.play('select')
    def update(self,dt):
        self.t+=dt; [b.upd(dt) for b in [self.b1, self.bR, self.b2, self.bRes]]
    def draw(self,surf):
        surf.blit(get_bg("menu_bg"),(0,0))
        ov=pygame.Surface((W,H),pygame.SRCALPHA); ov.fill((0,0,0,135)); surf.blit(ov,(0,0))
        bob=math.sin(self.t*1.5)*6
        dtxt(surf,"DRAW",F_TITLE,GOLD2,W//2,H//2-160*US+bob)
        dtxt(surf,"Les Ombres Jouent",F_BIG,GRAY,W//2,H//2-85*US+bob)
        self.b1.draw(surf); self.bR.draw(surf); self.bRes.draw(surf); self.b2.draw(surf)
        dtxt(surf,"Piochez sans jamais avoir de doublon...",F_SML,DIM,W//2,H-28*US)

# ── Rules ─────────────────────────────────────────────────────────────────────
class RulesScene:
    def __init__(self):
        self.bB=Btn("Retour",W//2,H-80*US,280*US,60*US,BORDER,BORDER2); self.next=None
    def handle(self,ev):
        if self.bB.hit(ev): self.next="title"; SFX.play('select')
    def update(self,dt): self.bB.upd(dt)
    def draw(self,surf):
        surf.blit(get_bg("menu_bg"),(0,0))
        ov=pygame.Surface((W,H),pygame.SRCALPHA); ov.fill((0,0,0,185)); surf.blit(ov,(0,0))
        dtxt(surf,"RÈGLES DU JEU",F_TITLE,GOLD2,W//2,100*US)
        txts = [
            "But: Avoir le plus de points sans doublon.",
            "Deck: 1x'1', 2x'2'... 10x'10'.",
            "Chaque carte rapporte sa valeur en points.",
            "1. 'Piocher 1': Un doublon ? Votre tour s'arrete.",
            "2. 'Piocher 3': 1 doublon jete, 2+ doublons = BUST.",
            "3. 'Valider': Vous gardez vos points actuels.",
            "Le gagnant est celui avec le plus haut score."
        ]
        for i,t in enumerate(txts):
            dtxt(surf,t,F_MED,WHITE,W//2,220*US+i*60*US)
        self.bB.draw(surf)

# ── Setup (fixed 2 players) ───────────────────────────────────────────────────
class SetupScene:
    def __init__(self):
        self.inputs=[TxtIn(W//2,310*US,420*US,60*US,"Joueur 1"),TxtIn(W//2,420*US,420*US,60*US,"Joueur 2")]
        self.inputs[0].act=True
        self.bok=Btn("Commencer",W//2,H-90*US,320*US,64*US,GREEN,GREEN2); self.next=None
    def handle(self,ev):
        for inp in self.inputs: inp.hit(ev)
        if self.bok.hit(ev):
            names=[inp.text or f"Joueur {i+1}" for i,inp in enumerate(self.inputs)]
            self.next=("cs",names); SFX.play('select')
    def update(self,dt):
        self.bok.upd(dt)
        for inp in self.inputs: inp.upd(dt)
    def draw(self,surf):
        surf.blit(get_bg("menu_bg"),(0,0))
        ov=pygame.Surface((W,H),pygame.SRCALPHA); ov.fill((0,0,0,150)); surf.blit(ov,(0,0))
        dtxt(surf,"Noms des joueurs",F_BIG,GOLD2,W//2,200*US)
        labels=["Joueur gauche","Joueur droit"]
        for i,inp in enumerate(self.inputs):
            # Label should be above input center (which are at 310*US and 420*US)
            dtxt(surf,labels[i],F_SML,GRAY,W//2,inp.rect.y - 12*US)
            inp.draw(surf)
        self.bok.draw(surf)

# ── Char select ───────────────────────────────────────────────────────────────
class CharScene:
    def __init__(self,names):
        self.names=names; self.cur=0; self.choices=[]; self.used=set(); self.t=0.0; self.next=None
    def handle(self,ev):
        if ev.type==pygame.MOUSEBUTTONDOWN:
            for i in range(len(ANIMALS)):
                if i in self.used: continue
                cx=W//2 + (i%3-1)*320*US; cy=H//2 + (i//3-0.5)*220*US
                sz2 = int(88*US)
                if pygame.Rect(cx-sz2,cy-sz2,sz2*2,sz2*2).collidepoint(ev.pos):
                    self.choices.append(i); self.used.add(i); self.cur+=1; SFX.play('select')
                    if self.cur>=len(self.names): self.next=("game",self.names,self.choices)
    def update(self,dt): self.t+=dt
    def draw(self,surf):
        surf.blit(get_bg("menu_bg"),(0,0))
        ov=pygame.Surface((W,H),pygame.SRCALPHA); ov.fill((0,0,0,160)); surf.blit(ov,(0,0))
        if self.cur<len(self.names):
            dtxt(surf,f"{self.names[self.cur]}  —  choisissez votre personnage",F_BIG,GOLD2,W//2,95*US)
        for i,a in enumerate(ANIMALS):
            cx=W//2 + (i%3-1)*340*US; cy=H//2 + (i//3-0.5)*240*US; taken=i in self.used
            sz2 = int(110*US)
            dpanel(surf,pygame.Rect(cx-sz2,cy-sz2,sz2*2,sz2*2),PANEL,DIM if taken else a["color"],8,3)
            p=get_portrait(a["key"])
            if p:
                ps = p if not taken else p.copy()
                surf.blit(ps,(cx-ps.get_width()//2,cy-ps.get_height()//2))
                if taken:
                    g2=pygame.Surface(ps.get_size(),pygame.SRCALPHA); g2.fill((0,0,0,155)); surf.blit(g2,(cx-ps.get_width()//2,cy-ps.get_height()//2))
            dtxt(surf,a["name"],F_SML,GRAY if taken else WHITE,cx,cy+78*US)
            if taken and i in self.choices:
                dtxt(surf,self.names[self.choices.index(i)],F_SML,GOLD,cx,cy+98*US)

# ── Game Scene ────────────────────────────────────────────────────────────────
class GameScene:
    def __init__(self,names,choices):
        self.players=[{"name":n,"animal":ANIMALS[c],"hand":[],"sc":0,"tot":0,"bust":False,"passed":False}
                      for n,c in zip(names,choices)]
        self.N=len(self.players)
        self.round=1; self.parts=Particles(); self.shake=0.0; self.t=0.0
        self.msg=""; self.msg_c=WHITE; self.msg_t=0.0
        # draw result state
        self.result_kept=[]; self.result_disc=[]; self.result_bust=False; self.result_card=None
        self.show_result=False; self.r_btn=Btn("Continuer",W//2,H//2+160*US,340*US,68*US,GOLD,GOLD2)
        # action buttons
        self.b1=Btn("Piocher 1",W//2-250*US,H-45*US,240*US,64*US,BORDER,BORDER2)
        self.b3=Btn("Piocher 3",W//2,H-45*US,260*US,64*US,BORDER,BORDER2)
        self.bP=Btn("Valider",W//2+250*US,H-45*US,240*US,64*US,DIM,GRAY)
        self.next=None; self._start()

    def _start(self):
        self.deck=build_deck()
        for p in self.players: p["hand"]=[]; p["sc"]=0; p["bust"]=False; p["passed"]=False
        self.cur=0; self.show_result=False

    def _all_done(self): return all(p["bust"] or p["passed"] for p in self.players) or not self.deck

    def _advance(self):
        for _ in range(self.N):
            self.cur=(self.cur+1)%self.N
            if not self.players[self.cur]["bust"] and not self.players[self.cur]["passed"]: return
        self._end_round()

    def _end_round(self):
        for p in self.players: p["tot"]+=p["sc"]
        self.show_result=True   # re-use show_result flag as end-of-round display
        self.result_bust=False; self.result_kept=[]; self.result_disc=[]
        self.result_card="ROUND_END"

    def _do1(self):
        card,bust=draw1(self.deck,self.players[self.cur]["hand"])
        p=self.players[self.cur]
        if card is None: self._advance(); return
        if bust:
            self.parts.burst(W//2,H//2,BUST_C,65); self.shake=0.6
            p["hand"]=[]; p["sc"]=0; p["bust"]=True
            self.result_kept=[]; self.result_disc=[card]; self.result_bust=True; SFX.play('bust')
        else:
            p["hand"].append(card); p["sc"]=score(p["hand"])
            self.result_kept=[card]; self.result_disc=[]; self.result_bust=False
            self.parts.burst(W//2,H//2,CARD_SYM[card-1],22); SFX.play('draw')
        self.result_card=card; self.show_result=True; self._advance()

    def _do3(self):
        kept,disc=draw3(self.deck,self.players[self.cur]["hand"])
        p=self.players[self.cur]
        if len(disc)>=2:
            self.parts.burst(W//2,H//2,BUST_C,80); self.shake=0.7
            p["hand"]=[]; p["sc"]=0; p["bust"]=True; self.result_bust=True; SFX.play('bust')
        else:
            p["hand"].extend(kept); p["sc"]=score(p["hand"]); self.result_bust=False; SFX.play('draw3')
            for c in kept: self.parts.burst(W//2,H//2,CARD_SYM[c-1],15)
        self.result_kept=kept; self.result_disc=disc; self.result_card=None; self.show_result=True; self._advance()

    def handle(self,ev):
        if self.show_result:
            if self.r_btn.hit(ev) or (ev.type==pygame.KEYDOWN and ev.key==pygame.K_RETURN):
                self.show_result=False
                if self.result_card=="ROUND_END": self.round+=1; self._start()
                elif self._all_done(): self.result_card="ROUND_END"; self.show_result=True
            self.r_btn.upd(0); return
        p=self.players[self.cur]
        if self.b1.hit(ev): self._do1()
        elif self.b3.hit(ev): self._do3()
        elif self.bP.hit(ev):
            p["passed"]=True; SFX.play('pass')
            if self._all_done(): self._end_round()
            else: self._advance()

    def update(self,dt):
        self.t+=dt
        if self.msg_t>0: self.msg_t-=dt
        if self.shake>0: self.shake-=dt
        self.parts.upd_draw  # no-op, drawn in draw()
        if not self.show_result:
            self.b1.upd(dt); self.b3.upd(dt); self.bP.upd(dt)
        else:
            self.r_btn.upd(dt)

    def _draw_player_zone(self,surf,idx,active=False):
        p=self.players[idx]
        if idx>=len(PZONE): return
        hx,hy,px,py,side=PZONE[idx]
        sc_f=1.05
        # portrait
        port=get_portrait(p["animal"]["key"])
        sz=int(120*US)
        ps=pygame.transform.scale(port,(sz,sz)) if port else None
        # active glow ring drawn BEFORE portrait so it appears behind
        if active and ps:
            gs=pygame.Surface((sz*2+20,sz*2+20),pygame.SRCALPHA)
            pygame.draw.circle(gs,(*p["animal"]["color"],80),(sz+10,sz+10),sz//2+10)
            surf.blit(gs,(px-sz-10,py-sz-10))
            pygame.draw.circle(surf,p["animal"]["color"],(int(px),int(py)),sz//2+8,2)
        # portrait on top of glow
        if ps: surf.blit(ps,(px-sz//2,py-sz//2))
        # name + score
        nc=p["animal"]["color"] if not p["bust"] else BUST_C
        dtxt(surf,p["name"],F_SML,nc,px,py+65*US)
        sc_txt="BUST" if p["bust"] else (f"{p['sc']} pts")
        dtxt(surf,sc_txt,F_SML,BUST_C if p["bust"] else GOLD2,px,py+85*US)
        # hand
        draw_hand(surf,p["hand"],hx,hy,sc_f)

    def _draw_results_overlay(self,surf):
        ov=pygame.Surface((W,H),pygame.SRCALPHA); ov.fill((0,0,0,195)); surf.blit(ov,(0,0))
        if self.result_card=="ROUND_END":
            dtxt(surf,f"Fin de la Manche {self.round-1}",F_BIG,GOLD2,W//2,90*US)
            sp=sorted(self.players,key=lambda x:x["sc"],reverse=True)
            medals=["Vainqueur","2eme"]
            for i,pl in enumerate(sp):
                y=180*US+i*110*US; r=pygame.Rect(W//2-300*US,y-45*US,600*US,90*US)
                dpanel(surf,r,PANEL2,pl["animal"]["color"] if i==0 else BORDER,8,int(2+(i==0)*US))
                port=get_portrait(pl["animal"]["key"])
                if port: surf.blit(port,(W//2-285*US,y-port.get_height()//2))
                dtxt(surf,f"{medals[i]}  {pl['name']}",F_MED,pl["animal"]["color"],W//2-160*US,y-10*US,"midleft")
                dtxt(surf,"BUST" if pl["bust"] else f"{pl['sc']} pts",F_MED,BUST_C if pl["bust"] else GOLD2,W//2+240*US,y-10*US)
                dtxt(surf,f"Total: {pl['tot']} pts",F_SML,GRAY,W//2+240*US,y+20*US)
            if i==0 and sp[0]["sc"]>0: SFX.play('win')
            self.r_btn.text="Manche suivante"; self.r_btn.draw(surf)
            return
        # Show draw result
        prev_cur=(self.cur-1)%self.N if self.N>1 else 0
        # find who just played - it's the player before cur
        prev_p=self.players[(self.cur-1)%self.N]
        dtxt(surf,f"Pioche de  {prev_p['name']}",F_BIG,prev_p["animal"]["color"],W//2,80*US)
        if self.result_bust:
            dtxt(surf,"BUST !",F_TITLE,BUST_C,W//2,H//2-80*US)
            dtxt(surf,"Toutes les cartes sont perdues.",F_MED,GRAY,W//2,H//2-10*US)
        else:
            # vertical layout centered in remaining screen space
            zone_top=130*US; zone_bot=H-100*US; zone_h=zone_bot-zone_top
            if self.result_kept and self.result_disc:
                kept_y=zone_top+zone_h//4; disc_y=zone_top+zone_h*2//3
            elif self.result_kept:
                kept_y=zone_top+zone_h//2-30*US; disc_y=None
            else:
                kept_y=None; disc_y=zone_top+zone_h//2-30*US
            if self.result_kept and kept_y:
                dtxt(surf,"Cartes gardées :",F_MED,GREEN2,W//2,kept_y-100*US)
                sp2=min(int(CW*1.8*US)+20*US,(W-100*US)//max(len(self.result_kept),1)); tot=sp2*(len(self.result_kept)-1)
                for i,v in enumerate(self.result_kept):
                    draw_card(surf,v,W//2-tot//2+i*sp2,kept_y+30*US,1.8,glow=True)
            if self.result_disc and disc_y:
                dtxt(surf,"Défaussée :",F_MED,BUST_C,W//2,disc_y-55*US)
                sp3=min(int(CW*1.5*US)+20*US,(W-100*US)//max(len(self.result_disc),1)); tot2=sp3*(len(self.result_disc)-1)
                for i,v in enumerate(self.result_disc):
                    draw_card(surf,v,W//2-tot2//2+i*sp3,disc_y+30*US,1.5,160)
        # button always at bottom
        self.r_btn.rect.centery=H-50
        self.r_btn.text="Continuer"; self.r_btn.draw(surf)

    def draw(self,surf):
        ox=int(math.sin(self.t*28)*self.shake*7) if self.shake>0 else 0
        oy=int(math.cos(self.t*28)*self.shake*5) if self.shake>0 else 0
        surf.blit(get_bg("game_bg"),(ox,oy))
        ov=pygame.Surface((W,H),pygame.SRCALPHA); ov.fill((0,0,0,95)); surf.blit(ov,(0,0))
        # Top bar
        dpanel(surf,pygame.Rect(0,0,W,50),PANEL,BORDER,0)
        dtxt(surf,f"Manche {self.round}",F_MED,GOLD,100,25)
        dtxt(surf,f"Paquet : {len(self.deck)}/55",F_MED,GRAY,W//2,25)
        if not self.show_result:
            dtxt(surf,f"Tour : {self.players[self.cur]['name']}",F_MED,self.players[self.cur]["animal"]["color"],W-150,25)
        # Deck pile center
        deck_y=int(H*0.42)
        for off in range(min(10,len(self.deck))): draw_card(surf,0,W//2+off,deck_y-off,1.8)
        dtxt(surf,f"{len(self.deck)} cartes",F_BIG,GRAY,W//2,deck_y+115*US)
        # All players
        for i in range(self.N):
            self._draw_player_zone(surf,i,active=(i==self.cur and not self.show_result))
        # Particles
        self.parts.upd_draw(surf)
        # Action buttons (only during play)
        if not self.show_result and not self._all_done():
            if self.deck: self.b1.draw(surf); self.b3.draw(surf)
            self.bP.draw(surf)
        # Result overlay
        if self.show_result:
            self._draw_results_overlay(surf)

# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    SFX.init()
    scene=TitleScene()
    while True:
        dt=min(clock.tick(FPS)/1000.0,0.05)
        for ev in pygame.event.get():
            if ev.type==pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type==pygame.KEYDOWN and ev.key==pygame.K_F11:
                reset_screen(W, H, not IS_FULL)
            scene.handle(ev)
        scene.update(dt)
        scene.draw(screen)
        pygame.display.flip()
        nxt=getattr(scene,"next",None)
        if nxt=="quit": pygame.quit(); sys.exit()
        elif nxt=="setup": scene=SetupScene()
        elif nxt=="rules": scene=RulesScene()
        elif nxt=="title": scene=TitleScene()
        elif isinstance(nxt,tuple):
            tag=nxt[0]
            if tag=="cs": scene=CharScene(nxt[1])
            elif tag=="game": scene=GameScene(nxt[1],nxt[2])

if __name__=="__main__":
    main()
