import os
import json
import base64
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)  # Permite llamadas desde GitHub Pages

CLAUDE_API_KEY = os.environ.get("CLAUDE_API_KEY")
CLAUDE_MODEL   = "claude-haiku-4-5-20251001"

@app.route("/", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "Medicon Proxy"})

@app.route("/analyze", methods=["POST"])
def analyze():
    try:
        data = request.get_json()
        image_b64  = data.get("imageBase64")
        image_mime = data.get("imageMime", "image/jpeg")

        if not image_b64:
            return jsonify({"error": "imageBase64 requerido"}), 400
        if not CLAUDE_API_KEY:
            return jsonify({"error": "API key no configurada en el servidor"}), 500

        payload = {
            "model": CLAUDE_MODEL,
            "max_tokens": 800,
            "messages": [{
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": image_mime,
                            "data": image_b64
                        }
                    },
                    {
                        "type": "text",
                        "text": 'Extrae la información de esta tarjeta de presentación. La tarjeta puede estar rotada — analiza el texto en cualquier orientación. Responde ÚNICAMENTE con JSON válido sin backticks ni texto extra. Reglas críticas: 1) Para el NOMBRE: lee cada letra con máximo cuidado, los apellidos suelen ser palabras completas en español o inglés — no inventes letras. 2) Para el EMAIL: transcribe exactamente tal como aparece incluyendo puntos, guiones y el dominio completo después del @. Verifica que el símbolo @ esté presente. 3) Transcribe teléfonos exactamente como aparecen incluyendo código de país y espacios. 4) Si hay múltiples valores sepáralos con coma. 5) Para institucion incluye hospital, universidad, clínica o empresa. 6) Las tarjetas pueden estar en cualquier idioma. Claves requeridas (usa "" si no encuentras): nombre, cargo, especialidad, institucion, telefono, celular, email, web, direccion, redes'
                    }
                ]
            }]
        }

        resp = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": CLAUDE_API_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json"
            },
            json=payload,
            timeout=25
        )

        result = resp.json()
        if "error" in result:
            return jsonify({"error": result["error"]["message"]}), 400

        raw = "".join(b["text"] for b in result.get("content", []) if b["type"] == "text")
        clean = raw.replace("```json", "").replace("```", "").strip()
        parsed = json.loads(clean)
        return jsonify({"success": True, "data": parsed})

    except json.JSONDecodeError as e:
        return jsonify({"error": "No se pudo parsear respuesta de Claude: " + str(e)}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
