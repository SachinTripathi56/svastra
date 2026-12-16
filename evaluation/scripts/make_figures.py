"""All report figures from files in evaluation/results (no model run). python evaluation/scripts/make_figures.py"""
import json, os, re
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, "..", "results"); F = os.path.join(R, "figures"); os.makedirs(F, exist_ok=True)
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
M = [("ft-e4b", "Clario fine-tuned E4B", "#1f6f8b"), ("base-e4b", "Base Gemma 4 E4B", "#e08a1e"), ("base-e2b", "Base Gemma 4 E2B", "#5a9e4b")]
D = {k: json.load(open(os.path.join(R, f"extraction_{k}-psytar300.json"))) for k, _, _ in M}
def labels(ax, bars, fmt="{:.3f}"):
    for b in bars: ax.text(b.get_x() + b.get_width() / 2, b.get_height(), fmt.format(b.get_height()), ha="center", va="bottom", fontsize=8)
def grouped(ax, keys, names, fmt="{:.3f}"):
    w = 0.8 / len(M)
    for i, (k, n, c) in enumerate(M):
        bars = ax.bar([j + (i - (len(M) - 1) / 2) * w for j in range(len(keys))], [D[k][x] for x in keys], w, label=n, color=c); labels(ax, bars, fmt)
    ax.set_xticks(range(len(keys))); ax.set_xticklabels(names)

# 1 accuracy
fig, ax = plt.subplots(figsize=(8, 4.2)); grouped(ax, ["resolved_entity_precision", "resolved_entity_recall", "resolved_entity_f1", "resolved_hpo_id_accuracy"], ["Precision", "Recall", "F1", "HPO-id accuracy"])
ax.set_ylim(0, 1); ax.set_title("PsyTAR-300 extraction, after the app's HPO check"); ax.legend(); plt.tight_layout(); plt.savefig(f"{F}/accuracy.png", dpi=140); plt.close()
# 2 raw vs resolved F1
fig, ax = plt.subplots(figsize=(7, 4)); grouped(ax, ["entity_f1", "fuzzy_f1", "resolved_entity_f1"], ["Raw (model's own HPO code)", "Fuzzy wording", "After HPO check"])
ax.set_ylim(0, 0.8); ax.set_title("What each scoring step adds (F1)"); ax.legend(); plt.tight_layout(); plt.savefig(f"{F}/f1_by_scoring.png", dpi=140); plt.close()
# 3 TP/FP/FN
fig, ax = plt.subplots(figsize=(7.5, 4)); bot = [0] * 3
for key, nm, col in [("resolved_tp", "Correct", "#5a9e4b"), ("resolved_fp", "Extra (not annotated)", "#d9534f"), ("resolved_fn", "Missed", "#999999")]:
    v = [D[k][key] for k, _, _ in M]; ax.bar([n for _, n, _ in M], v, bottom=bot, label=nm, color=col)
    for i, x in enumerate(v): ax.text(i, bot[i] + x / 2, str(x), ha="center", color="white", fontsize=9)
    bot = [a + b for a, b in zip(bot, v)]
ax.set_title("Entities after HPO check (gold = 491)"); ax.legend(); plt.tight_layout(); plt.savefig(f"{F}/tp_fp_fn.png", dpi=140); plt.close()
# 4 contract
fig, ax = plt.subplots(figsize=(8, 4)); grouped(ax, ["json_validity_rate", "schema_valid_rate", "quote_grounding_rate"], ["Valid JSON", "Strict schema", "Quote in patient text"], "{:.3f}")
ax.set_ylim(0.6, 1.05); ax.set_title("Output contract"); ax.legend(loc="lower right"); plt.tight_layout(); plt.savefig(f"{F}/contract.png", dpi=140); plt.close()
# 5 speed
fig, ax = plt.subplots(1, 3, figsize=(13, 3.8))
for a, keys, nm, t in [(ax[0], ["latency_p50_s", "latency_p95_s"], ["p50", "p95"], "Latency per diary (s)")]:
    grouped(a, keys, nm, "{:.1f}"); a.set_title(t); a.legend(fontsize=7)
