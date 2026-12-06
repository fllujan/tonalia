# Tonalia user guide

*Mix in harmony.* · [Español](user-guide.es.md)

Tonalia analyses your music on your computer: key, BPM, energy, structure and cue points. It then helps you prepare your sets: it writes the results to your tags, takes them to your DJ software, suggests mashups and transitions, separates stems and builds sets. No accounts, no telemetry, no servers.

To install it, see [`install.md`](install.md).

## Contents

1. [Getting started](#1-getting-started)
2. [The library](#2-the-library)
3. [Track detail: waveform, cues, wheel and piano](#3-track-detail)
4. [Editing a track's information](#4-editing-a-tracks-information)
5. [Writing and cleaning tags](#5-writing-and-cleaning-tags)
6. [Playlists and smart playlists](#6-playlists-and-smart-playlists)
7. [Exporting to your DJ software](#7-exporting-to-your-dj-software)
8. [Stems](#8-stems)
9. [Pro mode: mashups and DJ Mix](#9-pro-mode-mashups-and-dj-mix)
10. [Set builder](#10-set-builder)
11. [Settings](#11-settings)
12. [Keyboard shortcuts](#12-keyboard-shortcuts)
13. [Privacy and your files](#13-privacy-and-your-files)
14. [Troubleshooting](#14-troubleshooting)

---

## 1. Getting started

1. Open Tonalia. The first time, you see **"Welcome to Tonalia"**.
2. Drag your music folder onto the window or click **"Choose folder…"**. Subfolders are included. Tonalia reads MP3, AAC/M4A, ALAC, AIFF, WAV, OGG and FLAC.
3. The tracks are added to the library and analysed automatically. A progress bar shows how far along it is, and you can cancel it.

Later, you can drop folders or files anywhere on the window; it shows **"Drop to add and analyze"**.

> Tonalia **does not copy or move** your music: it remembers where each file is. If you move a file, it recognises it by its content and updates the location instead of duplicating it.

### What the analysis finds

| Value | What it means |
|---|---|
| **Key** | One of the 24 keys, with a confidence and two alternatives. Low confidence shows a small warning on the chip. If the track changes key, Tonalia tells you where ("Changes to 9A at 3:12"). |
| **BPM** | The tempo and its beat grid (where each bar falls). Tracks with a variable tempo are marked. |
| **Energy 1–10** | How intense the main part of the track is (not the intro), from 1 (calm) to 10 (peak). The energy curve is drawn over the waveform. You can tune it to how you hear it with [Calibrate energy](#calibrate-energy). |
| **Structure and cues** | Intro, build, drop, breakdown and outro, with up to 8 cue points at the important changes, always on a downbeat. |
| **Quality** | Clipping, low bitrate, fake high quality, very low loudness and long silences. Tracks with warnings appear in **Review quality**, where each problem says what to do (hover over it) and **✓ Mark as reviewed** takes the track off the list until a new problem shows up (the notice can undo it). |

### Calibrate energy

Energy is an opinion: one DJ's 7 is another's 6. If you want Tonalia to measure it the way you do, go to **Settings → Analysis → Calibrate energy…** (or the **Personal energy** card in Analyse):

1. **Listen:** each track plays 20 seconds from its drop. Rate it from 1 to 10 with the **1–9** and **0** (= 10) keys or with the mouse. **→** skips a track and **⌘Z** undoes the last rating. Tonalia doesn't show its own level so it doesn't steer you. Stop whenever you like: your ratings are saved.
2. **Import from tags** (optional): if you already noted the energy in the comment or grouping (“Energy 7”, “E7”, “7 - …”), Tonalia reads it as ratings, with a preview. Levels Tonalia wrote itself are left out.
3. With **30 ratings**, press **Calibrate**: you'll see the mean error before and after (for example “1.4 → 0.8 levels”, measured on tracks the calibration didn't see). If it improves, **Apply to the library** recalculates the energy of every track in a few seconds, without analysing the audio again.

Energies you set by hand don't change. **Back to the default model** undoes the calibration at any time. Tracks analysed with an earlier version of Tonalia need re-analysing to join the calibration.

### Personal key

Every DJ program decides the key its own way, and on uncertain tracks two programs may disagree (nearly always on a neighbouring key: a fifth or the relative). If your files already carry a key in their tags (written by another program or by you, in the key field or at the start of the comment: “7A - Energy 6”, “Am”), Tonalia uses it in two ways, always on your computer:

- **Suggestion:** when the analysis has low confidence and your tags say something else, the chip says so (“Your tags say 9A”) and, when you click it, **Your tags say: 9A · Use** applies it as a manual edit. In the track detail it appears under the confidence. Tonalia never changes it on its own.
- **Calibrate** (**Settings → Analysis → Personal key**): **Read key from tags** reads the key from all your files (without analysing the audio) and the card shows how many agree, the MIREX score and how they differ (fifth, relative, parallel, other). With **50 compared tracks**, **Calibrate** fits a few parameters of the analysis to your tags and shows the agreement before and after, measured on tracks it wasn't fitted on. If it improves, **Apply to the library** recalculates the key of every track in seconds, without analysing the audio again.

Keys you set by hand or imported don't change, and what Tonalia itself wrote in the tags doesn't count as a reference. **Back to the default model** undoes the calibration. Tracks analysed with a version before 3.1 need re-analysing to join the comparison.

### Reviewing the automatic cues

**"Review cues"** measures how many automatic cues land on a real section change. Open it from the **Cue review** card in Analyse (a batch of 20 tracks) or from a track's detail (that track only). Each cue plays for 8 bars and you answer with a key:

- **1** (or ↵) **Correct**: it lands right where the section changes.
- **2** **Misplaced**: drag its flag into place or press **F** ("Set cue here") with the playhead on the change, then **↵** to go on.
- **3** **One is missing here**: there is a change at the playhead with no cue.
- **→** skips, **Space** plays or pauses, **⌘Z** (Ctrl+Z) undoes.

The **report** below gives the share of correct cues and the failures by section type. It keeps no titles or paths: it is there to improve the section detection.

## 2. The library

**All tracks** is a table with artwork, title and artist, key, BPM, energy, cues, genre, length, status and date. It stays smooth with libraries of a hundred thousand tracks.

- **Search:** the field at the top (⌘F on Mac, Ctrl+F on Windows) searches title, artist and album as you type.
- **Sort:** click a column header. Click it again to reverse the order.
- **Density:** switch between comfortable and compact rows.
- **Selection:**
  - With the mouse: click, Shift+click for a range, ⌘/Ctrl+click for single tracks.
  - With the keyboard: arrows, Shift+arrows, Home/End and Page Up/Down. **⌘A** (Ctrl+A on Windows) selects every track in the list, with your search and filters applied.
- **Open a track:** double-click or Enter.
- **Selection bar:** selecting tracks shows a floating bar with Tags…, Re-analyse, Add to playlist, Build a set and “More actions” (edit info, open in Pro, stems, mark as played, remove from the playlist and **remove from the library**).
- **Remove from the library:** in “More actions” or with the **Delete** key (⌫ on Mac). Tonalia asks first and **never deletes the files**: they stay on your disk and you can add them again. It does forget what it knew about those tracks (analysis, edited cues, favourites, history and their place in playlists). To empty a whole list: ⌘A, then Delete. Inside a playlist, Delete only takes the tracks out of that playlist.

### Key notation

In **Settings → Analysis**, choose how keys are written:

| Notation | Example (A minor / C major) |
|---|---|
| Alphanumeric | 8A / 8B |
| Open Key | 1m / 1d |
| Classic | Am / C |
| Classic with flats | the same, with flats (E♭m instead of D♯m) |

The chip colour follows the position on the harmonic wheel, so neighbouring keys have neighbouring colours. The key text is always shown, so you never depend on colour alone.

The same section also has:
- **BPM range** (70–180 by default): tempo is searched between these values, and a track outside the range is read at half or double. For drum & bass, try 85 to 180. It applies to the next analyses.
- **Cue colours**: one colour per section type (intro, build, drop…). Automatic cues change colour at once; cues you coloured by hand stay as they are.
- **Parallel processes**: how many tracks are analysed at once. "Automatic" uses every core but one.

### Advanced filters

The **Filters** button opens a panel with these filters:
- Key, with **"Include compatible"**.
- BPM range, with **"Include ×2 / ÷2"** to find tracks at half or double tempo.
- Energy, genres, playlist, analysis status and quality.

Active filters appear as chips you can remove with ✕. **"Save as smart playlist"** turns the combination into a playlist that keeps itself up to date.

## 3. Track detail

Double-click a track to open it; **Back** (or Esc) returns to the list.

- **Big values:** key with its confidence and alternatives, BPM and energy.
- **Waveform:** coloured by band (lows, mids, highs), with labelled sections, the energy curve, numbered cues and a bar ruler.
- **Player:** Space to play or pause, and jumps to the previous or next cue.
- **Cue points:**
  - **1–8** jump to each cue.
  - **Drag** a cue flag to move it.
  - Click a pad to rename it, change its colour or delete it.
  - **"Set cue here"** (Snap Cue) places a cue at the current position, snapped to the beat.
  - **"Reset automatic"** recalculates the automatic cues. Re-analysing never touches your own cues; only this button does.
- **Harmonic wheel:** highlights the track's key and its compatible keys (same, ±1, relative, +2 energy…). Click a key to see the tracks compatible with it in the library.
- **Piano:** two octaves with the track's scale marked.
  - Play it with the mouse or the computer keyboard: A W S E D F T G Y H U J K O L P, with Z and X to change octave.
  - **"Play chord"** and **"Play scale"** let you check the key by ear.
  - **"Play along with the track"** plays the piano over the music.
- **Quality:** chips for bitrate, loudness (LUFS) and clipping, green when fine and amber when worth a look.

### Editing the beatgrid

If the grid doesn't land on the kick, press **"Edit grid"** under the waveform. A zoomed view opens with a line on every beat (stronger on the first of each bar) and these tools:

- **"First downbeat here"** (key **D**, or double-click the zoomed view): the beat under the playhead becomes the first of a bar.
- **Move the grid:** **,** and **.** move it 1 ms; with **⇧**, 10 ms. The −10 / −1 / +1 / +10 ms buttons do the same.
- **BPM** with decimals, **×2** and **÷2**.
- **Tap** (key **T**, with the track playing): tap the beat and Tonalia proposes the BPM and phase; press "Use … BPM" to apply them.
- **Metronome** (key **M**): a click on every beat, higher on the first of the bar, to check the grid by ear.
- **Variable tempo:** **"Add anchor here"** (key **A**) pins a beat at the playhead; drag the diamond to the real hit. Between anchors the beats are spread evenly. "Remove anchor" (or ⌫) deletes it.
- **Undo and redo** (⌘Z / ⇧⌘Z on Mac, Ctrl+Z / Ctrl+Y on Windows); **Esc** or "Cancel" close without saving.

When you **save**, the grid is **locked**: reanalysing the track won't change it (the padlock next to the BPM unlocks it). Automatic cues and sections move to the new bars; your own cues stay where they are and, if one no longer sits on a beat, Tonalia offers **"Snap to beat"**. **"Reset to the analysis"** brings back the grid the analysis found. Every export, Pro mode and the set builder use the edited grid.

The **Guides** item in the sidebar has tutorials on harmonic mixing, energy levels, cue points and phrasing, and mashups with stems.

## 4. Editing a track's information

**"Edit info"** opens a side panel with title, artist, album, genre, year, key, BPM, energy and comment. BPM has ×2, ÷2 and **Tap tempo** buttons.

- Manual changes win over the analysis and are marked **"Edited by hand"**.
- Title, artist, album, genre, year and comment are written **to the file**, with a backup, and can be undone.

## 5. Writing and cleaning tags

Select tracks and click **Tags**. With nothing selected, every track in the current view is used.

### Write results

- **Fields:** choose what to write: key, BPM and comment. You can also put the energy in "grouping" or in the rating.
- **Comment template:** use the variables `{key}`, `{key_alt}`, `{energy}`, `{bpm}` and `{comment_original}`.
  - The default is `{key} - Energy {energy}`.
  - It can go before the existing comment, after it, or replace it.
- **Preview:** shows before → after for each track. Nothing is written until you click **"Write to N tracks"**.
- **Undo:** the original tags are backed up first. The final message has **Undo**, which restores exactly what was there. Once the message is gone, the **History** tab of the Tags screen keeps every write (results, cleaning, bulk edit and Serato cues) with its date, its tracks and an **Undo** button, which works as long as the file has not changed since.
- Above the options, Tonalia says which tracks it will write to: the selection or every track in the view, with the first titles. **Change** goes back to the library.

Rekordbox, Serato, Traktor, VirtualDJ and most DAWs read these tags.

### Clean tags

Each rule can be switched on or off, with a preview:
- Remove URLs and domains, and promotional phrases (from a list you can edit).
- Remove track numbers from titles, and "(Original Mix)".
- Remove double spaces.
- Change ALL CAPS to Title Case.
- Normalise "feat." and move the guest artist to the title or the artist field.
- Unify the artist separator.

You can also edit any field on many tracks at once.

## 6. Playlists and smart playlists

- Create **folders** and **playlists**, nested as deep as you like. Each one has an icon; click it to change it.
- **Drag** tracks onto a playlist in the sidebar to add them. Drag playlists to reorder them or move them between folders.
- **Smart playlists** fill themselves with the tracks that meet all their conditions: key (or compatible keys), BPM range, energy, genre, not analysed, review quality or favourites.
- **M3U/M3U8:** import and export playlists to use them in other software.

### Watched folders

In **Settings → Watched folders**, add the folders where you download music. New tracks there are added and analysed on their own. Tonalia checks those folders every 30 seconds while it is open, and waits until each file has finished copying.

## 7. Exporting to your DJ software

**Export** brings the five destinations together. Always click **Simulate** first: it tells you what will change without writing anything. When you export, Tonalia backs up the previous file, and **"Show backup"** takes you to it.

| Destination | What goes across | How |
|---|---|---|
| **Rekordbox** | Hot cues with name and colour, beat grid, key and playlists | Tonalia writes a `rekordbox.xml`. In Rekordbox, choose the file under Preferences → Advanced → Database → "rekordbox xml". Then drag tracks or playlists from "rekordbox xml" in the sidebar into your collection. The screen walks you through it. |
| **Traktor** | Cues and key | Tonalia updates your `collection.nml`, which it finds on its own. **Close Traktor first**: if it is open, Tonalia warns you and writes nothing. |
| **Serato** | Hot cues with colour and name, and playlists | Cues go inside each file (MP3, M4A, FLAC, AIFF), where Serato reads them; playlists go into a “Tonalia” crate (replaced on every export; your own crates are left alone). Close Serato first so the playlists are written. |
| **VirtualDJ** | Cues, key and playlists | Tonalia updates its `database.xml` and creates a “Tonalia” folder in My Lists (replaced on every export; your own lists are left alone). Close VirtualDJ first. |
| **Engine DJ** | Hot cues with name and colour, beat grid, key and playlists | Tonalia updates its database (`Engine Library/Database2/m.db`, in your Music folder or on a USB drive). **Close Engine DJ first.** Tracks not yet in Engine DJ are added to its collection, and Engine analyses them when it opens. Your playlists appear inside a "Tonalia" playlist, replaced on every export. Pads without a Tonalia cue and Engine's own analysis are kept. |

Key, BPM and energy reach every program through the [tags](#5-writing-and-cleaning-tags).

### Importing from your DJ software

**Import** (sidebar, above Export) goes the other way: it brings into Tonalia what you already have in Rekordbox (an exported `rekordbox.xml`), Traktor (`collection.nml`), Serato (the `_Serato_` folder and the cues stored in the files), VirtualDJ (`database.xml` and My Lists) or Engine DJ (`m.db`). It brings hot cues (position, name and colour), memory cues and loops, the grid, key, BPM, rating, play count, comment and playlists, which go into an "Imported from …" folder.

- **Tonalia only reads.** It never writes to the other program's files or collection. If the program is open, a copy is read.
- **Preview first.** You see how many tracks match (by path, by a changed path — another drive letter or disk — or by their contents), which do not, and a "before → after" table of what changes. "Import" turns on after the preview.
- **If a track is already in Tonalia**, you choose per field: *Fill empty* (the usual: nothing Tonalia already has nor anything you edited by hand changes; automatic cues do make room for your program's), *Take imported* or *Keep Tonalia's*.
- What you import survives a new analysis: the cues stay "imported", the grid stays locked and the key and BPM are kept.
- **Undo** is in the result, in the notice and in the "Imports" list. Anything you changed after importing stays as you left it.
- Optionally, **"Add the missing tracks to the library"** adds the ones on disk but not in Tonalia, and analyses them.

### Taking your library from one program to another

In **Export → From one program to another** you choose from which program to which (for example, from Rekordbox to Traktor) and Tonalia does both in a row: it imports the first one's collection into your library and exports it to the second, with its cues, grid, key, BPM and playlists.

- **“Review the trip”** tries it all on a copy and changes nothing: how many tracks it finds, what would be written to the target and, above all, **what does not arrive** (for example, Traktor and VirtualDJ keep no cue colours or tempo changes; Serato uses a fixed palette and reads key and BPM from the tags; memory cues, loops, stars and play counts are not exported yet). “Take to …” turns on after the review.
- **If the track is already in Tonalia**, what the source program has arrives by default; you can also choose *Only fill what is missing*.
- If the target program is open, close it first: Tonalia does not write its collection while it is in use. Before changing it, Tonalia keeps a backup, which you can open from the result.
- What came into Tonalia can be undone with **“Undo in Tonalia”** (or from the “Imports” list). To put the target back as it was, use its backup.

### Spectrogram

In each track's detail (the **Spectrogram** section, under Quality) and when you click the “Spectral cut-off” or “Low bitrate” warnings in **Review quality**, Tonalia draws the spectrogram: lows to highs from bottom to top, the track from left to right. The dashed line marks how high the sound reaches. An MP3 cuts the highs according to its quality (about 16-17 kHz at 128 kbps), so a “320 kbps” file or a FLAC cut there was probably made from a worse copy; the sentence below says so.

### Gain (ReplayGain)

Tonalia works out how much to turn each track up or down so they all sound equally loud (ReplayGain 2.0, −18 LUFS reference) and its **true peak**, from the loudness the analysis already measures. It shows in the detail (the “Gain” chip, Quality section) and, if you switch it on in **Settings → General → “Gain” column**, in the table, where you can sort by it.

- **In the files:** in **Tags → Write results**, switch on “Gain (ReplayGain)”. The standard `REPLAYGAIN_TRACK_GAIN` and `REPLAYGAIN_TRACK_PEAK` tags are written, with the preview, backup and Undo of every other tag. Players that read them adjust the volume as they play. **The audio does not change.**
- **In Traktor:** when exporting, tick “Gain”. Tonalia replaces the gain Traktor works out (the one its *auto gain* uses) with its own, aiming at −14 LUFS so the level does not drop compared with Traktor's. It starts unticked because it changes a value from Traktor's own analysis.
- Tracks analysed before this version have the gain, but their true peak was not measured: the ordinary peak stands in until you analyse them again.

### Duplicates

**Duplicates** (sidebar, under “Review quality”) finds three kinds:

- **Identical:** the same file in two places.
- **Same audio:** the same track in another format, quality or with other tags (for example, the MP3 and the FLAC). Tonalia compares how each track sounds with an “audio fingerprint”, not its name.
- **Other version:** same artist and title with another mix (Original, Extended, Radio Edit, remix…).

Press **“Search for duplicates”**. The first time it works out the fingerprint of the tracks that do not have one yet; after that only for new or changed ones (the analysis already works it out). In each group Tonalia proposes **the best copy** and says why (lossless, higher bitrate, no quality warnings, more cues, in more playlists). You can choose another.

- **Merge into the chosen one:** the cues you set or imported, the memory cues, playlists, favourites, ratings and play counts of the other copies move to the chosen one, and the others leave the library. **Their files stay on disk**, and it can be undone from the notice.
- **Move to the trash:** only if you tick the group's box, and with confirmation. The files go to the system trash, where they can be recovered; Tonalia never deletes anything for good.
- **Keep all:** the group stops showing until another copy appears.
- **They are different versions:** those tracks are not shown together again.

### History

**History** (sidebar, under “Duplicates”) gathers what you have played:

- **Import history:** Tonalia reads what each program keeps, without changing anything in it. Rekordbox: export the collection as `rekordbox.xml` (File → Export Collection in xml format) and choose that file; Rekordbox only keeps the day, not the time. Traktor, Serato, VirtualDJ and Engine DJ: Tonalia finds their folder, or you choose it. Importing again updates the sessions instead of counting them twice.
- **Mark as played:** in a playlist's menu, in the set builder's footer or in the selection's “More actions”. Choose the day (today by default) and a name; the notice lets you undo it.
- Each **session** opens as a read-only list, in the order the tracks were played. “Forget session” removes it from Tonalia (an imported one comes back when you import again).
- The table shows **Times played** and **Last played** as soon as there are plays. “Times played” adds up the plays in the history (or the counter your program kept, if it is higher) and the ones you mark by hand.
- In **Filters** (and smart playlists) you can ask for “Not played in… N days”, “Played in the last… N days” and “Played at least N times”. History makes “Not played in 30 days” and “Most played” in one click.
- In the **set builder** and the Pro **idea filter**, “Avoid tracks played recently” leaves out the tracks played in the last N days, and says how many it left out.

## 8. Stems

Tonalia separates each track into **vocals, drums, bass, other** and **instrumental** (everything but the vocals), on your computer.

- **Model** (Settings → Stems, or in the dialog of your first separation):
  - "Fast" (`htdemucs`, about 85 MB), chosen by default: a 4-minute track takes under a minute on an Apple Silicon Mac;
  - "Best quality" (`htdemucs_ft`, about 340 MB): somewhat better, but about 4 times slower.

  After your first separation, each model says how long it takes **on your computer** ("≈ 40 s per 4-min track on this computer"; "estimate" until that model has been used). Stems you already separated with one model are kept and still used if you switch models.

  The model is downloaded **once**, the first time you separate, and Tonalia checks that the download is complete.
- **Acceleration:** the GPU on Apple Silicon Macs; otherwise the CPU.
- **NVIDIA GPU on Windows:** if the PC has a supported NVIDIA card, Settings → Stems offers "Download GPU acceleration" (about 2.6 GB, once). You can cancel the download and it resumes where it left off; when it finishes, Tonalia checks that the GPU works before using it. If it doesn't, or it fails during a separation, Tonalia carries on with the CPU and tells you. You can uninstall it from the same place. If the NVIDIA driver is too old, Tonalia asks you to update it.
- **Separate:** from the track detail or a Pro deck. **"Prepare stems"** separates a whole playlist at once.
- **Export:**
  - as WAV, AIFF or FLAC (24-bit);
  - in the original key and tempo, or with the pitch and tempo changes applied;
  - with a file name template (`{artist} - {title} ({stem}) [{key} {bpm}]`);
  - to a folder you choose or to your DAW project folder.
- The stem cache can be emptied in Settings → Stems.
- **Vocal presence:** the track detail says how much voice a track has and whether it is an **acapella**, an **instrumental** or a track with vocals. Before separating, Tonalia **estimates** it from the track's audio ("estimated"); once the stems exist, it **measures** it on them. Mashup and DJ Mix ideas use it, for instance to suggest one track's vocals over another's instrumental.

## 9. Pro mode: mashups and DJ Mix

Switch to **Pro** at the top of the sidebar, or click **"Open in Pro"** on a track. You get two decks: **A** (cyan) and **B** (coral).

### Mashup

1. Load a track on **Deck A**.
2. **Deck B** shows the best idea from your library, with its score and the **reason**: "Same key", "Relative", "+1 st on B", "Vocals A + Instr. B" and so on. Browse the ideas with ◀ ▶ (or ← →).
3. **"Try mashup"** (or Space) plays both decks together. B follows A's tempo and the downbeats line up.
4. Each deck has:
   - a **pitch shift** of ±6 semitones (the ideas update instantly);
   - a **stem selector** (Track / Vocals / Instrumental);
   - a **loop** of 1 to 32 bars.
5. Click a **cue** on either deck to hear that section in sync with the other deck.
6. **Idea filter:** narrow the suggestions by energy, BPM, playlists and genres, and allow or forbid pitch shifting (±2).
7. **Save favourite** keeps the combination: tracks, pitch shifts, cues, stems and mode. In **Favourite mashups** you can:
   - rate it with stars and add notes;
   - open it on the decks again;
   - export both processed files, ready for your DAW.

### DJ Mix

With the switch on **DJ Mix**, B suggests the next track for a smooth transition out of A.
- **"Try mix"** starts from the **mix points**: where B comes in and where A goes out, always at the start of a phrase of 8, 16 or 32 bars. Under the diagram a line says why ("32-bar outro over a 32-bar intro", "B's intro is short: 16-bar overlap") and how well the phrases fit. **◀ ▶** move A's point one phrase (8 bars) earlier or later.
- **Mix style:** *Intro/outro* (B's intro over A's outro), *Drop* (B's drop lands just as A's phrase ends) or *Cut* (no overlap). "16 / 32 bars" is the overlap you want; shorter sections shorten it. The style is saved and also used by the DJ Mix ideas (which score how well the phrases fit) and the set builder.
- When **exporting** to Rekordbox or Traktor, tick "Mix in / Mix out" to add two cues without a pad at those points to each track (memory cues in Rekordbox; cues without a hot cue in Traktor). They take no hot cue.
- **"Move B → A"** makes B the current track and finds new ideas.
- **"Add to playlist"** builds your set one track at a time.

## 10. Set builder

1. Choose the **source**: a playlist or the library selection.
2. Choose the **length**, in minutes or in tracks, and an optional **first track**.
3. Draw the **energy curve**: drag its points or use a template (Warm-up → Peak → Close, Flat, Rising). Double-click to add or remove a point.
4. Click **"Generate set"**.

Each transition shows its score:
- green ✓: good;
- amber ~: fair;
- red ✕: a key clash with no alternative.

You can reorder tracks by dragging, **replace** a track (Tonalia shows alternatives) or remove it. Then save the set as a playlist or export it to Rekordbox, Traktor or M3U.

### Render the set to an audio file

**"Render set…"** (at the foot of the builder, or in a playlist's menu) creates **one continuous file** with the transitions of the mix points:
- **Tempo:** *each track at its BPM* (in each transition the tempo moves little by little from one track's to the next one's) or a *fixed BPM* for the whole set.
- **Mix style** and **overlap** as in DJ Mix; optional **bass swap** (the next track comes in without its lows, and halfway through the lows move from one to the other); the set's key changes, if it has any.
- **Volume:** each track at its gain (ReplayGain) and the file at the loudness you choose (−14 LUFS by default). **Gain only, no compressor or limiter**: if a stretch would peak over −1 dBTP, that stretch is turned down a little.
- **Format:** 24-bit WAV or FLAC, or 320 kbps MP3; FLAC and MP3 can carry **chapters**. Next to the file goes the **track list with times** (`.txt` and `.cue`).
- **Listen to the transitions** before rendering the whole set: each one is prepared with 8 bars before and after.
- Processed tracks are cached: change one transition and only the two tracks it joins are processed again.

## 11. Settings

| Section | Options |
|---|---|
| General | Language (Spanish, English) and theme (light, dark or system) |
| Analysis | Notation, BPM decimals, number of automatic cues (0–8) |
| Watched folders | Folders that are imported and analysed automatically |
| Stems | Model, acceleration, cache, DAW folder and export template |
| Updates | Check for updates at start-up (can be turned off) and "Check now" |
| About | Version, licence, source code, **third-party licences** and "Open logs folder" |

## 12. Keyboard shortcuts

Press **?** at any time (or "Keyboard shortcuts" in the sidebar) for the full list. The most used:

| Shortcut | Action |
|---|---|
| Space | Play or pause (in Pro: try the mashup or the mix) |
| 1–8 | Jump to a cue |
| ⌘F / Ctrl+F | Search |
| ⌘1–4 / Ctrl+1–4 | Library, Pro, Favourites, Set builder |
| ⌘, / Ctrl+, | Settings |
| ← → | In Pro, previous or next idea |
| Esc | Close a dialog or panel, or go back from the detail |

The whole app works from the keyboard, with a visible focus.

## 13. Privacy and your files

- **Everything is local.** Analysis, stems and suggestions run on your computer. Tonalia only goes online for two things:
  - to download the stem model the first time;
  - to check for updates, which you can turn off.
- **Your data is never destroyed.** Tonalia makes a backup before it writes tags or changes a Traktor or VirtualDJ collection, and you can undo the change. Every write is atomic: a file is never left half-written.
- **No telemetry.** Logs stay on your computer (Settings → About → "Open logs folder").

## 14. Troubleshooting

**macOS says it cannot open Tonalia.** The app is not notarised by Apple. Follow [`install.md`](install.md) ("Open Anyway" in System Settings).

**A track's status is "error".** Hover over the icon to see why, for example a damaged file or a format that cannot be read. The rest of the queue carries on.

**The key has a ⚠ warning.** The confidence is low. Check it with the piano ("Play chord" with "Play along with the track") and fix it in "Edit info" if needed.

**The BPM is half or double.** In "Edit info", use ×2 or ÷2 (or "Tap tempo"). Manual changes are kept when you re-analyse.

**"The analysis engine has restarted" appears.** Tonalia restarts it on its own. If it keeps happening, click "Show details" and open the logs folder to [report the problem](https://github.com/fllujan/tonalia/issues/new/choose).

**Traktor, VirtualDJ or Engine DJ do not show the export.** Close the program before exporting and open it again afterwards.

**Engine DJ "did not close properly".** Open Engine DJ, quit it normally and export again. Tonalia never touches a database with pending changes.

Found a bug or have an idea? [Open an issue](https://github.com/fllujan/tonalia/issues/new/choose). To help build Tonalia, read [`CONTRIBUTING.md`](../CONTRIBUTING.md).
