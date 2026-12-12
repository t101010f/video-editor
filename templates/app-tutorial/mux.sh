#!/bin/bash
N=$1; O=${WORK:-$(cd "$(dirname "$0")/../.." && pwd)/work/app-tutorial}/$N
python3 - "$O" <<'PY'
import json,sys,subprocess
O=sys.argv[1]; t=json.load(open(O+'/timing.json')); fr=json.load(open(O+'/frames.json'))
s0=t['tStartVid']; end=t['tEnd']
fr.sort(key=lambda f:f['t'])
start_idx=max([i for i,f in enumerate(fr) if f['t']<=s0+0.05] or [0])
seq=fr[start_idx:]; seq=[f for f in seq if f['t']<=end] 
lines=[]
for i,f in enumerate(seq):
    a=max(f['t'],s0); b=seq[i+1]['t'] if i+1<len(seq) else end
    d=max(b-a,0.001); lines.append(f"file '{f['fn']}'\nduration {d:.4f}")
lines.append(f"file '{seq[-1]['fn']}'")
open(O+'/concat.txt','w').write('\n'.join(lines))
dur=end-s0
ins=['-f','concat','-safe','0','-i',O+'/concat.txt']; fl=[]
for i,m in enumerate(t['marks']):
    ins+=['-i',f"{O}/tts/{i}.wav"]; d=int((m-s0)*1000)+120
    fl.append(f"[{i+1}:a]adelay={d}|{d},aresample=48000[a{i}]")
n=len(t['marks'])
fl.append(''.join(f"[a{i}]" for i in range(n))+f"amix=inputs={n}:normalize=0,volume=1.6,apad[aout]")
fl.append("[0:v]fps=30,scale=1920:1080,format=yuv420p[vout]")
subprocess.run(['ffmpeg','-y','-loglevel','error',*ins,'-filter_complex',';'.join(fl),'-map','[vout]','-map','[aout]','-t',f"{dur:.3f}",
 '-c:v','libx264','-preset','veryfast','-crf','20','-c:a','aac','-b:a','128k','-movflags','+faststart',O+'/final.mp4'],check=True)
PY
ffprobe -v error -show_entries format=duration -of csv=p=0 $O/final.mp4
