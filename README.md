# Rave Blueprint Engine (`rave_blueprint_engine`) — Complete User Guide & Studio Manual

## 1. System Overview & Architecture

`rave_blueprint_engine` is a lightweight, DAW-agnostic, seed-driven **Rave Arrangement Engine & Groovebox Console** whose entire user interface lives inside **LibreOffice Calc** (`Rave_Arrangement_Console.ods`).

It pairs directly with **`lmms_custom` (v2.2.1-studio)**—or any standard MIDI DAW—through three zero-bloat outputs:
1. **Live Direct UDP MIDI Stream (`127.0.0.1:9900`):** Streams real-time notes, ratchets, pitch-bend dives, MIDI Clock (`0xF8`), and multi-CC performance macros straight into `lmms_custom`'s `UdpMidiBridge` with zero third-party kernel drivers.
2. **Native Studio Blueprint (`song_blueprint.json` v2.0):** Materializes a complete project inside `lmms_custom` via **File → Import Rave Blueprint (.json)...** (`BlueprintImporter v2.0`), automatically instantiating your custom synths, Mixer FX chains, MPE pitch slides, arrangement markers, and native automation tracks.
3. **Portable Standard MIDI (`output.mid`):** Exports multi-channel MIDI (`GM_CHANNEL_10` or `SPLIT_TRACKS_C5`) for dragging into any external DAW.

---

## 2. One-Time Installation & Setup

### Step 1: Clone the Repository & Install Python Dependencies
```bash
git clone <repo-url>
cd rave_blueprint_engine
pip install -r requirements.txt
```

### Step 2: Register the LibreOffice Calc Macro
Run the installer script once to copy `rave_calc_macro.py`, `engine/`, and `configs/` into LibreOffice's user Python scripts folder (`%APPDATA%\LibreOffice\4\user\Scripts\python\` on Windows or `~/.config/libreoffice/4/user/Scripts/python/` on Linux):
```bash
python calc_ui/install_macro.py
```

### Step 3: Enable Macros in LibreOffice Calc
1. Open LibreOffice Calc → **Tools → Options → LibreOffice → Security → Macro Security...**
2. Set security level to **Medium** (prompts you to click *Enable Macros* when opening `Rave_Arrangement_Console.ods`).
3. Open `calc_ui/Rave_Arrangement_Console.ods`.

*(Note: If LibreOffice's bundled Python lacks `mido`, `LMMS_DIRECT_UDP (127.0.0.1:9900)` still works natively using Python's built-in `socket` library—zero external packages required).*

---

## 3. End-to-End Studio Workflow (`Calc` → `lmms_custom`)

### Phase A: Dial In Era, Harmony & Runtime (`Global_Config` Tab)
1. **Pick a One-Click Era Preset:**
   - **`[ 94 PROTO-TRANCE / BALEARIC ]`**: `138 BPM`, `Dorian`, `Swing 0.50`, `Target_Syncopation 0.22`, enables `trance_gate_chops` + `parallel_sampler_planning`.
   - **`[ 92 UK BREAKBEAT HARDCORE ]`**: `158 BPM`, `Dorian`, `Swing 0.54`, `Target_Syncopation 0.48`, enables `parallel_sampler_planing`.
   - **`[ 94 DARKSIDE JUNGLE ]`**: `170 BPM`, `Phrygian`, `Swing 0.53`, `Target_Syncopation 0.62`, enables `jungle_gap_bloom` + `tape_brake_turnarounds`.
   - **`[ 97 DUTCH GABBER / HARDCORE ]`**: `175 BPM`, `Locrian`, `Swing 0.50`, `Target_Syncopation 0.18`, enables `parallel_sampler_planning` + `tape_brake_turnarounds`.
   - **`[ 92 BELGIAN HOOVER RAVE ]`**: `145 BPM`, `PhrygianDominant`, `Swing 0.50`, `Target_Syncopation 0.30`, enables `reese_detune_drift` + `neapolitan_bII_cadence`.
   - **`[ 89 DETROIT / CHICAGO ACID ]`**: `128 BPM`, `MinorPentatonic`, `Swing 0.56`, `Target_Syncopation 0.42`.
   - **`[ 98 GOA / CARNIVAL ACID ]`**: `144 BPM`, `HungarianMinor`, `Swing 0.50`, `Target_Syncopation 0.28`.
