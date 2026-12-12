# Prompt: Produce the PS3 project explanation video

_Paste everything below this line into the video/editing AI. Attach the files listed in section 3. Replace the two URL placeholders in section 3 first._

---

## 1 · Your job

You are a video producer. Produce a **narrated explainer video of about 13 minutes** (12:00 to 13:30 is fine) for a hackathon prize-verification submission.

- **Project:** PS3 Transaction Fraud Console, by Team NextAI, for Deep Data Hack 3.0 (K.R. Mangalam University, 23 Oct 2026). The team won 1st place.
- **Presenter:** Aditya Shibu, team lead. He is the only speaker.
- **Audience:** the organisers and faculty verifying the submission. They are technical but not specialists in fraud.
- **What the organisers require the video to cover:**
    1. Problem statement and objective
    2. Dataset and data preprocessing
    3. Methodology and technical approach
    4. Model development and implementation
    5. Results, findings and key insights
    6. Final solution, impact and future scope
- **Tone:** clear, confident and honest. A student team explaining real work. Not corporate, no hype.

The narration is fully written (appendix, section 8). **Use it as given.** Don't rewrite it, add claims, or shorten it unless asked.

## 2 · Hard rules

1. **Numbers.** Use only the numbers in section 4. If a number on a supplied image or slide differs from section 4, **don't "fix" it by redrawing the image**, and tell the user in your final notes. The only exception is the dashboard (rule 4).
2. **Cues are not narration.** In the appendix, the text under **Say:** is voiceover. Anything in italic square brackets, like `*[Switch to accuracy trap]*`, is a **stage direction. Never voice it.** Use it for cutting visuals.
3. **No invented footage.** Don't generate fake dashboard screens, fake charts or stock footage. Use only the supplied files. If a live dashboard screen recording is supplied, use it. Otherwise use the six dashboard screenshots with slow zoom/pan and highlight boxes.
4. **Dashboard numbers differ slightly.** The dashboard screenshots show an older run (AUROC 0.931, AUPRC 0.644, 231 of 420 caught, threshold 0.170). The script already has a line the narrator says to cover this. Don't overlay corrections on the screenshots. Do show the on-screen note in section 5, scene 6.
5. **Accuracy.** Never state or imply that the model's accuracy is 75%. Accuracy at the 2% operating point is 98.3%, and the point of the video is that accuracy is the wrong metric here. The honest number is precision, about 73%.
6. **No invented content.** Don't add EDA findings, benchmarks, comparisons to other teams, or any claim not in the script.
7. **Readability.** All text on screen must be legible at 1080p and on a phone. Don't crop slide text.
8. **No music.** Optionally a very quiet, steady room tone. No sound effects.

## 3 · Input files (attached by the user)

|File|Use in scene|
|---|---|
|`PS3-Transaction-Fraud-Console-updated.pptx` (11 slides). If you can't render PPTX, ask for it exported as PDF or PNGs.|0 to 5, 7|
|`explain_accuracy_trap.svg`|1|
|`fraud_pipeline.svg`|2|
|`explain_uid_trick.svg`|3|
|`explain_time_split.svg`|3|
|`explain_boosting_early_stopping.svg` (illustrative curve, say so on screen)|4|
|`explain_confusion_matrix.svg`|5|
|`explain_threshold_tradeoff.svg`|5|
|`01_overview.png`, `02_model.png`, `03_alert_console.png`, `04_explain.png`, `05_rescore.png`, `06_fraud_rings.png` (dashboard tabs). A live screen recording is better if supplied.|6|
|`notebook227d2e39b5.ipynb` (final Kaggle notebook). Show 5 seconds of scrolling the model cell in scene 4 if a screenshot is supplied.|4|
|`Untitled8.ipynb` (EDA notebook, not part of the submission). Show only 3 to 5 seconds, in scene 2.|2|
|Narrator recording, if supplied (see section 6)|all|
|Screen captures of the presenter's GitHub and LinkedIn profiles|7|

**Presenter links (for end card text):**

- GitHub: `[GITHUB URL]`
- LinkedIn: `[LINKEDIN URL]`

## 4 · Fact sheet (the only numbers you may show or say)

