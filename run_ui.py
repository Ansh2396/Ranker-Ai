#!/usr/bin/env python3
"""
Dashboard Server Launcher.
Starts a simple HTTP server serving the HTML/CSS/JS analytics dashboard
and automatically opens it in the browser.
"""

import os
import sys
import webbrowser
import http.server
import socketserver
import threading
import time

PORT = 8085  # Default fallback port
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UI_DIR = os.path.join(BASE_DIR, "ai-candidate-ranking-system", "ui")

class SafeHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=UI_DIR, **kwargs)

def open_browser(port):
    time.sleep(1.2)
    url = f"http://localhost:{port}"
    print(f"\n[Dashboard] Opening browser to: {url}")
    webbrowser.open(url)

def run_server():
    socketserver.TCPServer.allow_reuse_address = True
    # Try finding an available port dynamically by binding to 0
    try:
        # Create server socket first to acquire a free port
        with socketserver.TCPServer(("", 0), SafeHTTPRequestHandler) as httpd:
            free_port = httpd.server_address[1]
            print(f"[Dashboard] Found free port: {free_port}")
            # Start browser in a daemon thread passing the free port
            threading.Thread(target=open_browser, args=(free_port,), daemon=True).start()
            print(f"[Dashboard] Server started successfully on port {free_port}.")
            print(f"[Dashboard] Press Ctrl+C to terminate.")
            httpd.serve_forever()
    except Exception as e:
        print(f"[Dashboard] Failed to bind dynamically. Trying fallback port {PORT}...", file=sys.stderr)
        # Fallback to standard port
        threading.Thread(target=open_browser, args=(PORT,), daemon=True).start()
        with socketserver.TCPServer(("", PORT), SafeHTTPRequestHandler) as httpd:
            httpd.serve_forever()

if __name__ == "__main__":
    if not os.path.exists(UI_DIR):
        print(f"Error: UI directory not found at: {UI_DIR}", file=sys.stderr)
        sys.exit(1)
        
    # Start server in main thread
    try:
        run_server()
    except KeyboardInterrupt:
        print("\n[Dashboard] Server terminated by user.")
        sys.exit(0)
