import json

from scopeguard.report import Decision, Report


def test_formats_share_decisions_and_escape_content():
    report = Report([
        Decision("test_<x>", True, ["static dependency"], ["pay", "tax"], ["tax"]),
        Decision("other", False, ["no match"], [], []),
    ])
    assert report.render("terminal") == (
        "1/2 selected, 1 skipped\n"
        "SELECT  test_<x>  static dependency | pay -> tax | covered tax\n"
        "SKIP  other  no match"
    )
    data = json.loads(report.render("json"))
    assert data["totals"] == {"collected": 2, "selected": 1, "skipped": 1}
    assert data["decisions"][0]["path"] == ["pay", "tax"]
    html = report.render("html")
    assert "test_&lt;x&gt;" in html and "<x>" not in html
    assert "pay -&gt; tax" in html and "1/2 selected, 1 skipped" in html
