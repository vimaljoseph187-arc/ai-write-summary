from flask import Flask, request, jsonify, render_template
from google import genai
import os
import json

app = Flask(__name__)

# Get free key at: https://aistudio.google.com/app/apikey
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "your_api_key")
client = genai.Client(api_key=GEMINI_API_KEY)
MODEL = "gemini-2.5-flash-lite"   # free-tier model with new SDK


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/generate-from-title", methods=["POST"])
def generate_from_title():
    data = request.get_json()
    title = data.get("title", "").strip()
    field_names = data.get("field_names", [])

    if not title:
        return jsonify({"error": "Title is required"}), 400
    if not field_names:
        return jsonify({"error": "No field names provided"}), 400

    fields_list = "\n".join([f"- {f}" for f in field_names])

    prompt = f"""You are an expert academic and professional writer.

Given the document title: "{title}"

Generate realistic and detailed content for each of the following document fields.
Return ONLY a valid JSON object where each key is the exact field name and the value is the written content for that field.
Do not include any explanation, preamble, or markdown backticks. Just the raw JSON.

Fields to fill:
{fields_list}

Rules:
- Each field value should be 2-5 sentences, well-written and relevant to the title.
- The content should be coherent across all fields — they should feel like parts of the same document.
- Return strictly valid JSON only."""

    response = client.models.generate_content(model=MODEL, contents=prompt)
    raw = response.text.strip()

    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    try:
        fields_data = json.loads(raw)
    except json.JSONDecodeError:
        return jsonify({"error": "AI returned invalid JSON. Please try again."}), 500

    return jsonify({"fields": fields_data})


@app.route("/generate-summary", methods=["POST"])
def generate_summary():
    data = request.get_json()
    title = data.get("title", "").strip()
    fields = data.get("fields", {})

    if not fields:
        return jsonify({"error": "No fields provided"}), 400

    field_lines = "\n".join(
        [f"**{name.strip()}**: {value.strip()}" for name, value in fields.items() if value.strip()]
    )

    if not field_lines:
        return jsonify({"error": "All fields are empty"}), 400

    title_line = f'Document Title: "{title}"\n\n' if title else ""

    prompt = f"""You are an expert academic and professional writer.
Based on the following document fields, write a single coherent, well-structured summary paragraph.

{title_line}Document Fields:
{field_lines}

Write a concise but comprehensive summary (150-250 words) that captures the essence of all fields naturally and professionally.
Start directly with the summary — no preamble."""

    response = client.models.generate_content(model=MODEL, contents=prompt)
    return jsonify({"summary": response.text.strip()})


if __name__ == "__main__":
    app.run(debug=True, port=5000)