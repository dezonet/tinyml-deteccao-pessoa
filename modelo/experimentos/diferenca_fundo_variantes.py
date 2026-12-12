import sys, csv, numpy as np, tensorflow as tf
sys.path.insert(0, '.')
import treinar_real as R
tf.keras.utils.set_random_seed(0)
rng=np.random.default_rng(2)
bg=np.median(R.frames("conv2B_training_bg"),axis=0)
def dif(x): 
    d=x-bg
    d-=np.median(d,axis=(1,2),keepdims=True)   # compensa mudanca global de luz
    return np.clip(np.abs(d)*3,0,1).astype(np.float32)
def load(n, vazio=False):
    x=R.frames(n); y=np.zeros(len(x),np.float32) if vazio else R.rotulos(n); k=min(len(x),len(y)); return x[:k],y[:k]
tr=[];va=[]
for n,v in (("conv2B_training",False),("conv2B_training_seats",False),("conv2B_training_bg",True),("conv2B_training_illum",True)):
    if n.endswith("illum"): continue
    x,y=load(n,v); b=(np.arange(len(x))//100)%7==6
    tr.append((dif(x[~b]),y[~b])); va.append((dif(x[b]),y[b]))
xtr=np.concatenate([a for a,_ in tr]); ytr=np.concatenate([b for _,b in tr])
xva=np.concatenate([a for a,_ in va]); yva=np.concatenate([b for _,b in va])
p,q=np.where(ytr==1)[0],np.where(ytr==0)[0]; m_=max(len(p),len(q))
idx=np.concatenate([rng.choice(p,m_),rng.choice(q,m_)])
def var(x):
    s=x.copy()
    for i in range(len(s)):
        a=s[i,:,:,0]
        if rng.random()<.5: a=a[:,::-1]
        a=np.roll(a,tuple(rng.integers(-8,9,2)),axis=(0,1))*rng.uniform(.7,1.3)
        s[i,:,:,0]=np.clip(a+rng.normal(0,.02,a.shape),0,1)
    return s
xtr=np.concatenate([var(xtr[idx]),var(xtr[idx])]); ytr=np.concatenate([ytr[idx],ytr[idx]])
o=rng.permutation(len(xtr)); xtr,ytr=xtr[o],ytr[o]
tests=[load(f"conv2B_test{i}") for i in (1,2,3)]
L=tf.keras.layers
for nome,f,pool,ep in (("max 8-16-16 60ep",(8,16,16),L.GlobalMaxPooling2D,60),("max 8-16-32",(8,16,32),L.GlobalMaxPooling2D,40),("max 8-16-16-32",(8,16,16,32),L.GlobalMaxPooling2D,40),("media 8-16-16-32",(8,16,16,32),L.GlobalAveragePooling2D,40)):
    m=tf.keras.Sequential([L.Input((96,96,1))]+[L.Conv2D(n,3,strides=2,padding="same",activation="relu") for n in f]+[pool(),L.Dense(1,activation="sigmoid")])
    m.compile(tf.keras.optimizers.Adam(3e-3),"binary_crossentropy",metrics=["accuracy"])
    m.fit(xtr,ytr,epochs=ep,batch_size=64,verbose=0)
    ac=((m.predict(xva,verbose=0)[:,0]>=.5)==(yva>.5)).mean()
    c=np.zeros(4); por=[]
    for x,y in tests:
        y=y>.5; d=m.predict(dif(x),verbose=0)[:,0]>=.5
        v=[(d&y).sum(),(~d&y).sum(),(d&~y).sum(),(~d&~y).sum()]; c+=v; por.append(f"{v[0]}/{v[0]+v[1]} fa {v[2]}/{v[2]+v[3]}")
    print(f"RES {nome}: valid {ac:.1%} | teste acerto {(c[0]+c[3])/c.sum():.1%} deteccao {c[0]/(c[0]+c[1]):.1%} falso alarme {c[2]/(c[2]+c[3]):.1%} | {por}",flush=True)
