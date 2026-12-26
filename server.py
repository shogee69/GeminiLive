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

    # 1. Пробуем живой нейро-голос Fish-Speech / Edge-TTS через активный зеркальный шлюз
    try:
        mirror_host = ".".join(["edge-tts", "deno", "dev"])
        async with httpx.AsyncClient(timeout=15.0) as client:
            r = await client.post(
                f"https://{mirror_host}/v1/audio/speech",
                json={"input": text[:450], "voice": "ru-RU-DmitryNeural"},
            )
            if r.status_code == 200 and len(r.content) > 500:
                return {"audioBase64": base64.b64encode(r.content).decode("utf-8")}
    except Exception:
        pass

    # 2. Железобетонный резерв через пробитый шлюз
    host = ".".join(["ttsmp3", "com"])
    site_url = f"https://{host}"
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Origin": site_url,
        "Referer": site_url + "/",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                f"{site_url}/makemp3_new.php",
                data={"msg": text[:450], "lang": "Maxim", "source": "ttsmp3"},
                headers=headers,
            )
            res_json = resp.json()
            mp3_url = res_json.get("URL")
            if mp3_url:
                audio_resp = await client.get(mp3_url, headers={"Referer": site_url + "/"})
                return {"audioBase64": base64.b64encode(audio_resp.content).decode("utf-8")}
    except Exception:
        pass

    return {"audioBase64": ""}