|Item|Value|
|---|---|
|Fraud rate (train)|2.66% (about 3 in 100)|
|Train / test rows|80,000 / 20,000 (test is later in time)|
|Validation split|first 80% of train by time = 64,000 rows; last 20% = 16,000 rows with 420 frauds (2.62%)|
|V columns|339 trimmed to 138|
|Features|455 built, 254 kept|
|Model|LightGBM, early stopping on AUPRC, stopped at 530 trees|
|Final model|retrained on all 80,000 rows, 609 trees, 3 seeds (42, 7, 2026) averaged|
|AUPRC|0.648 (random = 0.026, about 25×)|
|AUROC|0.927|
|Alert threshold (top 2%)|0.150 (the 320th riskiest score)|
|At the 2% threshold|320 alerts, 235 real frauds, 85 false alarms, 185 missed, 15,495 correctly ignored|
|Precision / recall|73% / 56%|
|Accuracy|98.3% at the 2% threshold; 97.4% for "predict legit for everything"|
|Random review of 320|finds about 8 frauds|
|Submission|20,000 scores; 16,104 below 0.01; 415 above 0.150 (2.1%)|
|Top features (gain)|C12, C13, uid_amt_std, card2_count, card1; 5 of the top 10 are the team's own features|
|Dashboard (older run, scene 6 only)|6 tabs: Overview, Model, Alert console, Explain, Rescore, Fraud rings. At 2% capacity it shows 320 alerts. 400 flagged transactions form 18 rings; the biggest has 10 transactions, 6 cards, 1 email, 1 device.|

## 5 · Storyboard

Format: 16:9, 1920×1080, 30 fps. Slides and diagrams full-screen on a plain background. Use simple callouts (large number, short label) that appear as the narrator says each one and leave 3 to 4 seconds later. Keep a consistent font and colour palette that matches the slides.

|#|Time|Visuals|Callouts and notes|
|---|---|---|---|
|0|0:00 – 0:30|Slide 1.|Lower-third for 4 seconds: "Aditya Shibu · Team Lead · Team NextAI". Show AUPRC 0.648, AUROC 0.927 and "235 of 420 frauds caught at 2% review" as he says them.|
|1|0:30 – 1:45|Slide 2, then cut to `explain_accuracy_trap.svg` at "Why not accuracy?".|"2.66% fraud". Highlight 97.4% vs 98.3%. "AUPRC: random = 0.026".|
|2|1:45 – 3:15|Slide 3, then `fraud_pipeline.svg` zoomed to the load, join, features and V-trim steps. 3 to 5 seconds of the EDA notebook scrolling at "Before modelling we also did EDA".|"80,000 train / 20,000 test". "Left join on TransactionID". "339 to 138 V columns".|
|3|3:15 – 5:45|Slide 4, then `explain_uid_trick.svg`, then Slide 5 with `explain_time_split.svg`.|"455 to 254 features". Name the five groups as he lists them. "64,000 train / 16,000 validation".|
|4|5:45 – 7:30|`explain_boosting_early_stopping.svg` with the label "Illustrative, not our real curve". Then the notebook model cell if supplied, otherwise a text card of the settings.|"530 trees", "609 trees, 3 seeds: 42, 7, 2026".|
|5|7:30 – 10:00|Slide 6, Slide 7, `explain_confusion_matrix.svg`, `explain_threshold_tradeoff.svg`, Slide 8, Slide 9, in that order.|"AUPRC 0.648 · AUROC 0.927". "235 / 320 alerts = 73% precision". "235 / 420 frauds = 56% recall". "98.3% accuracy hides 185 missed frauds". "16,104 below 0.01 · 415 above 0.150".|
|6|10:00 – 12:00|Live dashboard recording if supplied. Otherwise the six screenshots in tab order, with slow zoom and a highlight box on the area being discussed. Tab name as a label each time.|At the start, a small note on screen for 6 seconds: "Dashboard is a separate run of the model, so its numbers differ slightly." Note this scene reads "[DASH]" in the script.|
|7|12:00 – 13:15|Slide 11, then screen captures of the presenter's GitHub and LinkedIn pages for the last few seconds, then a 3-second end card.|End card: "Team NextAI · Deep Data Hack 3.0 · PS3" plus the two URLs.|

