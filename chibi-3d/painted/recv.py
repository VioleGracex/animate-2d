"""takes pictures from the test page (this computer only): python recv.py folder count"""
import http.server,sys,os
out,n=sys.argv[1],int(sys.argv[2]);os.makedirs(out,exist_ok=True);got=set()
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(s):
        i=os.path.basename(s.path);open(f'{out}/{i}.png','wb').write(s.rfile.read(int(s.headers['Content-Length'])));got.add(i);s.send_response(204);s.send_header('Access-Control-Allow-Origin','*');s.end_headers()
    def log_message(s,*a): pass
v=http.server.HTTPServer(('127.0.0.1',5199),H);v.timeout=240
while len(got)<n:
    k=len(got);v.handle_request()
    if len(got)==k: print('stopped, got',k);break
print('frames',len(got))
