"""Одна папка и одна база на серию. Повторный запуск не меняет предыдущую."""
from pathlib import Path
from contextlib import closing
import sqlite3, json, sys, tempfile, webbrowser
from cryptography.fernet import Fernet, InvalidToken
from source import collect, process, replay
from display import plot, seal

schema = """
CREATE TABLE device(id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE metric(id INTEGER PRIMARY KEY, device_id INTEGER REFERENCES device(id) NOT NULL,
 code TEXT UNIQUE NOT NULL, unit TEXT NOT NULL);
CREATE TABLE sample(metric_id INTEGER REFERENCES metric(id) NOT NULL,
 seconds REAL NOT NULL, token BLOB NOT NULL, PRIMARY KEY(metric_id,seconds));
INSERT INTO device VALUES(1,'PC');
INSERT INTO metric VALUES(1,1,'CPU','%'),(2,1,'RAM','%');
"""

def save(db,packets):
    if db.exists():
        raise FileExistsError(db)
    with closing(sqlite3.connect(db)) as con,con:
        con.execute('PRAGMA foreign_keys=ON')
        con.executescript(schema)
        for t,code,token in packets:
            con.execute('INSERT INTO sample VALUES((SELECT id FROM metric WHERE code=?),?,?)',
                        (code,t,token))

def read(db,box,origin):
    data={}
    with closing(sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)) as con:
        for t,code,token in con.execute('SELECT seconds,code,token FROM sample JOIN metric ON metric_id=metric.id ORDER BY seconds'):
            src,stamp,metric,x,u=json.loads(box.decrypt(token))
            if (src,stamp,metric)!=(origin,t,code):
                raise ValueError('Подмена привязки')
            data.setdefault(t,{})[code]=(x,u)
    return [(t,p['CPU'][0],p['RAM'][0],p['CPU'][1],p['RAM'][1]) for t,p in data.items()]

def run(folder,path=None,n=15):
    folder=folder.resolve()
    origin='file' if path else 'live'
    if not path:
        path=folder/'series.csv'
        collect(path,n)
    rows=list(process(replay(path)))
    if len(rows)<2:
        raise ValueError('Нужны хотя бы две строки')
    keys=folder.parent/'keys'
    keys.mkdir(exist_ok=True)
    key=keys/(folder.name+'.key')
    with key.open('xb') as f:
        f.write(Fernet.generate_key())
    db=folder/'data.db'
    save(db,seal(Fernet(key.read_bytes()),rows,origin))
    restored=read(db,Fernet(key.read_bytes()),origin)
    if rows!=restored:
        raise ValueError('Расхождение после чтения')
    plot(restored,folder/'chart.png')
    with closing(sqlite3.connect(db)) as con:
        token=con.execute('SELECT token FROM sample LIMIT 1').fetchone()[0][:32].decode()
    page=f"""<!doctype html><meta charset="utf-8"><title>Мониторинг</title>
    <style>body{{font:21px Arial;margin:25px auto;width:960px;color:#15334a}}img{{width:100%}}p{{padding:14px;background:#edf5fa}}</style>
    <p>Источник: {origin} · Пар: {len(rows)} · SQLite: {2*len(rows)} записей · Проверка чтения: совпадение</p>
    <img src="chart.png"><p>Начало защищённой записи: {token}…</p>"""
    out=folder/'index.html'
    out.write_text(page,'utf8')
    print(out)
    return out

if __name__=='__main__':
    try:
        folder=Path(tempfile.mkdtemp(prefix='run_',dir='.'))
        webbrowser.open(run(folder,Path(sys.argv[1]) if len(sys.argv)>1 else None).as_uri())
    except (OSError,ValueError,sqlite3.Error,InvalidToken,KeyError,KeyboardInterrupt) as e:
        sys.exit('Остановка: '+type(e).__name__+' '+str(e))