If the narration runs longer or shorter than the times above, keep the **order** and let the cuts follow the narration. Never speed up or slow down the narrator by more than about 5%.

## 6 · Voiceover

- If the user supplies a recording: use it, cut breaths and long pauses lightly, and match visuals to it.
- If not: generate a calm, clear, natural-paced voice reading the narration exactly. Tell the user it is synthetic, and keep the timeline easy to swap for his own recording.
- Don't voice the stage directions in italic brackets (rule 2).

## 7 · Deliverables

1. `NextAI_PS3_Explanation_Video.mp4` (1080p, H.264, AAC).
2. `NextAI_PS3_Explanation_Video.srt` captions that match the narration exactly.
3. A chapter list with timestamps (one per scene).
4. A short list of anything you could not do, any supplied file that looked wrong or was missing, and any number on screen that differs from section 4.

If you cannot render video at all, deliver instead: (a) a scene-by-scene edit decision list with exact file names and in/out points, (b) the SRT, and (c) the narration split into timed segments, so a person can assemble it quickly in a video editor.

## 8 · Appendix: full narration and cues

Text under **Say:** is voiceover. Italic bracketed text is a cue only. `[DASH]` marks sections that show dashboard-run numbers.

## 0 · Intro `0:00 – 0:30`

**On screen:** Slide 1.

**Say:**

> Hi, I'm Aditya Shibu, team lead of Team NextAI. This is our full walkthrough of Problem Statement 3 at Deep Data Hack 3.0: e-commerce transaction fraud detection.
> 
> The one-line version: we don't just score transactions, we build the review queue, so analysts only look at the riskiest 2%.
> 
> Three numbers to remember: AUPRC 0.648, AUROC 0.927, and 235 of 420 frauds caught when analysts review only 2% of traffic.
> 
> I built the pipeline and the dashboard. Kshitij did the EDA and dataset work, Lakshya made the presentation, and Akash did the research.

---

## 1 · Problem statement and objective `0:30 – 1:45`

**On screen:** Slide 2, then `explain_accuracy_trap.svg`.

**Say:**

> The data is the IEEE-CIS fraud dataset from Vesta. We get 80,000 labelled training transactions and 20,000 test transactions with the labels hidden. About 2.66% of the training data is fraud, so roughly 3 in every 100.
> 
> The task: for every test transaction, output a fraud probability between 0 and 1. We're judged on AUPRC and AUROC.
> 
> _[Switch to accuracy trap]_ Why not accuracy? On our validation slice, a model that says "legit" for everything is 97.4% accurate and catches zero fraud. Our model at a 2% alert level is 98.3%. Less than one point better, even though it catches most of the fraud it flags. Accuracy can't see the difference, so we use AUPRC, where a random model scores about 0.026, and AUROC.
> 
> So our objective isn't "classify". It's rank: push the fraud to the top, because analysts can only review a small slice. We assumed 2%. That's an assumption, and it's one setting you can change.

---

## 2 · Dataset and preprocessing `1:45 – 3:15`

**On screen:** Slide 3, then `fraud_pipeline.svg` (steps 0 to 2b), then the EDA notebook.

**Say:**

> The data comes as two tables. The transaction table has amount, product, card, address, and the anonymous C, D, M and V columns. The identity table has device, browser and OS, but only for some transactions.
> 
> We left-join on TransactionID, so we never lose a transaction. Missing identity data stays blank, and LightGBM handles blanks natively, so we don't impute anything. We sort everything by time and check that the test set really comes after the training set. It does, and that's why our validation has to be time-based.
> 
> There are 339 anonymous V columns. They come in groups that are blank in exactly the same rows and are highly correlated, so most are near-copies. Inside each group we keep the most informative column and drop the ones that correlate above 0.75 with it. That takes 339 down to 138. Text columns become categories, so no one-hot encoding.
> 
> _[Flash the EDA notebook for a few seconds]_ Before modelling we also did EDA: class balance, missing rates, fraud by hour, amount and product, and which columns separate fraud. It wasn't part of the submission, but it's in the notebook if you want to look. It also gave us the first draft of our customer ID, which we refined in the final pipeline. I'll show that in a second.

---

## 3 · Methodology and technical approach `3:15 – 5:45`

