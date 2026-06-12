"""Tests for the address validation helper (default: RuleBasedStrategy)."""

from app.services.address_validation import validate_address_format


# ── Valid addresses ─────────────────────────────────────────────────────────

def test_valid_us_address():
    result = validate_address_format({"line1": "742 Evergreen Terrace, Springfield, IL 62704, USA"})
    assert result.is_valid is True
    assert result.extracted_entities["street"] == "742 Evergreen Terrace"
    assert result.extracted_entities["city"] == "Springfield"
    assert result.extracted_entities["state"] == "IL"
    assert result.extracted_entities["postal_code"] == "62704"
    assert result.extracted_entities["country"] == "USA"
    assert result.issues == []


def test_valid_us_address_zip_plus_4():
    result = validate_address_format({"line1": "1600 Amphitheatre Parkway, Mountain View, CA 94043-1351, United States"})
    assert result.is_valid is True
    assert result.extracted_entities["postal_code"] == "94043-1351"


# ── Missing components ──────────────────────────────────────────────────────

def test_missing_street():
    result = validate_address_format({"line1": "IL 62704, USA"})
    assert result.is_valid is False
    assert "missing_street" in result.issues
    assert "Street is missing from the address." in result.explanation


def test_missing_city():
    result = validate_address_format({"line1": "742 Evergreen Terrace, IL 62704, USA"})
    assert result.is_valid is False
    assert "missing_city" in result.issues


def test_uk_address_valid_without_state():
    result = validate_address_format({"line1": "221B Baker Street, London, NW1 6XE, UK"})
    assert result.is_valid is True
    assert result.extracted_entities["street"] == "221B Baker Street"
    assert result.extracted_entities["city"] == "London"
    assert result.extracted_entities["postal_code"] == "NW1 6XE"
    assert result.extracted_entities["country"] == "UK"


def test_canadian_address_valid():
    result = validate_address_format({"line1": "123 Maple Street, Toronto, ON M5A 1A1, Canada"})
    assert result.is_valid is True
    assert result.extracted_entities["city"] == "Toronto"
    assert result.extracted_entities["postal_code"] == "M5A 1A1"
    assert result.extracted_entities["state"] == "ON"


def test_missing_postal_code():
    result = validate_address_format({"line1": "742 Evergreen Terrace, Springfield, IL, USA"})
    assert result.is_valid is False
    assert "missing_postal_code" in result.issues


def test_missing_country():
    result = validate_address_format({"line1": "742 Evergreen Terrace, Springfield, IL 62704"})
    assert result.is_valid is False
    assert "missing_country" in result.issues


def test_multiple_missing_components():
    result = validate_address_format({"line1": "742 Evergreen Terrace"})
    assert result.is_valid is False
    assert len(result.issues) >= 3
    assert all(i.startswith("missing_") for i in result.issues)
    assert len(result.issues) == len(result.explanation)


# ── Edge cases ──────────────────────────────────────────────────────────────

def test_empty_address():
    result = validate_address_format({"line1": ""})
    assert result.is_valid is False
    assert "no_address_provided" in result.issues


def test_missing_line1_key():
    result = validate_address_format({})
    assert result.is_valid is False
    assert "no_address_provided" in result.issues


def test_none_address():
    result = validate_address_format({"line1": None})
    assert result.is_valid is False
    assert "no_address_provided" in result.issues
