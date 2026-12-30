""" test_descriptions_cd.py - test a class model with informal descriptions (requires xcm-parser 0.4.0 or later)"""

import pytest
from pathlib import Path
from xcm_parser.class_model_parser import ClassModelParser
from flatland.xuml.xuml_classdiagram import XumlClassDiagram

model_path = Path("class_diagrams/descriptions.xcm")
marker = "Informal"  # Included in each description in the model

def test_descriptions_parsed(flatland_db):
    """The model has a description in each permitted place, otherwise the drawing test isn't testing much"""
    model = ClassModelParser.parse_file(file_input=model_path, debug=False)
    classes = {c['name']: c for c in model.classes}
    rels = {r['rnum']: r for r in model.rels}
    tail_number = next(a for a in classes['Aircraft']['attributes'] if a['name'] == 'Tail number')

    assert marker in classes['Aircraft']['description']
    assert marker in classes['Aircraft']['id_description']
    assert marker in tail_number['description']
    assert classes['Flight']['description_images'] == ['images/flight-10.png']
    for rnum in ('R1', 'R2', 'OR3'):
        assert marker in rels[rnum]['description']

@pytest.mark.parametrize("ext", ["pdf", "svg"])
@pytest.mark.parametrize("notation", ["xUML", "Starr"])
def test_descriptions_not_drawn(flatland_db, notation, ext):
    """The diagram is drawn and leaves out the description text"""
    diagram_path = Path(f"output/{notation}_cd/t060.{ext}")
    diagram_path.unlink(missing_ok=True)  # So we can't pass using a file from an earlier run

    XumlClassDiagram(
        xuml_model_path=model_path,
        flatland_layout_path=Path(f"model_style_sheets/{notation}_cd/t060_descriptions.mls"),
        diagram_file_path=diagram_path,
        show_grid=False,
        nodes_only=False,
        no_color=False,
        show_rulers=False,
        show_ref_types=True
    )

    assert diagram_path.exists()
    if ext == "svg":
        svg = diagram_path.read_text()
        for drawn in ("Aircraft", "Pilot", "Flight", "Helicopter", "Fixed Wing", "Waypoint", "R1", "R2", "OR3"):
            assert drawn in svg
        assert marker not in svg
