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
from fastcore.script import call_parse
from fastcore.utils import Path

__all__ = ['pysym2md', 'generate_markdown']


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
                markdown.extend(symbols)
            elif verbose: print(f"No public symbols found in {module_name}")
        except Exception as e: raise RuntimeError(f"Error processing {module_name}: {str(e)}")
    return ''.join(markdown)


def _is_public_symbol(name): return not name.startswith('_') or (name.startswith('__') and name.endswith('__'))
def _get_decorators(obj): return [d.as_string() for d in obj.decorators.nodes] if obj.decorators else []
def _is_enum_builtin(name): return name in {'name', 'value', '_name_', '_value_', 'values', 'names'}


def _get_params(func):
    params = [arg.name for arg in func.args.args]
    if func.args.vararg: params.append(f"*{func.args.vararg}")
    if func.args.kwarg: params.append(f"**{func.args.kwarg}")
    return ', '.join(params)


def _doc(obj): return obj.doc_node.value if obj.doc_node else ""


def _definition(sig, decorators, doc='', indent=''):
    prefix = ''.join(f'@{d} ' for d in decorators)
    out = f"{indent}- `{prefix}{sig}`\n"
    if doc: out += f"{indent}    {doc.strip()}\n\n"
    return out


def _public_defs(scope, kinds, include_no_docstring):
    for name,obj in scope.items():
        if not isinstance(obj, kinds) or not _is_public_symbol(name): continue
        doc = _doc(obj)
        if doc or include_no_docstring: yield name,obj,doc


def _function_md(name, func, doc, indent='', prefix='def '):
    decs = _get_decorators(func)
    sig = name if indent and 'property' in decs else f'{name}({_get_params(func)})'
    return _definition(prefix+sig, decs, doc, indent)


def _class_md(name, cls, doc, include_no_docstring):
    enum = any('Enum' in str(b) for b in cls.bases)
    if enum:
        members = [n for n,m in cls.items() if not n.startswith('_') and not isinstance(m, FunctionDef) and not _is_enum_builtin(n)]
        out = _definition(f'class {name}(Enum)', _get_decorators(cls))
        if doc: out += '    ' + '\n    '.join(doc.strip().split('\n')) + '\n'
        out += f'    Members: {", ".join(members)}\n\n'
    else: out = _definition(f'class {name}', _get_decorators(cls), doc)
    for n,fn,desc in _public_defs(cls, FunctionDef, include_no_docstring):
        if enum and _is_enum_builtin(n): continue
        out += _function_md(n, fn, desc, '    ', '' if enum else 'def ')
    return out + '\n'


def _get_public_symbols(module, include_no_docstring):
    symbols = []
    for name,obj,doc in _public_defs(module, (FunctionDef, ClassDef), include_no_docstring):
        try:
            if isinstance(obj, FunctionDef): symbols.append(_function_md(name, obj, doc))
            else: symbols.append(_class_md(name, obj, doc, include_no_docstring))
        except Exception as e: raise RuntimeError(f"Error processing symbol {name}: {e}")
    return symbols

@call_parse
def pysym2md(
    package_name:str,                # Installed Python package name to inspect
    include_no_docstring:bool=False, # Include public symbols without docstrings?
    verbose:bool=False,              # Print per-module progress and write status?
    output_file:str='filelist.md',   # Destination Markdown path (unchanged if content matches)
):
    "Generate a Markdown list of public symbols in `package_name` and write it to `output_file`."
    md = generate_markdown(package_name, include_no_docstring, verbose)
    p = Path(output_file)
    if p.exists() and p.read_text() == md:
        if verbose: print(f"No changes to {output_file}")
        return
    p.write_text(md)
    if verbose: print(f"Documentation generated in {output_file}")
