"""Generate ps3_fraud_colab.ipynb from ps3_fraud_pipeline.py (single source of truth).

Run:  python build_notebook.py
"""
import json
import re

SRC = "ps3_fraud_pipeline.py"
OUT = "ps3_fraud_colab.ipynb"

text = open(SRC).read()
chunks = re.split(r"^# %%", text, flags=re.M)

def md(s):
    lines = []
    for ln in s.splitlines():
        if ln.startswith("# "):
            lines.append(ln[2:])
        elif ln.strip() == "#":
            lines.append("")
        elif ln.startswith("#"):
            lines.append(ln[1:].lstrip())
        else:
            lines.append(ln)
    return "\n".join(lines).strip()

cells = []

title = md(chunks[0])
cells.append({"cell_type": "markdown", "metadata": {}, "source": title.splitlines(True)})

cells.append({
    "cell_type": "markdown", "metadata": {},
    "source": [
        "## Colab setup\n",
        "1. Runtime -> Change runtime type -> **T4 GPU** (optional but faster).\n",
        "2. Upload the `PS3` folder (5 CSVs) to `/content/PS3`.\n",
        "3. Run all. Total time on a Colab CPU: ~25-35 min; on T4: ~15-20 min.\n",
        "4. Outputs: `/content/ps3_out/submission.csv` + `/content/ps3_out/artifacts/` + `PROOF.md`.\n",
    ],
})

cells.append({
    "cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
    "source": [
        "#@title Install (run once per session)\n",
        "!pip -q install lightgbm catboost \"xgboost>=2.1,<3\" 2>&1 | tail -3\n",
        "import lightgbm, xgboost, catboost\n",
        "print('lightgbm', lightgbm.__version__, '| xgboost', xgboost.__version__, '| catboost', catboost.__version__)\n",
    ],
})

cells.append({
    "cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
    "source": [
        "#@title Point DATA_DIR at the uploaded CSVs (skipped if the folder is already found)\n",
        "import os\n",
        "if not os.path.exists('/content/PS3/train_transaction.csv'):\n",
        "    print('Upload the PS3 folder here (drag & drop), then re-run this cell.')\n",
        "    from google.colab import files\n",
        "    files.upload()  # select train_transaction.csv first; better: upload the whole folder via the file browser\n",
        "os.environ['DATA_DIR'] = '/content/PS3'\n",
        "print('DATA_DIR =', os.environ['DATA_DIR'])\n",
    ],
})

for ch in chunks[1:]:
    body = ch
    is_md = body.lstrip().startswith("[markdown]")
    if is_md:
        body = body.split("\n", 1)[1] if "\n" in body else ""
        cells.append({"cell_type": "markdown", "metadata": {}, "source": md(body).splitlines(True)})
    else:
        body = body.split("\n", 1)[1] if "\n" in body else ""
        cells.append({"cell_type": "code", "metadata": {}, "execution_count": None,
                      "outputs": [], "source": body.strip("\n").splitlines(True)})

cells.append({
    "cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
    "source": [
        "#@title Package outputs for download\n",
        "import shutil, os\n",
        "shutil.make_archive('/content/ps3_out/artifacts', 'zip', '/content/ps3_out/artifacts')\n",
        "print('submission.csv', round(os.path.getsize('/content/ps3_out/submission.csv')/1e6, 2), 'MB')\n",
        "print('artifacts.zip', round(os.path.getsize('/content/ps3_out/artifacts.zip')/1e6, 2), 'MB')\n",
        "from google.colab import files\n",
        "files.download('/content/ps3_out/submission.csv')\n",
        "files.download('/content/ps3_out/artifacts.zip')\n",
        "print(open('/content/ps3_out/PROOF.md').read()[:2000])\n",
    ],
})

cells = [c for c in cells if "".join(c["source"]).strip()]

nb = {
    "cells": cells,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.11"},
        "colab": {"provenance": []},
        "accelerator": "GPU",
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}
json.dump(nb, open(OUT, "w"), indent=1)
print(f"wrote {OUT}: {len(cells)} cells")
