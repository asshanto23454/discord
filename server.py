import http.server
import socketserver
import json
import time
import sys
import os
import threading
import requests
from concurrent.futures import ThreadPoolExecutor

# Use the port provided by the cloud environment
PORT = int(os.environ.get("PORT", 8080))
DIRECTORY = "ui"

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def do_POST(self):
        if self.path == '/api/action':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            try:
                data = json.loads(post_data.decode('utf-8'))
            except json.JSONDecodeError:
                self.send_error(400, "Invalid JSON data")
                return
            
            raw_token = data.get('botToken', '').strip()
            bot_token = "".join(c for c in raw_token if ord(c) < 128)
            guild_id = data.get('guildId')
            action = data.get('action')
            payload = data.get('payload', {})

            # Prepare SSE Streaming
            self.send_response(200)
            self.send_header('Content-Type', 'text/event-stream')
            self.send_header('Cache-Control', 'no-cache, no-transform')
            self.send_header('Connection', 'keep-alive')
            self.send_header('X-Accel-Buffering', 'no')
            self.end_headers()
            
            def send_event(status, extra=None):
                data_obj = {"status": status}
                if extra: data_obj.update(extra)
                msg = f'data: {json.dumps(data_obj)}\n\n'
                try:
                    self.wfile.write(msg.encode('utf-8'))
                    self.wfile.flush()
                except: pass
            
            def discord_api(endpoint, method="GET", body=None):
                headers = {
                    "Authorization": f"Bot {bot_token}",
                    "Content-Type": "application/json",
                    "User-Agent": "DiscordUltra/5.1"
                }
                url = f"https://discord.com/api/v10{endpoint}"
                
                try:
                    while True:
                        if method == "GET":
                            response = requests.get(url, headers=headers, timeout=10)
                        elif method == "POST":
                            response = requests.post(url, headers=headers, json=body, timeout=10)
                        elif method == "DELETE":
                            response = requests.delete(url, headers=headers, timeout=10)
                        else: return None, "Unsupported"

                        if response.status_code == 429: # Rate Limited
                            retry_after = response.json().get('retry_after', 1)
                            send_event(f"⏳ Rate Limited! Waiting {retry_after}s...")
                            time.sleep(retry_after)
                            continue
                        
                        if 200 <= response.status_code < 300:
                            try: return response.json(), None
                            except: return {}, None
                        else:
                            try:
                                err = response.json().get('message', 'API Error')
                                return None, f"HTTP {response.status_code}: {err}"
                            except: return None, f"HTTP {response.status_code}"
                except Exception as e: return None, str(e)

            # Max concurrency for Ultra-Fast experience
            executor = ThreadPoolExecutor(max_workers=100)

            try:
                if action == 'get_guilds':
                    res, err = discord_api("/users/@me/guilds")
                    if err: send_event(f"❌ FAIL: {err}")
                    else: send_event(f"✅ SUCCESS: {len(res)} Servers Linked.", {"guilds": res})

                elif action == 'get_stats':
                    res, err = discord_api(f"/guilds/{guild_id}?with_counts=true")
                    if err: send_event(f"❌ FAIL: {err}")
                    else:
                        stats = {"name": res.get('name'), "members": res.get('approximate_member_count', 0), "roles_count": len(res.get('roles', []))}
                        send_event(f"📊 Stats Locked: {res.get('name')}", {"stats": stats})

                elif action == 'delete_all':
                    res, err = discord_api(f"/guilds/{guild_id}/channels")
                    if not err:
                        send_event(f"🔥 PURGE: Targeted {len(res)} channels.")
                        def del_worker(ch):
                            _, derr = discord_api(f"/channels/{ch['id']}", method="DELETE")
                            if not derr: send_event(f"🗑️ Deleted: {ch['name']}")
                        list(executor.map(del_worker, res))

                elif action == 'bulk_create':
                    count = int(payload.get('count', 1))
                    name = payload.get('name', 'managed')
                    send_event(f"🏗️ BUILDING: Deploying {count} channels...")
                    def create_worker(i):
                        _, cerr = discord_api(f"/guilds/{guild_id}/channels", method="POST", body={"name": f"{name}-{i}", "type": 0})
                        if not cerr: send_event(f"✅ Created: #{name}-{i}")
                    list(executor.map(create_worker, range(1, count + 1)))

                elif action == 'broadcast_all':
                    res, err = discord_api(f"/guilds/{guild_id}/channels")
                    if not err:
                        text_channels = [c for c in res if c.get('type') == 0]
                        msg_text = payload.get('message', 'Broadcast Message')
                        send_event(f"📢 BROADCAST: Sending to {len(text_channels)} channels...")
                        def msg_worker(ch):
                            _, merr = discord_api(f"/channels/{ch['id']}/messages", method="POST", body={"content": msg_text})
                            if not merr: send_event(f"🚀 Sent to: #{ch['name']}")
                        list(executor.map(msg_worker, text_channels))

                elif action == 'delete_roles':
                    res, err = discord_api(f"/guilds/{guild_id}/roles")
                    if not err:
                        roles = [r for r in res if not r.get('managed') and r['name'] != '@everyone']
                        send_event(f"🛡️ ROLE WIPE: Removing {len(roles)} roles...")
                        def role_worker(r):
                            _, rerr = discord_api(f"/guilds/{guild_id}/roles/{r['id']}", method="DELETE")
                            if not rerr: send_event(f"🗑️ Deleted Role: {r['name']}")
                        list(executor.map(role_worker, roles))

                send_event("🏁 TASK COMPLETED.")
            except Exception as e:
                send_event(f"❗ CRASH: {str(e)}")
            finally:
                executor.shutdown(wait=False)
        else:
            self.send_error(404, "Not Found")

class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True

if __name__ == "__main__":
    print(f"🚀 ULTRA-MANAGER 5.1 | Port: {PORT}")
    try:
        httpd = ThreadingHTTPServer(("", PORT), Handler)
        httpd.serve_forever()
    except KeyboardInterrupt:
        sys.exit(0)
