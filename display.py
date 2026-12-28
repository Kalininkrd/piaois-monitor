from PIL import Image,ImageDraw,ImageFont
from cryptography.fernet import Fernet
import json

def seal(box,rows,origin):
    for t,x,y,u,v in rows:
        for code,raw,avg in [('CPU',x,u),('RAM',y,v)]:
            yield t,code,box.encrypt(json.dumps([origin,t,code,raw,avg]).encode())

def plot(rows,path):
    im=Image.new('RGB',(1400,850),'white')
    d=ImageDraw.Draw(im)
    def label(x,y,s,size=24,color='#15334a'):
        d.text((x,y),s,font=ImageFont.truetype('arial.ttf',size),fill=color)
    label(42,20,'Мониторинг рабочей станции',36)
    label(810,28,'● Измерение',26,'#1762b0')
    label(1080,28,'● EMA (α = 1/3)',26,'#c44610')
    for j,title in enumerate(['Загрузка CPU, %','Занятая физическая память, %'],1):
        top=125+(j-1)*365
        label(42,top-42,title,27)
        values=[r[j] for r in rows]
        lo=max(0,min(values)-1)
        hi=min(100,max(values)+1)
        for k in range(5):
            y=top+65*k
            d.line((120,y,1340,y),'#ccd6df',2)
            label(23,y-14,f'{hi-(hi-lo)*k/4:.2f}')
        for col,color in [(j,'#1762b0'),(j+2,'#c44610')]:
            d.line([(120+1220*r[0]/rows[-1][0],top+260*(hi-r[col])/(hi-lo)) for r in rows],color,4)
        for k in range(6):
            label(110+244*k,top+267,f'{rows[-1][0]*k/5:.1f}')
    label(560,800,'Время от начала, с')
    im.save(path)