b = ax[1].bar([n.replace("Base ", "Base\n").replace("Clario ", "Clario\n") for _, n, _ in M], [D[k]["usage"]["completion_tokens_per_note"] for k, _, _ in M], color=[c for _, _, c in M]); labels(ax[1], b, "{:.0f}"); ax[1].set_title("Output tokens per diary")
b = ax[2].bar([n.replace("Base ", "Base\n").replace("Clario ", "Clario\n") for _, n, _ in M], [D[k]["wall_s"] / 60 for k, _, _ in M], color=[c for _, _, c in M]); labels(ax[2], b, "{:.1f}"); ax[2].set_title("Wall time, 300 diaries (min)")
plt.tight_layout(); plt.savefig(f"{F}/speed.png", dpi=140); plt.close()
# 6 accuracy vs speed
fig, ax = plt.subplots(figsize=(6, 4.2))
for k, n, c in M: ax.scatter(D[k]["wall_s"] / 300, D[k]["resolved_entity_f1"], s=140, color=c, label=n)
ax.set_xlabel("Seconds per diary (wall clock)"); ax.set_ylabel("F1 after HPO check"); ax.set_title("Accuracy against speed"); ax.legend(fontsize=8); plt.tight_layout(); plt.savefig(f"{F}/accuracy_vs_speed.png", dpi=140); plt.close()
# 7 reproduction vs published
pub = {"ft-e4b": 0.365, "base-e4b": 0.463}
fig, ax = plt.subplots(figsize=(6, 4)); xs = [0, 1]; w = 0.35
b1 = ax.bar([x - w / 2 for x in xs], [pub["ft-e4b"], pub["base-e4b"]], w, label="Published (RTX 5060 Ti)", color="#bbbbbb"); b2 = ax.bar([x + w / 2 for x in xs], [D["ft-e4b"]["resolved_entity_f1"], D["base-e4b"]["resolved_entity_f1"]], w, label="This run (RTX 3070)", color="#1f6f8b")
labels(ax, b1); labels(ax, b2); ax.set_xticks(xs); ax.set_xticklabels(["Fine-tuned E4B", "Base E4B"]); ax.set_ylim(0, 0.6); ax.set_title("Reproduction check, PsyTAR-300 F1"); ax.legend(); plt.tight_layout(); plt.savefig(f"{F}/reproduction.png", dpi=140); plt.close()
# 8 repo-documented synthetic results (historical, not re-run)
syn = [("Fine-tuned E4B, vLLM", .693), ("Fine-tuned E4B, GGUF Q4_K_M (CPU)", .644), ("DeepSeek-V4-Flash", .495), ("Gemma 4 31B", .471), ("Base Gemma 4 E4B", .356), ("Jev retrieve-then-decide", .324)]
fig, ax = plt.subplots(figsize=(8, 3.8)); b = ax.barh([n for n, _ in syn][::-1], [v for _, v in syn][::-1], color="#bbbbbb"); [ax.text(x.get_width(), x.get_y() + x.get_height() / 2, f" {x.get_width():.3f}", va="center") for x in b]
ax.set_xlim(0, 0.85); ax.set_title("Documented in the repo: 100 synthetic test diaries, F1 (not re-run here)"); plt.tight_layout(); plt.savefig(f"{F}/documented_synthetic.png", dpi=140); plt.close()
# 9 pii leak
txt = open(os.path.join(R, "pii_leak.txt"), encoding="utf-8").read()
test = txt.split("== dev")[0]
rows = [(m.group(1), float(m.group(2))) for m in re.finditer(r"^\s+(\w+)\s+n=\s*\d+ leak=([\d.]+)", test, re.M)]
fig, ax = plt.subplots(figsize=(8, 3.8)); b = ax.bar([r[0] for r in rows], [r[1] * 100 for r in rows], color="#d9534f"); labels(ax, b, "{:.1f}")
ax.set_ylabel("Identifiers missed (%)"); ax.set_title("De-identification miss rate by category (held-out half, overall 5.8 %)"); plt.xticks(rotation=35, ha="right"); plt.tight_layout(); plt.savefig(f"{F}/pii_leak.png", dpi=140); plt.close()
# 10 app test timings
app = json.load(open(os.path.join(R, "app_test_result.json"), encoding="utf-8"))
fig, ax = plt.subplots(figsize=(8, 3.8)); b = ax.bar([a["case"] for a in app], [a["secs"] for a in app], color=["#d9534f" if a.get("safety") else "#1f6f8b" for a in app]); labels(ax, b, "{:.1f}")
ax.set_ylabel("Seconds until extraction done"); ax.set_title("Live app, one diary entry each (red = safety notice raised)"); plt.xticks(rotation=25, ha="right"); plt.tight_layout(); plt.savefig(f"{F}/app_entry_time.png", dpi=140); plt.close()
# 11 tests
fig, ax = plt.subplots(figsize=(6, 2.8)); ax.barh(["Stock Windows", "With tzdata + UTF-8"], [724, 741], color=["#d9534f", "#5a9e4b"]); [ax.text(v, i, f" {v} / 741 pass", va="center") for i, v in enumerate([724, 741])]
ax.set_xlim(0, 900); ax.set_title("Backend test suite"); plt.tight_layout(); plt.savefig(f"{F}/tests.png", dpi=140); plt.close()
print("figures:", sorted(os.listdir(F)))
