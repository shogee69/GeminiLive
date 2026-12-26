import base64
import httpx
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
    if not text:
        return {"audioBase64": ""}

    # Вызываем бесплатный нейросетевой Silero TTS (голос eugene или aidar)
    hf_url = "https://hf.space"
    payload = {
        "data": [text[:450], "ru", "v4_ru", "eugene", 48000]
    }
    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(hf_url, json=payload)
            res_json = resp.json()
            audio_data = res_json["data"][0]
            if isinstance(audio_data, str) and audio_data.startswith("data:audio"):
                b64 = audio_data.split(",", 1)[1]
                return {"audioBase64": b64}
            return {"audioBase64": "", "debug": str(res_json)[:100]}
    except Exception as e:
        return {"audioBase64": "", "debug": str(e)}
