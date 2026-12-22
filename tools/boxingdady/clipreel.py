import json, subprocess, os, textwrap
from PIL import Image, ImageDraw, ImageFont
R='/home/claude/umm_render'; V='/home/claude/ummataliev_voice'; S='/home/claude/janob/voice/sfx/ummataliev_scenes'
ANTON="/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
MONT="/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf"
def dur(f): return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f]))
uz=open('/home/claude/repo/bebold/boxingdady/reels/ummataliev/lines_uz.txt').read().strip().split('\n')
en=open('/home/claude/repo/bebold/boxingdady/reels/ummataliev/subs_en.txt').read().strip().split('\n')
cta=f'{R}/cta.wav'; subprocess.run(['ffmpeg','-v','error','-y','-i','/home/claude/repo/bebold/boxingdady/assets/obuna_cta_boxing_daddy.wav','-ar','44100','-ac','1',cta],check=True)
L=[dur(f'{V}/Line {i:02d}.wav') for i in range(1,13)]; C=dur(cta)
T=L[:]; T[11]=L[11]+C+0.6
sfx=['arena_empty','street_dawn','heavy_bag','hand_wrap','amateur_bout','podium_cheer','river_city','corner_break','anthem_hall','rain_pen','walkout','pro_jab']
os.makedirs(f'{R}/seg',exist_ok=True)
for i in range(12):
    c=f'{R}/clips/c{i+1:02d}.mp4'; cl=dur(c); use=7.5 if i==11 else cl
    f=max(1.0,T[i]/use)
    vf=(f"trim=0:{min(use,T[i]):.3f},setpts=PTS-STARTPTS,crop=ih*9/16:ih,scale=540:960:flags=lanczos,"
        +(f"setpts={f:.4f}*PTS,minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1," if f>1.02 else "fps=30,")
        +"scale=1080:1920:flags=lanczos,unsharp=5:5:0.6,eq=brightness=0.03:contrast=1.05:saturation=1.05,"
        +"tpad=stop_mode=clone:stop_duration=3,format=yuv420p")
    subprocess.run(['ffmpeg','-v','error','-y','-i',c,'-vf',vf,'-an','-r','30','-t',f'{T[i]:.3f}','-c:v','libx264','-preset','veryfast','-crf','18',f'{R}/seg/v{i+1:02d}.mp4'],check=True)
    print('seg',i+1,round(T[i],2),'speed',round(f,2),flush=True)
for i in range(12):
    p=f'{R}/seg/v{i+1:02d}.mp4'; d=dur(p)
    if d<T[i]-0.01:
        subprocess.run(['ffmpeg','-v','error','-y','-i',p,'-vf',f'tpad=stop_mode=clone:stop_duration={T[i]-d+0.1:.3f}','-t',f'{T[i]:.3f}','-r','30','-c:v','libx264','-preset','veryfast','-crf','18',p+'.tmp.mp4'],check=True); os.replace(p+'.tmp.mp4',p)
# concat video
open(f'{R}/seg/list.txt','w').write(''.join(f"file '{R}/seg/v{i+1:02d}.mp4'\n" for i in range(12)))
subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',f'{R}/seg/list.txt','-c','copy',f'{R}/video_raw.mp4'],check=True)
# subtitles as PNG overlays
os.makedirs(f'{R}/subs',exist_ok=True)
fu=ImageFont.truetype(MONT,62); fu.set_variation_by_axes([800]); fe=ImageFont.truetype(MONT,34); fe.set_variation_by_axes([600])
def card(text,font,fill,stroke,path,maxw=940):
    im=Image.new('RGBA',(1080,400),(0,0,0,0)); d=ImageDraw.Draw(im)
    lines=[];cur=''
    for w in text.split():
        t=(cur+' '+w).strip()
        if d.textlength(t,font=font)<=maxw or not cur: cur=t
        else: lines.append(cur);cur=w
    lines.append(cur); y=0; lh=int(font.size*1.25)
    for l in lines:
        x=(1080-d.textlength(l,font=font))/2; d.text((x,y),l,font=font,fill=fill,stroke_width=stroke,stroke_fill=(0,0,0,255)); y+=lh
    im.crop((0,0,1080,max(1,y+10))).save(path)
