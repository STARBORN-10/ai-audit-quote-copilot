"""The homepage sketch and the simple questions behind it."""
import json
import re
from pathlib import Path

import pytest

from copilot.brief import FIXES, GOALS, new_website, upgrade
from copilot.concept import FEELS, KINDS, Brief, contrast, homepage, kind_of, look_for
from copilot.extract import extract_with_rules
from copilot.pipeline import run
from copilot.pricing import not_in_price, rebuild_quote
from ui import parts

STYLE = {"host": "example.in", "background": "#ffffff", "accents": ["#8f2c4c", "#d98a5b"], "serif": True, "radius": 0}


def test_client_text_is_escaped():
    page = homepage(Brief("<script>alert(1)</script>", "food"), "t")
    assert "<script" not in page


def test_no_inline_svg_because_streamlit_removes_it():
    for kind in KINDS:
        page = homepage(Brief("Shop", kind, frozenset({"online_store", "booking", "whatsapp_chat"})), "t")
        assert "<svg" not in page and page.count("data:image/svg+xml;base64,") >= 4


@pytest.mark.parametrize("feel", [None, *FEELS])
@pytest.mark.parametrize("style", [None, STYLE, {**STYLE, "background": "#101010", "accents": ["#ffff00"]}, {**STYLE, "accents": []}])
def test_text_is_readable_in_every_look(feel, style):
    for kind in KINDS:
        look = look_for(Brief("Shop", kind, feel=feel, style=style))
        assert contrast(look.ink, look.bg) >= 4.5, (kind, feel)


@pytest.mark.parametrize("text, kind", [("saree shop in Jaipur", "fashion"), ("I run a bakery", "food"), ("dental clinic", "health"), ("beauty parlour", "beauty"), ("coaching classes", "education")])
def test_business_type_is_understood(text, kind):
    assert kind_of(text) == kind


def test_every_goal_and_fix_is_understood():
    for goal in GOALS:
        assert extract_with_rules(new_website("Asha", "shop", [goal], None, None, None, None, "")).features, goal
    for fix in FIXES:
        assert extract_with_rules(upgrade([fix], None, None, "")).features, fix


def test_new_site_price_follows_the_size_of_the_old_one():
    req = extract_with_rules("Please redesign our website")
    assert rebuild_quote(req, {"pages": 2}).package == "launch"
    assert rebuild_quote(req, {"pages": 6}).package == "business"
    assert rebuild_quote(req, {"pages": 1, "has": {"online_store": True}}).package == "ecommerce"
    big = rebuild_quote(req, {"pages": 40})
    assert big.package == "pro" and any("40 pages" in line for line in big.needs_review)
    assert req.wants("redesign")  # the original request is not changed


def test_borrowed_colours_ignore_anything_that_is_not_a_colour():
    assert "url(" not in parts.swatches({"host": "x.in", "background": "#ffffff", "accents": ["red;background:url(x)", "#112233"]})
    assert re.search("our own", parts.swatches({"host": "x.in", "accents": []}))


def test_portfolio_is_not_mistaken_for_a_clinic():
    assert kind_of("Soham | AI & ML Engineer. LLM pipelines, clinical OCR and SQL analytics projects") == "portfolio"


def test_requested_3d_animation_is_priced_flagged_and_shown():
    """A real request that the app first answered with a price that left the animation out."""
    page = json.loads((Path(__file__).resolve().parent.parent / "samples" / "cynbit.json").read_text(encoding="utf-8"))
    words = "mujhe iss websire me 3D animation Chahiye , hero page pe ek moving animation chahiye jo ki responsive ho"
    result = run(upgrade(["Look modern"], None, "Within a month", words), page, use_ai=False)
    assert result.requirements.quote_for("animations") == "3D animation"
    assert not_in_price(result.requirements, result.quote) == ["animations"]
    assert result.advice == "pro" and not not_in_price(result.requirements, result.rebuild)
    row = result.coverage(result.rebuild)[0]
    assert (row.asked, row.verdict) == ("3D animation", "agree") and row.facts
    assert result.healthy and result.new_look  # a good website still gets the new look its owner asked for
    assert 'class="turn"' in homepage(result.brief, "t")
    assert any("moving homepage" in step for step in result.draft_for(result.rebuild).plan)


def test_no_movement_unless_asked():
    assert 'class="turn"' not in homepage(Brief("Shop", "fashion"), "t")
