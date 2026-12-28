"""ЛР 2. Пары отсчётов с общей относительной меткой времени."""
import ctypes as c
import csv
import time
from collections import deque

class Memory(c.Structure):
    _fields_ = [('size',c.c_uint32),('load',c.c_uint32)] + [
        (name,c.c_uint64) for name in 'total free page avail virtual unused extra'.split()]

def ticks():
    values = [c.c_uint64() for _ in range(3)]
    if not c.windll.kernel32.GetSystemTimes(*(c.byref(v) for v in values)):
        raise c.WinError()
    idle,kernel,user = (v.value for v in values)
    return idle,kernel+user  # Время ядра уже включает простой

def live(n):
    idle,total = ticks()
    start = time.perf_counter()
    for i in range(1,n+1):
        time.sleep(max(0,start+i-time.perf_counter()))
        a,b = ticks()
        mem = Memory()
        mem.size = c.sizeof(mem)
        if not c.windll.kernel32.GlobalMemoryStatusEx(c.byref(mem)):
            raise c.WinError()
        if b<=total or not mem.total:
            raise ValueError('Счётчики не обновились')
        yield (round(time.perf_counter()-start,4),
               round(100*(1-(a-idle)/(b-total)),2),
               round(100*(1-mem.free/mem.total),2))
        idle,total = a,b

header = ['seconds','cpu_pct','ram_pct']
def replay(path):
    with open(path,encoding='utf8',newline='') as f:
        reader = csv.reader(f)
        if next(reader,None)!=header:
            raise ValueError('Неверные столбцы CSV')
        for row in reader:
            yield tuple(map(float,row))

def process(rows,alpha=1/3):
    if not 0<alpha<=1:
        raise ValueError('Недопустимый вес')
    buf = deque(maxlen=5)
    avg = None
    for t,x,y in rows:
        if not (0<t<float('inf') and 0<=x<=100 and 0<=y<=100):
            raise ValueError('Недопустимое измерение')
        if buf and t<=buf[-1][0]:
            raise ValueError('Нарушен порядок времени')
        buf.append((t,x,y))
        pair = buf[-1][1:]
        avg = pair if avg is None else tuple(a+alpha*(v-a) for a,v in zip(avg,pair))
        yield (t,x,y,*avg)
    if not buf:
        raise ValueError('Нет данных')

def collect(path,n):
    with open(path,'x',encoding='utf8',newline='') as f:
        w = csv.writer(f)
        w.writerow(header)
        for row in live(n):
            w.writerow(row)
            f.flush()
            print(*row,flush=True)

if __name__=='__main__':
    import sys
    collect(sys.argv[1],int(sys.argv[2]))

