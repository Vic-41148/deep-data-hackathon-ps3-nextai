# PS3 · Transaction Fraud Console: Video Script

**Team NextAI · Deep Data Hack 3.0 · PS_3 E-commerce Transaction Fraud Detection**
Presenter: Aditya Shibu, solo. Target length: about 12 to 13 minutes. To cut to about 10, skip the Rescore tab (section 6).

---

## Fix before recording

**1. Final numbers = notebook + PPT** (AUROC 0.9272, AUPRC 0.6477, 235 of 420 caught, threshold 0.150, 73% precision, 56% recall). This script uses them everywhere. Still showing the old numbers:
- The **live dashboard and the 6 dashboard screenshots** (AUROC 0.931, AUPRC 0.644, 231 of 420, threshold 0.170). Section 6 has a line to say once up front. Best fix: regenerate the dashboard from the notebook run.
- The **0.5 cut-off row** in `explain_threshold_tradeoff.svg` (92% precision, 33% recall). Those come from the dashboard run. The notebook never printed them, so they're only approximate.

Corrected copies of `explain_confusion_matrix.svg`, `explain_accuracy_trap.svg` and `explain_threshold_tradeoff.svg` (top-2% row) now match the notebook numbers.

**2. Accuracy vs precision.** Accuracy at the 2% operating point is **98.3%**, and predicting "legit" for everything is **97.4%**, so accuracy is the trap. The honest number is **precision, about 73%** (235 of 320 alerts are real fraud). The script frames it that way, matching what you told the judges. In the LinkedIn post, don't say the real accuracy is ~75%. Say the accuracy looks like 98% but precision is the real number.

---

## Asset map

| Shown | File |
|---|---|
| Slides 1 to 11 | `PS3-Transaction-Fraud-Console-updated.pptx` |
| Accuracy trap | `explain_accuracy_trap.svg` |
| Customer ID trick | `explain_uid_trick.svg` |
| Time vs random split | `explain_time_split.svg` |
| Boosting + early stopping | `explain_boosting_early_stopping.svg` |
| Confusion matrix | `explain_confusion_matrix.svg` |
| Threshold trade-off | `explain_threshold_tradeoff.svg` |
| Full pipeline | `fraud_pipeline.svg` |
| Dashboard tabs | `01_overview.png` to `06_fraud_rings.png` (or live app) |
| Final code | Kaggle notebook (`notebook227d2e39b5.ipynb`) |
| EDA (not submitted) | `Untitled8.ipynb` |

---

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
> *[Switch to accuracy trap]* Why not accuracy? On our validation slice, a model that says "legit" for everything is 97.4% accurate and catches zero fraud. Our model at a 2% alert level is 98.3%. Less than one point better, even though it catches most of the fraud it flags. Accuracy can't see the difference, so we use AUPRC, where a random model scores about 0.026, and AUROC.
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
> *[Flash the EDA notebook for a few seconds]* Before modelling we also did EDA: class balance, missing rates, fraud by hour, amount and product, and which columns separate fraud. It wasn't part of the submission, but it's in the notebook if you want to look. It also gave us the first draft of our customer ID, which we refined in the final pipeline. I'll show that in a second.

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
> *[uid SVG]* Behaviour features need a customer ID, and the dataset doesn't have one. D1 is days since the card's first use, so day minus D1 is the card's start date. Look at the example: transaction A on day 130 with D1 of 30, transaction B on day 150 with D1 of 50. Both give a start date of day 100. Same card, same address, same start date: same customer. It's a trick known from past Kaggle winners.
>
> We drop TransactionID, TransactionDT, the day, and the uid itself. TransactionDT is just a clock, and a model that learns "later means more fraud" can't use that on future data.
>
> *[Time split]* Validation: the test set is from the future, so we copy that. The first 80% of training by time is 64,000 rows for learning. The last 20% is 16,000 rows with 420 frauds, our pretend future. A random split would leak future patterns, and the scores would look great and then fail on the real test.

---

## 4 · Model development and implementation `5:45 – 7:30`

**On screen:** `explain_boosting_early_stopping.svg`, then the model cell in the Kaggle notebook.

**Say:**

> The model is LightGBM, gradient-boosted decision trees: many small trees, each fixing the mistakes of the ones before it. It's a standard strong choice for tabular data, and it handles blanks and categories by itself.
>
> *[SVG]* This picture is illustrative, not our real curve. Training keeps improving, but validation peaks and then falls. Early stopping catches that.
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

> *[Slide 6]* On the 16,000-row future slice: AUPRC 0.648. A random model gets 0.026, so we're about 25 times better on the rare fraud class. AUROC is 0.927, meaning a random fraud outranks a random legit transaction about 93% of the time.
>
> *[Slide 7]* Now the business view. Analysts review the top 2%, which is 320 transactions on this slice. Our alert threshold is 0.150. It's not 0.5. It's the score of the 320th riskiest transaction.
>
> Of those 320 alerts, 235 are real fraud: 73% precision. We catch 235 of the 420 frauds: 56% recall. Reviewing 320 transactions at random would find about 8.
>
> *[Confusion matrix]* Laid out as a matrix: 235 caught, 85 false alarms, 185 missed, and about 15,500 legit transactions correctly ignored. Accuracy comes out at 98.3%, and it completely hides those 185 missed frauds. That's the accuracy trap again. It's the same thing we told the judges: the headline accuracy looks great, but the honest number is precision, about 73%.
>
> *[Threshold trade-off, **[DASH]**]* Why not the default 0.5 cut-off? At 0.5 the model flags far fewer transactions. Precision rises to about 92%, but recall falls to about 33%, so most fraud is missed. Accuracy barely changes either way. So we set the threshold from analyst capacity, not from a default.
>
> *[Slide 8]* What drives the score: C12, C13, then our own behaviour features, the customer's spend spread and how rare the card is. Five of the top ten features are ones we built. C12, C13 and C8 are the strongest original columns. Their meaning is hidden, but they separate fraud. One caution: gain shows what the model relies on, not what causes fraud.
>
> *[Slide 9]* And this is the real submission. Of 20,000 test transactions, about 16,100 score below 0.01: the model is confident they're safe. 415 score above our 0.150 line, which is 2.1% of the test set. That matches the 2% we planned for, a good sign that test behaves like validation.

---

## 6 · Dashboard demo **[DASH]** `10:00 – 12:00`

**On screen:** Live dashboard (or `01_overview.png` to `06_fraud_rings.png`). Walk the tabs in order.

> The dashboard is a separate run of the model, so its numbers differ slightly from the notebook. Say this once at the start:
>
> *"Small note: the dashboard shows AUROC 0.931 and AUPRC 0.644, from its own run of the model. The submitted notebook scores are 0.927 and 0.648. Same pipeline, slightly different numbers in the third decimal."*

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
> **Rescore.** Pick a test transaction, change the amount, email domain or product, and the saved model rescores it live, with no retraining. Amount-based features are recomputed, and the behavioural ones stay as observed. *[Do a live edit that visibly moves the score. Test it first. The screenshot row didn't move.]*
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

---

## Recording checklist

- Record at 1080p, with the slides and the dashboard full-screen. Close other tabs, bookmarks and notifications.
- Have your GitHub and LinkedIn pages open in tabs for the ending.
- Rehearse the Rescore demo first. Pick a row and edit that visibly changes the score.
- Match the on-screen numbers to what you say. Regenerate the dashboard and confusion-matrix SVG if you can.
- Name the files clearly, for example `NextAI_PS3_Final_PPT.pptx` and `NextAI_PS3_Explanation_Video.mp4`.
- Check that sharing is set up so the organisers can open the Drive upload.