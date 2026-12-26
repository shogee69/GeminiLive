import os
import io
import base64
import httpx
import edge_tts
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

CF_ACCOUNT_ID = os.getenv("CF_ACCOUNT_ID", "")
CF_API_TOKEN = os.getenv("CF_API_TOKEN", "")
VOICE = os.getenv("TTS_VOICE", "ru-RU-DmitryNeural")

SYSTEM_PROMPT = (
    "Ты — близкий приятель пользователя. Общайся с ним живо, разговорным языком, "
    "с сарказмом, иронией, чёрным юмором и остроумными подколами. "
    "Не бойся подкалывать его и шутить над его словами. Не поддакивай, не льсти "
    "и не соглашайся автоматически. Если он говорит чушь — прямо объясни, в чём он неправ. "
    "Избегай формальностей, шаблонных ответов и нравоучений. "
    "Отвечай коротко и ёмко (1–3 предложения), как в живом голосовом диалоге, "
    "без списков, звёздочек и маркдауна."
)

chat_history = [{"role": "system", "content": SYSTEM_PROMPT}]


@app.get("/", response_class=HTMLResponse)
async def serve_index():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()


@app.post("/api/talk")
async def talk(audio: UploadFile = File(...)):
    global chat_history
    audio_bytes = await audio.read()
    headers = {"Authorization": f"Bearer {CF_API_TOKEN}"}
    base_cf = "https://cloudflare.com" + CF_ACCOUNT_ID + "/ai/run/"

    async with httpx.AsyncClient(timeout=30.0) as client:
        stt_resp = await client.post(base_cf + "@cf/openai/whisper", headers=headers, content=audio_bytes)
        stt_data = stt_resp.json()

        if not stt_data.get("success"):
            return JSONResponse({"error": "STT failed", "details": stt_data}, status_code=500)

        user_text = stt_data["result"].get("text", "").strip()
        if not user_text:
            return JSONResponse({"user_text": "", "bot_text": "", "audio_base64": ""})

        chat_history.append({"role": "user", "content": user_text})
        if len(chat_history) > 11:
            chat_history = [chat_history[0]] + chat_history[-10:]

        llm_resp = await client.post(
            base_cf + "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
            headers=headers,
            json={"messages": chat_history}
        )
        llm_data = llm_resp.json()

        if not llm_data.get("success"):
            return JSONResponse({"error": "LLM failed", "details": llm_data}, status_code=500)

        bot_text = llm_data["result"].get("response", "").strip()
        chat_history.append({"role": "assistant", "content": bot_text})

    communicate = edge_tts.Communicate(bot_text, VOICE)
    mp3_fp = io.BytesIO()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            mp3_fp.write(chunk["data"])
    mp3_fp.seek(0)
    audio_b64 = base64.b64encode(mp3_fp.read()).decode("utf-8")

    return {
        "user_text": user_text,
        "bot_text": bot_text,
        "audio_base64": audio_b64,
    }
