# pysym2md

Generate a Markdown manifest of public functions, classes, and enums in an installed Python package with their docstrings.

## Install

```bash
pip install pysym2md
```

## Usage

From the command line:

```bash
pysym2md fastcore
pysym2md fastcore --output_file symbols.md --include_no_docstring
```

From Python:

```python
from pysym2md.core import generate_markdown

md = generate_markdown("fastcore", include_no_docstring=False)
```