2. **Set Track Length (`Total_Bars` or `Target_Duration`):**
   - Click **`[ 64 BARS (1-ACT) ]`**, **`[ 128 BARS (2-ACT) ]`**, **`[ 256 BARS (3-ACT) ]`**, or **`[ 512 BARS (12-MIN EPIC) ]`**.
   - **Or type an exact runtime (`mm:ss`)** into `Target_Duration` (e.g., `12:00` at `170 BPM`) and click **`[ FIT BARS TO TARGET TIME ]`**. The engine snaps to the nearest 8-bar musical phrase multiple (`512 Bars` = `12:03` actual runtime) and automatically adapts the song structure via `AUTO_BY_LENGTH`:
     - **`< 104 Bars` (1-Act Edit):** `Intro → Buildup → Drop 1 → Mini-Break → Climax → Outro`.
     - **`104–248 Bars` (2-Act Club Mix):** `DJ Intro → Build → Drop 1 → Breakdown → Riser → Drop 2 Peak → DJ Outro`.
     - **`256–512 Bars` (3-Act Epic Journey):** Adds **Act II** (Deep Breakdown, Key Shift & Peak Drop 2) and **Act III** (Stripped Acid Workout Bridge, Fakeout Drop, Octave-Lifted Drop 3 Climax & DJ Mix-Out).
3. **Optional Genre & Beat Hybridization:**
   - Set `Primary_Genre` (e.g., `proto_trance`) and `Beat_Hybrid_Genre` (e.g., `jungle`), set `Hybrid_Blend` (`0.0–1.0`), and enable `Trajectory_Evolution = TRUE` so the groove morphs across Acts I → III.
   - Use `Rhythm_Grid_Filter` (`STRICT_4X4`, `STRICT_2STEP_BREAK`, `NO_TRIPLETS`) to automatically gray out conflicting drum hits in `Pattern_Step_Grid` without deleting them.

### Phase B: Generate, Snapshot & Sculpt (`Global_Config` → `Timeline_Matrix`)
1. Click **`[ GENERATE FULL TRACK ]`** (or **`[ RANDOMIZE SEED & ROLL ]`**).
2. **Save a Snapshot (`[ SAVE A ]`):** Before experimenting, save your baseline arrangement into Slot A (`Snapshot_Store` holds 4 full A/B/C/D states).
3. **Partial Re-Rolls & Groove Rotation:**
   - Love the breakbeat but want a new acid line? Click **`[ RE-ROLL ACID & MELODY ]`**.
   - Want to shift Euclidean percussion phase by 1 sixteenth-note? Click **`[ ROTATE GROOVE +1 ]`**.
   - Want to test a wild hybrid variation? Save to **`[ SAVE B ]`** and A/B compare **`[ LOAD A ]`** vs **`[ LOAD B ]`**.
4. **Bar-by-Bar Editing (`Timeline_Matrix` Tab):**
   - Each column represents **1 Bar (16 steps)** with bold vertical hypermetric gridlines every **8 bars** and extra-thick borders every **32 bars**.
   - Click any channel cell (`ch_drums`, `ch_acid_main`, `ch_acid_grimy`, `ch_sub`, `ch_rave_stab`, `ch_melody`, `ch_pads`, `ch_fx`) and pick from the drop-down list:
     - `<pattern_id>`: Standard 1-bar playback.
     - `ALIAS:<pattern_id>` / `CLONE:<pattern_id>`: Linked vs. independent pattern reference.
     - `<pattern_id>:half`: Plays steps `0–7` twice (`A-A`) within the bar for chop tension.
     - `<pattern_id>:double_speed`: Compresses all 16 steps into half-bar double-time.
     - `<pattern_id>:invert` / `<pattern_id>:retrograde`: Pitch inversion or reversed step order.
     - `CONT`: Continues a multi-bar pattern from the previous bar.
     - `MUTED`: Silences the channel for that bar.

### Phase C: Live Jamming Over `LMMS_DIRECT_UDP` (`127.0.0.1:9900`)
1. Launch **`lmms_custom`** (its `UdpMidiBridge` automatically binds `127.0.0.1:9900` on startup).
2. In Calc (`Global_Config`), verify `MIDI_Out_Port` is set to **`LMMS_DIRECT_UDP (127.0.0.1:9900)`**.
3. Set `Start_From_Bar` (e.g., `1` for the start, or `65` to audition right before Drop 1) and click **`[ PLAY LIVE ]`**.
4. Watch the `"▼"` playhead glide bar-by-bar across `Timeline_Matrix` without UI lag while triggering live performance macros:
   - **`[ MACRO: CHAOS ]`**: Boosts `Acid_Density`, LFO depth, `GlitchTape.mix`, and `AcidShaper.wavefold`.
   - **`[ MACRO: WASH OUT ]`**: Sweeps `CosmicHall.mix` to `85%`, engages `CosmicHall.freeze`, opens `cutoff`, and widens `StereoImager.high_width`.
   - **`[ MACRO: ACID SCREAM ]`**: Spikes `AnalogPoly` resonance + `AcidShaper` `res_peak` & `drive`.
   - **`[ MACRO: BREAK FREEZE ]`**: Engages `GlitchTape` stutter + tape brake + bitcrush and mutes `ch_sub`.
   - Click **`[ MACRO: RESET ALL ]`** to snap all CCs back to baseline, or **`[ MIDI PANIC ]`** to silence all notes immediately.

