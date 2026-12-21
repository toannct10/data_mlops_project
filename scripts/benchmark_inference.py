"""Reproducible CPU inference benchmarks for the two local models.

    qwen     latency, tokens/s and memory of a running llama.cpp server
    phobert  FP32 versus PyTorch dynamic INT8 latency and weight size

Nothing here changes production settings or downloads a model. Results are written
as JSON (default: outputs/benchmarks/) so a run can be cited and compared.

Qwen: start one server per configuration (model file, --threads) and run once each.
The prompt file is JSON Lines, one object per line: {"system": "...", "user": "..."}.
Memory is read from the server process, so pass its PID with --server-pid
(inside the container: `pidof llama-server`; needs psutil in the same PID namespace).

    python scripts/benchmark_inference.py qwen --prompts my_prompts.jsonl \
        --label q4_k_m-4threads --server-pid 123 --model-file models/qwen_v3/*.gguf

PhoBERT: one review per line in a text file. F1 needs the labelled VLSP 2018 test set,
which is not in this repository, so this command reports latency, size and how often
INT8 predicts the same labels as FP32 (agreement), not F1.

    python scripts/benchmark_inference.py phobert --texts reviews.txt --threads 4
"""

import argparse
import json
import statistics
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

OUTPUT_DIR = Path("outputs/benchmarks")


