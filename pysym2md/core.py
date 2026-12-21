r"""Generate a Markdown manifest of public functions, classes, and enums in an installed Python package using `astroid`.

Run `pysym2md` from the command line to write the symbol list to a file, or call `generate_markdown` in Python to get the Markdown string directly.

```{python}
md = generate_markdown("pysym2md", False)
assert "## pysym2md.core" in md and "def generate_markdown(" in md
```

Raises `ImportError` if the target package cannot be imported and `RuntimeError` if `astroid` fails to parse a submodule.
"""
# - order: 1
# - title: Core API

import importlib, pkgutil
from astroid import MANAGER
from astroid.nodes import ClassDef, FunctionDef
from fastcore.script import call_parse, store_true
from fastcore.utils import Path

__all__ = ['pysym2md', 'generate_markdown']


@call_parse
def pysym2md(
    package_name:str,                      # Installed Python package name to inspect
    include_no_docstring:store_true=False, # Include public symbols without docstrings?
    verbose:store_true=False,              # Print per-module progress and write status?
    output_file:str='filelist.md',         # Destination Markdown path (unchanged if content matches)
):
    "Generate a Markdown list of public symbols in `package_name` and write it to `output_file`."
    markdown_content = generate_markdown(package_name, include_no_docstring, verbose)
    p = Path(output_file)
    if p.exists() and p.read_text() == markdown_content:
        if verbose: print(f"No changes to {output_file}")
        return
    p.write_text(markdown_content)
    if verbose: print(f"Documentation generated in {output_file}")


def generate_markdown(
    package_name:str,               # Installed Python package name to inspect
    include_no_docstring:bool=False, # Include public symbols without docstrings?
    verbose:bool=False,             # Print per-module progress?
) -> str:                           # Rendered Markdown listing modules, functions, classes, and enums
    "Walk submodules of `package_name` and format their public symbols as Markdown."
    markdown = [f"# {package_name} Module Documentation\n\n"]
    try: package = importlib.import_module(package_name)
    except ImportError: raise ImportError(f"Could not import package {package_name}. Is it installed?")
    for _, module_name, _ in pkgutil.walk_packages(package.__path__, package.__name__ + '.'):
        try:
            if verbose: print(f"Processing module: {module_name}")
            module = MANAGER.ast_from_module_name(module_name)
            symbols = _get_public_symbols(module, include_no_docstring)
            if symbols:
                markdown.append(f"## {module_name}\n\n")
                module_doc = _doc(module)
                if module_doc: markdown.append("> " + "\n> ".join(module_doc.strip().split('\n')) + "\n\n")
                markdown.extend(_render_symbol(sym) for sym in symbols)
            elif verbose: print(f"No public symbols found in {module_name}")
        except Exception as e: raise RuntimeError(f"Error processing {module_name}: {str(e)}")
    return ''.join(markdown)


def _is_public_symbol(name): return not name.startswith('_') or (name.startswith('__') and name.endswith('__'))
def _is_valid_method(method, method_name): return isinstance(method, FunctionDef) and _is_public_symbol(method_name)
def _get_decorators(obj): return [d.as_string() for d in obj.decorators.nodes] if obj.decorators else []
def _is_enum_builtin(name): return name in {'name', 'value', '_name_', '_value_', 'values', 'names'}


def _get_params(func):
    params = [arg.name for arg in func.args.args]
    if func.args.vararg: params.append(f"*{func.args.vararg}")
    if func.args.kwarg: params.append(f"**{func.args.kwarg}")
    return ', '.join(params)


def _doc(obj): return obj.doc_node.value if obj.doc_node else ""


def _process_function(func, name, include_no_docstring):
    doc = _doc(func)
    if not (include_no_docstring or doc): return None
    return ('function', name, f"{name}({_get_params(func)})", doc, _get_decorators(func))


def _process_method(method, method_name, include_no_docstring):
    doc = _doc(method)
    if not (include_no_docstring or doc): return None
    decs = _get_decorators(method)
    sig = method_name if any(d == 'property' for d in decs) else f"{method_name}({_get_params(method)})"
    return (method_name, sig, doc, decs)


def _methods(cls, include_no_docstring, enum=False):
    res = [_process_method(m, mn, include_no_docstring) for mn, m in cls.items() if _is_valid_method(m, mn) and not (enum and _is_enum_builtin(mn))]
    return [m for m in res if m]


def _process_class(cls, name, include_no_docstring):
    doc = _doc(cls)
    if not (include_no_docstring or doc): return None
    return ('class', name, doc, _get_decorators(cls), _methods(cls, include_no_docstring))


def _process_enum(cls, name, include_no_docstring):
    doc = _doc(cls)
    if not (include_no_docstring or doc): return None
    members = [mn for mn, m in cls.items() if not mn.startswith('_') and not isinstance(m, FunctionDef) and not _is_enum_builtin(mn)]
    return ('enum', name, (members, _methods(cls, include_no_docstring, enum=True)), doc, _get_decorators(cls))


def _get_public_symbols(module, include_no_docstring):
    symbols = []
    for name, obj in module.items():
        if not _is_public_symbol(name): continue
        try:
            if isinstance(obj, FunctionDef): fn = _process_function
            elif isinstance(obj, ClassDef): fn = _process_enum if any('Enum' in str(b) for b in obj.bases) else _process_class
            else: continue
            if sym := fn(obj, name, include_no_docstring): symbols.append(sym)
        except Exception as e: raise RuntimeError(f"Error processing symbol {name}: {e}")
    return symbols


def _definition(sig, decorators, doc='', indent=''):
    prefix = ''.join(f'@{d} ' for d in decorators)
    out = f"{indent}- `{prefix}{sig}`\n"
    if doc: out += f"{indent}    {doc.strip()}\n\n"
    return out


def _render_symbol(symbol):
    match symbol:
        case 'function', _, sig, doc, decs: return _definition(f'def {sig}', decs, doc)
        case 'class', name, doc, decs, methods:
            out = _definition(f'class {name}', decs, doc)
            method_prefix = 'def '
        case 'enum', name, (members, methods), doc, decs:
            out = _definition(f'class {name}(Enum)', decs)
            if doc: out += '    ' + '\n    '.join(doc.strip().split('\n')) + '\n'
            out += f'    Members: {", ".join(members)}\n\n'
            method_prefix = ''
        case _: return ''
    for _, sig, doc, decs in methods: out += _definition(method_prefix + sig, decs, doc, '    ')
    return out + '\n'
