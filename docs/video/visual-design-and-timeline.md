# PS3 Video: Visual Design and Timeline

**Team NextAI · Deep Data Hack 3.0 · about 13 min 15 s, 1920×1080, 30 fps**
Attach this file together with `PS3_video_prompt.md`. Where this file and the storyboard table in the prompt disagree, **this file wins**.

---

## 1 · Design idea

The video should look like a continuation of the deck: dark navy cover, light content slides, white cards, a serif headline, and the same blue, red and green accents. Nothing flashy. Every screen carries **one idea**, and a highlight shows the viewer where to look while the narrator talks.

Three rules:
1. **Never cover the content.** Slides and diagrams sit inside a fixed "stage". Labels and numbers live in a band under it, not on top of it.
2. **Highlight, don't animate.** Outlines and short zooms point at things. No spinning, bouncing or whooshing.
3. **Always show where we are.** A chapter tag and a progress bar tell the verifier which of the six required topics is on screen.

---

## 2 · Visual system

### Palette (taken from the deck's theme)

| Token | Hex | Use |
|---|---|---|
| Navy (dark bg) | `#0B1220` | Cover, roles card, dashboard scenes, end card |
| Navy card | `#1B2A47` | Cards and chips on dark backgrounds |
| Light bg | `#F1F4F8` | Content slides and SVG diagrams |
| White | `#FFFFFF` | Cards and chips on light backgrounds |
| Blue | `#2563EB` | Default highlight, model metrics (AUPRC, precision) |
| Red | `#D6333B` | Fraud, risk, missed cases, recall |
| Green | `#1F9D6B` | Fraud caught, correct, true positives |
| Amber | `#F2A93B` | Assumptions, limits, cautions |
| Slate | `#8FA3B3` / `#55657D` | Secondary text, inactive progress segments |

Colour always means the same thing across the video: blue = our model's metrics, red = fraud or missed, green = caught, amber = "assumption or limit".

### Type

- Headings and name labels: **Cambria**, bold.
- Everything else: **Calibri** (fallback: Carlito or Lato).
- On-screen text that we add: never below 24 px at 1080p. Stat numbers 56 px bold, their labels 24 px, chapter tag 26 px uppercase with wide letter spacing.

### The stage

- The stage is a 16:9 rectangle of **1632 × 918 px**, placed at x = 144, y = 80, with 14 px rounded corners and a soft shadow.
- Slides and SVG diagrams are placed **uncropped** in the stage, scaled to fit.
- Background around the stage: Navy `#0B1220` for dark slides (the cover merges into it), Light `#F1F4F8` for light slides and diagrams.
- Above the stage (y 24 to 64): the chapter tag, left-aligned at x = 144.
- Below the stage (y 1004 to 1064): the **callout band**, where chips appear.
- Bottom edge (y 1072 to 1080): the progress bar.

### Components

**Chapter tag.** Text like `2 · DATASET AND PREPROCESSING` in slate on the background. Slides in from the left in 0.3 s at each chapter change. Hidden during the intro and end card.

**Progress bar.** Full width, 8 px, seven segments with 4 px gaps (chapters 1 to 7, matching the script sections). Done = blue, current = blue filling left to right over the chapter, upcoming = slate at 40%.

**Highlight box.** 4 px outline, 10 px radius, Blue `#2563EB` (use white on blue elements). Fades in over 0.25 s, holds while the item is discussed, fades out over 0.25 s. Optionally dim everything outside it to 70% on dense slides.

**Zoom-in.** Optional 100% to 115% ease-in-out over 0.8 s onto a highlighted region, then back. Use only when the text would otherwise be too small.

**Stat chip** (callout band). A rounded card (white on light backgrounds, `#1B2A47` on dark), 56 px high, with a big number and a short label, for example **235 / 320** `alerts are real fraud`. Appears with a 0.25 s fade and 8 px rise, holds for 3.5 s, fades out. Max 3 chips at a time, centered in the band.

**Lower-third** (intro only). Navy bar with a blue left edge: name in Cambria bold 36 px, role in Calibri 24 px. Sits in the callout band, left-aligned at x = 144.

**Browser frame** (dashboard scenes). Navy background; screenshot in a rounded frame at the left, about 64% of the width; a right-hand panel (about 30%) with the tab name in Cambria bold 44 px, a one-line purpose in slate 28 px, and up to 2 stat chips.

### Motion and transitions

- Within a chapter: 0.3 s cross-dissolve between assets.
- Between chapters: 0.5 s dip through the background colour, and the chapter tag slides in.
- Static images get a very slow push-in (100% to 104% over the shot). Never faster.
- Tall dashboard screenshots (`04_explain.png`, `06_fraud_rings.png`) **pan vertically** at a constant slow speed from top to bottom across the shot. `05_rescore.png` is mostly empty below the controls: crop to the top 45%.
- No sound effects. No music.

