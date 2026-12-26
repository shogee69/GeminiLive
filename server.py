import base64
import json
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

    # 1. Вызываем живой нейросетевой Silero v4 (голос eugene — живой баритон, или aidar — молодой)
    space_host = "-".join(["snakers4", "silero", "tts"]) + ".hf.space"
    base_url = f"https://{space_host}/gradio_api/call/predict"
    payload = {
        "data": [text[:450], "ru", "v4_ru", "eugene", 48000]
    }

    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            # Шаг 1: ставим задачу в очередь и получаем event_id
            call_resp = await client.post(base_url, json=payload)
            event_id = call_resp.json().get("event_id")
            if event_id:
                # Шаг 2: забираем готовый аудиофайл по event_id
                sse_resp = await client.get(f"{base_url}/{event_id}")
                for line in sse_resp.text.splitlines():
                    if line.startswith("data: "):
                        parsed = json.loads(line[6:])
                        if isinstance(parsed, list) and len(parsed) > 0:
                            item = parsed[0]
                            audio_url = item.get("url") if isinstance(item, dict) else None
                            if audio_url:
                                wav_resp = await client.get(audio_url)
                                if len(wav_resp.content) > 500:
                                    return {"audioBase64": base64.b64encode(wav_resp.content).decode("utf-8")}
    except Exception:
        pass

    # 2. Резерв Maxim (если Silero временно перегружен)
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
