import json
from importlib.resources import files

from faultline.cases import Case


def test_distribution_resources_are_readable():
    package = files("faultline")
    for name in ("index.html", "app.js", "style.css", "favicon.svg"):
        assert len(package.joinpath("assets", name).read_bytes()) > 100
    case = Case.from_dict(json.loads(package.joinpath("data/demo.json").read_text()))
    assert case.expected_outcome == "collision"
