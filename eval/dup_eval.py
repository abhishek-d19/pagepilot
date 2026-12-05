"""Evaluate near-duplicate question detection on a 60-pair JEE Physics dataset (dev/test split)."""

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.duplicates import MODEL_NAME, classify_pair, is_available  # noqa: E402

DATA_PATH = ROOT / "eval" / "data" / "dup_pairs.json"
RESULTS_JSON = ROOT / "eval" / "results" / "dup_eval_results.json"
RESULTS_MD = ROOT / "eval" / "results" / "dup_eval_report.md"
SWEEP_MD = ROOT / "eval" / "results" / "dup_threshold_sweep.md"


def build_dataset() -> list[dict]:
    """Build 60 labelled question pairs: 15 exact/near-exact, 15 paraphrases, 15 hard negatives, 15 unrelated."""
    pairs: list[dict] = []

    # 15 Exact or near-exact duplicates (label = 1)
    exact_bases = [
        (
            "A cyclist starts from rest and accelerates uniformly at 2 m/s^2 for 5 seconds. What is the distance covered? A) 15 m B) 25 m C) 50 m D) 10 m",
            "A cyclist starts from rest and accelerates uniformly at 2 m/s^2 for 5 s. Find the distance covered. A) 15 m B) 25 m C) 50 m D) 10 m",
        ),
        (
            "A 5 kg block is pulled on a smooth horizontal surface by a horizontal force of 20 N. Find the acceleration of the block.",
            "A 5 kg block is pulled on a smooth horizontal surface by a 20 N horizontal force. Find its acceleration.",
        ),
        (
            "A ball is thrown vertically upwards with speed u. The maximum height H reached is u^2/(2g). If initial speed is doubled, by what factor does H increase?",
            "A ball is thrown vertically upward with speed u. Maximum height H = u^2/(2g). If the initial speed is doubled, by what factor does maximum height increase?",
        ),
        (
            "A car accelerates from 10 m/s to 30 m/s while covering a distance of 100 m. What is its uniform acceleration?",
            "A car accelerates uniformly from 10 m/s to 30 m/s over a distance of 100 m. Find its acceleration.",
        ),
        (
            "A projectile is fired at an angle of 30 deg with the horizontal with speed 40 m/s. Take g = 10 m/s^2. What is its speed at the highest point?",
            "A projectile is launched at 30 deg to the horizontal with speed 40 m/s (g = 10 m/s^2). Find its speed at the highest point.",
        ),
        (
            "Two trains A and B of lengths 100 m each move on parallel tracks in opposite directions with speeds 15 m/s and 25 m/s. How long do they take to cross each other?",
            "Two trains A and B, each 100 m long, move on parallel tracks in opposite directions at 15 m/s and 25 m/s. Time to cross completely?",
        ),
        (
            "A 2 kg body changes its velocity from 3 m/s to 9 m/s in 3 s under a constant force. What is the magnitude of the force?",
            "A body of mass 2 kg changes velocity from 3 m/s to 9 m/s in 3 s under constant force. Find the force magnitude.",
        ),
        (
            "A block of mass 10 kg rests on a rough horizontal floor with mu = 0.4. Take g = 10 m/s^2. What minimum horizontal force starts the block moving?",
            "A 10 kg block rests on a rough horizontal floor (mu = 0.4, g = 10 m/s^2). Minimum horizontal force needed to start motion?",
        ),
        (
            "A 0.5 kg ball moving at 10 m/s is brought to rest by a wall in 0.1 s. What is the average force exerted by the wall?",
            "A ball of mass 0.5 kg moving at 10 m/s is stopped by a wall in 0.1 s. Find the average force exerted by the wall.",
        ),
        (
            "Two blocks of masses 2 kg and 3 kg are connected by a light string over a smooth pulley. Take g = 10 m/s^2. Find the acceleration.",
            "Two masses 2 kg and 3 kg are connected by a light string passing over a smooth light pulley (g = 10 m/s^2). Find their acceleration.",
        ),
        (
            "A lift of mass 500 kg accelerates upward at 2 m/s^2. What is the tension in the cable? (g = 10 m/s^2)",
            "A 500 kg lift accelerates upwards at 2 m/s^2 (g = 10 m/s^2). Find the cable tension.",
        ),
        (
            "A 60 kg person stands on a weighing scale in a lift moving downward with constant velocity 2 m/s. What does the scale read? (g = 10 m/s^2)",
            "A 60 kg person stands on a weighing scale inside a lift moving down at constant velocity 2 m/s (g = 10 m/s^2). Scale reading?",
        ),
        (
            "The momentum of a particle varies with time as p = 4t^2 kg m/s. What is the force on the particle at t = 2 s?",
            "A particle's momentum varies as p = 4t^2 kg m/s (t in seconds). Find the force at t = 2 s.",
        ),
        (
            "A 1200 kg car moving at 20 m/s is brought to rest by brakes with mu = 0.5. Find the stopping distance. (g = 10 m/s^2)",
            "A car of mass 1200 kg moving at 20 m/s stops via brakes with friction coefficient mu = 0.5 (g = 10 m/s^2). Find stopping distance.",
        ),
        (
            "A stone is projected from a cliff of height 45 m with horizontal velocity 20 m/s. Taking g = 10 m/s^2, find the horizontal distance from the base.",
            "A stone is thrown horizontally at 20 m/s from a 45 m high cliff (g = 10 m/s^2). Find horizontal range from cliff base.",
        ),
    ]
    for idx, (a, b) in enumerate(exact_bases, 1):
        pairs.append({"id": f"exact_{idx}", "text_a": a, "text_b": b, "label": 1, "category": "exact_or_near_exact"})

    # 15 Paraphrases (label = 1, same numbers/meaning, reworded)
    paraphrases = [
        (
            "Starting from rest, a rider speeds up at a steady 2 m/s^2 for 5 seconds. How far does the rider travel?",
            "A cyclist begins at 0 m/s and maintains uniform acceleration of 2 m/s^2 over 5 s. Compute total displacement.",
        ),
        (
            "A horizontal pull of 20 N acts on a 5 kg crate resting on a frictionless table. Calculate its acceleration.",
            "What acceleration does a 5 kg mass experience when pushed by 20 N along a smooth flat plane?",
        ),
        (
            "An object is tossed straight up. If we double its launch speed, how many times larger is its peak altitude?",
            "A ball is projected vertically upward. Doubling the initial velocity multiplies the maximum height reached by what factor?",
        ),
        (
            "A vehicle increases speed from 10 m/s to 30 m/s in 100 m with constant acceleration. Determine the acceleration.",
            "Over a 100 m stretch, a car speeds up uniformly from 10 m/s to 30 m/s. What is its acceleration?",
        ),
        (
            "A cannonball is shot at 40 m/s at 30 deg above ground (g = 10 m/s^2). How fast is it moving at the apex?",
            "Fired at 30 deg elevation with 40 m/s initial speed (g = 10 m/s^2), what is the projectile's speed at maximum height?",
        ),
        (
            "Two 100 m trains approach each other on adjacent tracks at 15 m/s and 25 m/s. How many seconds until they pass completely?",
            "Find the time required for two 100 m long trains travelling in opposite directions at 15 m/s and 25 m/s to clear each other.",
        ),
        (
            "In 3 s, a constant force boosts a 2 kg object from 3 m/s to 9 m/s. Compute the applied force.",
            "A 2 kg mass accelerates steadily from 3 m/s to 9 m/s over 3 seconds. What force acts on it?",
        ),
        (
            "On a rough floor (mu = 0.4, g = 10 m/s^2), a 10 kg box sits still. Find the threshold horizontal push to move it.",
            "What least horizontal force will overcome static friction (mu = 0.4) for a 10 kg block on a level surface (g = 10 m/s^2)?",
        ),
        (
            "A 0.5 kg sphere hits a rigid wall at 10 m/s and stops in 0.1 s. Estimate the mean force from the wall.",
            "What average force does a wall apply to halt a 0.5 kg ball travelling at 10 m/s within 0.1 seconds?",
        ),
        (
            "Over a frictionless pulley, a light cord links 2 kg and 3 kg blocks (g = 10 m/s^2). Find system acceleration.",
            "An Atwood machine carries 2 kg and 3 kg masses on a massless string (g = 10 m/s^2). Calculate the magnitude of acceleration.",
        ),
        (
            "An elevator of 500 kg rises with 2 m/s^2 upward acceleration (g = 10 m/s^2). Find the supporting cable's tension.",
            "Calculate the tension in the hoist cable of a 500 kg elevator accelerating upward at 2 m/s^2, taking g = 10 m/s^2.",
        ),
        (
            "A 60 kg passenger rides an elevator descending steadily at 2 m/s (g = 10 m/s^2). What weight does the floor scale show?",
            "Inside a lift moving downward at uniform 2 m/s, a 60 kg person stands on a weighing machine (g = 10 m/s^2). Find the reading.",
        ),
        (
            "Given linear momentum p = 4t^2 kg m/s, determine the net force acting at t = 2 s.",
            "If a particle's momentum grows with time as p = 4t^2 kg m/s, what is the instantaneous force at t = 2 s?",
        ),
        (
            "Braking with friction coefficient 0.5 (g = 10 m/s^2), how far does a 1200 kg car at 20 m/s skid before stopping?",
            "A 1200 kg vehicle travelling at 20 m/s locks its brakes (mu = 0.5, g = 10 m/s^2). Compute the stopping distance.",
        ),
        (
            "Launched horizontally at 20 m/s from a 45 m cliff (g = 10 m/s^2), where does the stone hit the ground from the cliff foot?",
            "A rock is thrown sideways at 20 m/s off a 45 m tall cliff (g = 10 m/s^2). How far from the base does it land?",
        ),
    ]
    for idx, (a, b) in enumerate(paraphrases, 1):
        pairs.append({"id": f"para_{idx}", "text_a": a, "text_b": b, "label": 1, "category": "paraphrase"})

    # 15 Hard negatives: same wording/template, different numbers (label = 0)
    hard_negs = [
        (
            "A cyclist starts from rest and accelerates uniformly at 2 m/s^2 for 5 seconds. What is the distance covered?",
            "A cyclist starts from rest and accelerates uniformly at 4 m/s^2 for 8 seconds. What is the distance covered?",
        ),
        (
            "A 5 kg block is pulled on a smooth horizontal surface by a horizontal force of 20 N. Find the acceleration of the block.",
            "A 10 kg block is pulled on a smooth horizontal surface by a horizontal force of 50 N. Find the acceleration of the block.",
        ),
        (
            "A car accelerates from 10 m/s to 30 m/s while covering a distance of 100 m. What is its uniform acceleration?",
            "A car accelerates from 5 m/s to 25 m/s while covering a distance of 150 m. What is its uniform acceleration?",
        ),
        (
            "A projectile is fired at an angle of 30 deg with the horizontal with speed 40 m/s. Take g = 10 m/s^2. What is its speed at the highest point?",
            "A projectile is fired at an angle of 60 deg with the horizontal with speed 80 m/s. Take g = 10 m/s^2. What is its speed at the highest point?",
        ),
        (
            "Two trains A and B of lengths 100 m each move on parallel tracks in opposite directions with speeds 15 m/s and 25 m/s. How long do they take to cross?",
            "Two trains A and B of lengths 150 m each move on parallel tracks in opposite directions with speeds 20 m/s and 30 m/s. How long do they take to cross?",
        ),
        (
            "A 2 kg body changes its velocity from 3 m/s to 9 m/s in 3 s under a constant force. What is the magnitude of the force?",
            "A 4 kg body changes its velocity from 2 m/s to 14 m/s in 6 s under a constant force. What is the magnitude of the force?",
        ),
        (
            "A block of mass 10 kg rests on a rough horizontal floor with mu = 0.4. Take g = 10 m/s^2. What minimum horizontal force starts it moving?",
            "A block of mass 20 kg rests on a rough horizontal floor with mu = 0.3. Take g = 10 m/s^2. What minimum horizontal force starts it moving?",
        ),
        (
            "A 0.5 kg ball moving at 10 m/s is brought to rest by a wall in 0.1 s. What is the average force exerted by the wall?",
            "A 0.2 kg ball moving at 15 m/s is brought to rest by a wall in 0.05 s. What is the average force exerted by the wall?",
        ),
        (
            "Two blocks of masses 2 kg and 3 kg are connected by a light string over a smooth pulley. Take g = 10 m/s^2. Find the acceleration.",
            "Two blocks of masses 4 kg and 6 kg are connected by a light string over a smooth pulley. Take g = 10 m/s^2. Find the acceleration.",
        ),
        (
            "A lift of mass 500 kg accelerates upward at 2 m/s^2. What is the tension in the cable? (g = 10 m/s^2)",
            "A lift of mass 800 kg accelerates upward at 3 m/s^2. What is the tension in the cable? (g = 10 m/s^2)",
        ),
        (
            "A 60 kg person stands on a weighing scale in a lift moving downward at constant velocity 2 m/s. What does the scale read? (g = 10 m/s^2)",
            "A 75 kg person stands on a weighing scale in a lift moving downward at constant velocity 5 m/s. What does the scale read? (g = 10 m/s^2)",
        ),
        (
            "The momentum of a particle varies with time as p = 4t^2 kg m/s. What is the force on the particle at t = 2 s?",
            "The momentum of a particle varies with time as p = 6t^2 kg m/s. What is the force on the particle at t = 3 s?",
        ),
        (
            "A 1200 kg car moving at 20 m/s is brought to rest by brakes with mu = 0.5. Find the stopping distance. (g = 10 m/s^2)",
            "A 1500 kg car moving at 30 m/s is brought to rest by brakes with mu = 0.6. Find the stopping distance. (g = 10 m/s^2)",
        ),
        (
            "A stone is projected from a cliff of height 45 m with horizontal velocity 20 m/s. Taking g = 10 m/s^2, find the horizontal distance.",
            "A stone is projected from a cliff of height 80 m with horizontal velocity 15 m/s. Taking g = 10 m/s^2, find the horizontal distance.",
        ),
        (
            "A boat capable of 5 m/s in still water crosses a 200 m wide river flowing at 3 m/s along the shortest path. Find time taken.",
            "A boat capable of 10 m/s in still water crosses a 400 m wide river flowing at 6 m/s along the shortest path. Find time taken.",
        ),
    ]
    for idx, (a, b) in enumerate(hard_negs, 1):
        pairs.append({"id": f"hardneg_{idx}", "text_a": a, "text_b": b, "label": 0, "category": "hard_negative"})

    # 15 Unrelated pairs (label = 0)
    unrelated_pool = [
        (
            "A cyclist starts from rest and accelerates uniformly at 2 m/s^2 for 5 seconds. What is the distance covered?",
            "A 1200 kg car moving at 20 m/s is brought to rest by brakes with mu = 0.5. Find the stopping distance.",
        ),
        (
            "A 5 kg block is pulled on a smooth horizontal surface by a 20 N force. Find acceleration.",
            "Two trains A and B of lengths 100 m each move in opposite directions at 15 m/s and 25 m/s.",
        ),
        (
            "A ball is thrown vertically upwards with speed u. If speed doubles, by what factor does max height increase?",
            "The momentum of a particle varies with time as p = 4t^2 kg m/s. Find the force at t = 2 s.",
        ),
        (
            "A stone is projected from a 45 m cliff horizontally at 20 m/s. Find horizontal distance.",
            "A 60 kg person stands on a scale in a lift moving downward at constant 2 m/s.",
        ),
        (
            "A projectile is fired at 30 deg with speed 40 m/s. What is its speed at the highest point?",
            "Two blocks of masses 2 kg and 3 kg are connected over a smooth pulley. Find acceleration.",
        ),
        (
            "A boat capable of 5 m/s crosses a 200 m river flowing at 3 m/s. Find crossing time.",
            "A block of mass 10 kg rests on a rough floor with mu = 0.4. Find minimum horizontal force.",
        ),
        (
            "A 0.5 kg ball at 10 m/s is stopped by a wall in 0.1 s. Find average force.",
            "A car accelerates from 10 m/s to 30 m/s while covering 100 m. Find uniform acceleration.",
        ),
        (
            "A lift of mass 500 kg accelerates upward at 2 m/s^2. Find tension in the cable.",
            "The velocity-time graph of a particle is a rectangle and a triangle. Find displacement from t=0 to 6 s.",
        ),
        (
            "A 2 kg body changes velocity from 3 m/s to 9 m/s in 3 s. Find the force.",
            "A stone is thrown horizontally off a 45 m cliff. Find time to fall.",
        ),
        (
            "A block of 10 kg rests on a floor with mu = 0.4. Minimum force to start motion?",
            "A projectile launched at 30 deg has speed 40 m/s. Find speed at peak.",
        ),
        (
            "The momentum of a particle is p = 4t^2 kg m/s. Find force at t = 2 s.",
            "Two trains of 100 m each cross in opposite directions at 15 m/s and 25 m/s.",
        ),
        (
            "A 1200 kg car at 20 m/s stops with mu = 0.5. Find stopping distance.",
            "A boat moves at 5 m/s across a 200 m river flowing at 3 m/s.",
        ),
        (
            "A cyclist starts from rest with 2 m/s^2 for 5 s. Distance covered?",
            "A 500 kg lift accelerates upward at 2 m/s^2. Cable tension?",
        ),
        (
            "Two blocks of 2 kg and 3 kg hang over a smooth pulley. Find acceleration.",
            "A 0.5 kg ball at 10 m/s stops in 0.1 s against a wall. Average force?",
        ),
        (
            "A 60 kg person stands on a weighing scale in a lift at constant 2 m/s downward.",
            "A car speeds up from 10 m/s to 30 m/s over 100 m. Find acceleration.",
        ),
    ]
    for idx, (a, b) in enumerate(unrelated_pool, 1):
        pairs.append({"id": f"unrel_{idx}", "text_a": a, "text_b": b, "label": 0, "category": "unrelated"})

    return pairs