ov=[]; t0=0
for i in range(12):
    words=uz[i].split(); n=max(1,round(len(words)/4)); chunks=[' '.join(words[k*len(words)//n:(k+1)*len(words)//n]) for k in range(n)]
    span=L[i]-0.35; w=[len(c) for c in chunks]; tt=t0
    for k,ch in enumerate(chunks):
        d_=span*w[k]/sum(w); p=f'{R}/subs/u{i}_{k}.png'; card(ch,fu,(255,255,255,255),5,p); ov.append((p,tt,tt+d_,1230)); tt+=d_
    p=f'{R}/subs/e{i}.png'; card(en[i],fe,(255,196,0,255),3,p); ov.append((p,t0,t0+L[i]-0.1,1450))
    t0+=T[i]
# hook card first 3 s
hk=Image.new('RGBA',(1080,330),(0,0,0,0)); d=ImageDraw.Draw(hk); fa=ImageFont.truetype(ANTON,170)
for txt,y,col in (("KEYINGI",0,(255,255,255,255)),("BIVOL?",160,(255,196,0,255))):
    d.text(((1080-d.textlength(txt,font=fa))/2,y-20),txt,font=fa,fill=col,stroke_width=6,stroke_fill=(0,0,0,255))
hk.save(f'{R}/subs/hook.png'); ov.append((f'{R}/subs/hook.png',0.0,3.2,260))
cs=sum(T[:11])+L[11]; card("Obuna bo'ling: @boxing_dady",fu,(255,196,0,255),5,f'{R}/subs/cta.png'); ov.append((f'{R}/subs/cta.png',cs,cs+C+0.6,1230))
# handle at end
total=sum(T)
args=['ffmpeg','-v','error','-y','-i',f'{R}/video_raw.mp4']
for p,_,_,_ in ov: args+=['-i',p]
fc='[0:v]null[v0]';prev='v0'
for j,(p,a,b,y) in enumerate(ov):
    fc+=f";[{prev}][{j+1}:v]overlay=x=(W-w)/2:y={y}:enable='between(t,{a:.3f},{b:.3f})'[v{j+1}]"; prev=f'v{j+1}'
open(f'{R}/fc.txt','w').write(fc)
args+=['-filter_complex_script',f'{R}/fc.txt','-map',f'[{prev}]','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p',f'{R}/video_subs.mp4']
subprocess.run(args,check=True)
# audio: voice + scene sfx ducked
vo=f'{R}/voice_full.wav'
open(f'{R}/vlist.txt','w').write(''.join(f"file '{V}/Line {i:02d}.wav'\n" for i in range(1,13))+f"file '{cta}'\n")
subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',f'{R}/vlist.txt','-ar','44100','-ac','1',vo],check=True)
ai=['ffmpeg','-v','error','-y','-i',vo]; fc=''; t0=0; labs=[]
for i in range(12):
    ai+=['-stream_loop','-1','-i',f'{S}/{sfx[i]}.mp3']
    fc+=f"[{i+1}:a]atrim=0:{T[i]:.3f},asetpts=PTS-STARTPTS,aformat=sample_rates=44100:channel_layouts=mono,afade=t=in:d=0.25,afade=t=out:st={max(0,T[i]-0.4):.3f}:d=0.4,volume=0.55,adelay={int(t0*1000)}[s{i}];"
    labs.append(f'[s{i}]'); t0+=T[i]
fc+=''.join(labs)+f"amix=inputs=12:normalize=0[fx];[0:a]apad=whole_dur={total:.3f},asplit[vo1][vo2];[fx][vo2]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=300[fxd];[vo1][fxd]amix=inputs=2:normalize=0,alimiter=limit=0.95,atrim=0:{total:.3f}[a]"
ai+=['-filter_complex',fc,'-map','[a]','-ar','44100','-ac','2','-c:a','aac','-b:a','192k',f'{R}/audio.m4a']
subprocess.run(ai,check=True)
subprocess.run(['ffmpeg','-v','error','-y','-i',f'{R}/video_subs.mp4','-i',f'{R}/audio.m4a','-map','0:v','-map','1:a','-c','copy','-shortest','-movflags','+faststart',f'{R}/Ummataliev_reel.mp4'],check=True)
json.dump({'T':T,'total':total},open(f'{R}/timing.json','w'))
print('done',round(total,2))
