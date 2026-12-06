# Paper project

A manuscript project on the [scitex-writer](https://github.com/ywatanabe1989/scitex-writer)
workspace. The template ships no copy of the workspace: `make paper-init` asks
the installed scitex-writer to create it, so the layout and compile engine are
always the ones your scitex-writer version pins. The research template
(`scitex-template clone research`) uses the same layout.

## Start

```bash
pip install scitex-writer            # provides the scitex-writer command
scitex-template clone paper ./my-paper
cd my-paper
make paper-init                       # = scitex-writer create-project . --git-strategy none --yes
make compile                          # = scitex-writer compile-manuscript -p . --yes
```

`make paper-init` needs the network on its first run (it fetches the writer
template). It leaves an existing workspace alone, so it is safe to re-run.

## Layout

| Path | What it is |
|---|---|
| `./.scitex/writer` | The writer workspace (created by `make paper-init`) |
| `./paper` | Alias of `.scitex/writer` (a relative symlink; resolves after `make paper-init`) |
| `./paper/00_shared/` | Title, authors, keywords, bibliography (`bib_files/`) |
| `./paper/01_manuscript/contents/` | Manuscript sections, figures and tables |
| `./paper/02_supplementary/contents/` | Supplementary material |
| `./paper/03_revision/contents/` | Responses to the editor and reviewers |
| `./Makefile` | `paper-init`, `compile`, `compile-supplementary`, `compile-revision`, `check`, `clean-paper` |
| `./.gitignore` | Tracks the sources, figures and tables; ignores build outputs and local state |

The workspace is tracked by this repository (it has no git of its own).
`scitex-writer check-paper-symlink` (run by `make check`) reports if `paper`
ever stops being the alias and turns into a second copy.

## Already have a project?

Add the files this template provides without touching anything you have:

```bash
scitex-template clone paper . --into-existing --dry-run   # show what would be added
scitex-template clone paper . --into-existing             # add only missing files
make paper-init
```

## More

- `scitex-writer --help`, `scitex-writer show-usage`
- `scitex-writer gui open` for the browser editor
