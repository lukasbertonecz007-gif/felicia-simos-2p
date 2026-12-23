"""Read-only photogrammetry checks on the numbered JRD JPEGs. Pixel positions
refer to the original 2048x1536 images with origin in the upper left.
No photo is modified. No camera-to-crank calibration is assumed.
"""
import argparse
import hashlib
import json
from datetime import datetime
from itertools import product
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ALBUM = ROOT / "02_Stazene_podklady/JRD_Rapid_136_MPI_2008"
REPORT = ROOT / "03_Analyzy/RE_2026-12-22/JRD_odecet_070_071.json"
SHA = {
    69: "222f6047cedb2d5152ae52887017c1a6f778d134bdd7b82bb6d390abb1981188",
    70: "a95ffd8ae455fb006fa78dd03f291c98bb58528f8aa2a3ced798614c1f130fc0",
    71: "b6765becfd22b56d319d605c221eebbf883a76ddfd82ca796cc31f7c914a925b",
}


def source(i):
    p = ALBUM / "fotky" / f"{i:03}.jpg"
    if hashlib.sha256(p.read_bytes()).hexdigest() != SHA[i]:
        raise ValueError(f"{i}: source mismatch")
    with Image.open(p) as im:
        assert im.size == (2048,1536)
        exif = im.getexif()
        assert exif.get(274) == 1
        stamp = datetime.strptime(exif.get_ifd(34665)[36867], "%Y:%m:%d %H:%M:%S")
        return np.asarray(im.convert("L"),dtype=np.float32), stamp


def profile(img, y, h, sigma):
    line = img[y-h:y+h+1].mean(axis=0).reshape(1,-1)
    return cv2.GaussianBlur(line,(0,0),sigma).ravel()


def trend(ys, xs):
    y = np.array(ys, dtype=float)
    x = np.array(xs, dtype=float)
    i,j = np.triu_indices(len(y),1)
    slope = np.median((x[j]-x[i])/(y[j]-y[i]))
    intercept = np.median(x-slope*y)
    return float(slope),float(intercept)


def mmv(data):
    v=np.asarray(data,dtype=float)
    return [round(float(n),3) for n in (np.min(v),np.median(v),np.max(v))]


def scale(im):
    # Right to left: visually delimited ROIs for three neighboring ribs.
    # The association with 0,5,10 is a hypothesis from the referenced photo.
    zones = [(1151,1163),(1100,1113),(1041,1062)]
    trials=[]
    for half,sigma,start in product([2,4,6],[1.0,1.8,2.4],[685,693,701]):
        yy = list(range(start,751,2))
        prof = [profile(im,y,half,sigma) for y in yy]
        ticks=[]
        for left,right in zones:
            xs = [left+int(np.argmax(p[left:right])) for p in prof]
            m,b = trend(yy,xs)
            ticks.append([m*695+b,m*750+b,m*807+b])
        trials.append(ticks)
    arr=np.array(trials)
    # Locate a dark symmetric feature in a wide strip on the inner rim.
    found=[]
    for y,h,sm,spacing in product(range(805,811),[1,2],[0.9,1.6],[9,12,15]):
        line=profile(im,y,h,sm)
        contrast=0.5*(np.roll(line,spacing)+np.roll(line,-spacing))-line
        peak=int(np.argmax(contrast[990:1200]))+990
        found.append(peak)
    x=float(np.median(found))
    ticks = np.median(arr,axis=0)
    # Describe local image-space separation. No calibrated mechanical angle.
    apparent=[]
    for vals,xmark in product(arr[:,:,1].tolist()+arr[:,:,2].tolist(),[min(found),x,max(found)]):
        a,b,c=vals
        assert a>b>c
        apparent.append(1+(b-xmark)/(b-c))
    return dict(roi_x_exclusive=zones,rows_for_fits=[695,750,807],
                ribs_x=np.round(ticks,2).tolist(),n_fits=len(trials),
                x_at_750_by_rib=[mmv(arr[:,i,1]) for i in range(3)],
                x_extrapolated_at_807_by_rib=[mmv(arr[:,i,2]) for i in range(3)],
                notch_x=mmv(found),notch_y_band=[805,810],notch_trials=len(found),
                px_from_rightmost_at_y750=round(float(ticks[0,1]-x),2),
                spacing_in_divisions=mmv(apparent))


