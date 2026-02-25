import os
import sys
import signal
import requests
import re
import time
import urllib3
from dotenv import load_dotenv

urllib3.disable_warnings()
load_dotenv()

USERNAME = os.getenv("IITK_USERNAME")
PASSWORD = os.getenv("IITK_PASSWORD")

if not USERNAME or not PASSWORD:
    raise ValueError("Username or password not set in .env file")

session = requests.Session()
session.verify = False

def get_login_tokens():
    r = session.get("http://neverssl.com", timeout=10)

    js_redirect = re.search(r'window.location="(.*?)"', r.text)
    if not js_redirect:
        print("No JS redirect found. Already authenticated?")
        return None, None

    redirect_url = js_redirect.group(1)
    print("Redirecting to:", redirect_url)

    login_page = session.get(redirect_url, timeout=10)
    html = login_page.text

    magic_match = re.search(r'name="magic"\s+value="(.*?)"', html)
    redir_match = re.search(r'name="4Tredir"\s+value="(.*?)"', html)

    if not magic_match:
        print("Magic token not found")
        return None, None

    return magic_match.group(1), redir_match.group(1) if redir_match else ""


def login():
    magic, redir = get_login_tokens()
    if not magic:
        return None, None

    payload = {
        "username": USERNAME,
        "password": PASSWORD,
        "magic": magic,
        "4Tredir": redir
    }

    r = session.post("https://gateway.iitk.ac.in:1003/", data=payload)

    if "Authentication Failed" in r.text:
        print("Login failed")
        return None, None

    print("Login successful")

    keepalive_match = re.search(r'keepalive\?(.*?)"', r.text)
    if not keepalive_match:
        raise ValueError("Keepalive URL not found")

    token = keepalive_match.group(1)

    keepalive_url = f"https://gateway.iitk.ac.in:1003/keepalive?{token}"
    logout_url = f"https://gateway.iitk.ac.in:1003/logout?{token}"

    return keepalive_url, logout_url


def keep_alive(keepalive_url):
    while True:
        time.sleep(2300)
        print("Refreshing session...")
        session.get(keepalive_url)
        print("Session refreshed")


def logout(logout_url):
    if logout_url:
        print("Logging out...")
        session.get(logout_url)
        print("Logged out.")


def handle_exit(signum, frame, logout_url):
    logout(logout_url)
    sys.exit(0)


if __name__ == "__main__":
    keepalive_url, logout_url = login()

    if keepalive_url:
        
        signal.signal(signal.SIGINT, lambda s, f: handle_exit(s, f, logout_url))
        signal.signal(signal.SIGTERM, lambda s, f: handle_exit(s, f, logout_url))

        keep_alive(keepalive_url)