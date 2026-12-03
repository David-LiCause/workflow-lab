import pytest
from pydantic import ValidationError

from healthtech_market_landscape_boston.discovery.vc_firms import VCFirm, load_vc_firms
from workflow_lab.components.web_scraper import Action

FIRM = "- {firm_name: A, urls: ['https://a.com/portfolio'], focus: health_only}\n"


def test_committed_list_is_valid():
    firms = load_vc_firms()  # validates every entry and checks for duplicates
    names = {f.firm_name for f in firms}
    assert {"General Catalyst", "Y Combinator", "CVS Health Ventures", "Khosla Ventures"} <= names
    assert len({f.node for f in firms}) == len(firms)


def test_firm_names_node_source_and_actions():
    firm = VCFirm.model_validate(
        {
            "firm_name": "F-Prime Capital",
            "urls": ["https://f.com/a", "https://f.com/b"],
            "focus": "multi_sector",
            "actions": [
                {"kind": "click_until_gone", "text": "Load more", "max_iterations": 40},
                {"kind": "scroll_until_stable"},
            ],
        }
    )
    assert (firm.slug, firm.node, firm.source_id) == (
        "f_prime_capital",
        "scrape_vc_f_prime_capital",
        "vc_f_prime_capital",
    )
    assert firm.scraper_actions == (
        Action("click_until_gone", text="Load more", max_iterations=40),
        Action("scroll_until_stable"),
    )


@pytest.mark.parametrize(
    "extra",
    [
        "- {firm_name: A, urls: ['https://b.com/portfolio'], focus: health_only}\n",
        "- {firm_name: B, urls: ['https://A.com/portfolio'], focus: health_only}\n",
        "- {firm_name: 'a!', urls: ['https://b.com/portfolio'], focus: health_only}\n",
    ],
    ids=["duplicate firm", "duplicate url", "duplicate slug"],
)
def test_duplicates_are_rejected(tmp_path, extra):
    path = tmp_path / "firms.yaml"
    path.write_text(FIRM + extra)
    with pytest.raises(ValueError, match="duplicate"):
        load_vc_firms(path)


@pytest.mark.parametrize(
    "entry",
    [
        "{firm_name: A, urls: ['http://a.com/portfolio'], focus: health_only}",  # not https
        "{firm_name: A, urls: [], focus: health_only}",  # no URLs
        "{firm_name: A, urls: ['https://a.com/p'], focus: biotech}",  # unknown focus
        "{firm_name: '', urls: ['https://a.com/p'], focus: health_only}",  # no name
        "{firm_name: A, urls: ['https://a.com/p'], focus: health_only,"
        " actions: [{kind: click_until_gone}]}",  # nothing to click
        "{firm_name: A, urls: ['https://a.com/p'], focus: health_only,"
        " actions: [{kind: hover}]}",  # unknown action
    ],
)
def test_invalid_entries_are_rejected(tmp_path, entry):
    path = tmp_path / "firms.yaml"
    path.write_text(f"- {entry}\n")
    with pytest.raises(ValidationError):
        load_vc_firms(path)
