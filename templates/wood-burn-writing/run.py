"""كتابة حرق على الخشب — usage: python3 run.py T D out.mp4"""
import sys, os, subprocess, pickle, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
from letters import to_board, D as DOWN
from alphabet import ALPHABET, width
left, right = sys.argv[1].upper(), sys.argv[2].upper()
out = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 else os.path.join(HERE, f'{left}-heart-{right}.mp4')
for ch in (left, right):
    if ch not in ALPHABET: sys.exit(f'letter {ch} not supported (A-Z)')
def place(ch, center):
    sc = min(1.0, 90/width(ch))      # wide letters are scaled down so they do not touch the heart
    return to_board(ALPHABET[ch], center, scale=sc)
from letters import Rt
PL = {'M': {'strokes': place(left, tuple(np.array([472, 994]) + 16*DOWN - 6*Rt))},
      'R': {'strokes': place(right, tuple(np.array([652, 760]) - 24*DOWN))}}
if not os.path.exists('assets/source.mp4'): sys.exit('ضع مقطع القلب الخشبي الأصلي في assets/source.mp4 (الفيديوهات لا تُرفع إلى GitHub)')
pickle.dump(PL, open('plan.pkl', 'wb'))
os.makedirs('work', exist_ok=True)
def sh(cmd): print('>>', cmd); subprocess.run(cmd, shell=True, check=True)
SRC = 'assets/source.mp4'
sh('python3 synth.py work/syn.mp4')
sh('python3 compose4.py work/pend_raw.mp4 2292')
enc = '-c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p -c:a aac -ar 44100'
sh(f'ffmpeg -v error -y -t 23.8 -i {SRC} {enc} work/p1.mp4')
dur = subprocess.check_output('ffprobe -v error -show_entries format=duration -of csv=p=0 work/syn.mp4', shell=True).decode().strip()
sh(f'ffmpeg -v error -y -i work/syn.mp4 -ss 23.8 -t {dur} -i {SRC} -map 0:v -map 1:a {enc} -shortest work/pmid.mp4')
sh(f'ffmpeg -v error -y -i work/pend_raw.mp4 {enc} work/pend.mp4')
open('work/cat.txt', 'w').write("file 'p1.mp4'\nfile 'pmid.mp4'\nfile 'pend.mp4'\n")
sh('ffmpeg -v error -y -f concat -safe 0 -i work/cat.txt -c copy work/pre.mp4')
cnt = lambda f: subprocess.check_output(f'ffprobe -v error -count_frames -select_streams v -show_entries stream=nb_read_frames -of csv=p=0 {f}', shell=True).decode().strip()
sh(f'python3 smoke_post.py work/pre.mp4 "{out}" {cnt("work/p1.mp4")} {cnt("work/pmid.mp4")}')
print('DONE', out)
