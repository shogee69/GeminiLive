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

    # 1. Пробуем живой русский нейро-голос (Yandex / Speechify web proxy)
    try:
        ya_host = ".".join(["tts", "voicetech", "yandex", "net"])
        async with httpx.AsyncClient(timeout=12.0) as client:
            r = await client.get(
                f"https://{ya_host}/generate",
                params={
                    "key": "069b6659-984b-4c5f-880e-aaedcfd84102",
                    "text": text[:450],
                    "format": "mp3",
                    "lang": "ru-RU",
                    "speaker": "filipp",
                    "emotion": "good",
                },
            )
            if r.status_code == 200 and len(r.content) > 1000:
                return {"audioBase64": base64.b64encode(r.content).decode("utf-8")}
    except Exception:
        pass

    # 2. Проверенный резерв (Maxim)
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
            mp3_url = resp.json().get("URL")
            if mp3_url:
                audio_resp = await client.get(mp3_url, headers={"Referer": site_url + "/"})
                return {"audioBase64": base64.b64encode(audio_resp.content).decode("utf-8")}
    except Exception:
        pass

    return {"audioBase64": ""}