### Pacing

- A shot lasts at least 5 s, and no visual state stays unchanged for more than about 12 s: change the highlight, add a chip, or push in.
- Highlights and chips follow the **spoken phrase** in the "Cue" column. Use the narration's real timing; the timecodes below are targets.

### Captions

Deliver an `.srt` file. Don't burn in captions by default (they would collide with the chips). Offer a burned-in version only if asked: white text on a 60% navy bar at y = 960 to 1000, 34 px.

---

## 3 · Timeline at a glance

```
0:00  0:30      1:45        3:15            5:45          7:30              10:00           12:00         13:15 13:18
 |intro|   1     |    2      |      3        |     4       |       5         |      6        |     7        |end|
 | 30s | Problem | Dataset   | Methodology   | Model       | Results         | Dashboard     | Wrap-up      |3s |
 |     |  75s    |  90s      |  150s         |  105s       |  150s           |  120s         |  75s         |   |
```

| Chapter | Time | Length | Background | Main assets |
|---|---|---|---|---|
| Intro | 0:00 – 0:30 | 30 s | Navy | Slide 1, roles card |
| 1 · Problem and objective | 0:30 – 1:45 | 75 s | Light | Slide 2, accuracy trap SVG |
| 2 · Dataset and preprocessing | 1:45 – 3:15 | 90 s | Light | Slide 3, pipeline SVG, EDA notebook |
| 3 · Methodology | 3:15 – 5:45 | 150 s | Light | Slide 4, uid SVG, Slide 5, time split SVG |
| 4 · Model development | 5:45 – 7:30 | 105 s | Light | Boosting SVG, notebook params, flow card |
| 5 · Results and insights | 7:30 – 10:00 | 150 s | Light | Slides 6 to 9, confusion matrix and threshold SVGs |
| 6 · Dashboard | 10:00 – 12:00 | 120 s | Navy | Slide 10, six dashboard screens |
| 7 · Final solution and scope | 12:00 – 13:15 | 75 s | Light, then Navy | Slide 11, profile captures |
| End card | 13:15 – 13:18 | 3 s | Navy | Text only |

---

## 4 · Shot list

"Cue" is the first words of the narration that trigger the shot, highlight or chip. Chips use stat-chip style.

### Intro (navy)

| Shot | Time | Visual | Motion and highlights | Chips and labels | Cue |
|---|---|---|---|---|---|
| 0.1 | 0:00 – 0:08 | Slide 1 in the stage | Slow push-in | Lower-third: **Aditya Shibu** · Team Lead · Team NextAI (0:02 to 0:06) | "Hi, I'm Aditya Shibu" |
| 0.2 | 0:08 – 0:22 | Slide 1 | Outline each stat card in turn, dim the others to 70% | None (the cards already show the numbers) | "Three numbers to remember" |
| 0.3 | 0:22 – 0:30 | Roles card: navy bg, four navy-card chips in a row | Chips appear one by one as each person is named | **Aditya Shibu** pipeline + dashboard · **Kshitij** EDA + dataset · **Lakshya** presentation · **Akash** research | "I built the pipeline and the dashboard" |

### 1 · Problem and objective (light)

| Shot | Time | Visual | Motion and highlights | Chips and labels | Cue |
|---|---|---|---|---|---|
| 1.1 | 0:30 – 0:55 | Slide 2 | Outline the fraud dots, then the "0 → 1" block | **2.66%** `of training is fraud` | "The data is the IEEE-CIS fraud dataset" |
| 1.2 | 0:55 – 1:30 | `explain_accuracy_trap.svg` | Outline bar 1 (97.4%), then bar 2 (98.3%), then the two AUPRC bars | **97.4%** `says "legit" always` · **98.3%** `our model at 2%` · **0.026** `random AUPRC` | "Why not accuracy?" |
| 1.3 | 1:30 – 1:45 | Slide 2 | Outline the "2%" block | **2%** `review capacity (assumption)` in amber | "So our objective isn't classify" |

### 2 · Dataset and preprocessing (light)

