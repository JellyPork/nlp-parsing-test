import pytest
import json
from server import (
    app,
    extract_payment_terms,
    detect_text_type,
    parse_invoice,
    parse_resume,
    parse_academic,
    parse_general,
    nlp
)


# ==============================
# Fixtures
# ==============================

@pytest.fixture
def client():
    """Create a test client for the Flask app."""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


# ==============================
# Utility Function Tests
# ==============================

class TestExtractPaymentTerms:
    """Tests for extract_payment_terms function."""

    def test_pue_single_payment(self):
        """Test detection of PUE (single payment) terms."""
        text = "Pago en una sola exhibición"
        method, conditions = extract_payment_terms(text)
        assert method == "PUE"
        assert conditions is None

    def test_pue_cash_payment(self):
        """Test detection of cash payment (contado)."""
        text = "Pago de contado"
        method, conditions = extract_payment_terms(text)
        assert method == "PUE"
        assert conditions is None

    def test_ppd_installments(self):
        """Test detection of PPD (installment payment) terms."""
        text = "Pago en parcialidades"
        method, conditions = extract_payment_terms(text)
        assert method == "PPD"
        assert conditions is None

    def test_credit_with_days(self):
        """Test detection of credit terms with days."""
        text = "Crédito a 30 días"
        method, conditions = extract_payment_terms(text)
        assert method == "PPD"
        assert conditions == 30

    def test_credit_with_days_alternative_spelling(self):
        """Test detection with alternative spelling (días)."""
        text = "A plazo de 45 días"
        method, conditions = extract_payment_terms(text)
        assert method == "PPD"
        assert conditions == 45

    def test_no_payment_terms(self):
        """Test text with no payment terms."""
        text = "Este es un texto sin términos de pago"
        method, conditions = extract_payment_terms(text)
        assert method is None
        assert conditions is None


class TestDetectTextType:
    """Tests for detect_text_type function."""

    def test_detect_invoice(self):
        """Test invoice text detection."""
        text = "Factura para cliente por 1000 pesos"
        assert detect_text_type(text) == "invoice"

    def test_detect_invoice_with_payment(self):
        """Test invoice detection with payment terms."""
        text = "Pago de 500 MXN"
        assert detect_text_type(text) == "invoice"

    def test_detect_resume(self):
        """Test resume/CV text detection."""
        text = "Currículum de ingeniero en sistemas"
        assert detect_text_type(text) == "resume"

    def test_detect_resume_developer(self):
        """Test resume detection with developer keyword."""
        text = "Desarrollador con experiencia en Python"
        assert detect_text_type(text) == "resume"

    def test_detect_academic(self):
        """Test academic text detection."""
        text = "Estudio sobre modelo predictivo en educación"
        assert detect_text_type(text) == "academic"

    def test_detect_academic_research(self):
        """Test academic detection with research keyword."""
        text = "Investigación sobre aprendizaje automático"
        assert detect_text_type(text) == "academic"

    def test_detect_general(self):
        """Test general text detection (fallback)."""
        text = "Este es un texto genérico sin palabras clave específicas"
        assert detect_text_type(text) == "general"


# ==============================
# Parser Function Tests
# ==============================

class TestParseInvoice:
    """Tests for parse_invoice function."""

    def test_complete_invoice(self):
        """Test parsing a complete invoice with all fields."""
        text = "Factura para Empresa XYZ por servicios de consultoría. Monto: 15000 pesos MXN. Pago en una sola exhibición."
        doc = nlp(text)
        result = parse_invoice(doc, text)

        assert result["monto"] == "15000"
        assert result["moneda"] == "MXN"
        assert result["forma_pago"] == "PUE"
        assert result["estado"] == "completo"

    def test_invoice_with_usd(self):
        """Test invoice with USD currency."""
        text = "Factura para Cliente ABC por 500 dólares USD"
        doc = nlp(text)
        result = parse_invoice(doc, text)

        assert result["monto"] == "500"
        assert result["moneda"] == "USD"

    def test_invoice_with_credit_terms(self):
        """Test invoice with credit payment terms."""
        text = "Factura por 2000 pesos, crédito a 30 días"
        doc = nlp(text)
        result = parse_invoice(doc, text)

        assert result["forma_pago"] == "PPD"
        assert result["condiciones_pago"] == 30

    def test_invoice_incomplete(self):
        """Test invoice with missing critical fields."""
        text = "Servicios de consultoría"
        doc = nlp(text)
        result = parse_invoice(doc, text)

        assert result["estado"] == "requiere_confirmacion"


