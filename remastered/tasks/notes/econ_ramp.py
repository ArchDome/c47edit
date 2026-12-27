"""Which single rule makes early missions forgiving and late ones dangerous? Uses the economy branch's model, changes nothing there."""
import copy, sys; sys.path.insert(0, "J:/GameDev/C47-wt/economy/tools")
import economy_model as M
st = M.stock(); base = M.table(); O = M.ORDER[:-1]; old_bill = M.bill
def now(m, p): return m, p
def ramp(a, step, rew=None):
    def f(m, p):
        for i, t in enumerate(O): m[t]["cleaning"] = a + step * i
        if rew: 
            for t in O[1:]: m[t]["reward"] = [r * rew // 100 for r in m[t]["reward"]]
        return m, p
    return f
def share(k):
    def f(m, p):
        for t in O: m[t]["cleaning"] = max(20, round((m[t]["reward"][1] or 2000) * k / 100))
        return m, p
    return f
V = {"A now": now, "B +15 a mission from 30": ramp(30, 15), "B2 +20 from 25": ramp(25, 20), "B3 +25 from 20": ramp(20, 25), "C share of pay": share(1.1)}
if __name__ == "__main__":
    print(" " * 34 + " ".join("%5s" % t for t in O))
    for n, f in V.items():
        m, p = f(*copy.deepcopy(base)); print(n, [m[t]["cleaning"] for t in O])
        for d in (1, 2):
            for w in ("careful", "average", "sloppy"):
                rs = M.many(st, w, d, m, p); print("   %-12s %-8s bankrupt %%    " % (M.DIFF[d], w) + " ".join("%5.0f" % (100 * M.hit(rs, i)) for i in range(10)) + "  | again %.1f, good %.1f, stuck %d" % (M.redos(rs), M.goods(rs), any(x["stuck"] for r in rs for x in r)))
        bad, _ = M.goals(st, m, p); print("   goals missed:", [g[0] for g in bad if not g[1]])