def _metrics(y_true: list[int], y_pred: list[int]) -> dict:
    tp = sum(1 for t, p in zip(y_true, y_pred) if t == 1 and p == 1)
    fp = sum(1 for t, p in zip(y_true, y_pred) if t == 0 and p == 1)
    fn = sum(1 for t, p in zip(y_true, y_pred) if t == 1 and p == 0)
    tn = sum(1 for t, p in zip(y_true, y_pred) if t == 0 and p == 0)
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
    return {
        "precision": prec,
        "recall": rec,
        "f1": f1,
        "confusion_matrix": {"TP": tp, "FP": fp, "FN": fn, "TN": tn},
    }


def main() -> None:
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_JSON.parent.mkdir(parents=True, exist_ok=True)

    pairs = build_dataset()
    DATA_PATH.write_text(json.dumps(pairs, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[dup_eval] Saved {len(pairs)} pairs -> {DATA_PATH}")

    if not is_available():
        print("[dup_eval] sentence-transformers not installed; skipping embedding evaluation.")
        sys.exit(0)

    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(MODEL_NAME)
    texts_a = [p["text_a"] for p in pairs]
    texts_b = [p["text_b"] for p in pairs]
    emb_a = model.encode(texts_a, normalize_embeddings=True)
    emb_b = model.encode(texts_b, normalize_embeddings=True)
    sims = [float(emb_a[i] @ emb_b[i]) for i in range(len(pairs))]

    # Fixed-seed 50/50 split (30 dev, 30 test)
    indices = list(range(len(pairs)))
    rng = random.Random(42)
    rng.shuffle(indices)
    dev_idx = indices[: len(indices) // 2]
    test_idx = indices[len(indices) // 2 :]

    # Tune threshold on DEV only (maximise F1 with numeric check)
    best_th = 0.80
    best_dev_f1 = -1.0
    dev_true = [pairs[i]["label"] for i in dev_idx]
    for step in range(50, 96):
        th = step / 100.0
        dev_pred = [
            1 if classify_pair(pairs[i]["text_a"], pairs[i]["text_b"], sims[i], th) == "duplicate" else 0
            for i in dev_idx
        ]
        m = _metrics(dev_true, dev_pred)
        if m["f1"] > best_dev_f1:
            best_dev_f1 = m["f1"]
            best_th = th

    # Evaluate on TEST only: (1) without numeric check, (2) with numeric check
    test_true = [pairs[i]["label"] for i in test_idx]
    pred_no_num = [1 if sims[i] >= best_th else 0 for i in test_idx]
    pred_with_num = [
        1 if classify_pair(pairs[i]["text_a"], pairs[i]["text_b"], sims[i], best_th) == "duplicate" else 0
        for i in test_idx
    ]

    res_no_num = _metrics(test_true, pred_no_num)
    res_with_num = _metrics(test_true, pred_with_num)

    # Threshold sweep 0.30 to 0.80 in 0.05 steps (dev & test, with numeric check)
    sweep_lines = [
        "# Near-Duplicate Threshold Sweep (0.30 – 0.80)",
        "",
        "| Threshold | Dev Precision | Dev Recall | Dev F1 | Test Precision | Test Recall | Test F1 |",
        "|---|---|---|---|---|---|---|",
    ]
    for step in range(30, 85, 5):
        th = step / 100.0
        d_pred = [
            1 if classify_pair(pairs[i]["text_a"], pairs[i]["text_b"], sims[i], th) == "duplicate" else 0
            for i in dev_idx
        ]
        t_pred = [
            1 if classify_pair(pairs[i]["text_a"], pairs[i]["text_b"], sims[i], th) == "duplicate" else 0
            for i in test_idx
        ]
        dm = _metrics(dev_true, d_pred)
        tm = _metrics(test_true, t_pred)
        sweep_lines.append(
            f"| {th:.2f} | {dm['precision']:.1%} | {dm['recall']:.1%} | {dm['f1']:.1%} | "
            f"{tm['precision']:.1%} | {tm['recall']:.1%} | {tm['f1']:.1%} |"
        )
    sweep_lines.append("")
    SWEEP_MD.write_text("\n".join(sweep_lines), encoding="utf-8")
    print(SWEEP_MD.read_text(encoding="utf-8"))

    # Collect misclassified test pairs (with numeric-aware check at chosen threshold)
    misclassified = []
    for idx_pos, pair_idx in enumerate(test_idx):
        if pred_with_num[idx_pos] != test_true[idx_pos]:
            p = pairs[pair_idx]
            misclassified.append({
                "id": p["id"],
                "category": p["category"],
                "label": p["label"],
                "pred": pred_with_num[idx_pos],
                "similarity": sims[pair_idx],
                "text_a": p["text_a"],
                "text_b": p["text_b"],
            })

    summary = {
        "model": MODEL_NAME,
        "dataset_size": len(pairs),
        "dev_size": len(dev_idx),
        "test_size": len(test_idx),
        "note": "Small synthetic dataset (60 pairs); threshold tuned on dev split only.",
        "tuned_threshold_dev": best_th,
        "dev_best_f1": best_dev_f1,
        "test_without_numeric_check": res_no_num,
        "test_with_numeric_check": res_with_num,
        "misclassified_test_pairs": misclassified,
    }
    RESULTS_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    md = [
        "# Near-Duplicate Detection Evaluation",
        "",
        f"- **Model:** `{MODEL_NAME}`",
        f"- **Dataset:** `{len(pairs)}` pairs total (`{len(dev_idx)}` dev, `{len(test_idx)}` test — small synthetic dataset)",
        f"- **Threshold tuned on dev only (max F1):** `{best_th:.2f}` (dev F1: `{best_dev_f1:.1%}`)",
        "",
        "## Test Set Results (30 unseen pairs)",
        "",
        "| Variant | Precision | Recall | F1 | Confusion Matrix (TP / FP / FN / TN) |",
        "|---------|-----------|--------|----|--------------------------------------|",
    ]
    for name, r in [
        ("Cosine similarity only", res_no_num),
        ("Cosine + numeric-aware check", res_with_num),
    ]:
        cm = r["confusion_matrix"]
        md.append(
            f"| {name} | {r['precision']:.1%} | {r['recall']:.1%} | {r['f1']:.1%} | "
            f"{cm['TP']} / {cm['FP']} / {cm['FN']} / {cm['TN']} |"
        )
    md.extend(["", "## Misclassified Test Pairs (Cosine + Numeric Check)", ""])
    if not misclassified:
        md.append("None.")
    else:
        for mc in misclassified:
            md.append(
                f"- **`{mc['id']}`** (`{mc['category']}`, gold={mc['label']}, pred={mc['pred']}, sim={mc['similarity']:.3f}):\n"
                f"  - A: {mc['text_a']}\n"
                f"  - B: {mc['text_b']}"
            )
    md.append("")
    RESULTS_MD.write_text("\n".join(md), encoding="utf-8")
    print(RESULTS_MD.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
