#!/bin/bash
R=D:/Projects/svastra; cd $R
for m in "clario-e4b-v3-q4_k_m.gguf clario-e4b ft-e4b" "gemma-4-E4B-it-Q4_K_M.gguf gemma4-e4b base-e4b" "gemma-4-E2B-it-Q4_K_M.gguf gemma4-e2b base-e2b"; do set -- $m
 tools/llama.cpp/llama-server.exe -m models/$1 --alias $2 -c 8192 --port 8094 --host 127.0.0.1 --jinja -ngl 99 -np 1 > runs/server_b_$3.log 2>&1 &
 for i in $(seq 1 60); do sleep 3; curl -s localhost:8094/health | grep -q ok && break; done
 PYTHONUTF8=1 uv --directory backend run --with openai --with httpx python $R/bench/bench.py --base-url http://127.0.0.1:8094/v1 --allow-no-key --model $2 --label local-3070-$3 --backend llama.cpp-cuda --workload extract --concurrency 1 --n 30 --json-object > runs/bench_$3.log 2>&1
 taskkill //F //IM llama-server.exe > /dev/null 2>&1; sleep 4
done
echo DONE
