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

| Group | Elements |
|---|---|
| 2D | triangles from GeoMsh (`microstrip2d`, `waveguide2d`, `pair2d`), quadrilaterals (`coax_quad2d`), and both (`layers_mixed2d`) |
| 3D, tetrahedra | the models of GeoMsh |
| 3D, other elements | hexahedra (`pipe_hex`), prisms (`chip_prism`), and hexahedra, pyramids and tetrahedra in one mesh (`box_mixed`) |
| STEP parts | tetrahedra in the test parts of GeoMsh |

GeoMsh makes triangles and tetrahedra only. The meshes with other elements are finished `.msh` files, written by
`examples/make.py`. 2D models and STEP parts need a version of GeoMsh that supports them.

| Hexahedra | Hexahedra, pyramids and tetrahedra |
|---|---|
| ![A pipe with a bend, cut open](docs/hexahedra.jpg) | ![A box with three types of elements](docs/mixed.jpg) |

## Use

- **Open** a model (`.json`), a CAD part (`.step`) or a mesh (`.msh`, Gmsh's format 2.2), or drop it on the page.
- **Edit** the model on the left and press Ctrl+Enter to mesh it again. Your files are never changed.
- **Look around:** drag to turn, right-drag to pan, wheel to zoom, F to fit.
- **Cut** along X, Y or Z, color by attribute, element type or quality, hide regions, or show only poor elements.
- **Quality** is 1 for ideal elements: 3 r/R for tetrahedra, 2 r/R for triangles, and the smallest scaled Jacobian of the corners
  for all others. The two cannot be compared directly.

| Section through a 3D mesh, colored by quality | Flat mesh with curved sides |
|---|---|
| ![Section](docs/section-2d.jpg) | ![Flat mesh](docs/flat-2d.jpg) |

A STEP part:

![A bracket from a STEP file](docs/step.jpg)