**On screen:** Slide 4, `explain_uid_trick.svg`, then Slide 5 with `explain_time_split.svg`.

**Say:**

> The core idea: fraud is behaviour that doesn't fit the customer. So we don't hand the model raw IDs, we describe how each customer normally behaves. We built 455 candidate features and kept 254 after trimming the V columns. Five groups:
> 
> **Time:** hour and day of week. Fraud rates shift across the day.
> 
> **Amount:** log amount, and the cents part, because fraudsters favour certain amount patterns.
> 
> **Email match:** whether the purchaser and recipient email domains are the same.
> 
> **Rarity:** how often a card, address, email domain or device appears, counted across train and test inputs. Never labels. A raw ID like card1 is meaningless to a model, but "how rare is this card" is a real signal.
> 
> **Behaviour:** the customer's average spend and spread, how far this purchase is from it, how long since their last purchase, and how many purchases so far.
> 
> _[uid SVG]_ Behaviour features need a customer ID, and the dataset doesn't have one. D1 is days since the card's first use, so day minus D1 is the card's start date. Look at the example: transaction A on day 130 with D1 of 30, transaction B on day 150 with D1 of 50. Both give a start date of day 100. Same card, same address, same start date: same customer. It's a trick known from past Kaggle winners.
> 
> We drop TransactionID, TransactionDT, the day, and the uid itself. TransactionDT is just a clock, and a model that learns "later means more fraud" can't use that on future data.
> 
> _[Time split]_ Validation: the test set is from the future, so we copy that. The first 80% of training by time is 64,000 rows for learning. The last 20% is 16,000 rows with 420 frauds, our pretend future. A random split would leak future patterns, and the scores would look great and then fail on the real test.

---

## 4 · Model development and implementation `5:45 – 7:30`

**On screen:** `explain_boosting_early_stopping.svg`, then the model cell in the Kaggle notebook.

**Say:**

> The model is LightGBM, gradient-boosted decision trees: many small trees, each fixing the mistakes of the ones before it. It's a standard strong choice for tabular data, and it handles blanks and categories by itself.
> 
> _[SVG]_ This picture is illustrative, not our real curve. Training keeps improving, but validation peaks and then falls. Early stopping catches that.
> 
> Our settings: up to 2,000 trees, but a learning rate of 0.03 so each tree only nudges the answer. 48 leaves, at least 40 rows per leaf. Each tree sees 30% of the features and 80% of the rows, with L2 regularisation of 5, all to fight overfitting.
> 
> We stop when validation AUPRC hasn't improved for 100 rounds. We watch AUPRC because it's our main metric. It settled at 530 trees.
> 
> For the final model, now that the setup is trusted, we retrain on all 80,000 rows with 15% more trees, 609, because there's more data. We average three seeds: 42, 7 and 2026. The output is one probability per test row, in the same order as the sample file. We assert the length matches, nothing is missing, and every value is between 0 and 1. The mean probability is about 0.02, the same ballpark as the fraud rate.

---

## 5 · Results, findings and key insights `7:30 – 10:00`

**On screen:** Slide 6, Slide 7, `explain_confusion_matrix.svg`, `explain_threshold_tradeoff.svg`, Slide 8, Slide 9.

**Say:**

> _[Slide 6]_ On the 16,000-row future slice: AUPRC 0.648. A random model gets 0.026, so we're about 25 times better on the rare fraud class. AUROC is 0.927, meaning a random fraud outranks a random legit transaction about 93% of the time.
> 
> _[Slide 7]_ Now the business view. Analysts review the top 2%, which is 320 transactions on this slice. Our alert threshold is 0.150. It's not 0.5. It's the score of the 320th riskiest transaction.
> 
> Of those 320 alerts, 235 are real fraud: 73% precision. We catch 235 of the 420 frauds: 56% recall. Reviewing 320 transactions at random would find about 8.
> 
> _[Confusion matrix]_ Laid out as a matrix: 235 caught, 85 false alarms, 185 missed, and about 15,500 legit transactions correctly ignored. Accuracy comes out at 98.3%, and it completely hides those 185 missed frauds. That's the accuracy trap again. It's the same thing we told the judges: the headline accuracy looks great, but the honest number is precision, about 73%.
> 
> _[Threshold trade-off, **[DASH]**]_ Why not the default 0.5 cut-off? At 0.5 the model flags far fewer transactions. Precision rises to about 92%, but recall falls to about 33%, so most fraud is missed. Accuracy barely changes either way. So we set the threshold from analyst capacity, not from a default.
> 
> _[Slide 8]_ What drives the score: C12, C13, then our own behaviour features, the customer's spend spread and how rare the card is. Five of the top ten features are ones we built. C12, C13 and C8 are the strongest original columns. Their meaning is hidden, but they separate fraud. One caution: gain shows what the model relies on, not what causes fraud.
> 
> _[Slide 9]_ And this is the real submission. Of 20,000 test transactions, about 16,100 score below 0.01: the model is confident they're safe. 415 score above our 0.150 line, which is 2.1% of the test set. That matches the 2% we planned for, a good sign that test behaves like validation.

