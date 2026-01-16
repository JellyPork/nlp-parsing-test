# Spanish NLP Text Analysis API

A Flask-based REST API that uses spaCy to automatically analyze and extract structured information from unstructured Spanish text. The system intelligently detects the type of text (invoice, resume, academic, or general) and applies specialized parsers to extract domain-specific information.

## Features

- **Automatic Text Type Detection**: Classifies input text into invoice, resume, academic, or general categories
- **Domain-Specific Parsing**:
  - **Invoice Parser**: Extracts client, product/service, amount, currency, payment method (PUE/PPD), and payment terms
  - **Resume Parser**: Extracts name, profession, and skills from CV text
  - **Academic Parser**: Extracts topic, methodology, and research area from academic abstracts
  - **General Parser**: Falls back to named entity extraction for unrecognized text types
- **Spanish Language Support**: Built specifically for Spanish text processing using spaCy's `es_core_news_md` model
- **RESTful API**: Simple JSON-based API for easy integration

## Installation

### Prerequisites

- Python 3.13 or higher
- pip package manager

### Setup

1. **Clone or navigate to the project directory**:
   ```bash
   cd proto_nlp_json_parsing
   ```

2. **Create and activate a virtual environment**:
   ```bash
   # On Windows
   python -m venv venv
   venv\Scripts\activate

   # On Linux/Mac
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Download the Spanish spaCy model**:
   ```bash
   python -m spacy download es_core_news_md
   ```

## Usage

### Starting the Server

```bash
python server.py
```

The server will start on `http://localhost:5000` with debug mode enabled.

### API Endpoint

**POST** `/analyze-text`

Analyzes Spanish text and returns structured information based on the detected text type.

#### Request

```json
{
  "texto": "Your Spanish text here"
}
```

#### Response

```json
{
  "type": "invoice|resume|academic|general",
  "entities": {
    // Structured data specific to the text type
    "estado": "completo|requiere_confirmacion"
  },
  "confidence": 0.9,
  "modelo": "spaCy es_core_news_md"
}
```

### Examples

#### Invoice Analysis

**Request**:
```bash
curl -X POST http://localhost:5000/analyze-text \
  -H "Content-Type: application/json" \
  -d '{
    "texto": "Factura para Empresa ABC por servicios de consultoría. Monto: 15,000 pesos MXN. Pago en una sola exhibición."
  }'
```

**Response**:
```json
{
  "type": "invoice",
  "entities": {
    "cliente": "Empresa ABC",
    "producto_servicio": "servicios de consultoría",
    "monto": "15000",
    "moneda": "MXN",
    "forma_pago": "PUE",
    "condiciones_pago": null,
    "estado": "completo"
  },
  "confidence": 0.9,
  "modelo": "spaCy es_core_news_md"
}
```

#### Resume Analysis

**Request**:
```bash
curl -X POST http://localhost:5000/analyze-text \
  -H "Content-Type: application/json" \
  -d '{
    "texto": "Currículum de María González. Ingeniera en sistemas con 5 años de experiencia en Python, JavaScript y desarrollo web."
  }'
```

**Response**:
```json
{
  "type": "resume",
  "entities": {
    "nombre": "María González",
    "profesion": "Ingeniera en sistemas con 5 años de experiencia en Python, JavaScript y desarrollo web.",
    "habilidades": ["Python", "JavaScript"],
    "estado": "completo"
  },
  "confidence": 0.9,
  "modelo": "spaCy es_core_news_md"
}
```

#### Academic Text Analysis

**Request**:
```bash
curl -X POST http://localhost:5000/analyze-text \
  -H "Content-Type: application/json" \
  -d '{
    "texto": "Estudio sobre la aplicación de modelos predictivos en educación mediante aprendizaje automático."
  }'
```

**Response**:
```json
{
  "type": "academic",
  "entities": {
    "tema": "modelos predictivos",
    "metodologia": "aprendizaje automático",
    "area": "educación",
    "estado": "completo"
  },
  "confidence": 0.9,
  "modelo": "spaCy es_core_news_md"
}
```

## Project Structure

```
proto_nlp_json_parsing/
├── server.py           # Main Flask application with NLP logic
├── test_server.py      # Comprehensive test suite
├── input.json          # Example input for testing
├── requirements.txt    # Python dependencies
├── .gitignore          # Git ignore rules
├── README.md          # This file
├── CLAUDE.md          # Developer guidance for Claude Code
└── venv/              # Virtual environment (not in version control)
```

## Text Type Detection

The system uses keyword-based heuristics to classify text:

| Text Type | Keywords |
|-----------|----------|
| **Invoice** | factura, pago, pesos, mxn, dólares |
| **Resume** | currículum, cv, ingeniero, desarrollador, experiencia en |
| **Academic** | modelo predictivo, estudio, aprendizaje automático, investigación |
| **General** | Fallback for unrecognized patterns |

## Payment Terms Recognition (Invoices)

The invoice parser recognizes Mexican fiscal payment methods:

- **PUE (Pago en Una Exhibición)**: Single payment
  - Keywords: "pago en una sola exhibición", "contado", "de contado", "pago inmediato"
- **PPD (Pago en Parcialidades o Diferido)**: Installment/deferred payment
  - Keywords: "pago en parcialidades", "pago diferido", "pago a plazos"
  - Also extracts credit terms (e.g., "crédito 30 días" → 30 days)

## Development

### Running Tests

The project includes a comprehensive test suite covering all endpoints and utility functions.

**Run all tests:**
```bash
python -m pytest test_server.py -v
```

**Run specific test class:**
```bash
python -m pytest test_server.py::TestAnalyzeTextEndpoint -v
```

**Run a specific test:**
```bash
python -m pytest test_server.py::TestAnalyzeTextEndpoint::test_invoice_endpoint -v
```

**Test Coverage:**
- Utility functions: `extract_payment_terms()`, `detect_text_type()`
- Parser functions: `parse_invoice()`, `parse_resume()`, `parse_academic()`, `parse_general()`
- API endpoint: `/analyze-text` with various input scenarios
- Edge cases: empty text, missing fields, whitespace-only input
- 33 tests total, covering all major functionality

### Adding a New Text Type

1. Add keyword patterns to `detect_text_type()` function in `server.py`
2. Create a new parser function (e.g., `parse_contract()`)
3. Add the parser to the `parsers` dictionary in the `/analyze-text` endpoint
4. Update routing logic if needed

## Dependencies

- **Flask 3.1.2**: Web framework for REST API
- **spaCy >=3.7.0**: NLP library for text processing
- **es_core_news_md**: Spanish language model (must be downloaded separately)

## License

This project is provided as-is for educational and commercial purposes.

## Notes

- The system is optimized for Spanish text processing
- Confidence score is currently fixed at 0.9
- The `estado` field indicates whether the extraction is "completo" (complete) or "requiere_confirmacion" (requires confirmation) based on whether critical fields were successfully extracted
