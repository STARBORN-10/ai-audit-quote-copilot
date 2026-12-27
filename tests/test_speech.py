"""Spoken words: the spellings below are what Chrome's Hindi and English speech recognition writes."""
from pathlib import Path

import pytest

from copilot.brief import FIXES, GOALS, SIZES
from copilot.pipeline import run
from copilot.speech import REPAIRS, TICKS, answers, roman, tidy

SHOP = "मुझे अपनी साड़ी की दुकान के लिए ऑनलाइन स्टोर चाहिए व्हाट्सएप बटन भी चाहिए बजट तीस हज़ार रुपए है"


def test_hindi_speech_becomes_hinglish_or_stays_hindi():
    assert tidy(SHOP) == "Mujhe apni saree ki dukaan ke liye online store chahiye. WhatsApp button bhi chahiye. Budget 30000 rupees hai."
    assert tidy(SHOP, "hindi").startswith("मुझे अपनी साड़ी की दुकान के लिए ऑनलाइन स्टोर चाहिए। WhatsApp button भी चाहिए।")
    assert roman("दुकानदार नमकीन") == "dukaandaar namkeen"


@pytest.mark.parametrize("language", ["hinglish", "hindi"])
def test_spoken_request_fills_the_form_and_the_price(language):
    text = tidy(SHOP, language)
    got = answers(text)
    assert got["kind"] == "Fashion and jewellery" and got["goals"] == ["Sell products online", "WhatsApp button"] and got["budget"] == 30000
    assert run(text, use_ai=False).quote.total_label == "₹24,999"


@pytest.mark.parametrize("language", ["hinglish", "hindi"])
def test_refusing_one_thing_does_not_cancel_the_rest(language):
    text = tidy("मुझे अपने सैलून की वेबसाइट चाहिए ऑनलाइन पेमेंट नहीं चाहिए व्हाट्सएप बटन चाहिए डेढ़ लाख तक खर्च कर सकते हैं", language)
    assert answers(text)["goals"] == ["WhatsApp button"] and answers(text)["budget"] == 150000


def test_english_speech_without_full_stops():
    text = tidy("I need a website for my bakery with online payment I don't want a blog I have 40 products and my budget is 25000", "english")
    got = answers(text)
    assert "I don't want a blog. I have 40 products" in text
    assert got["goals"] == ["Sell products online", "Take payments"] and got["products"] == 40 and got["budget"] == 25000


def test_complaints_about_an_old_website():
    got = answers(tidy("हमारी वेबसाइट पुरानी है और मोबाइल पर बहुत स्लो चलती है बुकिंग भी चाहिए", "hindi"))
    assert got["fixes"] == ["Look modern", "Work better on phones", "Load faster", "Take bookings"]


def test_nothing_is_guessed_and_labels_exist():
    assert not any(answers(tidy("नमस्ते")).values()) and tidy("  ") == ""
    assert set(TICKS.values()) <= set(GOALS) and set(REPAIRS) == set(FIXES)
    assert all(answers(f"I need {n} pages")["size"] in (*SIZES, None) for n in (2, 5, 12, 20))


def test_voice_keeps_what_the_visitor_already_chose(monkeypatch):
    import ui.voice as voice
    state = {"kind": "Food and bakery", "goals": ["Blog or news"], "words": "Open on Sundays."}
    monkeypatch.setattr(voice.st, "session_state", state)
    voice.fill("new", {"text": SHOP, "lang": "hinglish"}, "words")
    assert state["kind"] == "Food and bakery" and state["goals"] == ["Blog or news", "Sell products online", "WhatsApp button"]
    assert state["words"].startswith("Open on Sundays. Mujhe apni saree") and state["budget"] == 30000
    assert state["heard"]["ticked"] == ["Sell products online", "WhatsApp button", "Budget ₹30,000"]

    voice.undo()
    assert state["words"] == "Open on Sundays." and state["goals"] == ["Blog or news"] and not state["budget"] and state["heard"] is None


@pytest.mark.parametrize("heard, written", [
    ("मेरी बकरी है मुझे वेबसाइट चाहिए", "Meri bakery hai. Mujhe website chahiye."),  # "goat" for "bakery"
    ("मुझे सालों के लिए वेबसाइट चाहिए", "Mujhe salon ke liye website chahiye."),  # "years" for "salon"
    ("मुझे साथ पेज की वेबसाइट चाहिए मार्कशीट बटन के साथ", "Mujhe saat page ki website chahiye. WhatsApp button ke saath."),
    ("मुझे पार्टिकल मोर एनीमेशन चाहिए", "Mujhe particle morph animation chahiye."),
    ("मेरे पास बकरियां हैं", "Mere paas bakriyaan hain."),
])
def test_words_that_speech_recognition_mixes_up(heard, written):
    assert tidy(heard) == written


def test_english_mishearings():
    text = tidy("I want to sell jewellery online I don't want a block but it is 30000", "english")
    assert text == "I want to sell jewellery online. I don't want a blog. Budget is 30000." and answers(text)["budget"] == 30000


def test_a_list_of_things_not_wanted():
    text = tidy("I need a website for my clinic patients should book appointments no blog no online payment", "english")
    assert text.endswith("appointments. No blog. No online payment.") and answers(text)["goals"] == ["Take bookings"]
    assert tidy("मुझे होटल के लिए वेबसाइट चाहिए जिसमें बुकिंग हो सके बजट ₹10000", "hindi").endswith("जिसमें booking हो सके। बजट ₹10000।")


def test_small_talk_fills_in_nothing():
    assert not any(answers(tidy("आज मौसम बहुत अच्छा है")).values())


def test_microphone_code_loads_nothing_from_outside():
    assert "http" not in (Path(__file__).parent.parent / "ui" / "voice.js").read_text(encoding="utf-8")


def test_typed_words_fill_the_form_and_stay_as_written(monkeypatch):
    import ui.voice as voice
    state = {}
    monkeypatch.setattr(voice.st, "session_state", state)
    wrote = "I run a bakery in Jaipur. I want to sell cakes online, with a WhatsApp button. My budget is 25,000."
    voice.fill("new", {"text": wrote, "typed": True}, "words")
    assert state["words"] == wrote and state["heard"]["typed"]
    assert state["kind"] == "Food and bakery" and state["budget"] == 25000
    assert {"Sell products online", "WhatsApp button"} <= set(state["goals"])
    voice.undo()
    assert not state["words"] and not state["goals"] and not state["budget"]
    voice.fill("upgrade", {"text": voice.EXAMPLES["upgrade"], "typed": True}, "up_words")
    assert {"Look modern", "Load faster", "Work better on phones", "Take bookings"} <= set(state["fixes"])


def test_typed_words_are_not_corrected_like_speech(monkeypatch):
    import ui.voice as voice
    state = {}
    monkeypatch.setattr(voice.st, "session_state", state)
    voice.fill("new", {"text": "We need a block of flats page", "typed": True}, "words")
    assert state["words"] == "We need a block of flats page"