---

## 6 · Dashboard demo **[DASH]** `10:00 – 12:00`

**On screen:** Live dashboard (or `01_overview.png` to `06_fraud_rings.png`). Walk the tabs in order.

> The dashboard is a separate run of the model, so its numbers differ slightly from the notebook. Say this once at the start:
> 
> _"Small note: the dashboard shows AUROC 0.931 and AUPRC 0.644, from its own run of the model. The submitted notebook scores are 0.927 and 0.648. Same pipeline, slightly different numbers in the third decimal."_

**Say:**

> The dashboard is what an analyst would actually use. Six tabs.
> 
> **Overview.** The holdout has 16,000 transactions, 420 frauds, about $48,000 in fraud value. The chart shows volume and fraud rate by hour. Fraud rate runs highest in the early-morning hours, when overall volume is lowest.
> 
> **Model.** ROC and precision-recall curves, with the random baseline for comparison. The header is upfront that these scores came from a validation slice that also chose the model, so they're an upper bound.
> 
> **Alert console.** The main tool. Move the review-capacity slider and everything updates: threshold, alerts, frauds caught, precision, recall. At 2% that's 320 alerts, and a bit over half of the frauds caught. At 0.5% every one of the 80 alerts is real fraud. Set a review cost per alert and it estimates net savings: about $20,900 at an assumed $5 per alert. That's a proxy, not observed loss. It assumes a caught fraud would otherwise be lost in full.
> 
> **Explain.** The left chart is what drives the score overall. Below it you pick any alert and see why it was flagged. Alert 2453, a $60 transaction at 0.997, was driven mostly by the device info.
> 
> **Rescore.** Pick a test transaction, change the amount, email domain or product, and the saved model rescores it live, with no retraining. Amount-based features are recomputed, and the behavioural ones stay as observed. _[Do a live edit that visibly moves the score. Test it first. The screenshot row didn't move.]_
> 
> **Fraud rings.** Flagged transactions that share a card-and-address key or a device get grouped. At 2%, 400 flagged transactions form 18 rings of three or more. The biggest is 10 transactions across 6 different cards, but one email and one device. That's a ring an analyst would want to look at together, not one alert at a time.

---

## 7 · Final solution, impact and future scope `12:00 – 13:15`

**On screen:** Slide 11, then your GitHub and LinkedIn profiles for the last few seconds.

**Say:**

> To sum up: a LightGBM model on behaviour and rarity features, validated on the future, with an alert threshold set from analyst capacity, plus a dashboard that turns scores into a review queue.
> 
> The impact: instead of reading 16,000 transactions, an analyst reads 320 and finds more than half the fraud. And the rings view shows where the same device or email is behind several cards.
> 
> We want to be upfront about the limits. The validation slice also picked the tree count, so our scores are slightly optimistic. The 2% capacity is an assumption. Counts and customer averages use train and test inputs, never labels. And the customer ID is a proxy that may weaken if card habits change.
> 
> With more time we'd blend XGBoost and CatBoost with LightGBM, tune the hyperparameters, keep a sealed final slice and score it once, and feed analyst decisions back in as labels so the model retrains regularly.
> 
> We built the queue, not just another score. Thank you to the judges, the organisers, and K.R. Mangalam University. My GitHub and LinkedIn are on screen now if you want to see more of our work. I'm Aditya Shibu, with Kshitij, Lakshya and Akash: Team NextAI.

