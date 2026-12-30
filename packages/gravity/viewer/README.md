# Gravity Observatory

Offline, interactive visualization of native Blood trajectory outputs. No
gravity calculations are performed in JavaScript: the page renders and
linearly interpolates the saved positions. All coordinates remain in SI, and the
camera and physical radius display can be adjusted independently.

## Build and launch with real native output

From the repository root:

```sh
mkdir -p build
blood build gravity.main -o "$PWD/build/gravity"
./build/gravity --solar-large 384 365 > build/catalog.json
./build/gravity --solar-large 2048 14 > build/massive.json
./build/gravity --solar-tracers 8192 14 > build/tracers.json
python3 packages/gravity/viewer/build_observatory.py build/Gravity_Observatory.html \
    "Catalog=build/catalog.json" "Massive 2048=build/massive.json" "Tracers 8192=build/tracers.json"
```

Open the generated HTML directly in a modern browser. It embeds the complete
gzip-compressed trajectory JSON without quantization and the repository's
planet textures. No internet, local server, or Three.js CDN is needed.
Use Import trajectory to load another native JSON file. The browser can
display up to 20,000 bodies and one million body-frame records.

Controls: drag to rotate, Shift-drag to pan, wheel to zoom, click a body or
search by name to inspect it. Switch inner/outer system views, focus a body,
play/pause, change playback speed, or scrub the timeline. Planet markers may
be exaggerated; the physical-radius setting has a subpixel visibility floor.
Recorded paths are only actual samples, not predicted full Keplerian orbits.

All 384 catalog bodies are displayed in the new large-N exports, including
Pluto, the 343 asteroids and 30 KBOs. Added stress-test bodies are clearly
marked synthetic; the massless mode additionally has no tracer backreaction.
To run the source viewer without embedding, serve packages/gravity with a
local HTTP server and open viewer/observatory.html, then import a trajectory.
The older Three.js viewer is retained at viewer/index.html.

Planet textures: Solar System Scope, CC BY 4.0, as documented in
../textures/ATTRIBUTION.md. The background stars are decorative, not a
measured sky catalog. Saturn's displayed rings and lighting are illustrative.
