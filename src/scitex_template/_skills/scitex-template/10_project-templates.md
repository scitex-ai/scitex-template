---
description: |
  [TOPIC] Project Templates
  [DETAILS] The six vendored project templates (pip-project, minimal, cloud-module, research, singularity, paper), how to clone one into a new directory or align an existing repository with one (`clone --into-existing`), what the research and paper templates lay down (the scitex-writer workspace `.scitex/writer`), and the legacy `clone_template` dispatcher.
tags: [scitex-template-project-templates, scitex-template, scitex-package]
---

# Project Templates

Every template is vendored in the scitex-template repository under
`templates/<id>/` and listed in `templates/REGISTRY.yaml`. `clone` copies one
from the local cache (`~/.scitex/template/cache/`, a shallow clone refreshed
on each call) into your target.

## Template ids

The ids are exactly what `scitex-template list-templates` prints:

| id | what you get |
|---|---|
| `pip-project` | Generic pip-installable Python package (CI, tests, docs) |
| `minimal` | Minimal scitex-* starter: src/tests/pyproject |
| `cloud-module` | SciTeX Cloud workspace module (TypeScript + Python backend) |
| `research` | Research project with the MNIST showcase: scholar -> dataset -> ml/stats -> figrecipe -> clew claims -> writer -> live paper |
| `singularity` | Apptainer/Singularity recipe and build scripts |
| `paper` | Paper project on the scitex-writer workspace (`.scitex/writer`, alias `paper/`) |

## Clone into a new directory

```bash
scitex-template list-templates
scitex-template show-info paper
scitex-template clone paper ./my-paper
scitex-template clone research ./my-study --branch develop   # template branch
scitex-template clone research ./my-study --offline          # cache as-is, no network
```

```python
from scitex_template import clone_template_from_cache, load_registry

clone_template_from_cache("paper", "./my-paper")
[e.id for e in load_registry()]
```

`clone` refuses a target that already has files (exit code 2). Every clone
stamps `.scitex/template/MANIFEST.yaml` (template id/version, monorepo
commit, generator version).

## Align an existing repository

```bash
scitex-template clone paper . --into-existing --dry-run   # list what would be added
scitex-template clone paper . --into-existing             # add only missing files
```

```python
from scitex_template import align_template_from_cache

result = align_template_from_cache("research", ".", dry_run=True)
result.added, result.kept, result.conflicts
```

Only paths the target does not have are added. Nothing is overwritten or
deleted, and nothing is written through a symlink: a symlink or a file where
the template has a directory is reported under `conflicts` and skipped.

## Paper and research: the scitex-writer workspace

Both templates put the manuscript in the scitex-writer workspace
`<project>/.scitex/writer` (the path `scitex-writer` and the SciTeX Hub resolve).

- `paper` ships no workspace. `make paper-init` runs
  `scitex-writer create-project . --git-strategy none --yes`, so the layout and
  compile engine are the ones the installed scitex-writer pins. `paper` is a
  relative symlink to `.scitex/writer`; `make compile` builds
  `paper/01_manuscript/manuscript.pdf`.
- `research` commits the manuscript text in `.scitex/writer` (alias
  `manuscript/`) and runs `make paper-init` / `make paper` around it.

Both `.gitignore` files track scripts, config, `<script>_out/` summaries,
figures and tables; they ignore session run records (`*_out/RUNNING/`,
`*_out/FINISHED*/`), raw downloads, large binary formats, secrets, virtual
environments and caches.

## Legacy dispatcher (back-compat)

`clone_template(template_id, project_dir, git_strategy="child", branch=None,
tag=None, **kwargs) -> bool` and the `clone_<name>` wrappers are still
exported for existing callers. They use older ids (`research_minimal`,
`scitex_minimal`, `pip_project`, `paper_directory`, `module`, `scitex_app`,
plus aliases such as `paper` -> `paper_directory`) that are **not** the
registry ids above, and `paper_directory` git-clones the scitex-writer
repository itself rather than the `paper` template. New code should use
`scitex-template clone` / `clone_template_from_cache`.

## MCP

`list_templates`, `get_template_info`, `clone_template`,
`list_git_strategies`, `get_code_template`, `list_code_templates`
(`scitex-template mcp list-tools -v`). The MCP `clone_template` tool goes
through the legacy dispatcher.
