# GeoMsh Viewer

A small local viewer for the meshes of GeoMsh, in 3D and 2D. It runs in the browser, needs no packages, and nothing leaves
your computer.

![A 3D mesh, cut open to show the tetrahedra inside](docs/cut-3d.jpg)

## Start

With [uv](https://docs.astral.sh/uv/):

    uv run serve.py

or double-click `start.bat` on Windows. The viewer opens at http://localhost:8123.

It expects a release build of GeoMsh in a folder named `GeoMsh` next to this one. If yours is somewhere else:

    uv run serve.py --exe path/to/geomsh.exe

Without GeoMsh, you can still open finished `.msh` files.

| Option | Meaning |
|---|---|
| `--port N` | another port than 8123 |
| `--exe FILE` | the `geomsh.exe` to use |
| `--no-open` | do not open the browser |

## Examples

The list has 2D models, 3D models and STEP parts. Three 2D models are in `examples` here: a microstrip line, a waveguide with
a dielectric slab, and a shielded pair of wires. The others come from the GeoMsh folder. 2D models and STEP parts need a
version of GeoMsh that supports them.

## Use

- **Open** a model (`.json`), a CAD part (`.step`) or a mesh (`.msh`, Gmsh's format 2.2), or drop it on the page.
- **Edit** the model on the left and press Ctrl+Enter to mesh it again. Your files are never changed.
- **Look around:** drag to turn, right-drag to pan, wheel to zoom, F to fit.
- **Cut** along X, Y or Z, color by attribute or quality, hide regions, or show only poor elements.

| Section through a 3D mesh, colored by quality | Flat mesh with curved sides |
|---|---|
| ![Section](docs/section-2d.jpg) | ![Flat mesh](docs/flat-2d.jpg) |

A STEP part:

![A bracket from a STEP file](docs/step.jpg)
