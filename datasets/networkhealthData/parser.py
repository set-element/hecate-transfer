import json

file_name="latency_1.json"
old_latency = 0.0

with open(file_name) as f:
    data = json.load(f)
    
    for d in data:
        jitter = abs(float(d["val"]["mean"]) - old_latency)
        #print(d["ts"],d["val"]["mean"],jitter)
        print(d["ts"],",",jitter)
        old_latency = float(d["val"]["mean"])
