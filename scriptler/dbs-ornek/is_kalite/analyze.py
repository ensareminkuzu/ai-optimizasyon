"""Task count and quality proxies for UI work, R0 vs R6, from prompts.jsonl + labels.json."""
import collections
import json
import re
import statistics as st

R = [json.loads(l) for l in open("prompts.jsonl", encoding="utf-8")]
R = [r for r in R if r["calls"]]
S = {r["sid"] for r in R if r["cat"] == "ui" and r["reg"] in (0, 6)}
R = sorted([r for r in R if r["sid"] in S and r["reg"] in (0, 6)], key=lambda r: r["ts"])  # same order as list.txt
L = json.load(open("labels.json", encoding="utf-8"))
task_of = {int(k): v for k, v in L["task"].items()}
corr = {int(k): v for k, v in L["corr"].items()}

ui_idx = [i for i, r in enumerate(R) if r["cat"] == "ui"]
assert set(ui_idx) == set(task_of), sorted(set(ui_idx) ^ set(task_of))

CORR_KW = re.compile(r"olmad|olmamış|istediğim gibi|hata|bozul|kayıyor|kaymış|çalışmıyor|yanlış|geri al|eksik|yok neden|"
                     r"hizalı değil|çıkmasın|beğenmedim|çöp|kötü|boşluk var|mock", re.I)

for reg in (0, 6):
    idx = [i for i in ui_idx if R[i]["reg"] == reg]
    tasks = collections.defaultdict(list)
    for i in idx:
        tasks[task_of[i]].append(i)
    units_t = [sum(R[i]["units"] for i in v) for v in tasks.values()]
    calls_t = [sum(R[i]["calls"] for i in v) for v in tasks.values()]
    hard = [i for i in idx if corr.get(i) == "hard"]
    taste = [i for i in idx if corr.get(i) == "taste"]
    t_hard = {task_of[i] for i in hard}
    tested = [t for t, v in tasks.items() if any(R[i]["tests"] for i in v)]
    last_ok = []
    for t, v in tasks.items():
        res = [x for i in v for x in R[i]["tests"] if x in ("pass", "fail")]
        if res:
            last_ok.append(res[-1] == "pass")
    print(f"== R{reg}: {len(idx)} UI prompts, {len(tasks)} tasks, {sum(calls_t)} calls")
    print(f"   per task: median calls {st.median(calls_t):.0f}, median units {st.median(units_t) / 1000:.0f}k, "
          f"mean units {st.mean(units_t) / 1000:.0f}k")
    print(f"   corrections: hard {len(hard)} ({len(hard) / len(tasks):.2f}/task, tasks with >=1: {len(t_hard)}/{len(tasks)}), "
          f"taste {len(taste)}")
    print(f"   tests run in {len(tested)}/{len(tasks)} tasks; last parsed test passed in {sum(last_ok)}/{len(last_ok)}")
    print("   tasks:", {t: len(v) for t, v in tasks.items()})

# keyword rule vs manual labels (all UI prompts)
pred = {i for i in ui_idx if CORR_KW.search(R[i]["txt"])}
gold = {i for i in ui_idx if i in corr}
print(f"\nkeyword rule vs manual: tp {len(pred & gold)}, fp {sorted(pred - gold)}, fn {sorted(gold - pred)}")

# full-task variant: include non-UI-classified prompts that belong to a task
full = dict(task_of)
full.update({int(k): v for k, v in L["extra"].items()})
corr_all = dict(corr)
corr_all.update({int(k): v for k, v in L["corr_outside_ui"].items()})
print("\n== full-task variant")
for reg in (0, 6):
    tasks = collections.defaultdict(list)
    for i, t in full.items():
        if R[i]["reg"] == reg:
            tasks[t].append(i)
    u = [sum(R[i]["units"] for i in v) for v in tasks.values()]
    c = [sum(R[i]["calls"] for i in v) for v in tasks.values()]
    hard = [i for i, t in full.items() if R[i]["reg"] == reg and corr_all.get(i) == "hard"]
    print(f"R{reg}: {len(tasks)} tasks, {sum(len(v) for v in tasks.values())} prompts, {sum(c)} calls, "
          f"units/call {sum(u) / sum(c) / 1000:.1f}k, calls/task mean {st.mean(c):.1f} median {st.median(c):.0f}, "
          f"units/task median {st.median(u) / 1000:.0f}k mean {st.mean(u) / 1000:.0f}k, "
          f"hard corr {len(hard)} ({len(hard) / len(tasks):.2f}/task)")
