"""Where the tokens went, last N hours, from Claude's own session logs on this PC (numbers only)."""
import collections, datetime as D, glob, json, os, sys
H = float(sys.argv[1]) if len(sys.argv) > 1 else 24
t0 = D.datetime.now(D.timezone.utc) - D.timedelta(hours=H); H0 = os.path.expanduser("~")
W = dict(i=1, cw=1.25, cr=0.1, o=5)                # rough price weights: input, cache write, cache read, output
def size(c):                                        # tokens, a picture = about 1500
    if isinstance(c, list): return sum(1500 if x.get("type") == "image" else len(json.dumps(x)) // 4 for x in c if isinstance(x, dict))
    return len(json.dumps(c)) // 4
S = collections.defaultdict(lambda: collections.Counter()); big = collections.Counter(); tools = collections.Counter(); seen = set()
for f in glob.glob(H0 + "/.claude*/projects/**/*.jsonl", recursive=True):
    if os.path.getmtime(f) < t0.timestamp(): continue
    acc = f[len(H0) + 1:].replace("\\", "/").split("/")[0]; sub = "subagents" in f.replace("\\", "/") or os.path.basename(f).startswith("agent-")
    sid = os.path.basename(f)[:13]; names = {}
    for line in open(f, encoding="utf-8", errors="replace"):
        try: r = json.loads(line)
        except ValueError: continue
        try: t = D.datetime.fromisoformat(r["timestamp"].replace("Z", "+00:00"))
        except Exception: continue
        if t < t0: continue
        m = r.get("message") or {}; c = m.get("content")
        if r.get("type") == "assistant":
            if isinstance(c, list):
                for b in c:
                    if b.get("type") == "tool_use": names[b["id"]] = b["name"]
            u = m.get("usage"); k = m.get("id")
            if not u or (k in seen): continue
            seen.add(k); x = S[(acc, "helper" if sub else "main", sid)]
            i, cw, cr, o = u.get("input_tokens", 0), u.get("cache_creation_input_tokens", 0), u.get("cache_read_input_tokens", 0), u.get("output_tokens", 0)
            x.update(n=1, i=i, cw=cw, cr=cr, o=o); x["max"] = max(x["max"], i + cw + cr)
        elif isinstance(c, list):
            for b in c:
                if b.get("type") == "tool_result": tools[(acc, names.get(b.get("tool_use_id"), "?"))] += size(b.get("content"))
        elif isinstance(c, str): tools[(acc, "messages to it")] += len(c) // 4
def cost(x): return sum(W[k] * x[k] for k in W)
A = collections.defaultdict(collections.Counter)
for (a, k, s), x in S.items():
    for q in ("n", "i", "cw", "cr", "o"): A[(a, k)][q] += x[q]
    A[(a, k)]["s"] += 1
for a, x in sorted(A.items()):
    T = cost(x); print("%-28s sessions %3d calls %5d | share: reread %2.0f%% new context %2.0f%% output %2.0f%% | avg context %3.0fk" % (" ".join(a), x["s"], x["n"], 100 * W["cr"] * x["cr"] / T, 100 * (W["cw"] * x["cw"] + x["i"]) / T, 500 * x["o"] / T, (x["i"] + x["cw"] + x["cr"]) / x["n"] / 1000), "| weight %.1fM" % (T / 1e6))
print("-- heaviest sessions")
for (a, k, s), x in sorted(S.items(), key=lambda z: -cost(z[1]))[:12]: print("%-10s %-6s %s calls %4d avg ctx %3.0fk max %3.0fk weight %.1fM" % (a, k, s, x["n"], (x["i"] + x["cw"] + x["cr"]) / x["n"] / 1000, x["max"] / 1000, cost(x) / 1e6))
print("-- what came into contexts (k tokens)"); print(", ".join("%s %s %.0fk" % (a, n, v / 1000) for (a, n), v in tools.most_common(14)))
