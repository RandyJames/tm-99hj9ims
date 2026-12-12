from PIL import Image, ImageDraw, ImageFont
W,H=1200,630
im=Image.new('RGB',(W,H)); d=ImageDraw.Draw(im)
for y in range(H):
    t=y/H*0.35; d.line([(0,y),(W,y)],fill=(int(27+215*t),int(27+79*t),int(27+6*t)))
cx,cy,r=1000,315,190; k='#2a1206'
d.ellipse([cx-r,cy-r,cx+r,cy+r],fill='#F26A21',outline=k,width=9)
d.line([cx-r,cy,cx+r,cy],fill=k,width=9); d.line([cx,cy-r,cx,cy+r],fill=k,width=9)
d.arc([cx-r-125,cy-r,cx-r+175,cy+r],-60,60,fill=k,width=9); d.arc([cx+r-175,cy-r,cx+r+125,cy+r],120,240,fill=k,width=9)
f1=ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Black.otf',92); f2=ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf',42)
d.text((70,150),'Maynard',font=f1,fill='white'); d.text((70,250),'Basketball',font=f1,fill='#F26A21')
d.text((70,375),'2026–27 · Varsity & JV',font=f2,fill='#dddddd'); d.text((70,435),'Schedules · scores · game video',font=f2,fill='#aaaaaa')
im.save('site/og.jpg',quality=85)