| Shot | Time | Visual | Motion and highlights | Chips and labels | Cue |
|---|---|---|---|---|---|
| 2.1 | 1:45 – 2:15 | Slide 3 | Outline Transactions, Identity, then the join line | **80,000** `train` · **20,000** `test, later in time` | "The data comes as two tables" |
| 2.2 | 2:15 – 2:45 | `fraud_pipeline.svg` | Start on the full diagram for 2 s, then zoom to the load/join and V-trim steps and outline them | **339 → 138** `V columns` | "There are 339 anonymous V columns" |
| 2.3 | 2:45 – 3:05 | EDA notebook (`Untitled8.ipynb`), scrolling slowly | Plain code scroll, no highlights | Small label in the band: `EDA notebook, not part of the submission` | "Before modelling we also did EDA" |
| 2.4 | 3:05 – 3:15 | Text card on light bg | Two lines appear in order | `EDA draft:  card1 + card2 + addr1` then `Final:  card1 + addr1 + (day − D1)` | "It also gave us the first draft of our customer ID" |

### 3 · Methodology (light)

| Shot | Time | Visual | Motion and highlights | Chips and labels | Cue |
|---|---|---|---|---|---|
| 3.1 | 3:15 – 3:30 | Slide 4 | Outline the bottom line "Fraud is behaviour that doesn't fit the customer" | **455 → 254** `features` | "The core idea" |
| 3.2 | 3:30 – 4:20 | Slide 4 | Outline Time, Amount, Rarity, Behaviour in the order spoken (about 10 s each). Add a small `+ email match` label when it's mentioned | None | "Time: hour and day of week" |
| 3.3 | 4:20 – 4:55 | `explain_uid_trick.svg` | Outline transaction A, then B, then "100", then the uid formula | **130 − 30 = 100** and **150 − 50 = 100** | "Behaviour features need a customer ID" |
| 3.4 | 4:55 – 5:10 | Text card on light bg | List appears line by line | `Not given to the model:  TransactionID · TransactionDT · day · uid` | "We drop TransactionID" |
| 3.5a | 5:10 – 5:25 | Slide 5 | Outline the three blocks: train part, validation, test | **64,000** `train part` · **16,000** `validation` · **20,000** `test` | "Validation: the test set is from the future" |
| 3.5b | 5:25 – 5:45 | `explain_time_split.svg` | Outline the random-split row, then the time-split row | `Random split leaks the future` in red, `Time split: what we use` in green | "A random split would leak" |

### 4 · Model development (light)

| Shot | Time | Visual | Motion and highlights | Chips and labels | Cue |
|---|---|---|---|---|---|
| 4.1 | 5:45 – 6:20 | `explain_boosting_early_stopping.svg` | Outline Tree 1, 2, 3 in turn, then the "validation peaks" curve | Label in the band: `Illustrative, not our real curve` in amber | "The model is LightGBM" |
| 4.2 | 6:20 – 6:50 | Notebook model cell (screenshot if supplied), otherwise a params card | Outline each parameter as spoken | `learning_rate 0.03 · num_leaves 48 · min_child_samples 40 · colsample 0.3 · subsample 0.8 · reg_lambda 5` | "Our settings" |
| 4.3 | 6:50 – 7:05 | SVG from 4.1, or the params card | Outline the "best_iter" marker | **530 trees** `stopped on AUPRC, patience 100` | "We stop when validation AUPRC" |
| 4.4 | 7:05 – 7:30 | Flow card: four boxes with arrows, appearing one by one | Each box appears as it's spoken | `All 80,000 rows` → `609 trees (530 × 1.15)` → `3 seeds: 42, 7, 2026, averaged` → `submission.csv: 20,000 probabilities, 0 to 1` | "For the final model" |

### 5 · Results and insights (light)

| Shot | Time | Visual | Motion and highlights | Chips and labels | Cue |
|---|---|---|---|---|---|
| 5.1 | 7:30 – 7:55 | Slide 6 | Outline the AUPRC card, the AUROC card, then the precision-recall curve | **0.648** `AUPRC` (blue) · **0.927** `AUROC` · **~25×** `random` | "On the 16,000-row future slice" |
| 5.2 | 7:55 – 8:30 | Slide 7 | Outline "320 alerts", then the bar chart (8 vs 235), then precision, then recall | **235 / 320** `precision 73%` (blue) · **235 / 420** `recall 56%` (red) | "Now the business view" |
| 5.3 | 8:30 – 8:55 | `explain_confusion_matrix.svg` | Outline 235 (green), 85, 185 (red), then the accuracy line | **98.3%** `accuracy hides 185 missed frauds` in amber | "Laid out as a matrix" |
| 5.4 | 8:55 – 9:15 | `explain_threshold_tradeoff.svg` | Outline the top-2% column, then the 0.5 column | `Top 2%: our choice` in blue, `0.5 default: most fraud missed` in amber | "Why not the default 0.5 cut-off?" |
| 5.5 | 9:15 – 9:35 | Slide 8 | Outline C12 and C13, then the "5 of the top 10 are ours" bars, then "A guide, not proof" | **5 of top 10** `built by us` | "What drives the score" |
| 5.6 | 9:35 – 10:00 | Slide 9 | Outline the "< 0.01" bar, then the "≥ 0.5" and "0.15 to 0.5" bars | **16,104** `below 0.01` · **415** `above 0.150 (2.1%)` | "And this is the real submission" |

