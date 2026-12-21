from astroid import parse
from pysym2md.core import _get_public_symbols, _render_symbol, generate_markdown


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
    def undoc_method(self): pass
    def _secret(self): pass

class BareClass:
    def run(self): pass

@unique
class Color(Enum):
    "Colors"
    RED = 'red'
    BLUE = 'blue'
    def label(self):
        "Label"
    def raw(self): pass

class BareEnum(Enum):
    A = 1
""")
    pub, box, color = map(_render_symbol, _get_public_symbols(mod, False))
    assert 'def pub(a, *args, **kwargs)' in pub
    assert 'class Box' in box and '@property' in box and 'val' in box and 'val(' not in box
    assert '_secret' not in box and 'undoc_method' not in box
    assert '@unique class Color(Enum)' in color and 'Members: RED, BLUE' in color and 'label(self)' in color
    assert 'raw(' not in color
    all_syms = _get_public_symbols(mod, True)
    all_md = ''.join(map(_render_symbol, all_syms))
    assert len(all_syms) == 6
    assert 'class BareClass' in all_md and 'class BareEnum(Enum)' in all_md
    assert 'def undoc_method(self)' in all_md and 'raw(self)' in all_md


def test_generate_markdown_package():
    md = generate_markdown('pysym2md', False)
    assert '# pysym2md Module Documentation' in md
    assert 'def generate_markdown(' in md
    assert '_get_public_symbols' not in md
