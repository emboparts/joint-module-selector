# joint-module-selector

A small, dependency-free tool for shortlisting robot **joint modules** (harmonic and planetary) by arm duty. Enter a payload, reach, number of axes and posture; it computes the torque demand at every axis, checks a module's rated / peak torque against it, and names the lightest passing swap when an axis falls short.

It ships in four forms, all driven by the **same CSV data**:

| Form | Path | What it is |
|---|---|---|
| Python library | `src/joint_selector/` | Pure functions + CLI, no third-party deps |
| Static web demo | `web/index.html` | Self-contained single page — open it directly, no server |
| MCP server | `mcp/worker.js` | Three read-only tools over Streamable HTTP (MCP `2026-07-28`) |
| Live demo | <https://emboparts.com/joint-modules/selector/> | Hosted interactive version on EmboParts |

The web demo is also published with GitHub Pages at `<user>.github.io/joint-module-selector/`.

## Why this exists

Engineers pick a joint module from a datasheet table, but the torque at each axis depends on the whole arm — downstream mass, reach, posture and acceleration. This tool does the first-pass screening so you can shortlist candidates before doing a real structural evaluation.

> **Screening only.** No collision, thermal, backlash, lifetime or control-bandwidth check. Rated and peak torque are different tiers and are never compared directly. Verify any selection against a manufacturer datasheet and a physical sample before designing it in.

## Quick start

```bash
# Library / CLI — no install needed from a checkout
python -m pip install -e .
joint-selector info
joint-selector brands
joint-selector list --gear harmonic --min-rated 100 --limit 10
joint-selector size --payload 5 --reach 0.7 --dof 7
joint-selector swaps --payload 5 --reach 0.7 --axis 1
```

All commands emit JSON, so they compose with `jq` and scripts.

```python
from joint_selector import load_modules, size

mods, _ = load_modules()
result = size(mods, {"payload": 5, "reach": 0.7, "dof": 7})
print(result["worst_margin"], result["bottleneck_axis"])
```

**Web demo:** open `web/index.html` in a browser (double-click works — data is inlined, no build step for end users).

**MCP server** (Cloudflare Worker or any Streamable HTTP host):

```bash
python scripts/build.py          # regenerate mcp/data.js from the CSV
cp mcp/wrangler.toml.example mcp/wrangler.toml
cd mcp && wrangler deploy
node mcp/selftest.mjs            # 27 local checks
```

Then point an MCP client at `https://<your-worker>/mcp`. Tools:

- `list_joint_modules` — filter by gear / sensor / brake / brand / torque / frame / model substring
- `size_arm_joints` — per-axis torque demand and lightest passing shortlist
- `suggest_swaps` — lightest passing replacements for one axis (worst by default)

All tools are read-only (`readOnlyHint: true`), stateless and cacheable.

## Data

`data/joint-modules.csv` is a snapshot of the normalised table in
[emboparts/emboparts-specs](https://github.com/emboparts/emboparts-specs) — 142 configurations across 6 brands, derived from manufacturer parameter tables published on Emboparts. 8 rows that publish a ratio range without a per-ratio torque figure are excluded.

To refresh from upstream:

```bash
python scripts/sync_data.py      # copies the CSV from emboparts-specs, then rebuild
```

Every module row links back to an `emboparts.com` page. Figures are transcribed from datasheets and are approximate — confirm the exact configuration, firmware and current rating at quotation.

## Project layout

```
joint-module-selector/
├── data/joint-modules.csv          # data snapshot (single source of truth)
├── src/joint_selector/
│   ├── model.py                    # axes, weights, build-attribute vocabulary
│   ├── data.py                     # CSV parsing + series attributes
│   ├── sizing.py                   # evaluate / autoselect / candidates / size / swaps
│   ├── cli.py                      # CLI entry point
│   └── __init__.py
├── web/
│   └── index.html                  # generated, self-contained demo (served by Pages)
├── mcp/
│   ├── worker.js                   # MCP server
│   ├── data.js                     # generated data module
│   ├── selftest.mjs                # 27 local checks
│   └── wrangler.toml.example
├── scripts/
│   ├── index.template.html         # demo template with /*__DATA__*/ placeholder
│   ├── build.py                    # CSV -> demo + MCP data
│   └── sync_data.py                # refresh CSV from emboparts-specs
├── tests/                          # unittest suite
└── .github/workflows/pages.yml     # publish demo to GitHub Pages
```

`scripts/build.py` is the only generator: it reads the CSV and writes both `web/index.html` and `mcp/data.js`, so the demo and the MCP server can never drift from each other.

## Development

```bash
python -m unittest discover -s tests -v   # 12 checks, no external deps
node mcp/selftest.mjs                     # 27 checks, no external deps
python scripts/build.py                   # regenerate demo + MCP data
```

## License

- **Code:** MIT — see [LICENSE](LICENSE).
- **Data:** CC BY 4.0 — © [EmboParts](https://emboparts.com). Use it commercially; just credit `EmboParts (emboparts.com)` and link back.

This tool is published by EmboParts as an open-source utility. The hosted interactive version and full technical evaluation are available at <https://emboparts.com/joint-modules/selector/> and via <sales@emboparts.com>.
