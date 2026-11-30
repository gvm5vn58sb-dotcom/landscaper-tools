# landscaper-tools

Free, open-source software for landscapers and small outdoor trades.

Most landscaping companies are 1 to 10 people. They run on paper, spreadsheets and
software built for large firms. This project builds simple tools for the trade,
starting with the field: **turning site measurements into a clean, dimensioned plan
that a client can understand.**

> **Status: early alpha (v0.1).** One module works today (`gardenplan`).
> Everything else listed under *Roadmap* is planned, not built.

![Example plan](docs/example-plan.png)

## What works today — `gardenplan`

- Reads a survey as a CSV file (from a tape, a laser, or any device that exports points)
- Draws a plan to a standard scale (1:50, 1:100, 1:200…) on A4 or A3, chosen automatically
- Writes edge lengths, areas (m²), spot levels, a scale bar, a north arrow and a title block
- Exports **SVG** (open in any browser, print, or edit in Inkscape) and **DXF** (for CAD tools)
- Handles French spreadsheets (`;` separator, `1,50` decimals)
- No dependencies: plain Python 3.10+
- 15 automated tests

## Quick start

```bash
git clone https://github.com/gvm5vn58sb-dotcom/landscaper-tools.git
cd landscaper-tools
python3 -m gardenplan examples/garden_survey.csv -o plan.svg --dxf plan.dxf --title "Smith garden"
```

Open `plan.svg` in your browser. Options: `--paper A3`, `--scale 100`,
`--no-dimensions`, `--decimal-point`. Run `python3 -m gardenplan --help` for all options.

## Survey file format

One row per point. Rows with the same `shape` name form one shape, in order.

| column  | required | meaning |
|---------|----------|---------|
| `layer` | yes | `boundary`, `house`, `terrace`, `pool`, `lawn`, `bed`, `path`, `hedge`, `fence`, `level`, or any name |
| `shape` | yes | name of the shape (e.g. `House`); empty for `level` rows |
| `x`, `y`| yes | position in metres, in your own site frame |
| `z`     | no  | level in metres (relative to a reference, e.g. finished floor = 0) |
| `label` | no  | text shown next to the level |

`path`, `hedge`, `fence`, `line` and `edge` are drawn as open lines; every other
layer is a closed area. `level` rows are isolated spot levels.

See [`examples/garden_survey.csv`](examples/garden_survey.csv).

## Use as a library

```python
from gardenplan import load_csv, render_svg, render_dxf

survey = load_csv("survey.csv", title="Smith garden")
for shape in survey.shapes:
    print(shape.name, round(shape.area(), 2), "m²")
open("plan.svg", "w").write(render_svg(survey, paper="A3"))
```

## Roadmap

See [ROADMAP.md](ROADMAP.md). In short: device imports and a browser version of the
planner, then a business toolkit for landscapers (clients, maintenance contracts,
reminders, scheduling).

## Contributing

Landscapers, gardeners and developers are all welcome — real survey files and
field feedback are as valuable as code. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT — see [LICENSE](LICENSE).

---

### En français

Outils libres et gratuits pour les paysagistes. Le module `gardenplan` transforme un
relevé de terrain (fichier CSV, séparateur `;` et virgule décimale acceptés) en plan
coté à l'échelle, avec surfaces, niveaux, échelle graphique et export SVG/DXF.
Projet en phase de démarrage : seules les fonctions listées ci-dessus existent.
