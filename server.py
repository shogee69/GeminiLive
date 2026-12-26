import base64
import io
import edge_tts
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.api_route("/api/tts", methods=["GET", "POST"])
async def tts(request: Request):
    try:
        data = await request.json()
    except Exception:
        data = {}
    text = str(data.get("text", "")).strip()
    voice = str(data.get("voice", "ru-RU-DmitryNeural")).strip()
    if not text:
        return {"audioBase64": "", "debug": "empty_text_received"}
    try:
        communicate = edge_tts.Communicate(text, voice)
        mp3_fp = io.BytesIO()
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                mp3_fp.write(chunk["data"])
        mp3_fp.seek(0)
        raw = mp3_fp.read()
        if not raw:
            return {"audioBase64": "", "debug": "empty_audio_stream"}
        return {"audioBase64": base64.b64encode(raw).decode("utf-8")}
    except Exception as e:
        return {"audioBase64": "", "debug": str(e)}
