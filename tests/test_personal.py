import spacy

from src.resume_parser.fields.personal import PersonalExtractor


def test_extract_indian_phone_and_email():
    nlp = spacy.blank("en")
    text = "Ananya Rao\n+91 9400738640\nananya.rao@example.com"
    result = PersonalExtractor().extract(text, nlp.make_doc(text))
    assert result.name == "Ananya Rao"
    assert result.email == "ananya.rao@example.com"
    assert result.phone == ["+91 94007 38640"]


def test_extract_present_address():
    text = (
        "Vilas S Khole\n"
        "Present Address: 401- Tamkeen Towers, Al Khan Street, Sharjah (UAE)\n"
        "Permanent Address: G-401, Kubhera Vistas, Coimbatore 641035 [IN]\n"
        "vskhole@yahoo.com"
    )
    result = PersonalExtractor().extract(text, spacy.blank("en").make_doc(text))
    assert result.address == "401- Tamkeen Towers, Al Khan Street, Sharjah (UAE)"


def test_extract_unlabeled_location_address():
    text = "Janak Ramesh\njanakramesh2003@gmail.com\nVadakara, Kozhikode"
    result = PersonalExtractor().extract(text, spacy.blank("en").make_doc(text))
    assert result.address == "Vadakara, Kozhikode"
