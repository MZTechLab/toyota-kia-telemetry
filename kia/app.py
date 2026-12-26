from werkzeug.security import check_password_hash
from functools import lru_cache
import json
import logging
import os
import secrets
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from flask import Flask, request, abort, jsonify, send_file
from waitress import serve

logging.disable(logging.WARNING)
os.umask(0o077)
root = Path(os.getenv("DATA_DIR", "/data"))
config = root / "settings.json"
if not config.exists():
    raise SystemExit("Najpierw uruchom konfigurację przez setup.py")
settings = json.loads(config.read_text())
users = settings["users"]
allow_commands = os.getenv("ALLOW_COMMANDS") == "1"

@lru_cache(maxsize=2)
def valid(username, password):
    if username not in users or not check_password_hash(users[username], password):
        raise ValueError
    return True


csrf = secrets.token_urlsafe(32)
interval = max(300, int(os.getenv("INTERVAL", "600")))
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 4096
@contextmanager
def db():
    conn = sqlite3.connect(root / "telemetry.db", timeout=10)
    try:
        with conn:
            yield conn
    finally:
        conn.close()

@app.before_request
def protect():
    header = request.authorization
    try:
        if not header or header.type != "basic":
            raise ValueError
        valid(header.username, header.password or "")
    except ValueError:
        return "", 401, {"WWW-Authenticate": 'Basic realm="Kia"'}
    if request.method == "POST" and request.headers.get("X-CSRF") != csrf:
        abort(403)


@app.after_request
def secure(response):
    response.headers.update({"Cache-Control": "no-store", "X-Frame-Options": "DENY",
                             "Referrer-Policy": "strict-origin-when-cross-origin", "X-Content-Type-Options": "nosniff",
                             "Content-Security-Policy": "default-src 'self'; img-src 'self' data: https://tile.openstreetmap.org; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"})
    return response


@app.get("/")
def index():
    return send_file("index.html")


from dataclasses import asdict
from datetime import date, timedelta
from hyundai_kia_connect_api.VehicleManager import VehicleManager
from hyundai_kia_connect_api.ApiImpl import WindowRequestOptions, POIInfo, POICoord

with db() as c:
    for table in ('sample','day','month','actions'):
        c.execute(f'create table if not exists {table}(t text primary key, j text)')

def save(table,key,value):
    with db() as c:
        c.execute(f'insert or replace into {table} values (?,?)',(str(key),json.dumps(value,default=str)))

def rows(table,n):
    with db() as c:
        return [(t,json.loads(j)) for t,j in c.execute(f'select * from {table} order by t desc limit ?', (n,))]

def flatten(d,p=''):
    result={}
    for k,v in d.items():
        if any(s in k.lower() for s in ('token','password','vin','email','phone','secret','deviceid','address','pin','userid','account','keyid')):
            continue
        if isinstance(v,dict):
            result.update(flatten(v,p+k+'.'))
        elif isinstance(v,(str,float,bool,int)) and len(str(v))<160:
            result[p+k]=v
    return result

extra={}
def capture(v):
    fields={k:getattr(v,k) for k in set(vars(v))|set(vars(type(v))) if not k.startswith(('_','supports_')) and k not in ('data','id','key','VIN','name','hu_client_id','mqtt_vehicle_id','supports') and (k in vars(v) or isinstance(getattr(type(v),k,None),property))}
    fields={k:x for k,x in fields.items() if x is not None and not isinstance(x,(list,dict,tuple))}
    save('sample',int(time.time()),dict(values=extra|fields,flags=asdict(v.supports),raw=flatten(v.data or {})))

creds=settings["account"]
managers={}
def connect(region):
    if region not in managers:
        managers[region]=VehicleManager(region,1,**creds,pin='')
    m=managers[region]
    m.check_and_refresh_token()
    v, = m.vehicles.values()
    if not v.VIN or (state.get('vin') and state['vin']!=v.VIN):
        raise ValueError('vehicle mismatch')
    state['vin']=v.VIN
    return m,v

guard=threading.Lock()
trip_guard=threading.Lock()
state={'status':'Uruchamianie','history':'Pobieranie historii'}
def history():
    m,v=connect(1)
    m.update_vehicle_with_cached_state(v.id)
    extra.update({k:getattr(v,k) for k in ('registration_date','smart_key_battery_warning_is_on','driver_seat_location','accessory_on')})
    today=date.today()
    month=today.replace(day=1)
    known=dict(rows('day',400))
    months=dict(rows('month',24))
    pending=[]
    for i in range(12):
        key=month.strftime('%Y%m')
        if i and key in months:
            info=months[key]
        else:
            m.update_month_trip_info(v.id,key)
            if not v.month_trip_info: break
            info=asdict(v.month_trip_info)
            save('month',key,info)
        for day in reversed(info['day_list']):
            t=day['yyyymmdd']
            if t not in known or len(known[t]['trip_list'])!=day['trip_count'] or t==today.strftime('%Y%m%d'):
                pending.append(t)
        if len(pending)>=8 or (i and not info['day_list']): break
        month=(month-timedelta(days=1)).replace(day=1)
    for t in pending[:12]:
        m.update_day_trip_info(v.id,t)
        if v.day_trip_info:
            save('day',t,asdict(v.day_trip_info))
        time.sleep(.6)
    state['history']='Synchronizacja starszych dni' if len(pending)>12 else 'Historia zsynchronizowana'

