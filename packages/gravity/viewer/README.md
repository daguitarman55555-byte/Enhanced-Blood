# Solar system trajectory viewer

From the repository root, build the native Blood solver and generate a trajectory:

```sh
mkdir -p build
blood build gravity.main -o "$PWD/build/gravity"
./build/gravity --solar-system 365 > build/solar-system.json
cd packages/gravity
python3 viewer/fetch_textures.py
python3 -m http.server 8000
```

Open http://localhost:8000/viewer/ and load the generated
`build/solar-system.json` using the file picker. The bundled
`viewer/initial_state.json` contains the JPL Horizons starting state
(JD 2460676.5 TDB) and `initial_preview.json` is an immediate single-frame
preview. The data script regenerates these snapshots from the pinned observation
record. Optional `--refresh PATH` writes a separate candidate observation
archive; update native `solar.blood` deliberately if changing initial
conditions. The default native solver integrates Pluto, 40 asteroids and 30 Kuiper
Belt objects as invisible perturbers, with a 36-point prescribed ring;
the ten displayed bodies remain unchanged. The JSON records the
integrated body count and model label. `--solar-system-fast` produces a
lower-cost preview; `--solar-system-pa-integrated` integrates the ring
particles themselves. See the gravity package README for limitations.

Positions are in meters. Frames are one simulated day apart; playback is
30 samples/sec, not physical real time. Planet radii are exaggerated.
Orbit controls: drag, scroll, right-drag. The viewer only displays native
solver trajectories; the WebGL renderer does not compute gravity.
Internet is required for the Three.js CDN. Eleven realistic Solar System Scope
textures are bundled locally; the verified manifest pins their bytes and the
fetch script restores a missing or modified file from Wikimedia Commons.
Saturn ring UVs follow radial distance, with the bundled transparent ring map.
See `../textures/ATTRIBUTION.md` and the manifest for CC BY 4.0 attribution.
