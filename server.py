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

    space_host = "-".join(["snakers4", "silero", "tts"]) + ".hf.space"
    base_url = f"https://{space_host}/gradio_api/call/predict"
    payload = {
        "data": [text[:450], "ru", "v4_ru", "eugene", 48000]
    }

    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            call_resp = await client.post(base_url, json=payload)
            raw_call = call_resp.text
            if call_resp.status_code != 200:
                return {"audioBase64": "", "debug": f"call_{call_resp.status_code}: {raw_call[:80]}"}
            event_id = json.loads(raw_call).get("event_id")
            sse_resp = await client.get(f"{base_url}/{event_id}")
            return {"audioBase64": "", "debug": sse_resp.text[:140]}
    except Exception as e:
        return {"audioBase64": "", "debug": str(e)}