### Phase D: Native Studio Materialization in `lmms_custom`
1. In Calc, click **`[ EXPORT BLUEPRINT (.json) & MIDI (.mid) ]`** to write `song_blueprint.json` and `output.mid`.
2. Switch to **`lmms_custom`** and click **File → Import Rave Blueprint (.json)...**.
3. Select `song_blueprint.json`. `BlueprintImporter v2.0` automatically:
   - Sets project BPM and `4/4` time signature.
   - Instantiates all 8 custom synths (`AnalogPoly`, `WaveMorph`, `Bass808`, `PolyFM`, `SuperSawPro`, `ChordPadEnsemble`, `MultiSampler`, `DrumPadRack`) with full `init_patch` XML parameters.
   - Creates dedicated Mixer channels and attaches your custom effects (`AcidShaper`, `SubTightener`, `RavePump`, `CosmicHall`, `GlitchTape`, `StereoImager`, `TapeDelay`).
   - Places all patterns, ratchets (`sub_divisions`), MPE per-note pitch slides, timeline section markers, and native `AutomationTrack` curves.

---

## 4. Workbook Sheet-by-Sheet Reference (All 8 Tabs)

| Tab # | Sheet Name | Purpose & Key Controls |
|---|---|---|
| **1** | `Global_Config` | Main Groovebox Control Deck: Live UDP/MIDI transport, Clock Mode, 4 Performance Macros, A/B/C/D Snapshots, `Target_Duration` (`mm:ss`) fitter, Camelot key readout, 7 Era Presets, Hybridizer, and Research dials (`Target_Syncopation`, `Harmonic_Complexity`, `Bass_Follow_Mode`, `Buildup_Convergence`, `Pre_Drop_Breath`, `Low_End_Unmasking`). |
| **2** | `Timeline_Matrix` | Horizontal 1-bar-per-column playlist (`Bar 1`..`512`) with bar-by-bar `"▼"` playhead, `mm:ss` timestamps, `Act_Number`, `Energy_Arc` + `REPT("█")` sparklines, `Playhead_Action` (`NEXT`, `SKIP_TO_NEXT_DROP`, `LOOP_4_BARS`), `Key_Shift`, `Progression`, `SFX_Cue`, and 8 instrument rows. |
| **3** | `Pattern_Step_Grid` | Step-level editor (`Step 0–15`) with `Syncopation_Score`, `Euclidean_Spec`, Orca `Trigger_Prob (0–100%)`, `Grid_Tag`, `Active_Status` (`ACTIVE` / `GRAYED_OUT`), `Chord_Tone`, `Scale_Deg`, `Octave`, `Velocity` + `Vel_Meter` sparklines, `Accent`, `Slide`, `Is_Grimy`, `Sub_Divisions (1–4)`, and Renoise `Step_FX`. |
| **4** | `Automation_Preview` | Bar-by-bar preview of summed 4-layer MIDI CC automation (`0–127`) with `REPT("█")` sparklines for synth and FX parameters. |
| **5** | `Motif_Vault` | Cross-project DNA library for saving (`[ SAVE HOOK TO VAULT ]`) and transplanting (`[ IMPORT / MASHUP FROM VAULT ]`) hooks, basslines, and breakbeats across songs. |
| **6** | DJ_Cue_Sheet | Auto-generated DJ cue sheet listing every section's Bar, Timestamp (mm:ss), Camelot_Key (1A–12B), Section_Name, Energy_Level, and mix-in/mix-out notes. |
| **7** | Dropdown_Lists | Reference lists powering all Calc Data Validation drop-downs (scales, genres, progressions, pattern modifiers, MIDI ports). |
| **8** | Snapshot_Store | Backing storage for your A/B/C/D arrangement snapshots. |

### 5. Default MIDI Channel & CC Routing Map (configs/synth_registry.json)

