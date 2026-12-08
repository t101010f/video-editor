import numpy as np, cv2
_rng=np.random.default_rng(3)
def _noise(H,W,s):
    n=cv2.resize(_rng.random((H//s+2,W//s+2)).astype(np.float32),(W+2*s,H+2*s),interpolation=cv2.INTER_CUBIC)[:H,:W]
    return n
def make_tex(H,W):
    return dict(n1=_noise(H,W,3),n2=_noise(H,W,9),n3=_noise(H,W,20))
def burn_layers(a,tex,halo_strength=1.0):
    """base: float32 BGR, a: stroke alpha 0..1 (same HxW)."""
    n1,n2,n3=tex['n1'],tex['n2'],tex['n3']
    # rough edges
    ar=np.clip((cv2.GaussianBlur(a,(0,0),1.1)-0.5+0.35*(n1-0.5))*2.2+0.5,0,1)
    ar=cv2.GaussianBlur(ar,(0,0),0.7)
    # scorch halo (orange-brown) around strokes
    h=(cv2.GaussianBlur(a,(0,0),4)*0.55+cv2.GaussianBlur(a,(0,0),11)*0.35)*(0.75+0.5*n3)*halo_strength
    hm=h[...,None]*np.array([.62,.42,.22],np.float32)
    # burn core: dark brown, lighter grey sheen near the centre of the stroke
    dt=cv2.distanceTransform((a>0.5).astype(np.uint8),cv2.DIST_L2,3); c=np.clip(dt/7.0,0,1)
    dark=np.array([22,30,42],np.float32); sheen=np.array([78,84,96],np.float32)
    k=np.clip(c*c*(0.3+0.9*n2)-0.15,0,1)[...,None]*0.75
    core=dark*(1-k)+sheen*k
    core=core*(0.8+0.4*n1[...,None])
    return hm,ar,core
def apply_burn(base,a,tex,halo_strength=1.0):
    hm,ar,core=burn_layers(a,tex,halo_strength)
    return base*(1-hm)*(1-ar[...,None])+core*ar[...,None]
