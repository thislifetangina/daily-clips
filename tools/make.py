"""Usage: python3 tools/make.py jokes.json
jokes.json: [{"id":"2027-01-08","setup":"...","punchline":"...","color":"#8ecae6","art":"<svg markup, 1080x1080 canvas, no outer svg tag>"}]
Writes images/<id>.png (1080x1080, art only) and clips/<id>.mp4 (1080x1920, 7 s) and previews/<id>.png (not committed).
Needs playwright, a Chrome/Chromium, ffmpeg, numpy and the Fira Sans font."""
import json,math,os,shutil,subprocess,sys,tempfile,wave,html
import numpy as np
from playwright.sync_api import sync_playwright
K='#22223b';F='font-family="Fira Sans" font-weight="800"'
def box(x,y,s,mouth=True):
  return f'''<g transform="translate({x} {y}) scale({s})" stroke="{K}" stroke-width="12" stroke-linejoin="round" stroke-linecap="round">
<path d="M-250-150L-330-250L-70-250L0-150z" fill="#e0a867"/><path d="M250-150L330-250L70-250L0-150z" fill="#e0a867"/>
<rect x="-250" y="-150" width="500" height="410" rx="22" fill="#f0bd7d"/>
<path d="M-48-150h96v92l-16-12-16 12-16-12-16 12-16-12-16 12z" fill="#fff3cd"/>
<ellipse cx="-105" cy="30" rx="50" ry="50" fill="#fff"/><ellipse cx="105" cy="30" rx="50" ry="50" fill="#fff"/>
<circle cx="-92" cy="42" r="17" fill="{K}"/><circle cx="118" cy="42" r="17" fill="{K}"/>
<path d="M-160 14h110M50 14h110" stroke-width="16"/><path d="M-160-62l100 12M55-78l105-14" stroke-width="16"/>
<path d="M-50 150q55 0 100-22" fill="none" stroke-width="16"/></g>
<g transform="translate({x} {y}) scale({s})" fill="#ff8fa3" opacity=".75"><ellipse cx="-185" cy="105" rx="32" ry="20"/><ellipse cx="185" cy="105" rx="32" ry="20"/></g>'''
P='<circle cx="540" cy="540" r="455" fill="#ffe08a"/>'+box(540,560,1.05)
R=2.8;D=7.0;FPS=30;sr=44100
def sound(path):
  a=np.zeros(int(D*sr));rng=np.random.default_rng(1)
  def add(t0,s): i=int(t0*sr);a[i:i+len(s)]+=s[:len(a)-i]
  def tom(f): t=np.arange(int(.3*sr))/sr;return .55*np.sin(2*np.pi*(f*t+6*(1-np.exp(-t*25))))*np.exp(-t*13)
  t=np.arange(int(.12*sr))/sr;pop=.35*np.sin(2*np.pi*(400*t+1800*t*t))*np.exp(-t*30)
  c=np.diff(rng.normal(size=int(1.1*sr)+1));c=.13*c*np.exp(-np.arange(len(c))/sr*4.5)
  add(.15,pop);add(R-.38,tom(150));add(R-.19,tom(105));add(R,c)
  w=wave.open(path,'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(a,-1,1)*32000).astype('<i2').tobytes());w.close()
def back(p):
  p=max(0,min(1,p));return 1+2.7*(p-1)**3+1.7*(p-1)**2
def main(f):
  root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
  for d in('images','clips','previews'): os.makedirs(os.path.join(root,d),exist_ok=True)
  wav=os.path.join(tempfile.mkdtemp(),'s.wav');sound(wav)
  chrome=next((c for c in map(shutil.which,('google-chrome','chromium','chromium-browser')) if c),None)
  with sync_playwright() as p:
    b=p.chromium.launch(executable_path=chrome,args=['--no-sandbox'])
    for j in json.load(open(f)):
      n,q,z,col,art=j['id'],*(html.escape(j[k]).replace('\n','<br>') for k in('setup','punchline')),j['color'],j['art']
      g=b.new_page(viewport=dict(width=1080,height=1080))
      g.set_content(f'<body style="margin:0"><svg width="1080" height="1080" style="display:block;background:{col}">{art}</svg>');g.wait_for_timeout(200);g.screenshot(path=f'{root}/images/{n}.png');g.close()
      g=b.new_page(viewport=dict(width=1080,height=1920))
      g.set_content(f'''<style>body{{margin:0;background:{col};width:1080px;height:1920px;overflow:hidden;font-family:"Fira Sans";color:{K};text-align:center;position:relative}}div,svg{{position:absolute}}.t{{left:90px;width:900px;font-weight:800;line-height:1.12}}.c{{display:flex;align-items:center;justify-content:center}}</style>
<div class=t style="top:225px;font-size:36px;opacity:.6">Get Get Ows</div><div class="t c" id=q style="top:300px;height:260px"><span style="font-size:70px">{q}</span></div>
<div class="t c" id=z style="top:590px;height:180px"><span style="background:#fff;border:8px solid {K};border-radius:36px;padding:18px 36px;font-size:58px">{z}</span></div>
<svg id=m viewBox="0 0 1080 1080" style="left:165px;top:790px;width:750px;height:750px">{P}</svg><svg id=r viewBox="0 0 1080 1080" style="left:165px;top:790px;width:750px;height:750px">{art}</svg>''')
      g.wait_for_timeout(200)
      g.evaluate('()=>{for(const [i,h] of [["q",260],["z",180]]){const s=document.querySelector("#"+i+" span");let z=parseFloat(s.style.fontSize);while(s.offsetHeight>h&&z>30){z-=2;s.style.fontSize=z+"px"}}}')
      out=f'{root}/clips/{n}.mp4'
      ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','image2pipe','-framerate',str(FPS),'-c:v','mjpeg','-i','-','-i',wav,'-c:v','libx264','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart','-shortest',out],stdin=subprocess.PIPE)
      for i in range(int(D*FPS)):
        t=i/FPS;s={'q':back(.3+t/.35),'z':back((t-R)/.35) if t>R else 0,'m':1 if t<R else 0,'r':back((t-R)/.4) if t>R else 0}
        g.evaluate('([s,y,rot])=>{for(const k in s){const e=document.getElementById(k);e.style.visibility=s[k]>0?"visible":"hidden";e.style.transform=`scale(${s[k]})`+(k=="m"||k=="r"?` translateY(${y}px) rotate(${rot}deg)`:"")}}',[s,8*math.sin(t*3),2*math.sin(t*2.2)])
        ff.stdin.write(g.screenshot(type='jpeg',quality=93))
        if i==150: g.screenshot(path=f'{root}/previews/{n}.png')
      ff.stdin.close()
      if ff.wait(): sys.exit(f'ffmpeg failed for {n}')
      g.close();print('made',n)
if __name__=='__main__': main(sys.argv[1])
