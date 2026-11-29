from astroid import parse
from pysym2md.core import _format_enum, _get_public_symbols, generate_markdown


def test_parse_symbols_and_enums():
    mod = parse("""
def pub(a, *args, **kwargs):
    "Public doc"

def undoc(): pass
def _priv(): pass

class Box:
    "Box doc"
    @property
    def val(self):
        "Value"
    def _secret(self): pass

class Color(Enum):
    "Colors"
    RED = 'red'
    BLUE = 'blue'
    def label(self):
        "Label"
""")
    syms = _get_public_symbols(mod, False)
    assert [s[:2] for s in syms] == [('function', 'pub'), ('class', 'Box'), ('enum', 'Color')]
    assert syms[0][2] == 'pub(a, *args, **kwargs)'
    assert [m[0] for m in syms[1][4]] == ['val']
    assert syms[1][4][0][1] == 'val'
    enum_md = _format_enum(syms[2][1], syms[2][2], syms[2][3])
    assert 'Members: RED, BLUE' in enum_md and 'label(self)' in enum_md
    assert len(_get_public_symbols(mod, True)) == 4


def test_generate_markdown_package():
    md = generate_markdown('pysym2md', False)
    assert '# pysym2md Module Documentation' in md
    assert 'def generate_markdown(' in md
    assert '_get_public_symbols' not in md
