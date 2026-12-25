from fastapi import FastAPI, HTTPException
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

# 你的 Gemini API 金鑰
import os
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

class ChatRequest(BaseModel):
    prompt: str

# 首頁直接回傳一個好看的聊天網頁！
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
            body { font-family: sans-serif; max-width: 600px; margin: 20px auto; padding: 0 15px; background: #f4f4f9; }
            #chat-box { background: white; height: 400px; overflow-y: auto; padding: 15px; border-radius: 10px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); margin-bottom: 15px; }
            .msg { margin-bottom: 12px; line-height: 1.5; }
            .user { color: #0066cc; font-weight: bold; }
            .ai { color: #333; background: #eef2f5; padding: 8px 12px; border-radius: 8px; display: inline-block; }
            .input-area { display: flex; gap: 10px; }
            input { flex: 1; padding: 10px; border: 1px solid #ccc; border-radius: 8px; font-size: 16px; }
            button { padding: 10px 20px; background: #0066cc; color: white; border: none; border-radius: 8px; font-size: 16px; cursor: pointer; }
            button:disabled { background: #999; }
        </style>
    </head>
    <body>
        <h2>🤖 我的專屬 AI 助理</h2>
        <div id="chat-box"><div class="msg"><span class="ai">你好！請問有什麼我可以幫你的嗎？</span></div></div>
        <div class="input-area">
            <input type="text" id="prompt" placeholder="輸入你的問題..." onkeypress="if(event.key==='Enter') sendMsg()">
            <button id="send-btn" onclick="sendMsg()">送出</button>
        </div>
        <script>
            async function sendMsg() {
                const input = document.getElementById('prompt');
                const btn = document.getElementById('send-btn');
                const box = document.getElementById('chat-box');
                const text = input.value.trim();
                if (!text) return;

                box.innerHTML += `<div class="msg user">你：${text}</div>`;
                input.value = '';
                btn.disabled = true;
                box.scrollTop = box.scrollHeight;

                try {
                    const res = await fetch('/chat', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ prompt: text })
                    });
                    const data = await res.json();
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

@app.post("/chat")
async def chat_with_ai(request: ChatRequest):
    if not request.prompt.strip():
        raise HTTPException(status_code=400, detail="輸入內容不能為空")
    try:
        response = client.models.generate_content(
                      model="gemini-3.5-flash-lite",
 contents=request.prompt,
            config=types.GenerateContentConfig(
                system_instruction="你是一個友善且專業的 AI 助理，請用繁體中文簡潔回答問題。",
                temperature=0.7,
            )
        )
        return {"reply": response.text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI 處理失敗: {str(e)}")