def worker():
    while True:
        try:
            with guard:
                m,v=connect(9)
                m.update_vehicle_with_cached_state(v.id)
                capture(v)
                state['status']='Połączono z Kia'
        except Exception as e:
            state['status']='Błąd odczytu • '+type(e).__name__
            managers.pop(9,None)
        try:
            if state.get('vin'):
                with trip_guard: history()
        except Exception as e:
            state['history']='Historia • '+type(e).__name__
            managers.pop(1,None)
        time.sleep(interval)

commands={
 'force_refresh_vehicle_state':('Wybudź auto',None),
 'lock':('Zarygluj drzwi','door_lock'),'unlock':('Odrygluj drzwi','door_unlock'),
 'turn_off_lamp':('Wyłącz światła','lamp_off'),
 'start_valet_mode':('Włącz Valet','valet_mode'),'stop_valet_mode':('Wyłącz Valet','valet_mode'),
 'start_hazard_lights':('Światła awaryjne','hazard'),
 'start_hazard_lights_and_horn':('Klakson i światła','horn_light'),
 'set_navigation':('Wyślij cel GPS',None)}
for scope,name in [('front','Przednie szyby'),('all','Wszystkie szyby')]:
    for i,verb in enumerate(['zamknij','otwórz','uchyl']):
        commands[f'{scope}_{i}']=(name+' · '+verb,'window_control')

@app.get('/api')
def api():
    with db() as c:
        trend=c.execute("select t,"+",".join("json_extract(j,'$.values."+key+"')" for key in ('odometer','total_driving_range','car_battery_percentage','location_latitude','location_longitude'))+" from sample order by t desc limit 1008").fetchall()
    samples=rows('sample',1)
    return jsonify(csrf=csrf,status=state['status'],history=state['history'],commands=commands,
        admin=allow_commands,latest=samples[0][1] if samples else {},
        samples=trend,
        months=rows('month',12),days=rows('day',366),actions=rows('actions',20))

def confirm_locks(manager, vehicle, target, previous, sent):
    for delay in (4, 4, 6, 8, 8):
        time.sleep(delay)
        manager.update_vehicle_with_cached_state(vehicle.id)
        stamp = vehicle.last_updated_at
        if not stamp or stamp.timestamp() < sent or (previous and stamp <= previous):
            continue
        capture(vehicle)
        locks = [getattr(vehicle, side + '_door_is_locked', None)
                 for side in ('front_left','front_right','back_left','back_right')]
        if all(value is target for value in locks):
            result = 'zaryglowane' if target else 'odryglowane'
            return f'Potwierdzono o {stamp.astimezone():%H:%M:%S} • wszystkie drzwi {result}'
    return 'Wysłano • brak potwierdzenia stanu czterech zamków w ciągu 30 s'


@app.post('/command')
def command():
    body=request.json
    op=body.get('op')
    pin=body.get('pin','')
    refresh = op == 'force_refresh_vehicle_state'
    if refresh:
        pin = ''
    if not allow_commands or op not in commands:
        abort(403)
    if not refresh and (not pin.isdigit() or not 4<=len(pin)<=8):
        abort(403)
    if not guard.acquire(False):abort(409)
    try:
        now=int(time.time())
        if any(now-int(t)<20 for t,_ in rows('actions',1)):abort(429)
        m,v=connect(9)
        label,flag=commands[op]
        if flag and getattr(v.supports,flag) is False:abort(409)
        args=[]
        method=op
        if flag=='window_control':
            val=int(op[-1])
            rear=val if op.startswith('all') else None
            args=[WindowRequestOptions(front_left=val,front_right=val,back_left=rear,back_right=rear)]
            method='set_windows_state'
        if op=='set_navigation':
            if not trip_guard.acquire(False):abort(409)
            nav=True
            m,v=connect(1)
            lat,lon=map(float,body['coords'].split(','))
            if not (-90<=lat<=90 and -180<=lon<=180):abort(400)
            args=[[POIInfo(name='Cel',coord=POICoord(lat=lat,lon=lon))]]
        save('actions',now,[label,'Wysyłanie'])
        previous = v.last_updated_at
        sent = int(time.time())
        try:
            m.pin=m.token.pin=pin
            action=getattr(m,method)(v.id,*args)
        except Exception as e:
            import re
            code = re.search(r'(?<![0-9])[45][0-9]{2}-[0-9]{3}(?![0-9])',str(e))
            msg='Błąd wysyłania • '+type(e).__name__+(' • '+code.group() if code else '')
        else:
            msg='Pobrano nowszy stan auta' if refresh else 'Wysłano bez potwierdzenia wykonania'
            save('actions',now,[label,msg])
            try:
                if op in ('lock','unlock'):
                    msg=confirm_locks(m,v,op=='lock',previous,sent)
                elif op=='set_navigation':
                    if action:
                        msg=str(m.check_action_status(v.id,action,synchronous=True,timeout=25))
                else:
                    if not refresh:
                        time.sleep(5)
                        m.update_vehicle_with_cached_state(v.id)
                    capture(v)
            except Exception:
                msg='Wysłano • nie udało się potwierdzić wyniku. Sprawdź Kia App.'
        finally:
            m.pin=m.token.pin=''
        save('actions',now,[label,msg])
        return jsonify(result=msg)
    finally:
        if locals().get('nav'): trip_guard.release()
        guard.release()

if __name__=='__main__':
    threading.Thread(target=worker,daemon=True).start()
    serve(app,host='0.0.0.0',port=8080,max_request_body_size=4096)
