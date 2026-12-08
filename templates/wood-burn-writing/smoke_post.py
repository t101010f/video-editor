import cv2,numpy as np,pickle,subprocess,sys
ev=pickle.load(open('assets/events.pkl','rb'))
def starts(lst,box,t0,t1):
    out=[];last=-99
    for k,x,y,n in lst:
        if not(t0<=k<=t1 and box[0]<=x<=box[1] and box[2]<=y<=box[3]): continue
        if k-last>15: out.append((k,x,y))
        last=k
    return out
S0=starts(ev[0],(540,720,800,960),5,1330)
S1=starts(ev[1],(420,520,780,920),2300,3330)+starts(ev[1],(600,830,880,1080),2300,3330)
print('heart',len(S0),'small+love',len(S1))
IN=sys.argv[1];OUT=sys.argv[2];N1=int(sys.argv[3]);NS=int(sys.argv[4])
def to_out(k): return k if k<N1 else N1+NS+(k-2292)
FPS=3554/63.2729
import smoke2
W,H=1080,1920
rng=np.random.default_rng(21)
def conts(lst,box,t0,t1): return [(to_out(k),x,y,'cont') for k,x,y,n in lst if t0<=k<=t1 and box[0]<=x<=box[1] and box[2]<=y<=box[3]]
CE=conts(ev[0],(540,720,800,960),5,1330)+conts(ev[1],(420,520,780,920),2300,3330)+conts(ev[1],(600,830,880,1080),2300,3330)
PARTS=smoke2.make_parts([(to_out(k),x,y,'start') for k,x,y in S0+S1]+CE,rng)
cap=cv2.VideoCapture(IN)
ff=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','3554/63.2729','-i','-','-i',IN,'-map','0:v','-map','1:a','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-c:a','copy','-shortest','-movflags','+faststart',OUT],stdin=subprocess.PIPE)
i=0
while True:
    ok,f=cap.read()
    if not ok:break
    A=smoke2.alpha(PARTS,i)
    if A is not None: f=np.clip(smoke2.apply(f.astype(np.float32),A),0,255).astype(np.uint8)
    ff.stdin.write(f.tobytes());i+=1
ff.stdin.close();ff.wait();print('done',i)
