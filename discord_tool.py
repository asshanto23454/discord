import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import urllib.request
import urllib.error
import json
import threading
import time
import sys
import re

# --- Constants & Colors ---
BG_COLOR = "#0b0d12"
SIDEBAR_COLOR = "#0f1118"
ACCENT_COLOR = "#5865F2"
TEXT_COLOR = "#ffffff"
MUTED_COLOR = "#8b92a5"
DANGER_COLOR = "#ed4245"
SUCCESS_COLOR = "#57F287"

class DiscordTool:
    def __init__(self, root):
        self.root = root
        self.root.title("Discord Manager V5.1 - Fix Edition")
        self.root.geometry("1000x680")
        self.root.configure(bg=BG_COLOR)
        self.root.resizable(False, False)

        self.token = tk.StringVar()
        self.selected_guild_id = tk.StringVar()
        self.guilds_map = {} # Name -> ID

        self.setup_ui()
        self.log("System Ready. Paste your Bot Token and click 'LOAD SERVERS'.")

    def setup_ui(self):
        # Sidebar
        self.sidebar = tk.Frame(self.root, bg=SIDEBAR_COLOR, width=220)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        brand_label = tk.Label(self.sidebar, text="MANAGER V5.1", bg=SIDEBAR_COLOR, fg=ACCENT_COLOR, font=("Inter", 14, "bold"))
        brand_label.pack(pady=30)

        # Content Area
        self.content = tk.Frame(self.root, bg=BG_COLOR)
        self.content.pack(side="right", fill="both", expand=True, padx=30, pady=30)

        # --- Top Section: Connection ---
        conn_frame = tk.LabelFrame(self.content, text=" BOT CONNECTION ", bg=BG_COLOR, fg=MUTED_COLOR, font=("Inter", 9, "bold"), bd=1, relief="flat")
        conn_frame.pack(fill="x", pady=(0, 20))
        
        tk.Label(conn_frame, text="Bot Token:", bg=BG_COLOR, fg=TEXT_COLOR).pack(side="left", padx=10, pady=15)
        self.token_entry = tk.Entry(conn_frame, textvariable=self.token, show="*", bg="#161921", fg="white", borderwidth=0, font=("Inter", 10))
        self.token_entry.pack(side="left", fill="x", expand=True, padx=10, ipady=5)
        
        self.btn_connect = tk.Button(conn_frame, text="LOAD SERVERS", bg=ACCENT_COLOR, fg="white", font=("Inter", 9, "bold"), command=self.load_guilds, relief="flat", borderwidth=0, cursor="hand2")
        self.btn_connect.pack(side="left", padx=10, ipadx=10, ipady=3)

        # Guild Selector
        self.guild_label = tk.Label(self.content, text="Selected Server:", bg=BG_COLOR, fg=MUTED_COLOR, font=("Inter", 8, "bold"))
        self.guild_label.pack(anchor="w")
        self.guild_selector = ttk.Combobox(self.content, state="readonly", font=("Inter", 10))
        self.guild_selector.pack(fill="x", pady=(5, 20))
        self.guild_selector.bind("<<ComboboxSelected>>", self.on_guild_select)

        # --- Main Actions Section ---
        actions_grid = tk.Frame(self.content, bg=BG_COLOR)
        actions_grid.pack(fill="x")

        # Column 1: Channels
        col1 = tk.Frame(actions_grid, bg=BG_COLOR)
        col1.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        tk.Label(col1, text="CHANNEL MANAGEMENT", bg=BG_COLOR, fg=ACCENT_COLOR, font=("Inter", 9, "bold")).pack(anchor="w", pady=5)
        self.btn_del_all = tk.Button(col1, text="DELETE ALL CHANNELS", bg=DANGER_COLOR, fg="white", font=("Inter", 9, "bold"), borderwidth=0, relief="flat", command=lambda: self.start_thread("delete_all"))
        self.btn_del_all.pack(fill="x", pady=5, ipady=8)
        
        col1_sub = tk.Frame(col1, bg=BG_COLOR)
        col1_sub.pack(fill="x", pady=5)
        tk.Label(col1_sub, text="Count:", bg=BG_COLOR, fg=TEXT_COLOR, font=("Inter", 8)).pack(side="left")
        self.ch_count = tk.Entry(col1_sub, width=5, bg="#161921", fg="white", borderwidth=0)
        self.ch_count.insert(0, "10")
        self.ch_count.pack(side="left", padx=10)
        
        self.btn_create_ch = tk.Button(col1, text="MASS CREATE CHANNELS", bg=ACCENT_COLOR, fg="white", font=("Inter", 9, "bold"), borderwidth=0, relief="flat", command=lambda: self.start_thread("bulk_create"))
        self.btn_create_ch.pack(fill="x", pady=5, ipady=8)

        # Column 2: Roles / Broadcast
        col2 = tk.Frame(actions_grid, bg=BG_COLOR)
        col2.pack(side="left", fill="both", expand=True, padx=(10, 0))

        tk.Label(col2, text="ROLES & MESSAGING", bg=BG_COLOR, fg=ACCENT_COLOR, font=("Inter", 9, "bold")).pack(anchor="w", pady=5)
        self.btn_del_roles = tk.Button(col2, text="DELETE ALL ROLES", bg=DANGER_COLOR, fg="white", font=("Inter", 9, "bold"), borderwidth=0, relief="flat", command=lambda: self.start_thread("delete_roles"))
        self.btn_del_roles.pack(fill="x", pady=5, ipady=8)
        
        col2_sub = tk.Frame(col2, bg=BG_COLOR)
        col2_sub.pack(fill="x", pady=5)
        tk.Label(col2_sub, text="Msg:", bg=BG_COLOR, fg=TEXT_COLOR, font=("Inter", 8)).pack(side="left")
        self.bc_msg_entry = tk.Entry(col2_sub, bg="#161921", fg="white", borderwidth=0)
        self.bc_msg_entry.pack(side="left", fill="x", expand=True, padx=10, ipady=3)
        
        self.btn_bc = tk.Button(col2, text="GLOBAL BROADCAST", bg=SUCCESS_COLOR, fg="black", font=("Inter", 9, "bold"), borderwidth=0, relief="flat", command=lambda: self.start_thread("broadcast_all"))
        self.btn_bc.pack(fill="x", pady=5, ipady=8)

        # --- Console Output ---
        tk.Label(self.content, text="TERMINAL LOG", bg=BG_COLOR, fg=MUTED_COLOR, font=("Inter", 8, "bold")).pack(anchor="w", pady=(20, 5))
        self.console = scrolledtext.ScrolledText(self.content, bg="black", fg=SUCCESS_COLOR, font=("Consolas", 10), borderwidth=0)
        self.console.pack(fill="both", expand=True)

    def log(self, text, type="info"):
        timestamp = time.strftime("[%H:%M:%S]")
        self.console.insert(tk.END, f"{timestamp} {text}\n")
        self.console.see(tk.END)

    def get_clean_token(self):
        # Fix: Remove any non-ASCII characters that cause 'latin-1' encoding error
        raw_token = self.token.get().strip()
        clean_token = re.sub(r'[^\x00-\x7F]+', '', raw_token)
        return clean_token

    def api_request(self, endpoint, method="GET", data=None):
        clean_token = self.get_clean_token()
        if not clean_token: return None
        
        headers = {
            "Authorization": f"Bot {clean_token}",
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0"
        }
        
        req = urllib.request.Request(f"https://discord.com/api/v10{endpoint}", headers=headers, method=method)
        if data: req.data = json.dumps(data).encode("utf-8")
        
        try:
            with urllib.request.urlopen(req, timeout=12) as res:
                return json.loads(res.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            try:
                err_data = json.loads(e.read().decode('utf-8'))
                self.log(f"API Reject: {err_data.get('message', 'Unknown Error')}", "error")
            except:
                self.log(f"HTTP Error: {e.code}", "error")
            return None
        except Exception as e:
            self.log(f"Connection Error: {str(e)}", "error")
            return None

    def load_guilds(self):
        def task():
            self.log("Connecting to Discord API...")
            res = self.api_request("/users/@me/guilds")
            if res is not None:
                self.guilds_map = {g['name']: g['id'] for g in res}
                self.guild_selector['values'] = list(self.guilds_map.keys())
                self.log(f"✅ Connection Stable. Found {len(res)} servers.")
                if len(res) > 0: self.guild_selector.current(0)
            else:
                self.log("❌ Authentication Failed. Check your token.", "error")
                messagebox.showerror("Error", "Authentication Failed.\n1. Enable 'Server Members Intent' in Discord Developer Portal.\n2. Ensure token is copied correctly without spaces.")
        threading.Thread(target=task).start()

    def on_guild_select(self, event):
        name = self.guild_selector.get()
        self.selected_guild_id.set(self.guilds_map[name])
        self.log(f"Target Server Set: {name}")

    def start_thread(self, action):
        if not self.get_clean_token() or not self.guild_selector.get():
            return messagebox.showwarning("Warning", "Authentication Required!")
        
        threading.Thread(target=lambda: self.run_action(action)).start()

    def run_action(self, action):
        guild_id = self.guilds_map[self.guild_selector.get()]
        self.log(f"--- Starting {action.upper()} ---")

        if action == "delete_all":
            channels = self.api_request(f"/guilds/{guild_id}/channels")
            if channels:
                for ch in channels:
                    time.sleep(1.2)
                    self.api_request(f"/channels/{ch['id']}", method="DELETE")
                    self.log(f"🗑️ Deleted: {ch['name']}")
        
        elif action == "bulk_create":
            try:
                count = int(self.ch_count.get())
                for i in range(1, count + 1):
                    time.sleep(1.2)
                    self.api_request(f"/guilds/{guild_id}/channels", method="POST", data={"name": f"managed-{i}", "type": 0})
                    self.log(f"✅ Created: #managed-{i} ({i}/{count})")
            except: self.log("Invalid Count!")

        elif action == "delete_roles":
            roles = self.api_request(f"/guilds/{guild_id}/roles")
            if roles:
                for r in roles:
                    if r['name'] == '@everyone' or r.get('managed'): continue
                    time.sleep(1.2)
                    self.api_request(f"/guilds/{guild_id}/roles/{r['id']}", method="DELETE")
                    self.log(f"🗑️ Deleted Role: {r['name']}")

        elif action == "broadcast_all":
            msg = self.bc_msg_entry.get()
            channels = self.api_request(f"/guilds/{guild_id}/channels")
            if channels:
                text_channels = [c for c in channels if c.get('type') == 0]
                for ch in text_channels:
                    time.sleep(1.5)
                    self.api_request(f"/channels/{ch['id']}/messages", method="POST", data={"content": msg})
                    self.log(f"🚀 Sent to: #{ch['name']}")

        self.log(f"--- Finsihed {action.upper()} ---")

if __name__ == "__main__":
    root = tk.Tk()
    style = ttk.Style()
    style.theme_use('clam')
    style.configure("TCombobox", fieldbackground="#161921", background=ACCENT_COLOR, foreground="white")
    app = DiscordTool(root)
    root.mainloop()
