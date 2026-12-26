import base64
import io
import edge_tts
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class TTSRequest(BaseModel):
    text: str = ""
    voice: str = "ru-RU-DmitryNeural"

@app.post("/api/tts")
async def tts(req: TTSRequest):
    if not req.text.strip():
        return {"audioBase64": ""}
    communicate = edge_tts.Communicate(req.text.strip(), req.voice)
    mp3_fp = io.BytesIO()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            mp3_fp.write(chunk["data"])
    mp3_fp.seek(0)
    return {"audioBase64": base64.b64encode(mp3_fp.read()).decode("utf-8")}
