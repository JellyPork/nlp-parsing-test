from flask import Flask, request, jsonify
import spacy
import re

# Load Spanish spaCy model
nlp = spacy.load("es_core_news_md")

# --- Pattern dictionaries ---
PAYMENT_PATTERNS = {
    "PUE": ["pago en una sola exhibición", "contado", "de contado", "pago inmediato"],
    "PPD": ["pago en parcialidades", "pago diferido", "pago a plazos"],
}

# Initialize Flask app
app = Flask(__name__)

# ==============================
# 🔹 Shared Utility Functions
# ==============================
def extract_payment_terms(text):
    """Detect payment method (PUE/PPD) and credit terms in days."""
    payment_method = None
    payment_conditions = None
    lower = text.lower()

    for method, keywords in PAYMENT_PATTERNS.items():
        if any(keyword in lower for keyword in keywords):
            payment_method = method
            break

    match = re.search(r"(cr[eé]dito|a plazo)[^\d]*(\d+)\s*d[ií]as", lower)
    if match:
        payment_conditions = int(match.group(2))
        payment_method = payment_method or "PPD"

    return payment_method, payment_conditions


# ==============================
# 🔹 Specialized Parsers
# ==============================

def parse_invoice(doc, text):
    """Extracts structured data from invoice-like text."""
    cliente = None
    producto = None
    monto = None
    moneda = "MXN"

    # Extract client (PERSON or ORG)
    for ent in doc.ents:
        if ent.label_ in {"PER", "ORG"} and not cliente:
            cliente = ent.text

    # Extract amount
    match = re.search(
        r"(\d+(?:[.,]\d{1,2})?)\s*(?:pesos?|mxn|usd|d[oó]lares?|dlls?)?",
        text.lower()
    )
    if match:
        monto_raw = match.group(1)
        monto = monto_raw.replace(",", "").replace(" ", "")
        if re.search(r"usd|d[oó]lar|dlls", text.lower()):
            moneda = "USD"
        elif re.search(r"peso|mxn", text.lower()):
            moneda = "MXN"

    forma_pago, condiciones = extract_payment_terms(text)

    tokens = [t.text for t in doc if not t.ent_type_]
    producto = " ".join(tokens).strip()

    return {
        "cliente": cliente,
        "producto_servicio": producto,
        "monto": monto,
        "moneda": moneda,
        "forma_pago": forma_pago,
        "condiciones_pago": condiciones,
        "estado": "completo" if cliente and monto else "requiere_confirmacion"
    }


def parse_resume(doc):
    """Extracts basic personal and skill information from resume-like text."""
    nombre = None
    profesion = None
    habilidades = []

    for ent in doc.ents:
        if ent.label_ == "PER" and not nombre:
            nombre = ent.text
        elif ent.label_ in {"ORG", "MISC"}:
            habilidades.append(ent.text)

    for token in doc:
        if "ingenier" in token.text.lower() or "desarroll" in token.text.lower():
            profesion = token.sent.text
            break

    return {
        "nombre": nombre,
        "profesion": profesion,
        "habilidades": list(set(habilidades)),
        "estado": "completo" if nombre else "requiere_confirmacion"
    }


def parse_academic(doc):
    """Extracts topic and methodology from academic abstract-like text."""
    tema = None
    metodologia = None
    area = None

    for chunk in doc.noun_chunks:
        if "modelo" in chunk.text.lower():
            tema = chunk.text
            break

    for token in doc:
        if "aprendizaje" in token.text.lower():
            metodologia = "aprendizaje automático"
        if "académic" in token.text.lower():
            area = "educación"

    return {
        "tema": tema,
        "metodologia": metodologia,
        "area": area,
        "estado": "completo" if tema else "requiere_confirmacion"
    }


def parse_general(doc):
    """Fallback parser — returns named entities."""
    return {
        "entities": [{"text": ent.text, "label": ent.label_} for ent in doc.ents],
        "estado": "detectado"
    }


# ==============================
# 🔹 Type Detection + Routing
# ==============================

def detect_text_type(text: str) -> str:
    """Classify text domain based on keywords (simple heuristic)."""
    t = text.lower()
    if any(x in t for x in ["factura", "pago", "pesos", "mxn", "dólares"]):
        return "invoice"
    elif any(x in t for x in ["currículum", "cv", "ingeniero", "desarrollador", "experiencia en"]):
        return "resume"
    elif any(x in t for x in ["modelo predictivo", "estudio", "aprendizaje automático", "investigación"]):
        return "academic"
    else:
        return "general"


# ==============================
# 🔹 Flask Endpoints
# ==============================

@app.route("/analyze-text", methods=["POST"])
def analyze_text():
    """Main NLP endpoint — detects type and routes to appropriate parser."""
    data = request.get_json()
    texto = data.get("texto", "").strip()

    if not texto:
        return jsonify({"error": "Texto vacío o no procesable"}), 400

    doc = nlp(texto)
    text_type = detect_text_type(texto)

    parsers = {
        "invoice": parse_invoice,
        "resume": parse_resume,
        "academic": parse_academic,
        "general": parse_general
    }

    if text_type == "invoice":
        result = parse_invoice(doc, texto)
    else:
        result = parsers[text_type](doc) if text_type in parsers else {}

    response = {
        "type": text_type,
        "entities": result,
        "confidence": 0.9,
        "modelo": "spaCy es_core_news_md"
    }

    return jsonify(response)


# ==============================
# 🔹 Run Server
# ==============================
if __name__ == "__main__":
    app.run(port=5000, debug=True)
