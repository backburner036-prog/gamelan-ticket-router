#!/usr/bin/env python3
"""Animated demo v2: tickets fly in, sort into queues, fallback recovers."""
import math, os, subprocess
from PIL import Image, ImageDraw, ImageFont

W,H,FPS,DUR = 1280,720,15,42
OUT = os.path.dirname(os.path.abspath(__file__))
FR = os.path.join(OUT,"demo-frames-v2"); os.makedirs(FR,exist_ok=True)
BG,GOLD,CREAM,MUT,RED,GREEN,PANEL = (18,16,28),(232,184,75),(245,238,220),(170,164,190),(235,110,90),(120,220,150),(36,32,54)
QUEUES = [("TECHNICAL",(235,110,90)),("BILLING",(232,184,75)),("ACCOUNT",(120,190,235)),("GENERAL",(120,220,150))]
TICKETS = [("T-1","Urgent: production login","error 500, users blocked","P1"),
           ("T-2","Please refund this invoice,","double charge","P3"),
           ("T-3","How do I change the email","on my profile?","P3"),
           ("T-4","The gamelan rehearsal page","looks great, thanks!","P3")]

def font(s,b=False):
    for p in [f"/usr/share/fonts/truetype/noto/NotoSans-{'Bold' if b else 'Regular'}.ttf",
              f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if b else ''}.ttf"]:
        if os.path.exists(p): return ImageFont.truetype(p,s)
    return ImageFont.load_default()
F = {s:font(s) for s in (20,22,24,26,30)}; FB = {s:font(s,True) for s in (22,26,30,40,48)}
def clamp(x): return max(0.0,min(1.0,x))
def ease(x): x=clamp(x); return 1-(1-x)**3
def lerp(a,b,x): return a+(b-a)*ease(x)

def kawung(d):
    for x in range(20,W,64):
        for dx,dy in [(0,-16),(0,16),(-16,0),(16,0)]:
            d.ellipse([x+dx-17,648+dy-17,x+dx+17,648+dy+17],outline=(120,92,40),width=2)
        d.ellipse([x-4,644,x+4,652],fill=GOLD)

def card(d,x,y,i,scale=1.0,shake=0,flash=None):
    tid,l1,l2,prio = TICKETS[i]; q,c = QUEUES[i]
    w,h = int(430*scale),int(104*scale); x+=shake
    d.rounded_rectangle([x+6,y+8,x+w+6,y+h+8],16,fill=(8,8,14))
    d.rounded_rectangle([x,y,x+w,y+h],16,fill=flash or PANEL,outline=c,width=3)
    d.rectangle([x,y,x+12,y+h],fill=c)
    fs=max(13,int(22*scale))
    d.text((x+20*scale,y+12*scale),tid,font=font(max(15,int(26*scale)),True),fill=c)
    d.text((x+82*scale,y+14*scale),l1,font=font(fs),fill=CREAM)
    d.text((x+82*scale,y+46*scale),l2,font=font(fs),fill=MUT)
    return w,h

