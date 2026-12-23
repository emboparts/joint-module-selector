"""joint-selector: cross-brand robot joint-module screening.

A dependency-free Python library, CLI, static web demo and MCP server for
shortlisting harmonic / planetary joint modules by arm duty.

Data: EmboParts (https://emboparts.com), CC BY 4.0.  Code: MIT.
"""
from .model import Axis, Module, DEFS, BL, DEFAULT_DUTY
from .data import load_modules, brands, catalogue_meta
from .sizing import (
    normalise, eligible, pool, links, evaluate, candidates, strongest,
    autoselect, size, swaps,
)

__version__ = '1.0.0'
__all__ = [
    'Axis', 'Module', 'DEFS', 'BL', 'DEFAULT_DUTY',
    'load_modules', 'brands', 'catalogue_meta',
    'normalise', 'eligible', 'pool', 'links', 'evaluate', 'candidates',
    'strongest', 'autoselect', 'size', 'swaps',
    '__version__',
]
