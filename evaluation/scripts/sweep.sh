#!/bin/bash
# Sweep: serve each GGUF with llama.cpp CUDA, run PsyTAR-300 eval + latency bench. One server at a time.
R=D:/Projects/svastra
cd $R
run() { f=$1; alias=$2; label=$3
  echo "=== $label $(date +%T)"
  tools/llama.cpp/llama-server.exe -m models/$f --alias $alias -c 8192 --port 8094 --host 127.0.0.1 --jinja -ngl 99 -np 1 > runs/server_$label.log 2>&1 &
  SP=$!
  for i in $(seq 1 60); do sleep 3; curl -s localhost:8094/health | grep -q ok && break; done
  nvidia-smi --query-gpu=memory.used --format=csv,noheader > runs/vram_$label.txt
  PYTHONUTF8=1 uv --directory backend run --with tzdata python $R/eval/extraction_eval.py --data $R/eval/data/psytar_hpo.jsonl --dataset psytar-hpo-first300 --base-url http://127.0.0.1:8094/v1 --model $alias --backend "llama.cpp b13382 CUDA 12.4, RTX 3070 8GB, Q4_K_M" --label $label-psytar300 --limit 300 --concurrency 1 --out-dir $R/runs > runs/eval_$label.log 2>&1
  PYTHONUTF8=1 uv --directory backend run --with openai --with httpx python $R/bench/bench.py --base-url http://127.0.0.1:8094/v1 --allow-no-key --model $alias --label local-3070-$label --workload extract --concurrency 1 --n 30 --stream > runs/bench_$label.log 2>&1
  taskkill //F //PID $(tasklist | grep llama-server | awk '{print $2}') > /dev/null 2>&1; sleep 5
}
taskkill //F //IM llama-server.exe > /dev/null 2>&1; sleep 3
run clario-e4b-v3-q4_k_m.gguf clario-e4b ft-e4b
run gemma-4-E4B-it-Q4_K_M.gguf gemma4-e4b base-e4b
run gemma-4-E2B-it-Q4_K_M.gguf gemma4-e2b base-e2b
echo SWEEP DONE $(date +%T)