for fr in range(FPS*DUR):
    t = fr/FPS
    im = Image.new("RGB",(W,H),BG); d = ImageDraw.Draw(im)
    d.rectangle([0,0,W,10],fill=GOLD); kawung(d)
    # drifting gold notes (always moving background)
    for k in range(14):
        nx = (k*173 + t*36*(1+k%3)) % W; ny = 130 + (k*67)%430 + 14*math.sin(t*1.7+k)
        d.ellipse([nx-6,ny-6,nx+6,ny+6],fill=(190,150,70))
    # header / phase caption
    if t<4: title,sub = "Gamelan Ticket Router","An OpenClaw workflow - Workshop Wonders"
    elif t<14: title,sub = "Four tickets arrive at once","Mock data, one batch, real run"
    elif t<24: title,sub = "Classify + prioritise","Every step traced: latency, tokens, cost, status"
    elif t<33: title,sub = "Draft replies - human approves sends","Break the draft tool on purpose..."
    else: title,sub = "A review queue, ready to approve","13 spans - 65 est. tokens - $0.00 - unittest 4/4"
    d.text((70,44),title,font=FB[40],fill=CREAM)
    d.text((72,100),sub,font=F[24],fill=MUT)
    d.text((1160,48),f"{int(t)+1}s",font=F[20],fill=MUT)

    if t<5:
        for r in range(3):
            rad = 60+((t*90+r*110)%330)
            d.ellipse([1020-rad,330-rad,1020+rad,330+rad],outline=(120,92,40),width=3)
    inbox = [(90,190+i*118) for i in range(4)]
    slots = [(70+i*300,250) for i in range(4)]
    # queue columns appear during sorting
    if t>=13:
        a = ease((t-13)/1.5)
        for i,(q,c) in enumerate(QUEUES):
            x = 70+i*300
            d.rounded_rectangle([x,215,x+270,500],18,outline=c,width=3)
            d.text((x+22,228),q,font=FB[22],fill=c)
    for i in range(4):
        start = 1.6+i*2.6
        if t < start: continue
        # fly in from left to inbox
        p = ease((t-start)/1.4)
        x = lerp(-470,inbox[i][0],p); y = inbox[i][1] + 8*math.sin(t*2+i)*(1-p)
        scale = 1.0
        # sort into queue slot (shrink to column width via scale)
        if t>=14.5+i*1.6:
            p2 = ease((t-(14.5+i*1.6))/1.6)
            x = lerp(inbox[i][0],slots[i][0]+8,p2)
            y = lerp(inbox[i][1],slots[i][1]+40,p2)
            scale = lerp(1.0,0.59,p2)
        shake = int(7*math.sin(t*40)) if (i==1 and 28.5<=t<30) else 0
        flash = (90,36,36) if (i==1 and 28.5<=t<30) else ((30,70,44) if (i==1 and 30<=t<33) else None)
        y = y + 4*math.sin(t*2.4+i*1.3)
        w,h = card(d,x,y,i,scale,shake,flash)
        # priority badge pops in after sorting, P1 pulses
        if t>=16+i*1.6:
            pop = ease((t-(16+i*1.6))/0.5)
            pulse = 1+0.18*math.sin(t*6) if i==0 else 1
            bw,bh = max(4,62*pop*pulse),max(4,36*pop*pulse)
            bx,by = x+w-bw-10,y+h-bh-8
            d.rounded_rectangle([bx,by,bx+bw,by+bh],max(1,int(bh//2)-1),fill=RED if i==0 else (80,74,105))
            if pop>0.6: d.text((bx+14,by+5),TICKETS[i][3],font=FB[22],fill=(255,255,255))
        # draft bubble grows under sorted card
        if t>=24.5+i*0.9 and not (i==1 and t<30):
            bp = ease((t-(24.5+i*0.9))/0.8)
            by = y+h+14
            d.rounded_rectangle([x,by,x+254*bp,by+44],12,fill=(24,44,34),outline=GREEN,width=2)
            if bp>0.75: d.text((x+14,by+9),"draft ready",font=F[20],fill=GREEN)
        if i==1 and 28.5<=t<30:
            d.text((x+10,y+h+16),"draft tool ERROR",font=FB[22],fill=RED)
        if i==1 and 30<=t<33:
            d.text((x+10,y+h+62),"fallback OK",font=FB[22],fill=GREEN)
    # trace counter + approval stamp at the end
    if t>=33:
        n = min(13,int((t-33)/5*13)+1)
        d.text((70,528),f"traces.json spans recorded: {n} / 13",font=F[26],fill=GOLD)
        for k in range(n):
            cx = 520+k*44; cy = 542+10*math.sin(t*4+k)
            d.ellipse([cx-9,cy-9,cx+9,cy+9],fill=GOLD if k<12 else RED)
    if t>=37.5:
        a = ease((t-37.5)/0.7); sw,sh = 430*a,74*a
        d.rounded_rectangle([640-sw/2,585-sh/2,640+sw/2,585+sh/2],14,outline=GREEN,width=4)
        if a>0.7: d.text((468,562),"HUMAN APPROVES SENDS",font=FB[30],fill=GREEN)
    d.rectangle([0,H-8,W*t/DUR,H],fill=GOLD)
    im.save(os.path.join(FR,f"{fr:04d}.png"))

out = os.path.join(OUT,"gamelan-ticket-router-demo-v2.mp4")
subprocess.run(["ffmpeg","-y","-framerate",str(FPS),"-i",os.path.join(FR,"%04d.png"),
                "-i",os.path.join(OUT,"demo-audio.wav"),"-t",str(DUR),
                "-c:v","libx264","-pix_fmt","yuv420p","-r","24","-c:a","aac","-shortest",out],
               check=True,capture_output=True)
print(out,os.path.getsize(out))
