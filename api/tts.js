const { MsEdgeTTS, OUTPUT_FORMAT } = require("msedge-tts");

module.exports = async (req, res) => {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Methods", "POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type");

  if (req.method === "OPTIONS") return res.status(200).end();

  try {
    const { text, voice } = req.body || {};
    if (!text) return res.status(200).json({ audioBase64: "" });

    const tts = new MsEdgeTTS();
    await tts.setMetadata(
      voice || "ru-RU-DmitryNeural",
      OUTPUT_FORMAT.AUDIO_24KHZ_48KBITRATE_MONO_MP3
    );

    const { audioStream } = tts.toStream(text);
    const chunks = [];
    for await (const chunk of audioStream) {
      chunks.push(chunk);
    }

    const buffer = Buffer.concat(chunks);
    return res.status(200).json({ audioBase64: buffer.toString("base64") });
  } catch (err) {
    return res.status(500).json({ error: err.message, audioBase64: "" });
  }
};
