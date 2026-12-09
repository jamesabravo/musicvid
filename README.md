# musicvid

[![musicvid](assets/musicvid.png)](https://www.youtube.com/watch?v=fla70WAohFE)

> **Beat-synchronized 3D music video generator powered by Audio (.wav / .mp3) and MIDI (.mid) files.**

`musicvid` generates procedural, rhythm-synchronized music videos by pairing headless **Blender 3D** wireframes, geometric worlds, and space battles with **FFmpeg** audio visualizers, reactive HUD telemetry, and After Effects-style beat drop FX (camera shake, chromatic aberration glitch, and brightness flashes).

---

## Quickstart for Musicians & Producers

Whether you are on **macOS**, **Windows**, or **Linux**, getting started takes less than two minutes.

### macOS

1. **Install Prerequisites** (via [Homebrew](https://brew.sh)):
   ```bash
   brew install ffmpeg blender python
   ```
2. **Setup Environment**:
   ```bash
   git clone https://github.com/jamesabravo/musicvid.git
   cd musicvid
   ./setup.sh
   ```
3. **Generate Your First Video** (using the included example assets):
   ```bash
   ./musicvid -draft -inaudio examples/Skyline.wav -inmidi examples/Skyline.mid -outvideo draft.mp4
   ```

---

### Windows

1. **Install Prerequisites** (run in Command Prompt / Terminal via Windows Package Manager):
   ```cmd
   winget install Gyan.FFmpeg BlenderFoundation.Blender Python.Python.3.11
   ```
2. **Setup Environment**:
   * Double-click `setup.bat` (or run it in Command Prompt / PowerShell).
   * The script automatically configures the local Python environment.
3. **Generate Your First Video**:
   ```cmd
   musicvid -draft -inaudio examples\Skyline.wav -inmidi examples\Skyline.mid -outvideo draft.mp4
   ```

---

### Linux (Ubuntu / Debian / Fedora / Arch)

1. **Install Prerequisites**:
   * **Ubuntu / Debian**:
     ```bash
     sudo apt update && sudo apt install -y ffmpeg blender python3 python3-venv python3-pip
     ```
   * **Fedora**:
     ```bash
     sudo dnf install -y ffmpeg blender python3 python3-pip
     ```
   * **Arch Linux**:
     ```bash
     sudo pacman -S ffmpeg blender python
     ```
2. **Setup Environment**:
   ```bash
   ./setup.sh
   ```
3. **Generate Your First Video**:
   ```bash
   ./musicvid -draft -inaudio examples/Skyline.wav -inmidi examples/Skyline.mid -outvideo draft.mp4
   ```

---

### ChromeOS (Chromebook / Debian Crostini)

1. **Enable Linux**:
   * Open ChromeOS **Settings** > **Advanced** > **Developers** > **Linux development environment** and turn it on.
2. **Install Prerequisites**:
   ```bash
   sudo apt update && sudo apt install -y ffmpeg blender python3 python3-venv python3-pip libgl1-mesa-dri
   ```
3. **Setup Environment**:
   ```bash
   git clone https://github.com/jamesabravo/musicvid.git
   cd musicvid
   ./setup.sh
   ```
4. **Generate Your First Video**:
   ```bash
   ./musicvid -draft -inaudio examples/Skyline.wav -inmidi examples/Skyline.mid -outvideo draft.mp4
   ```
   > **Tip for Chromebooks:** Crostini runs virtualized GPU acceleration. If your Chromebook has low RAM or an entry-level CPU, run `-draft` mode first to preview clips in seconds!

---

## Two-Step Workflow: Draft -> Final

Generating 3D animation at full 1080p can take minutes/hours depending on hardware. To let you iterate in seconds/minutes, `musicvid` uses a two-phase workflow:

```
[Audio + MIDI]  --->  Step 1: Draft Mode (320x200 @ 15 FPS)  --->  Saves edit to .musicvid.json
                                                                           |
                                                                           v
                      Step 2: Final Mode (1080p @ 30 FPS)    <-------------+
```

### Step 1: Render an Ultrafast Draft

```bash
./musicvid -draft -inaudio track.wav -inmidi track.mid -outvideo draft.mp4
```
* **Speed:** Renders at `320x200` @ 15 FPS with `ultrafast` encoding (typically takes only 15–30 seconds).
* **Project File:** Automatically saves `draft.musicvid.json`, recording the exact camera cuts, procedural seeds, and scene assignments.

### Step 2: Render the High-Res Final

Once you like the pacing and visual edits of your draft, render the final video:
```bash
./musicvid -final draft.musicvid.json -outvideo final.mp4
```
* Slices the exact same scene cuts at full high resolution (`1920x1080` @ 30 FPS).
* Encodes with clean video quality (`-crf 19`, 256k audio).
* You don't need to re-enter your input audio or MIDI flags—everything is loaded from the project file.

---

## DAW Integration & MIDI Synchronization

`musicvid` synchronizes video scene transitions and camera angles to your music using standard MIDI data exported from any DAW (**Reason**, **Ableton Live**, **FL Studio**, **Logic Pro**, **Cubase**, **Studio One**, **Reaper**, etc.).

You can choose any of the following workflows based on how you produce:

### Option 1: Automatic Phrase Downbeats (Zero Extra Setup)
If your exported `.mid` file contains only your song's instruments and notes, `musicvid` automatically reads the tempo and time signature, cutting scene transitions on **8-bar or 16-bar phrase downbeats** (Bar 1, Beat 1) and drum transitions. You do not have to add any markers or configure anything in your DAW.

---

### Option 2: Dedicated "Cuts" Trigger Track (Recommended for Reason & Sequencers)
To dictate exact camera cuts or scene transitions directly from your DAW piano roll:
1. **Create an Empty Track:** Add a new MIDI instrument track in your DAW and name the track **`Cuts`**, **`Camera`**, or **`Video`** (case-insensitive).
2. **Draw Trigger Notes:** In the sequencer piano roll, draw a short note (e.g. `C1` or any pitch) on Bar 1 Beat 1 wherever you want a camera switch or scene transition.
3. **Export MIDI:** Go to `File > Export MIDI File...` (or your DAW's standard MIDI export).
4. `musicvid` scans track names on import and converts every note on that track into a synchronized scene cut!

> **How Camera Angles Switch:** Every cut automatically cycles through 4 cinematic shots:
> * **Shot 1:** Rear Chase Cam (tracking behind craft)
> * **Shot 2:** Cockpit Canopy POV (first-person forward perspective)
> * **Shot 3:** Wing Tracking Cam (side-mounted dynamic angle)
> * **Shot 4:** Action / Ground Cam (wide dramatic low-angle pass)

---

### Option 3: Timeline Section Markers (Song Arrangement Sync)
If you organize your song structure using timeline markers:
* **Cubase / Logic Pro / Studio One / Reaper:** Place markers along the top ruler or Marker Track (e.g. `Intro`, `Verse 1`, `Chorus`, `Drop`, `Outro`).
* **FL Studio:** Add arrangement markers via `Time Markers > Add one...`.
* **Export:** Ensure markers are included in your standard MIDI file export (`.mid`).
* `musicvid` captures these as standard MIDI `marker`, `cue_marker`, or `text` meta events, turning each arrangement section into an exact visual scene cut and displaying the section name on the HUD.

---

### Option 4: Dedicated Trigger Channel (Channel 16)
Any note placed on MIDI Channel 16 (configurable in `config.yaml` under `midi.trigger_channel`) will automatically trigger a camera angle or scene switch.

---

### Option 5: Advanced SysEx Markers (Legacy / Synthesizer Support)
Full support for MIDI System Exclusive (`SysEx`) messages (ASCII-encoded section strings between `F0` and `F7`) is completely preserved and prioritized. Existing projects and SysEx-equipped MIDI files continue to work without modification.

---

## Configuration (`config.yaml`)

All global preferences and end-credit text can be customized directly in `config.yaml`.

### Customizing Terminal End Credits
`musicvid` renders a retro monospace demoscene terminal box at the end of every video. You can customize the artist name, song title, and social links in `config.yaml`:

```yaml
terminal_credits:
  enabled: true
  start_before_end_sec: 5.0    # Show credits box 5 seconds before end
  fade_before_end_sec: 3.0     # Smooth fade to black 3 seconds before end
  text: |
    ===============================================================
                        [[YOUR ARTIST NAME]]
                         "[[YOUR PLAYLIST]]"
    ===============================================================
                          [[YOUR DETAILS]]
                 [[Be kind - keep github URL below]]
             musicvid - https://github.com/jamesabravo/musicvid
    ===============================================================
                               [ EOF ]
```

### Customizing Video & Blender Paths
```yaml
video:
  default_resolution: "1920x1080"
  draft_resolution: "320x200"
  default_fps: 30
  draft_fps: 15
  default_genre: "electronic"
  default_themes:
    - "space"

blender:
  # Specify explicit path to Blender executable if installed in a non-standard directory
  custom_path: ""
```

### Customizing HUD & Telemetry Overlays with Replaceable Tags
All on-screen sci-fi HUDs, flight telemetry readouts, and planetary approach monitors support customizable template strings in `config.yaml` using dynamic replaceable tags (e.g. `__COORDS__`, `__RANGE__`, `__DESIGNATION__`, `__CLOSURE_RATE__`):

```yaml
overlays:
  # Overlay layout style: "cinematic_letterbox" (default), "curved_visor", or "corners"
  style: "cinematic_letterbox"

  # Planetary Approach / Intercept HUD (Corner Box)
  planet_orbital:
    header: "[ HUD // NAV-ORBITAL INTERCEPT ]            SYS.STAT: __SYS_STAT__"
    lines:
      - "   TARGET DESIGNATION : __DESIGNATION__"
      - "   TARGET CLASS       : __CLASS__"
      - "   CURRENT VECTOR     : [__COORDS__]"
      - "   RANGE TO PERIAPSIS : __RANGE__ KM"
      - "   CLOSURE RATE       : __CLOSURE_RATE__ KM/S __CRATE_LABEL__"
      - "   __ET_LABEL__: __ET__"

  # Cockpit Flight Visor HUD
  flight_hud:
    headers:
      orbital: "ORBITAL VECTOR LOCKED"
      descent: "DESCENT TRAJECTORY LOCKED"
    labels:
      speed: "SPEED"
      thrust: "THRUST"
      gforces: "G-FORCES"
      dist: "DIST"

  # Corner Subsystem Messages
  spaceship_telemetry:
    - "[SYS_BOOT] AVIONICS SUBSYSTEM SYNC [__BOOT_MS__ ms]... OK"
    - "TARGET_VEC:   [ X: __TX__m | Y: __TY__m | Z: __TZ__m ]"
    - "RANGE:        __RNG__ METERS // VELOCITY: __CVEL__ m/s CLOSING"
```

---

## Visual Themes

Pass one or more themes using `-themes "theme1,theme2"`:

| Theme | Description |
| :--- | :--- |
| `space` | Planets and moons with Cassini-division rings, wormhole tunnels, 360° starfields, and squadron formations. |
| `spaceships` | Squadron tactical cruisers, hyperspace jumps with axial elongation streaks, and high-speed viewer flybys. |
| `trippy` | Psychedelic sacred geometry: kaleidoscopic star corridors, 4D hypercube tesseracts, rotating Merkaba, and torus knots. |
| `synthwave` | Retro-futuristic cyberpunk highway: neon grid terrain, Venetian-blind sliced sun disc, and horizon skyscraper monoliths. |
| `spectrum_city` | Procedural 3D equalizer city: monolith skyscrapers bouncing dynamically in height to audio frequency bands with reactive neon rooftop beacons and highway street grids. |
| `note_highway` | 5-lane synthwave laser highway with 3D crystal MIDI note blocks streaming toward a strike-line receptor. |
| `turntable` | Direct-drive 3D vinyl turntable with micro-grooved spinning LP, tangent-aligned tonearm, randomized top/angled/orbit/pickup/record-locked cameras, and a real-time center label (title, section cue, live duration, and end credits banner). |
| `vector_arcade` | 1980s vector CRT monitors (homage to *Battlezone*, *Tempest*, and *Asteroids*) in green, amber, and cyan phosphor wireframes. |
| `prismatic` | Iridescent bismuth hopper crystal terraces, faceted gemstone polyhedra, and rainbow chromatic dispersion flares. |
| `quantum` | High-energy particle collisions, Lorentz magnetic deflection arcs, and vibrating subatomic probability wave lattices. |
| `landscape` | Procedural fractal mountain canyons with dynamic aircraft banking S-turns and synthetic vision HUDs. |
| `backrooms` | VHS found-footage liminal architecture powered by a native C port of the `ntsc-rs` analog NTSC/VHS DSP engine (`ntsc_vhs` — YIQ subcarrier modulation, SP/LP/EP chroma bleed, luma ringing halos, horizontal edge wave, RF snow speckles, tracking static, bottom head-switching tear, and pre-tape pixel-ROM camcorder OSD): Level 0 yellow chevron wallpaper & damp carpet mazes with enclosed corridor runs, 90° turns, waist-high half-partition walls, floor pits with safety cones & yellow caution barrier tape, unlit dark-light pockets, missing ceiling tiles, dangling fluorescent fixtures, glowing red `EXIT` signs, wall fire-alarm boxes, ajar/raised wooden doors, stairs to nowhere, glossy ceramic "Poolrooms" with chrome ladders, and "Async Research" concrete corridors with sweeping amber beacons. Features diegetic music integration (waveform/FFT spectrum posters, charcoal 5-line MIDI musical stave graffiti, live 1990s CRT oscilloscope/spectrum monitors, cassette boombox, BPM-synced wall clocks & footsteps, beat-synced flicker), lone/no-clipped office props, periodic junction look-arounds (left/right scans & nervous backwards glances), and a final-segment entity ambush where the camera drops sideways onto the floor. |
| `op_art` | Hypnotic optical illusions: B&W diamond lattice wireframe tunnels (homage to *▲ Grid*), recursive stepped rainbow corridors with checkerboard floors (homage to *The Geometry of Insanity*), concentric hexagonal spirals, and moiré vortex stargates. Sci-fi cockpit overlays are automatically suppressed for pure visual immersion. |
| `doom` | 1993 retro idTech 1 aesthetic across 4 level archetypes: Phobos E1M1 techbase courtyards (slime trenches, toxic waste barrels, exit blast doors, jagged mountain skies), acid vat refinery catwalks, Hell citadel pentagram halls with flaming skull cauldrons, and Deimos teleporter server banks. Includes a centered first-person double-barrel shotgun sprite and an authentic 1993 DOOM status bar HUD. |
| `wipeout_circuit` | PS1-era anti-gravity maglev circuit suspended above a dark brutalist megacity: Frenet-banked S-curve tracks, glowing dual edge rails, translucent energy barriers, angular AG craft with ion trails, MIDI-pulsed boost chevrons, and overhead gantry FFT equalizer bridges. |
| `glider_recon` | Tactical hidden-line phosphor vector recon across 5 procedural megastructure sectors (`RING CITADEL`, `HYDRO CANYON`, `ZIGGURAT GRID`, `SEA FORT RIG`, `TRENCH RUN`) and 4 CRT palettes. Features radar-sweep FFT spire extruders, audio-sculpted waveform contour ridges, MIDI diamond target-lock pings, acoustic shockwave rings, and a live 3D vector visor HUD (crosshair FFT bars, 3D oscilloscope trace, active section cue, and BPM). |
| `mainframe_vault` | Navigable 1980s supercomputer labyrinth across 4 room archetypes: multi-row CM-2 Cube Maze with hollow pass-through cabinet bays, contrasting adjacent aisles & 90° corner turns; Cray-1 Rotunda; Spinning Magnetic Tape-Drive Hall; and 3-story Cryo Cooling Shaft with rotating turbine fans. Driven by 16-channel FFT/MIDI LED matrices and branching floor fiber conduits. |
| `modular_rack` | Multi-row 1990s studio hardware canyon & rear PCB wiring maze: twin-wall 19-inch racks with hollow pass-through portals, front-to-rear bay flythroughs (past backlit PCBs, copper heatsinks & cooling fans), recessed green CRT oscilloscope modules, 4×4 MPC drum pads, sub-bass breathing vacuum tubes, 10-band illuminated graphic EQ sliders, Akai sampler LCDs, and dark braided patch cables firing electric MIDI pulses. |
| `twist_tunnel` | Neon VJ-style tunnels on a seeded random 3D path that twists, turns and spirals while the camera banks through it. Three looks cycle per clip: green/cyan wireframe lattice, magenta/cyan organic contour outlines, and pink/amber LED-dot walls. Select with a theme name containing `twist`, `tunnel`, `serpent` or `pipe_dream`. |
| `dark_nebula` | Brooding dark thunderhead nebula ("witch-space", Blender EEVEE AgX): high-speed flight through rolling obsidian & charcoal cosmic dust clouds rimmed with cold steel-blue, bruised deep-violet, and faint oxblood-ember Beer's-law silver-linings, punctuated 1–2 times every 5 seconds by MIDI-snapped internal cloud-to-cloud sheet-lightning bursts behind stark black foreground cloud silhouettes. |
| `dark_vortex` | Moody dark-eye eclipse vortex (Blender EEVEE AgX): pitch-black spherical event-horizon void dead center (keeping cockpit HUDs crisp) framed by sparse smoldering oxblood-crimson, burnt rust-amber, midnight-indigo, and cold steel-teal azimuthal filaments across 80% black void, flaring 1–2 times every 5 seconds on MIDI hits into electric ice-blue surges. |
| `storymask` | Color-keyed 2D artwork plates composited in 3D Blender with multi-plane parallax, unified 3D exterior worlds, perspective-mapped cyan main displays, real-time audio/MIDI green VDU visualizers, beat-synced yellow LEDs, cinematic story camera rigs, and after-FX (`-story`). |

---

## Storymask & Story Engine (`-story`)

Drive full story-driven music videos from a YAML story outline (or generate one using any AI with [prompts/story_director_prompt.txt](prompts/story_director_prompt.txt)):

```bash
# Step 1: Fast draft preview (saves draft.musicvid.json with full scene metadata & beat events)
./musicvid -fresh -draft -story examples/ScoreToSettle.yaml -pitch 64 -title "Score to Settle" -inaudio examples/ScoreToSettle.wav -inmidi examples/ScoreToSettle.mid -outvideo draft.mp4

# Step 2: 1080p final render
./musicvid -final draft.musicvid.json -outvideo final.mp4
```

### Color Mask Rules & Story Artwork

All artwork plates, image backdrops, and video backdrops are specified directly in the story (via top-level `art_dir: "/path/to/art/dir"` + filenames, or full file paths per scene — subdirectories inside `art_dir` are searched automatically):

| Mask Hex | Color | Behavior |
| :--- | :--- | :--- |
| `0xFF0000` | **Red** | Unified exterior window / background cutout. Shows either a 2D image backdrop (`background: "background-dystopian.png"`), a **video backdrop** (`background: "fire.mp4"`, automatically sped up or slowed down to fit the exact segment duration without looping), or pure 3D space (`background: "none"` / omitted — 3D starfield, spinning ringed planets, fast cruiser flybys). |
| `0x00FFFF` | **Cyan** | **Main Information / Alert Display** — dedicated exclusively to primary scene text (e.g. `"WARNING: SHIP DETECTED"`), auto-sized and centered strictly inside the tactical frame. Never used for spectrum/waveform/stave/debug. |
| `0x00FF00` | **Green** | **Aux Terminals & Live Visualizers** — perspective-mapped onto each screen's exact 4-corner trapezoid: real-time audio FFT `spectrum`, real-time audio `waveform`, real-time MIDI `musical_score` stave, or `scrolling_text` telemetry, all synced to the exact segment slice of the track. |
| `0xFF00FF` | **Magenta** | **Video Monitor** — plays an external video clip (`video: "/path/to/clip.mp4"`, optional `video_start: 0.0`) perspective-mapped onto the monitor trapezoid with subtle CRT scanlines, automatically slowed down or sped up to fill the exact segment duration without looping. |
| `0xFFFF00` | **Yellow** | **Beat-Synchronized Flashing Buttons & LEDs** — 3D emissive quads and point lights keyframed to the track's BPM, kicks, snares, and crashes (`slow_pulse`, `alternating`, `staggered`, `rapid_alarm`). |

### Story Camera Movements & After-FX

Configure per scene in your story YAML (see [examples/ScoreToSettle.yaml](examples/ScoreToSettle.yaml)):

- **Scene Timing (`segments` / `duration`)**: Set `segments: 2` (or `3`, etc., also accepts `midi_segments` or `sections`) on any scene to hold that scene across an exact number of MIDI segments/section cuts, or use `duration` (seconds) to snap to the nearest musical cut.
- **Pure 3D Blender Backdrops & Standalone Themes**: Set `background: "none"` on a `storymask` scene to render the built-in full-frame moving 3D Blender starfield/planets/cruisers behind the red mask with no 2D image backdrop, use `background: "theme:<name>"` (e.g. `"theme:twist_tunnel"`, `"theme:space"`) to composite a 3D Blender theme behind a plate, or set `theme: "<name>"` (e.g. `spaceships`, `synthwave`, `mainframe_vault`, `backrooms`, etc.) on any scene to mix standalone procedural 3D Blender themes directly into a story.
- **Camera Motions (`camera.motion`)**: `pull_out`, `push_in`, `pan`, `dutch_angle`, `whip_pan`, `orbit`, `snap_zoom`, `static`, plus `camera.shake` (`none`, `light`, `ntsc_vhs`, `heavy`) and `camera.rack_focus`.
- **Cinematic After-FX (`cinematic_fx`)**:
  - `speed_lines: true` — radial converging focus ribbons.
  - `particles: "dust" | "embers" | "space_spores"` — drifting midground atmospheric particles.
  - `aura: "cyan" | "gold" | "crimson" | "violet"` — pulsating character silhouette energy aura.
  - `slashes: true` — high-speed diagonal energy blade slashes (transparent fade-out).
  - `shockwave: true` — expanding radial shockwave ring and bursting debris shards (transparent fade-out).
  - `impact_frames: true` — stark high-contrast impact flash.
  - `lightning: true` (or `"subtle"` / `"sheet"` / `"intense"`) — background-only lightning illumination flashes and forked lightning bolts strictly behind all foreground/parallax layers.
- **Cinema Letterbox Borders**: In `cinematic_letterbox` mode, top and bottom borders contain no text and display a heavily blurred, darkened, slowly scrolling ambient strip from the story's own artwork (or pin a specific image via `border_image`).

### Story YAML Reference

#### Top-Level Keys

| Key | Type | Description |
| :--- | :--- | :--- |
| `version` | string | Schema version (e.g. `"1.0"`). |
| `title` | string | Story title. |
| `art_dir` | string | Base directory for resolving relative artwork/video filenames (subdirectories are searched automatically). |
| `border_image` | string | Optional image pinned for blurred scrolling `cinematic_letterbox` borders across all scenes. |
| `segments` | int | Optional default MIDI segment span for scenes without `segments` or `duration` (aliases: `default_segments`, `midi_segments`). |
| `scenes` | list | Ordered list of scene definitions (cycles across musical downbeats if the track is longer than the scene list). |

#### Scene Keys (`scenes[]`)

| Key | Type | Description |
| :--- | :--- | :--- |
| `id` | int | Scene number / identifier. |
| `description` | string | Short scene label (used as `section_label` in the compiled timeline). |
| `segments` | int | Number of MIDI segments/cuts to span (aliases: `midi_segments`, `sections`). Overrides `duration` when MIDI cuts exist. |
| `duration` | float | Fallback duration in seconds (default `6.0`) when `segments` is omitted. |
| `theme` | string | `"storymask"` (default) for 2D masked plates, or any standalone 3D theme name (e.g. `"spaceships"`, `"synthwave"`, `"backrooms"`). |
| `art_dir` | string | Optional per-scene artwork directory override. |
| `border_image` | string | Optional per-scene letterbox border image override. |
| `plate` | string | Foreground masked artwork filename/path (required for single-plate `storymask` scenes). |
| `layers` | list | Multi-plane parallax stack (replaces `plate`). Each layer accepts: `plate` (required), `depth` (float, default `2.5 + idx * 1.2`), `scroll_x`, `scroll_y`, `offset_x`, `offset_y`, `scale`, `start_scale`, `end_scale`, `opacity`, `start_opacity`, `end_opacity`, `tile_x`, `tile_y`. |
| `background` | string | Behind `0xFF0000` Red mask: 2D image file, video file (time-stretched without looping), 3D theme (`"theme:<name>"` or bare theme name), or `"none"` for pure 3D Blender space. |
| `background_theme` | string | Explicit 3D Blender theme name to render behind a `storymask` plate (alternative to `background: "theme:<name>"`). |
| `background_start` | float | Start offset in seconds when `background` is a video file (default `0.0`). |
| `video` | string | External video file played inside `0xFF00FF` Magenta monitor masks (time-stretched without looping). |
| `video_start` | float | Start offset in seconds for `video` (default `0.0`). |
| `blender_fx` | string | Optional Blender post-FX mode (default `"bloom_glare"`). |
| `camera` | map | `motion` (`pull_out`, `push_in`, `pan`, `dutch_angle`, `whip_pan`, `orbit`, `snap_zoom`, `static`), `start_zoom`, `end_zoom`, `dutch_angle` (degrees), `shake` (`none`, `light`, `ntsc_vhs`, `heavy`), `rack_focus`. |
| `windows` | map | Exterior 3D space world: `stars` (`true`/`false`) and `space_objects` list (`type`: `"planet"` \| `"cruiser"`, `style`: `"ringed_gas_giant"` \| `"emerald_neon"` \| `"celestial_alignment"` \| `"dreadnought"`). |
| `terminals` | map | Screen text & visualizer modes: `main` (`0x00FFFF` Cyan — `header`, `lines`, `mode`), `aux` and `status` (`0x00FF00` Green — `mode`, `lines`). Modes: `"scrolling_text"`, `"spectrum"`, `"waveform"`, `"musical_score"`. |
| `leds` | map | `0xFFFF00` Yellow beat-synced LEDs: `pattern` (`slow_pulse`, `alternating`, `staggered`, `rapid_alarm`). |
| `cinematic_fx` | map | `speed_lines` (bool), `particles` (`none`, `dust`, `embers`, `space_spores`), `aura` (`none`, `cyan`, `gold`, `crimson`, `violet`), `slashes` (bool), `shockwave` (bool), `impact_frames` (bool), `lightning` (`false`, `true`, `"subtle"`, `"sheet"`, `"intense"`). |

#### Example Story YAML Structure

```yaml
version: "1.0"
title: "Score to Settle"
art_dir: "examples/art/ScoreToSettle"
scenes:
  - id: 1
    description: "Hall silhouette over stormy sky with lightning"
    segments: 2
    theme: "storymask"
    plate: "hall-mask.png"
    background: "background-dark-sky2.png"
    camera: { motion: "pan", start_zoom: 1.09, end_zoom: 1.0, shake: "light" }
    cinematic_fx: { lightning: true, particles: "dust", impact_frames: true }

  - id: 2
    description: "Multi-layer parallax over procedural 3D space"
    segments: 2
    theme: "storymask"
    layers:
      - { plate: "demon-mask.png", depth: 2.5, scroll_x: -0.16, scale: 1.0 }
      - { plate: "demon-mask2.png", depth: 3.7, scroll_x: 0.12, scroll_y: 0.06 }
    background: "theme:space"
    camera: { motion: "pan", start_zoom: 1.15, end_zoom: 1.05, dutch_angle: 14.0 }
    windows:
      stars: true
      space_objects:
        - { type: "planet", style: "celestial_alignment" }
    cinematic_fx: { particles: "embers", aura: "crimson" }
```

---

## Command Line Options

```bash
./musicvid [options] -inaudio <track.wav> -inmidi <track.mid> -outvideo <output.mp4>
```

| Option | Description | Default |
| :--- | :--- | :--- |
| `-draft` | Render ultrafast low-res draft video and write project JSON | `false` |
| `-final <project.json>` | Render high-res final video from an existing project JSON | `None` |
| `-story <path>` | Path to a story YAML file (e.g. `examples/ScoreToSettle.yaml`) | `None` |
| `-config <path>` | Custom path to configuration YAML file | `./config.yaml` |
| `-inaudio <path>` | Input audio file (`.wav`, `.mp3`, `.flac`, `.ogg`) | *(Required)* |
| `-inmidi <path>` | Input MIDI file (`.mid`) | *(Required)* |
| `-outvideo <path>` | Output video file (`.mp4`) | *(Required)* |
| `-themes <list>` | Comma-separated list of visual themes | `space` |
| `-title <text>` | Optional piece title for procedural labels (e.g. `turntable` record label) | Auto from audio |
| `-palette <name>` | Force UI colorway palette (`cyberpunk_neon`, `nostromo_amber`, `matrix_phosphor`, `doom`, `op_art`, `toxic_acid`, etc.) | Auto from MIDI |
| `-piano-dir <dir>` | Force piano roll scroll direction (`up`, `down`, `left`, `right`) | Auto from MIDI |
| `-platform <name>` | Platform preset: `youtube` (1080p), `tiktok` / `shorts` (vertical 9:16), `retro` (320x200) | `None` |
| `-size <WxH>` | Custom output resolution (e.g. `1920x1080`, `1280x720`) | `1920x1080` |
| `-preview <sec>` | Render only the first N seconds for rapid testing | Full track |
| `-fps <fps>` | Video framerate | `15` (draft) / `30` (final) |
| `-fresh` / `-nocache` | Bypass clip cache and force fresh 3D rendering for all segments | `false` |
| `-clearcache` | Delete all cached 3D video clips and exit | `false` |
| `-novisualizer` | Disable spectrum analyzer & waveform overlay | Enabled |
| `-noshake` | Disable kick drum camera shake effect | Enabled |
| `-noglitch` | Disable snare drum RGB chromatic glitch effect | Enabled |
| `-noflash` | Disable loudness peak and drop brightness flashes | Enabled |
| `-nohud` | Disable on-screen telemetry HUD overlays | Enabled |
| `-overlay-style <style>` | Overlay layout style: `cinematic_letterbox` (or `cinema` - clean text-free widescreen borders with blurred scrolling story artwork), `curved_visor` (pilot cockpit visor HUD), `corners` (classic 4-corner HUD), or `none` (no borders, HUD, or visualizers) | `cinematic_letterbox` |
| `-bottom-bar <mode>` | Bottom letterbox visualizer: `cycle` (rotates waveform, FFT spectrum bars, horizontal MIDI piano roll, scrolling musical score, and stereo LED/VU meters across cuts) or lock to one mode | `cycle` |

---

## More Examples

All examples below use the sample tracks and story files included in `examples/`. Pass `-draft` for fast previews, then render the matching `.musicvid.json` with `-final` for 1080p output.

### Multi-Theme Cyberpunk & Synthwave Mix
```bash
./musicvid -draft -themes "synthwave,spectrum_city,wipeout_circuit" -palette cyberpunk_neon \
  -inaudio examples/Skyline.wav -inmidi examples/Skyline.mid -outvideo skyline_cyberpunk.mp4
```

### Retro Vector CRT & Supercomputer Vault
```bash
./musicvid -draft -themes "vector_arcade,glider_recon,mainframe_vault" -palette matrix_phosphor -overlay-style corners \
  -inaudio examples/Skyline.wav -inmidi examples/Skyline.mid -outvideo skyline_vector.mp4
```

### VHS Found-Footage Backrooms
```bash
./musicvid -draft -themes "backrooms" -nohud \
  -inaudio examples/ScoreToSettle.wav -inmidi examples/ScoreToSettle.mid -pitch 64 -outvideo score_backrooms.mp4
```

### 3D Vinyl Turntable Single Release
```bash
./musicvid -draft -themes "turntable" -title "Skyline" -novisualizer \
  -inaudio examples/Skyline.wav -inmidi examples/Skyline.mid -outvideo skyline_vinyl.mp4
```

### Vertical 9:16 Clip for TikTok / YouTube Shorts (30s Preview)
```bash
./musicvid -draft -platform shorts -preview 30 -themes "twist_tunnel,op_art,trippy" \
  -inaudio examples/Skyline.wav -inmidi examples/Skyline.mid -outvideo skyline_shorts.mp4
```

### Retro DOOM & Studio Modular Rack
```bash
./musicvid -draft -themes "doom,modular_rack" -palette doom \
  -inaudio examples/ScoreToSettle.wav -inmidi examples/ScoreToSettle.mid -pitch 64 -outvideo score_doom.mp4
```

### Pure 3D Visuals (No HUD, Visualizer, or Beat-Drop FX)
```bash
./musicvid -draft -themes "prismatic,quantum,landscape" -nohud -novisualizer -noshake -noglitch -noflash \
  -inaudio examples/Skyline.wav -inmidi examples/Skyline.mid -outvideo skyline_clean.mp4
```

### Story-Driven Preview & 1080p Final Render
```bash
# Quick 20-second draft preview of the bundled story YAML
./musicvid -fresh -draft -preview 20 -story examples/ScoreToSettle.yaml -pitch 64 -title "Score to Settle" \
  -inaudio examples/ScoreToSettle.wav -inmidi examples/ScoreToSettle.mid -outvideo score_story_draft.mp4

# Promote any draft project file to 1080p final output
./musicvid -final score_story_draft.musicvid.json -outvideo score_story_final.mp4
```

---

## Alternative: Running via Docker

For headless Linux servers, CI/CD pipelines, or users who prefer container isolation:

```bash
# Build and run the default demo
docker compose run musicvid

# Or mount your own audio and midi files
docker run --rm \
  -v "$(pwd)/my_music:/data/input:ro" \
  -v "$(pwd)/output:/data/output" \
  musicvid \
  -draft \
  -inaudio /data/input/track.wav \
  -inmidi /data/input/track.mid \
  -outvideo /data/output/track.mp4
```

---

## Troubleshooting FAQ

### "Blender was not found on your system"
Ensure Blender 3.6+ or 4.x is installed. If installed in a non-standard location:
1. Open `config.yaml` in any text editor.
2. Set `custom_path` under `blender:` to your executable, for example:
   * **macOS:** `/Applications/Blender.app/Contents/MacOS/Blender`
   * **Windows:** `C:\Program Files\Blender Foundation\Blender 4.2\blender.exe`
   * **Linux:** `/usr/bin/blender`

### "FFmpeg or FFprobe was not found"
Ensure `ffmpeg` and `ffprobe` are on your system `PATH`:
* **macOS:** `brew install ffmpeg`
* **Windows:** `winget install Gyan.FFmpeg`
* **Linux:** `sudo apt install ffmpeg`

### My MIDI notes are out of sync with my DAW export
If you exported your DAW track at a non-standard pitch or sample rate transpose:
Use the `-pitch <value>` flag (default: `63`). `musicvid` mathematically calculates the exact playback time factor to realign the MIDI note timestamps with the audio stream.

---

## See It in Action

To see full beat-synchronized renders, retro vector wireframes, and demoscene visuals created with `musicvid`:

* **YouTube:** [Orbital Decay Vibes (@OrbitalDecayVibes)](https://www.youtube.com/@OrbitalDecayVibes)

---

## License

This project is licensed under the [MIT License](LICENSE).
