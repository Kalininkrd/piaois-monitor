from source import replay,process
import statistics as st
# Файл создаётся локально командой python source.py series.csv 60
raw=list(replay('series.csv'))
rows=list(process(raw))
def metrics(a):
 b=[x[3] for x in a]
 return [round(st.mean(b),2),round(st.pstdev(b),2),round(max(b),2),round(a[b.index(max(b))][0]),sum(x>=40 for x in b)]
for weight in [.1,.2,1/3,.5,.8,1]:
 print(weight,metrics(list(process(raw,weight))))
for k in (2,3,5,10):
 print(k,[(max(x[1] for x in raw[j::k]),sum(x[1]>=40 for x in raw[j::k])) for j in range(k)])
for k in [2,3,5,10]:
 print('block',k,max(st.mean(x[1] for x in raw[j:j+k]) for j in range(0,60,k)))
for n in [0,20,40]:
 print('segment',n,metrics(rows[n:n+20]),st.mean(x[1] for x in rows[n:n+20]))
print('restart',rows[40],list(process(raw[40:]))[0])
print('gap',list(process(raw[:43]+raw[44:]))[43],rows[44])
print('corr',st.correlation([x for t,x,y in raw],[y for t,x,y in raw]),st.correlation([x for t,x,y in raw if x!=59.82],[y for t,x,y in raw if x!=59.82]))
print('median',st.median(x[1] for x in raw),st.median(x[2] for x in raw))