class TestParseResume:
    """Tests for parse_resume function."""

    def test_resume_with_name(self):
        """Test resume parsing with person name."""
        text = "Currículum de Juan Pérez, ingeniero en sistemas"
        doc = nlp(text)
        result = parse_resume(doc)

        assert result["nombre"] is not None
        assert result["estado"] == "completo"

    def test_resume_with_profession(self):
        """Test resume with profession detection."""
        text = "Desarrollador web con experiencia en Python"
        doc = nlp(text)
        result = parse_resume(doc)

        assert result["profesion"] is not None

    def test_resume_incomplete(self):
        """Test resume without name."""
        text = "Experiencia en programación y desarrollo"
        doc = nlp(text)
        result = parse_resume(doc)

        assert result["estado"] == "requiere_confirmacion"


class TestParseAcademic:
    """Tests for parse_academic function."""

    def test_academic_with_topic(self):
        """Test academic text with topic detection."""
        text = "Estudio sobre modelo predictivo en educación"
        doc = nlp(text)
        result = parse_academic(doc)

        assert result["tema"] is not None
        assert result["estado"] == "completo"

    def test_academic_with_methodology(self):
        """Test academic text with methodology."""
        text = "Investigación utilizando aprendizaje automático"
        doc = nlp(text)
        result = parse_academic(doc)

        assert result["metodologia"] == "aprendizaje automático"

    def test_academic_incomplete(self):
        """Test academic text without clear topic."""
        text = "Una investigación sobre varios temas"
        doc = nlp(text)
        result = parse_academic(doc)

        assert result["estado"] == "requiere_confirmacion"


class TestParseGeneral:
    """Tests for parse_general function."""

    def test_general_with_entities(self):
        """Test general parser with named entities."""
        text = "Juan trabaja en Microsoft en Madrid"
        doc = nlp(text)
        result = parse_general(doc)

        assert "entities" in result
        assert result["estado"] == "detectado"
        assert isinstance(result["entities"], list)


# ==============================
# API Endpoint Tests
# ==============================

class TestAnalyzeTextEndpoint:
    """Tests for /analyze-text API endpoint."""

    def test_invoice_endpoint(self, client):
        """Test endpoint with invoice text."""
        response = client.post(
            '/analyze-text',
            data=json.dumps({
                'texto': 'Factura para Empresa ABC por 5000 pesos MXN, pago de contado'
            }),
            content_type='application/json'
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['type'] == 'invoice'
        assert 'entities' in data
        assert data['confidence'] == 0.9
        assert data['modelo'] == 'spaCy es_core_news_md'

    def test_resume_endpoint(self, client):
        """Test endpoint with resume text."""
        response = client.post(
            '/analyze-text',
            data=json.dumps({
                'texto': 'Currículum de María González, ingeniera de software'
            }),
            content_type='application/json'
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['type'] == 'resume'
        assert 'entities' in data

    def test_academic_endpoint(self, client):
        """Test endpoint with academic text."""
        response = client.post(
            '/analyze-text',
            data=json.dumps({
                'texto': 'Estudio sobre modelo predictivo utilizando aprendizaje automático'
            }),
            content_type='application/json'
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['type'] == 'academic'
        assert 'entities' in data

    def test_general_endpoint(self, client):
        """Test endpoint with general text."""
        response = client.post(
            '/analyze-text',
            data=json.dumps({
                'texto': 'Este es un texto general sin categoría específica'
            }),
            content_type='application/json'
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['type'] == 'general'
        assert 'entities' in data

    def test_empty_text(self, client):
        """Test endpoint with empty text."""
        response = client.post(
            '/analyze-text',
            data=json.dumps({'texto': ''}),
            content_type='application/json'
        )

        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data

    def test_missing_text_field(self, client):
        """Test endpoint with missing 'texto' field."""
        response = client.post(
            '/analyze-text',
            data=json.dumps({}),
            content_type='application/json'
        )

        assert response.status_code == 400

    def test_whitespace_only_text(self, client):
        """Test endpoint with whitespace-only text."""
        response = client.post(
            '/analyze-text',
            data=json.dumps({'texto': '   '}),
            content_type='application/json'
        )

        assert response.status_code == 400

    def test_complex_invoice(self, client):
        """Test endpoint with complex invoice containing multiple fields."""
        response = client.post(
            '/analyze-text',
            data=json.dumps({
                'texto': 'Factura para Tecnología Avanzada S.A. de C.V. por desarrollo de software personalizado. Monto total: 25,500.00 pesos mexicanos. Condiciones: crédito a 45 días.'
            }),
            content_type='application/json'
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['type'] == 'invoice'
        entities = data['entities']
        assert entities['forma_pago'] == 'PPD'
        assert entities['condiciones_pago'] == 45
        assert entities['moneda'] == 'MXN'

    def test_mixed_currency_text(self, client):
        """Test invoice with multiple currency mentions."""
        response = client.post(
            '/analyze-text',
            data=json.dumps({
                'texto': 'Factura por 100 dólares USD'
            }),
            content_type='application/json'
        )

        assert response.status_code == 200
        data = json.loads(response.data)
        entities = data['entities']
        assert entities['moneda'] == 'USD'
        assert entities['monto'] == '100'
