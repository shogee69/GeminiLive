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

    host = ".".join(["ttsmp3", "com"])
    api_url = f"https://{host}/makemp3_new.php"

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                api_url,
                data={"msg": text[:450], "lang": "Maxim", "source": "ttsmp3"},
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
            res_json = resp.json()
            mp3_url = res_json.get("URL")
            if not mp3_url:
                return {"audioBase64": "", "debug": str(res_json)[:100]}

            audio_resp = await client.get(mp3_url)
            b64 = base64.b64encode(audio_resp.content).decode("utf-8")
            return {"audioBase64": b64}
    except Exception as e:
        return {"audioBase64": "", "debug": str(e)}
