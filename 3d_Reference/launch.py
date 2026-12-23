import socket,threading,webbrowser,time,urllib.request,uvicorn
from app import app
def open_view(url):
    for _ in range(60):
        try:
            with urllib.request.urlopen(url, timeout=1) as r:
                if r.status==200: break
        except OSError: time.sleep(.3)
    else:return
    webbrowser.open(url)
if __name__=='__main__':
    sock=socket.socket()
    try: sock.bind(('127.0.0.1',8000))
    except OSError: sock.bind(('127.0.0.1',0))
    port=sock.getsockname()[1]
    url=f'http://127.0.0.1:{port}/viewer'
    print('Open',url,flush=True)
    threading.Thread(target=open_view,args=(url,),daemon=True).start()
    uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=port)).run(sockets=[sock])