| Blueprint Channel | Default lmms_custom Synth | MIDI Ch (1-based) | Key Automated CCs |
|---|---|---|---|
| ch_acid_main | AnalogPoly | Ch 1 (0) | CC 74 (cutoff), CC 71 (res), CC 25 (drive), CC 24 (env_amt) |
| ch_acid_grimy | WaveMorph | Ch 2 (1) | CC 74 (cutoff), CC 21 (detune), CC 25 (drive) |
| ch_sub | Bass808 | Ch 3 (2) | CC 7 (volume ducking), CC 74 (cutoff), CC 75 (decay) |
| ch_rave_stab | PolyFM | Ch 4 (3) | CC 74 (cutoff), CC 21 (detune), CC 22 (width) |
| ch_melody | SuperSawPro | Ch 5 (4) | CC 74 (cutoff), CC 21 (detune), CC 22 (width) |
| ch_pads | ChordPadEnsemble | Ch 6 (5) | CC 74 (cutoff), CC 73 (attack), CC 22 (width) |
| ch_fx | MultiSampler | Ch 7 (6) | CC 74 (cutoff), CC 7 (volume) |
| ch_drums | DrumPadRack | Ch 10 (9) | GM Drum Map (35–51) or Split C5 tracks |

### Custom Effect CC Map

- AcidShaper: cutoff (CC 80), res_peak (CC 81), drive (CC 82), wavefold (CC 83), mix (CC 84)
- SubTightener: mono_hz (CC 85), punch (CC 86), mud_cut (CC 87), mix (CC 88)
- RavePump: depth (CC 89), shape (CC 90), sync_div (CC 91), attack_ms (CC 92), release_ms (CC 93), sidechain_ch (CC 94), mix (CC 95)
- CosmicHall: size (CC 96), decay (CC 97), shimmer (CC 98), shimmer_pitch (CC 99), predelay (CC 100), damp (CC 101), freeze (CC 102), mix (CC 103)
- GlitchTape: rate (CC 104), brake (CC 105), brake_speed (CC 106), crush (CC 107), wow (CC 108), flutter (CC 109), mix (CC 110)
- StereoImager: low_width (CC 111), mid_width (CC 112), high_width (CC 113), mono_bass_hz (CC 114), haas_ms (CC 115), mix (CC 116)
- TapeDelay: time_l (CC 117), time_r (CC 118), ping_pong (CC 119), feedback (CC 26), flutter (CC 27), tone_hz (CC 28), sat (CC 29), freeze (CC 30), mix (CC 31)

### 6. Seed Pack Loader (configs/seed_pack/)

A machine-readable seed pack lives in `configs/seed_pack/` and can be loaded into a copy of the registry (it never overwrites `configs/synth_registry.json`):

- `headers.csv` — one row per preset (id, bpm, swing, bars, sec, scale, grid): `pt94`, `bb150`, `bel92`, `ac89`, `goa98`, `jng94`, `gab97`.
- `details.csv` — layer rows joined to presets by `id`: chapter 4 `perc` rows (ch_drums, MIDI Ch 10, GM note:velocity pairs), chapter 5/6 synth rows (ch_acid_main, ch_acid_grimy, ch_sub, ch_rave_stab, ch_melody, ch_pads, ch_fx), chapter 7 mix_chain rows (bus FX, midi_ch 0), and chapter 8 reference rows.
- `engine/seed_pack_loader.py` exposes `parse_kv`, `load_seed_pack`, and `compile_seed_pack`.
- Compile (defaults: reads `configs/seed_pack/headers.csv`, `details.csv`, `configs/synth_registry.json`; writes `configs/seed_pack_compiled.json`):

```bash
python -c "from engine.seed_pack_loader import compile_seed_pack; compile_seed_pack()"
# or via CLI: python engine/seed_pack_loader.py --out configs/seed_pack_compiled.json
```

`load_seed_pack` returns the registry dict with a `seed_presets` mapping (each preset with its `layers`) plus `dropdown_scales` and `dropdown_grids` derived from the CSVs. Unit tests: `python3 -m pytest tests/test_seed_pack.py`.

---

## 6. Troubleshooting

- **Buttons in Calc don't trigger:** Ensure LibreOffice Macro Security is set to Medium (Tools → Options → Security → Macro Security) and that you clicked Enable Macros when opening `Rave_Arrangement_Console.ods`. Re-run `python calc_ui/install_macro.py` if you moved the repository folder.
- **No sound during [ PLAY LIVE ] in lmms_custom:**
  1. Confirm lmms_custom is open and MIDI_Out_Port in Calc is set to LMMS_DIRECT_UDP (127.0.0.1:9900).
  2. Check that your InstrumentTracks in LMMS have MIDI Input enabled on channels 1–10 (importing any song_blueprint.json via File → Import Rave Blueprint (.json)... configures these automatically).
  3. If using a custom port, set LMMS_UDP_MIDI_PORT in your environment before launching LMMS.
- **No-Macro Fallback Mode:** If working on a machine where LibreOffice macros are restricted, run `python calc_ui/auto_watch_calc.py` in the background—every time you press Ctrl+S in Calc, it automatically compiles updated song_blueprint.json and output.mid files.