def percentile(values, q):
    ordered = sorted(values)
    if not ordered:
        return None
    position = (len(ordered) - 1) * q
    low, high = int(position), min(int(position) + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def write_result(name, label, result):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    path = OUTPUT_DIR / f"{name}_{label}_{stamp}.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def load_prompts(path):
    rows = []
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        row = json.loads(line)
        if "user" not in row:
            raise SystemExit(f"{path}:{number}: each line needs a 'user' field")
        rows.append({"system": row.get("system", ""), "user": row["user"]})
    if not rows:
        raise SystemExit("Prompt file is empty")
    return rows


def server_memory_mb(pid):
    if not pid:
        return None
    try:
        import psutil

        return round(psutil.Process(pid).memory_info().rss / 1024 / 1024, 1)
    except Exception as error:  # psutil missing, wrong namespace, process gone
        print(f"memory not measured: {error}", file=sys.stderr)
        return None


def run_qwen(args):
    import requests

    prompts = load_prompts(args.prompts)
    url = args.url.rstrip("/") + "/v1/chat/completions"
    requests.get(args.url.rstrip("/") + "/health", timeout=5).raise_for_status()

    def one(prompt):
        messages = []
        if prompt["system"]:
            messages.append({"role": "system", "content": prompt["system"]})
        messages.append({"role": "user", "content": prompt["user"]})
        payload = {
            "messages": messages,
            "temperature": 0,
            "seed": 42,
            "max_tokens": args.max_tokens,
            "stream": False,
            "cache_prompt": False,  # every request pays for its full prompt
        }
        started = time.perf_counter()
        response = requests.post(url, json=payload, timeout=args.timeout)
        elapsed = time.perf_counter() - started
        response.raise_for_status()
        body = response.json()
        choice = body["choices"][0]
        return {
            "seconds": elapsed,
            "output_tokens": body.get("usage", {}).get("completion_tokens", 0),
            "finish_reason": choice.get("finish_reason"),
            "non_empty": bool(choice["message"].get("content", "").strip()),
        }

    for _ in range(args.warmup):
        one(prompts[0])
    runs = [one(prompt) for _ in range(args.repeats) for prompt in prompts]

    seconds = [r["seconds"] for r in runs]
    tokens = sum(r["output_tokens"] for r in runs)
    result = {
        "benchmark": "qwen",
        "label": args.label,
        "timestamp": datetime.now(UTC).isoformat(),
        "requests": len(runs),
        "prompts": len(prompts),
        "repeats": args.repeats,
        "max_tokens": args.max_tokens,
        "model_file": args.model_file,
        "model_file_mb": round(Path(args.model_file).stat().st_size / 1024 / 1024)
        if args.model_file and Path(args.model_file).is_file()
        else None,
        "server_rss_mb": server_memory_mb(args.server_pid),
        "mean_seconds": round(statistics.fmean(seconds), 2),
        "p95_seconds": round(percentile(seconds, 0.95), 2),
        "output_tokens": tokens,
        "ms_per_output_token": round(1000 * sum(seconds) / tokens) if tokens else None,
        # Completed normally with text. This is NOT the citation/grounding "valid"
        # rate: that is checked by the RAG v3 validators, not by this script.
        "completed_share": round(
            sum(r["finish_reason"] == "stop" and r["non_empty"] for r in runs) / len(runs), 3
        ),
    }
    return result


def run_phobert(args):
    import torch

    from src.foody.review_models.phobert_absa_adapter import PHOBERT_ROOT, load_phobert_resources
    from src.foody.schema import normalize

    torch.set_num_threads(args.threads)
    texts = [
        normalize(line)
        for line in Path(args.texts).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if not texts:
        raise SystemExit("Text file is empty")
    root = Path(args.root or PHOBERT_ROOT)
    fp32, tokenizer, _, spec = load_phobert_resources(root)
    int8 = torch.ao.quantization.quantize_dynamic(fp32, {torch.nn.Linear}, dtype=torch.qint8)

    def weights_mb(model):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "weights.pt"
            torch.save(model.state_dict(), target)
            return round(target.stat().st_size / 1024 / 1024)

    def predict(model, text):
        tokens = tokenizer(
            [text],
            return_tensors="pt",
            truncation=True,
            max_length=int(spec["max_length"]),
        )
        with torch.inference_mode():
            return model(**tokens).argmax(dim=-1).squeeze(0).tolist()

    rows = {}
    labels = {}
    for name, model in (("fp32", fp32), ("dynamic_int8", int8)):
        for text in texts[: args.warmup]:
            predict(model, text)
        millis, predicted = [], []
        for text in texts:
            started = time.perf_counter()
            predicted.append(predict(model, text))
            millis.append(1000 * (time.perf_counter() - started))
        labels[name] = predicted
        rows[name] = {
            "weights_mb": weights_mb(model),
            "mean_ms": round(statistics.fmean(millis), 1),
            "p95_ms": round(percentile(millis, 0.95), 1),
        }
    pairs = [(a, b) for x, y in zip(labels["fp32"], labels["dynamic_int8"], strict=True)
             for a, b in zip(x, y, strict=True)]
    result = {
        "benchmark": "phobert",
        "label": args.label,
        "timestamp": datetime.now(UTC).isoformat(),
        "texts": len(texts),
        "threads": args.threads,
        "batch_size": 1,
        "variants": rows,
        "int8_label_agreement_with_fp32": round(sum(a == b for a, b in pairs) / len(pairs), 4),
        "note": "Latency and size only. F1 needs the labelled VLSP 2018 test set.",
    }
    return result


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)

    qwen = sub.add_parser("qwen", help="benchmark a running llama.cpp server")
    qwen.add_argument("--prompts", required=True)
    qwen.add_argument("--url", default="http://127.0.0.1:8193")
    qwen.add_argument("--label", required=True, help="e.g. q4_k_m-4threads")
    qwen.add_argument("--model-file", help="GGUF path, only to record its size")
    qwen.add_argument("--server-pid", type=int, help="llama.cpp server PID, to record memory")
    qwen.add_argument("--repeats", type=int, default=2)
    qwen.add_argument("--warmup", type=int, default=1)
    qwen.add_argument("--max-tokens", type=int, default=256)
    qwen.add_argument("--timeout", type=int, default=300)
    qwen.set_defaults(run=run_qwen)

    phobert = sub.add_parser("phobert", help="FP32 versus dynamic INT8")
    phobert.add_argument("--texts", required=True)
    phobert.add_argument("--root", help="checkpoint folder, default models/phobert_absa")
    phobert.add_argument("--threads", type=int, default=4)
    phobert.add_argument("--warmup", type=int, default=3)
    phobert.add_argument("--label", default="cpu")
    phobert.set_defaults(run=run_phobert)
    return parser


def main():
    args = build_parser().parse_args()
    result = args.run(args)
    path = write_result(args.command, args.label, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(f"Saved {path}")


if __name__ == "__main__":
    main()