def opening(sm, cx, cy, r, width, threshold):
    # Estimate the central projection of the visible rim, not the physical
    # axis at the flywheel. Remove outliers at a radial residual of 4 px.
    phi=np.radians(np.arange(0,360,3))
    rad=np.arange(r-width,r+width+1,dtype=np.float32)
    xx=(cx+np.cos(phi[:,None])*rad).astype(np.float32)
    yy=(cy+np.sin(phi[:,None])*rad).astype(np.float32)
    profiles=cv2.remap(sm,xx,yy,cv2.INTER_LINEAR)
    grad=np.gradient(profiles,axis=1)
    idx=grad.argmax(axis=1)
    mask=(grad.max(axis=1)>threshold)&(idx>0)&(idx<len(rad)-1)
    pts=np.column_stack([cx+np.cos(phi)*rad[idx],cy+np.sin(phi)*rad[idx]]).astype(np.float32)
    for n in range(4):
        assert mask.sum()>40
        (x,y),(d1,d2),angle=cv2.fitEllipse(pts[mask])
        if n==3:
            break
        t=np.radians(angle)
        diff=(pts-[x,y])@np.array([[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]])
        residual=(np.sqrt(((diff/[d1/2,d2/2])**2).sum(axis=1))-1)*r
        mask &= np.abs(residual)<4.0
    return x,y,d1,d2,angle,int(mask.sum())


def window(im,i):
    # 69 has a dark line. 71 shows an intensity increase from left to right.
    x0,y0,r,lo,hi,first,last = {69:(1087,711,82,1090,1114,687,766),
                                 71:(1068,813,88,1048,1078,814,884)}[i]
    fits=[]
    for sigma in (1,1.65,2.4):
        sm=cv2.GaussianBlur(im,(0,0),sigma)
        for dx,dy,w,th in product([-3,0,3],[-3,0,3],[12,14],[2,3]):
            fits.append(opening(sm,x0+dx,y0+dy,r,w,th))
    ellipse=opening(cv2.GaussianBlur(im,(0,0),1.65),x0,y0,r,14,2.5)
    lines=[]
    for h,sigma,shift in product([1,3,5],[1,1.6,2.4],[0,4]):
        ys=list(range(first+shift,last-shift,2))
        xs=[]
        for y in ys:
            p=profile(im,y,h,sigma)
            criterion=np.gradient(p) if i==71 else -p
            xs.append(lo+int(np.argmax(criterion[lo:hi])))
        lines.append(trend(ys,xs))
    slope,offset=np.median(lines,axis=0)
    x,y,d1,d2,deg,_=ellipse
    angle=np.radians(deg)
    diameter=1/np.hypot(np.cos(angle)/d1,np.sin(angle)/d2)
    deltas=[m*fy+b-fx for (m,b),(fx,fy,*_) in product(lines,fits)]
    delta=slope*y+offset-x
    return dict(ellipse_xy_d1_d2_angle_samples=[round(n,3) for n in ellipse],
                horizontal_chord_px=round(float(diameter),3),
                visible_edge_fit_rows=[first,last-1],
                edge_x_at_center_height=round(float(slope*y+offset),3),
                edge_endpoints=[[round(float(slope*t+offset),2),t] for t in (first,last-1)],
                dx_px=round(float(delta),3),dx_percent_chord=round(float(100*delta/diameter),3),
                n_ellipses=len(fits),n_edge_fits=len(lines),
                x_centers=mmv([p[0] for p in fits]),y_centers=mmv([p[1] for p in fits]),
                combined_dx_px=mmv(deltas))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    frames={i:source(i) for i in SHA}
    times={i:t for i,(_,t) in frames.items()}
    result=dict(sha256=SHA,exif={i:t.isoformat() for i,t in times.items()},
                interval_seconds=[int((times[i+1]-times[i]).total_seconds()) for i in [69,70]],
                order_for_ranges=["min","median","max"],scale_070=scale(frames[70][0]),
                aperture_071=window(frames[71][0],71),aperture_069=window(frames[69][0],69),
                measured_crank_degrees=None,measured_G28_transition=None)
    raw=(json.dumps(result,indent=2,ensure_ascii=False)+"\n").encode()
    if args.check:
        assert REPORT.read_bytes()==raw
    else:
        REPORT.write_bytes(raw)
    print(json.dumps(result,ensure_ascii=False))


if __name__=="__main__":
    main()