### 6 · Dashboard (navy, browser frame)

If a live screen recording is supplied, use it for 6.1 to 6.6 and skip the zooms and pans. Add the same right-hand panel to each.

| Shot | Time | Visual | Motion and highlights | Panel and chips | Cue |
|---|---|---|---|---|---|
| 6.0 | 10:00 – 10:12 | Slide 10 (the six tabs) | Outline the tabs as listed | Note in the band for 6 s, amber: `Dashboard is a separate run of the model, so its numbers differ slightly` | "Small note: the dashboard shows" |
| 6.1 | 10:12 – 10:30 | `01_overview.png` | Highlight the volume and fraud-by-hour chart, especially the early-morning rise | Panel: **Overview** `volume and fraud by hour, amounts, breakdowns` · chips: **16,000** `transactions` · **420** `frauds` · **$48,063** `fraud value` | "Overview." |
| 6.2 | 10:30 – 10:45 | `02_model.png` | Highlight the ROC and precision-recall curves, then the baseline line | Panel: **Model** `curves vs random baseline` · chip in amber: `Upper bound: validation also picked the model` | "Model." |
| 6.3 | 10:45 – 11:15 | `03_alert_console.png`, or live: drag the slider 2% → 0.5% → 5% | Highlight the slider, then the five metric tiles, then the net saving tile | Panel: **Alert console** `set review capacity, see the trade-off` · chips: **320** `alerts at 2%` · **~$20,900** `net saving at $5/alert (assumption)` in amber | "Alert console." |
| 6.4 | 11:15 – 11:30 | `04_explain.png`, panning top to bottom | Highlight the top features bar chart, then the selected alert's reasons | Panel: **Explain** `why was this flagged?` · chip: `Alert #2453 · p = 0.997 · top reason: DeviceInfo` | "Explain." |
| 6.5 | 11:30 – 11:45 | `05_rescore.png` cropped to the top 45%, or live edit | Highlight the three inputs, then the Rescore button, then the result tiles | Panel: **Rescore** `edit a test row, saved model rescores live, no retraining` | "Rescore." |
| 6.6 | 11:45 – 12:00 | `06_fraud_rings.png`, panning top to bottom | Highlight the counters, a ring graph, then the first table row | Panel: **Fraud rings** `flagged transactions sharing an identifier` · chips: **400** `flagged` · **18** `rings` · `Biggest: 10 txns · 6 cards · 1 email · 1 device` | "Fraud rings." |

### 7 · Final solution and scope (light, then navy)

| Shot | Time | Visual | Motion and highlights | Chips and labels | Cue |
|---|---|---|---|---|---|
| 7.1 | 12:00 – 12:20 | Slide 11 (full view) | Outline the bottom line "We built the queue, not just another score" | **0.648 · 0.927 · 235 of 420** as three chips | "To sum up" |
| 7.2 | 12:20 – 12:45 | Slide 11 | Outline the four limits in order, in amber | None | "We want to be upfront about the limits" |
| 7.3 | 12:45 – 13:05 | Slide 11 | Outline the four next steps in order, in blue | None | "With more time we'd blend XGBoost" |
| 7.4 | 13:05 – 13:15 | Screen captures of GitHub, then LinkedIn (about 5 s each) | Slow push-in, 0.3 s dissolve between them | Lower-third: **Aditya Shibu** · Team Lead, Team NextAI | "My GitHub and LinkedIn are on screen now" |
| End | 13:15 – 13:18 | End card: navy bg, text only | Fade in | **Team NextAI** (Cambria 72 px, white) · `Deep Data Hack 3.0 · PS3 · Transaction Fraud Console` · GitHub and LinkedIn URLs | After the last word |

---

## 5 · Export checklist

- 1920×1080, 30 fps, H.264 MP4, AAC audio, voice loudness about −16 LUFS.
- Every chip number matches the fact sheet in `PS3_video_prompt.md`.
- Nothing is cropped on any slide or diagram, and no chip overlaps the stage.
- Chapter tag and progress bar are correct in every chapter.
- The amber "dashboard is a separate run" note appears in 6.0.
- The "Illustrative, not our real curve" label appears in 4.1.
- Deliver the `.srt`, the chapter list, and a note listing anything that differed from this spec.