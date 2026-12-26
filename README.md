# Superpower gas turbine: a CAD study written as code

![The film on top, the bare 3D model below: same camera, same frame. Then a cut through the whole engine](proof/preview.webp)

**Turn the engine yourself:** [download the 3D viewer](https://github.com/SANCHES-Pedro/superpower-turbine-cad/releases/download/v1.1/superpower-engine-3d.html) (one file, 4.6 MB) and open it in a browser on a computer. Open the casing, cut the engine anywhere.

A 3D model of the engine inside Boom Supersonic's Superpower power unit, built with implicit (signed-distance) CAD in GSL, and a short film of it starting up. 7,603 solids, made from 183 different parts. Every part is a function in `engine/`.

Independent study. Not made, checked or endorsed by Boom Supersonic. No Boom files or logos are used.

**The outside is measured from Boom's published pictures. The inside is my engineering estimate**, except most of the stage counts, which are published.

No image or video generator was used. Claude wrote the code under my direction, Blender rendered the film.

**Do you know the real engine? Tell me what I got wrong.** Open an issue: one corrected number already helps.

![The model cut along the shafts. White: published by Boom. Orange: my guess](proof/superpower-section.png)

## Open these first

| File | On GitHub | What it is |
|---|---|---|
| `superpower-engine-3d.html` | [release](https://github.com/SANCHES-Pedro/superpower-turbine-cad/releases/download/v1.1/superpower-engine-3d.html), also in the repository | the 3D viewer: turn the engine, open the casing, cut it anywhere. Double-click the downloaded file: it opens in your browser and works without internet |
| `proof/superpower-proof.mp4` | [release](https://github.com/SANCHES-Pedro/superpower-turbine-cad/releases/download/v1.0/superpower-proof.mp4) | the film on top, the bare 3D model below, same camera and same frame, then a cut through the whole engine. 40 s, with sound |
| `proof/superpower-cut.mp4` | [release](https://github.com/SANCHES-Pedro/superpower-turbine-cad/releases/download/v1.0/superpower-cut.mp4) | only the cut, 14 s |
| `proof/superpower-bearing-support.mp4` | [release](https://github.com/SANCHES-Pedro/superpower-turbine-cad/releases/download/v1.1/superpower-bearing-support.mp4) | the new rear bearing support while the shaft runs up through the first Campbell crossing. 5 s, no sound |
| `superpower-engine-film.mp4` | [release](https://github.com/SANCHES-Pedro/superpower-turbine-cad/releases/download/v1.0/superpower-engine-film.mp4) | the film, 26 s, 1080p, with sound (48 MB) |
| `superpower-engine-film-small.mp4` | [release](https://github.com/SANCHES-Pedro/superpower-turbine-cad/releases/download/v1.0/superpower-engine-film-small.mp4) | the same film, more compressed, for phones and chat apps (25 MB) |
| `superpower-engine-cutaway.usdz` | [release](https://github.com/SANCHES-Pedro/superpower-turbine-cad/releases/download/v1.1/superpower-engine-cutaway.usdz) | double-click on a Mac: the opened engine in 3D, all three spools turning |
| `superpower-engine.glb` | [release](https://github.com/SANCHES-Pedro/superpower-turbine-cad/releases/download/v1.1/superpower-engine.glb) | the whole assembled engine for Blender and other 3D programs: one node per solid, three turning spools. Hide the group `window_panels` to look inside |
| `proof/superpower-section.png`, `proof/superpower-code.png` | in the repository | the model cut along the shafts with labels, and one blade as code and as a solid |
| `renders/` | in the repository | six still pictures: closed, opened, the three spools alone, the core, the burner, full power |
| `engine/live_*.gsl` | in the repository | the four rotors as live CAD in the browser: they spin, with a speed slider |

Not on GitHub: the meshes in `engine/parts` (285 MB). The code makes them in about three minutes, see below.

## Published or estimated

| Item | Value in the model | Where it comes from |
|---|---|---|
| Output | 42 MW, shown in the film | published |
| Low-pressure compressor | 4 stages | published |
| High-pressure compressor | 6 stages | published |
| High-pressure turbine | 1 stage | published |
| Low-pressure turbine | 2 stages | inferred: Boom says one turbine stage fewer than Symphony |
| Power turbine | 3 stages, own shaft | published |
| Outer shape, flanges, pipe runs, stands | scaled from the side picture, 3.6 mm per pixel | measured from a published picture; absolute scale is an estimate |
| Length, nose to end of the output shaft | 5.93 m | estimate, follows from that scale |
| Blade counts, blade shapes, discs, shafts, bearings, burner, seals | see `engine/spec/spec.gsl` | my estimate |
| Fuel nozzles | 16 | my estimate from the visible fittings |
| Shaft speeds | 3,600 / 6,400 / 10,500 rpm (power turbine, low, high) | estimate; 3,600 follows from a 60 Hz two-pole generator |

Boom publishes about 39 % efficiency, full output up to 110 °F, natural gas with diesel backup and no water use. The model does not simulate any of that: it is geometry, not a performance calculation.

The film shows the engine in slow motion, so you can see the blades: the output shaft turns at 3 rpm while we look inside and at 55 rpm at the end, instead of 3,600. The ratios between the three shafts stay as in the table. The flames, the glow and the sound are staged.

## Rear bearing support

![The rear bearing on its spring cage and oil film while the shaft runs up through the first Campbell crossing](proof/superpower-bearing-support.webp)

The first version carried the rear low-pressure bearing on a plain cone, with no spring and no damper. Now the bearing sits in a spring cage (24 bars, 13 kN/mm), and the ring of that cage floats in an oil film 0.15 mm thick, a squeeze-film damper. A ribbed housing takes the load to the 8 struts.

The stiffness and the film come from a rotor calculation in `engine/rotor`: both rotors as beams, with the masses taken from the CAD and the gyroscopic effect included.

| First crossing in the Campbell diagram | Rigid seat on the plain cone | Spring cage and oil film |
|---|---|---|
| Speed | 2,500 rpm | 2,100 rpm |
| Damping | 2 % (my assumption for every mode) | 29 % |
| Vibration at mid-shaft (orbit radius), unbalance grade G2.5 | 111 µm | 9 µm |
| Largest vibration between 4,500 and 6,400 rpm | 48 µm | 19 µm |

The beam code gives the [published critical speeds of the Nelson-McVaugh test rotor](https://help.altair.com/hwsolvers/os/topics/solvers/os/complex_eigenvalue_analysis_rotor_bearing_verification_r.htm) within 0.3 %. With each stiffness I had to guess halved and doubled, the new peak stays between 9 and 10 µm. With half or double the oil damping it stays between 8 and 16 µm. Not calculated: stress in 3D, heat, a lost blade. The other bearings still sit on plain cones. The film, its two clips and the pictures in `renders/` are from before this change: the engine with the plain cone, 7,393 solids.

To see the new support in the 3D viewer, press "Along" and zoom in on the rear end of the blue shaft.

```
python3 engine/rotor/beam.py          # checks against published and textbook values
python3 engine/rotor/tune.py --map    # the numbers above, and other stiffness and oil values
python3 engine/rotor/sensitivity.py   # my guesses halved and doubled
python3 engine/rotor/cage3d.py        # stiffness of the spring cage, one bar in 3D
```

## Checked

| Check | Result |
|---|---|
| Rebuilt from a fresh copy of this repository | all 187 meshes came out byte for byte the same as the ones used here |
| Every CAD solid is closed | 187 meshes, 0 open edges. About 100 edges out of millions are shared by more than two triangles, mostly in the turbine blade and the burner liners |
| Outline against Boom's side picture | 95.4 % shared area (the box at the front of the picture is left out on purpose); typical edge error 11 mm on top, 7 mm below, at the estimated scale |
| `superpower-engine.glb` | opens in Blender and in the trimesh library with the right size and all parts; every part keeps its volume within 2 %, and no corner of the mesh lies more than 1.4 mm away from the CAD |
| `superpower-engine-cutaway.usdz` | passes Apple's `usdchecker --arkit`; Apple's RealityKit loads it in about 1 s and SceneKit draws it with all three shafts turning. Not opened in the Quick Look window itself. Small parts are simplified in this file |
| `superpower-engine-3d.html` | works in Chrome, at desktop and phone size, and in WebKit, the engine of Safari: no errors, no network requests. Not tried on a real phone |
| Proof clip | 960 pictures, 40.0 s. Film and model compared in 49 pictures: the same place to within 1 pixel of 960 from second 2.2 on, up to 3 pixels before that |
| Live modules | same solids as the CAD functions: 49,491 random points compared, 1 differs, by 0.03 mm. All four opened and drew in a Chromium browser on an Apple M3 |
| Film | 624 pictures, 1920 x 1080, 24 per second, 26.0 s. Every picture scanned: none frozen, none out of line with its neighbours |
| Slow motion | the blades never move more than 0.43 of a blade gap per frame before the speed-up, so they do not seem to turn backwards |
| Same moment rendered twice | largest difference 4 of 255 levels, not visible |
| Sound | measured in the MP4: -14.2 LUFS, true peak -1.6 dB |

Known flaw in the browser viewer: to keep it small its mesh is simplified. Corners lie up to 3.3 mm away from the CAD, and some thin walls fold through themselves. You only notice it in a cut at high zoom.

Known differences from the pictures: the upper copper pipe sits about 35 mm lower, the starter about 40 mm further forward, and the hanger and rear stand are a little slimmer.

## How it is built

![One blade as code, as a solid, as a stage and in the whole engine](proof/superpower-code.png)

`engine/spec` holds the main dimensions. Each module (`lpc`, `hpc`, `combustor`, `turbine`, `core`, `casing`, `hotcase`, `fuel`, `piping`, `gear`, `mounts`, `service`) is a set of GSL functions; `kit` and `airfoil` hold the shared ones.
`engine/parts.py` lists every unique part, how many copies there are and what turns it. `engine/film` holds the Blender scene, the clock that times everything, the captions and the soundtrack.

You need Python 3 with `numpy`, `scipy` and `pillow`, Blender 4.4, ffmpeg, and the `gsl` command. The captions use fonts that come with macOS:

```bash
pip install omega-core==0.2.0
```

Look at the live modules (opens your browser, the menu lists all four). Press play to make them turn:

```bash
gsl viewer engine/live_1_low_pressure_compressor.gsl
```

Add `&play&renderScale=0.5` to the address in the browser and they turn by themselves and run smoothly: 24 pictures a second on an Apple M3 at half resolution, about 1 at full resolution. They need a browser with WebGPU, such as Chrome. If you change `parts.py` or a package, write them again with `python3 engine/make_live.py`.

Mesh every part into `engine/parts` and check that each solid is closed. It takes about three minutes on an Apple M3. Parts that did not change are skipped, so you can stop it and run it again:

```bash
python3 engine/build.py --seconds 3600
```

Build the Blender scene, then render the film. Frames that exist are skipped:

```bash
blender -b --factory-startup -P engine/film/make_blend.py -- engine.blend
```

```bash
blender -b engine.blend -P engine/film/film.py -- --out frames --frames 0:624 --scale 1.0 --spp 12 --varyseed
```

```bash
python3 engine/film/sound.py sound.wav
```

```bash
python3 engine/film/finish.py frames superpower-engine-film.mp4 --sound sound.wav
```

The still pictures and the 3D model files:

```bash
blender -b engine.blend -P engine/film/still.py -- engine/film/stills.json renders
```

```bash
blender -b --factory-startup -P engine/film/export_glb.py -- superpower-engine.glb engine/parts
```

```bash
blender -b --factory-startup -P engine/film/export_glb.py -- quicklook.glb engine/parts 9000 130 0.05 acc_tubes.tubes,hpt_blade.blade,comb_swirler.swirler,hpt_shroud.comb,case_lpc_a.rivets,case_lpc_b.bolts,case_hpc_3.bolts,case_barrel.bolts,hpt_vane.vane
```

```bash
blender -b --factory-startup -P engine/film/export_usdz.py -- quicklook.glb superpower-engine-cutaway.usdz
```

The proof clip, the labelled section, the code picture and the browser viewer. They need the `playwright` Python package and Google Chrome. Render one thing at a time: when another program takes the graphics chip away the script stops, and finished pictures are kept:

```bash
python3 engine/viewer/pack.py quicklook.glb web.bin.gz
```

```bash
python3 engine/viewer/pack.py superpower-engine.glb full.bin.gz
```

```bash
python3 engine/viewer/build.py web.bin.gz superpower-engine-3d.html
```

```bash
python3 engine/film/proof.py mesh web.bin.gz mesh
```

```bash
python3 engine/film/proof.py scan full.bin.gz scan
```

```bash
python3 engine/film/proof.py strip full.bin.gz strip.png
```

```bash
python3 engine/film/section.py strip.png proof/superpower-section.png
```

```bash
python3 engine/film/codepic.py superpower-engine.glb full.bin.gz proof/superpower-code.png
```

```bash
python3 engine/film/proof_sound.py sound.wav proof.wav
```

```bash
python3 engine/film/proof.py compose frames mesh scan strip.png proof/superpower-proof.mp4 --sound proof.wav
```

The clip of the rear bearing: calculation, motion plan, main view, close-up of the oil film, charts and labels, film:

```bash
python3 engine/rotor/tune.py engine/rotor/result.json
```

```bash
python3 engine/film/bearing_plan.py engine/rotor/result.json plan.json
```

```bash
blender -b --factory-startup -P engine/film/bearing.py -- plan.json pictures 0:150 8
```

```bash
blender -b --factory-startup -P engine/film/bearing.py -- plan.json pictures 0:150 8 1 film
```

```bash
python3 engine/film/bearing_page.py engine/rotor/result.json plan.json pictures pages
```

```bash
ffmpeg -framerate 30 -i pages/p_%04d.png -c:v libx264 -crf 15 -pix_fmt yuv420p proof/superpower-bearing-support.mp4
```

## Sources

- https://boomsupersonic.com/superpower
- https://boomsupersonic.com/flyby/ai-needs-more-power-than-the-grid-can-deliver-supersonic-tech-can-fix-that
- https://www.theflightbrief.com/articles/boom-superpower-core-first-light-off
- https://www.autonocion.com/us/42-megawatt-turbine-core-supersonic-engine/
- https://gasturbineworld.com/airline-engine-company-develops-new-industrial-gas-turbine/
- https://en.wikipedia.org/wiki/Boom_Symphony
