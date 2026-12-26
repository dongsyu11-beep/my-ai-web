import os
import sqlite3
import hashlib
import secrets
from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from google import genai
from google.genai import types

app = FastAPI(title="My AI Website")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

DB_FILE = "users.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (username TEXT PRIMARY KEY, password_hash TEXT, token TEXT)''')
    conn.commit()
    conn.close()

init_db()

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

class AuthRequest(BaseModel):
    username: str
    password: str

class ChatRequest(BaseModel):
    prompt: str

@app.get("/", response_class=HTMLResponse)
async def home():
    return """
    <!DOCTYPE html>
    <html lang="zh-TW">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>我的專屬 AI 助理</title>
        <style>
            body { font-family: sans-serif; max-width: 600px; margin: 30px auto; padding: 0 15px; background: #f4f4f9; }
            .card { background: white; padding: 25px; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
            .hidden { display: none !important; }
            .auth-box { max-width: 360px; margin: 50px auto; text-align: center; }
            .auth-box input { width: 100%; box-sizing: border-box; padding: 12px; margin: 8px 0; border: 1px solid #ccc; border-radius: 8px; font-size: 16px; }
            .auth-btn { width: 100%; padding: 12px; margin-top: 10px; background: #0066cc; color: white; border: none; border-radius: 8px; font-size: 16px; cursor: pointer; font-weight: bold; }
            .auth-btn.secondary { background: #28a745; }
            .error-msg { color: #d93025; font-size: 14px; margin-top: 10px; min-height: 20px; }
            .header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px; }
            .logout-btn { padding: 6px 12px; background: #666; color: white; border: none; border-radius: 6px; cursor: pointer; font-size: 14px; }
            #chat-box { background: white; height: 400px; overflow-y: auto; padding: 15px; border-radius: 10px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); margin-bottom: 15px; }
            .msg { margin-bottom: 12px; line-height: 1.5; }
            .user { color: #0066cc; font-weight: bold; }
            .ai { color: #333; background: #eef2f5; padding: 8px 12px; border-radius: 8px; display: inline-block; }
            .input-area { display: flex; gap: 10px; }
            .input-area input { flex: 1; padding: 10px; border: 1px solid #ccc; border-radius: 8px; font-size: 16px; }
            .input-area button { padding: 10px 20px; background: #0066cc; color: white; border: none; border-radius: 8px; font-size: 16px; cursor: pointer; }
            button:disabled { background: #999; }
        </style>
    </head>
    <body>
        <div id="auth-section" class="card auth-box">
            <h2>🔐 歡迎使用 AI 助理</h2>
            <p style="color: #666; font-size: 14px;">請先登入或建立新帳號</p>
            <input type="text" id="username" placeholder="請輸入帳號（英文或數字）">
            <input type="password" id="password" placeholder="請輸入密碼">
            <button class="auth-btn" onclick="handleAuth('/login')">登入</button>
            <button class="auth-btn secondary" onclick="handleAuth('/register')">建立新帳號（註冊）</button>
            <div id="auth-msg" class="error-msg"></div>
        </div>

        <div id="chat-section" class="hidden">
            <div class="header">
                <h2 style="margin:0;">🤖 AI 助理 (<span id="display-user"></span>)</h2>
                <button class="logout-btn" onclick="logout()">登出</button>
            </div>
            <div id="chat-box">
                <div class="msg"><span class="ai">你好！歡迎回來，請問有什麼我可以幫你的嗎？</span></div>
            </div>
            <div class="input-area">
                <input type="text" id="prompt" placeholder="輸入你的問題..." onkeypress="if(event.key==='Enter') sendMsg()">
                <button id="send-btn" onclick="sendMsg()">送出</button>
            </div>
        </div>

        <script>
            window.onload = () => {
                const token = localStorage.getItem('ai_token');
                const user = localStorage.getItem('ai_user');
                if (token && user) showChat(user);
            };

            function showChat(username) {
                document.getElementById('auth-section').classList.add('hidden');
                document.getElementById('chat-section').classList.remove('hidden');
                document.getElementById('display-user').innerText = username;
            }

            function logout() {
                localStorage.removeItem('ai_token');
                localStorage.removeItem('ai_user');
                document.getElementById('chat-section').classList.add('hidden');
                document.getElementById('auth-section').classList.remove('hidden');
                document.getElementById('auth-msg').innerText = '';
            }

            async function handleAuth(endpoint) {
                const username = document.getElementById('username').value.trim();
                const password = document.getElementById('password').value.trim();
                const msgBox = document.getElementById('auth-msg');

                if (!username || !password) {
                    msgBox.innerText = '請輸入帳號與密碼！';
                    return;
                }

                msgBox.style.color = '#666';
                msgBox.innerText = '處理中...';

                try {
                    const res = await fetch(endpoint, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ username, password })
                    });
                    const data = await res.json();

                    if (!res.ok) {
                        msgBox.style.color = '#d93025';
                        msgBox.innerText = data.detail || '操作失敗';
                        return;
                    }

                    localStorage.setItem('ai_token', data.token);
                    localStorage.setItem('ai_user', data.username);
                    showChat(data.username);
                } catch (e) {
                    msgBox.style.color = '#d93025';
                    msgBox.innerText = '連線伺服器失敗';
                }
            }

            async function sendMsg() {
                const input = document.getElementById('prompt');
                const btn = document.getElementById('send-btn');
                const box = document.getElementById('chat-box');
                const text = input.value.trim();
                const token = localStorage.getItem('ai_token');

                if (!text) return;

                box.innerHTML += `<div class="msg user">你：${text}</div>`;
                input.value = '';
                btn.disabled = true;
                box.scrollTop = box.scrollHeight;

                try {
                    const res = await fetch('/chat', {
                        method: 'POST',
                        headers: { 
                            'Content-Type': 'application/json',
                            'Authorization': token
                        },
                        body: JSON.stringify({ prompt: text })
                    });
                    const data = await res.json();
                    
                    if (res.status === 401) {
                        alert('登入已過期或無效，請重新登入！');
                        logout();
                        return;
                    }

                    box.innerHTML += `<div class="msg"><span class="ai">AI：${data.reply || data.detail}</span></div>`;
                } catch (e) {
                    box.innerHTML += `<div class="msg"><span class="ai">連線發生錯誤</span></div>`;
                }
                btn.disabled = false;
                box.scrollTop = box.scrollHeight;
            }
        </script>
    </body>
    </html>
    """

@app.post("/register")
async def register(req: AuthRequest):
    if len(req.username.strip()) < 2 or len(req.password.strip()) < 4:
        raise HTTPException(status_code=400, detail="帳號至少 2 個字，密碼至少 4 個字")
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT username FROM users WHERE username = ?", (req.username,))
    if c.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="這個帳號已經被註冊過了，請換一個")
    token = secrets.token_hex(16)
    c.execute("INSERT INTO users (username, password_hash, token) VALUES (?, ?, ?)",
              (req.username, hash_password(req.password), token))
    conn.commit()
    conn.close()
    return {"username": req.username, "token": token}

@app.post("/login")
async def login(req: AuthRequest):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT password_hash FROM users WHERE username = ?", (req.username,))
    row = c.fetchone()
    if not row or row[0] != hash_password(req.password):
        conn.close()
        raise HTTPException(status_code=401, detail="帳號或密碼錯誤")
    token = secrets.token_hex(16)
    c.execute("UPDATE users SET token = ? WHERE username = ?", (token, req.username))
    conn.commit()
    conn.close()
    return {"username": req.username, "token": token}

@app.post("/chat")
async def chat_with_ai(request: ChatRequest, authorization: str = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="請先登入")
