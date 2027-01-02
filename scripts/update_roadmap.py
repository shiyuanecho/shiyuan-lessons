#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成并刷新 shiyuan-lessons 全学段（小学/初中/高中）语数英全版本 591 册生产台账（ROADMAP.json + ROADMAP.md）。"""
import datetime
import json
import os
import re
from collections import Counter

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAPX_PATH = os.path.join(
    os.path.dirname(REPO_ROOT),
    "shiyuanskill", "skills", "study-textbook-download", "references", "tapx_catalog.json",
)
INDEX_PATH = os.path.join(REPO_ROOT, "index.json")
ROADMAP_JSON = os.path.join(REPO_ROOT, "ROADMAP.json")
ROADMAP_MD = os.path.join(REPO_ROOT, "ROADMAP.md")

TIER1_KEYS = ("统编", "人教")
TIER2_KEYS = ("北师大", "苏教", "外研", "译林", "沪教", "青岛", "冀教", "北京版")

STAGE_ORDER = {"小学": 1, "初中": 2, "高中": 3}
SUB_ORDER = {"语文": 1, "数学": 2, "英语": 3}


def classify_tier(edition: str) -> int:
    ed = edition or ""
    if any(k in ed for k in TIER1_KEYS):
        return 1
    if any(k in ed for k in TIER2_KEYS):
        return 2
    return 3


def norm_ed(s: str) -> str:
    return re.sub(r"[\s（）()·\-_]+", "", s or "").lower()


def main():
    if os.path.isfile(TAPX_PATH):
        raw = json.load(open(TAPX_PATH, encoding="utf-8"))
        books_all = raw.get("books", raw) if isinstance(raw, dict) else raw
    elif os.path.isfile(ROADMAP_JSON):
        books_all = json.load(open(ROADMAP_JSON, encoding="utf-8")).get("books", [])
    else:
        raise SystemExit("Missing tapx_catalog.json and ROADMAP.json")

    idx = json.load(open(INDEX_PATH, encoding="utf-8")) if os.path.isfile(INDEX_PATH) else {"packs": []}
    packs = idx.get("packs") or []

    # Build lookup from completed packs
    pack_index = []
    for p in packs:
        pack_index.append({
            "id": p.get("id", ""),
            "stage": p.get("stage", ""),
            "system": p.get("system") or "六三",
            "grade": p.get("grade", 0),
            "volume": p.get("volume", ""),
            "subject": p.get("subject", ""),
            "edition": p.get("edition", ""),
            "preview_count": p.get("preview_count", 0),
            "learn_count": p.get("learn_count", 0),
            "units": p.get("units", []),
        })

    def match_pack(b):
        st = b.get("st") or b.get("stage") or ""
        sy = b.get("sy") or b.get("system") or "六三"
        su = b.get("su") or b.get("subject") or ""
        g = b.get("g") or b.get("grade") or 0
        v = b.get("v") or b.get("volume") or ""
        ed = b.get("ed") or b.get("edition") or ""
        ned = norm_ed(ed)
        for p in pack_index:
            if p["stage"] == st and p["system"] == sy and p["subject"] == su and p["grade"] == g and p["volume"] == v:
                ped = norm_ed(p["edition"])
                if ped == ned:
                    return p
        return None

    items = []
    for b in books_all:
        su = b.get("su") or b.get("subject") or ""
        if su not in ("语文", "数学", "英语"):
            continue
        st = b.get("st") or b.get("stage") or ""
        ed = b.get("ed") or b.get("edition") or ""
        g = b.get("g") or b.get("grade") or 0
        v = b.get("v") or b.get("volume") or ""
        sy = b.get("sy") or b.get("system") or "六三"
        tier = classify_tier(ed)
        mp = match_pack(b)
        status = "done" if mp else "pending"
        items.append({
            "tier": tier,
            "stage": st,
            "system": sy,
            "grade": g,
            "volume": v,
            "subject": su,
            "edition": ed,
            "source_path": b.get("p") or b.get("source_path") or "",
            "status": status,
            "pack_id": mp["id"] if mp else "",
            "lessons": mp["preview_count"] if mp else 0,
            "files": (mp["preview_count"] + mp["learn_count"]) if mp else 0,
        })

    items.sort(key=lambda x: (
        x["tier"],
        STAGE_ORDER.get(x["stage"], 9),
        x["grade"] or 99,
        x["volume"],
        SUB_ORDER.get(x["subject"], 9),
        x["edition"],
    ))

    now = datetime.date.today().isoformat()
    done_cnt = sum(1 for x in items if x["status"] == "done")
    tier_stats = {}
    for t in (1, 2, 3):
        sub_list = [x for x in items if x["tier"] == t]
        tier_stats[str(t)] = {
            "total": len(sub_list),
            "done": sum(1 for x in sub_list if x["status"] == "done"),
        }

    out_obj = {
        "updated_at": now,
        "scope": "小学/初中/高中 全版本 语文、数学、英语",
        "total_books": len(items),
        "done_books": done_cnt,
        "tier_stats": tier_stats,
        "books": items,
    }
    with open(ROADMAP_JSON, "w", encoding="utf-8") as f:
        json.dump(out_obj, f, ensure_ascii=False, indent=2)

    # Render concise Markdown progress dashboard
    stage_c = Counter(x["stage"] for x in items)
    ed_c = Counter(x["edition"] for x in items)
    lines = [
        "# 全学段语数英（全版本）预制内容生产台账",
        "",
        f"> 更新日期：{now} · 范围：小学 / 初中 / 高中 全部版本（语文、数学、英语） · 总计 **{len(items)} 册**（覆盖 **{len(ed_c)} 个版本**），当前已完成 **{done_cnt} 册**。",
        "",
        "## 一、分梯队总进度",
        "",
        "| 梯队 | 版本范围 | 总册数 | 已完成 | 剩余 | 进度 |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    tier_names = {
        1: "第一梯队（全国主力）",
        2: "第二梯队（高频大版）",
        3: "第三梯队（地方全补齐）",
    }
    tier_desc = {
        1: "统编版语文 + 人教版数学 + 人教版英语（含 PEP / 起点 / 必修选必）",
        2: "北师大版、苏教版、外研社版、译林版、沪教版、青岛版、冀教版、北京版",
        3: "鲁教版、教科版、西南师大/西南大学版、重庆大学版、科普版、沪外教版等其余全部版本",
    }
    for t in (1, 2, 3):
        tot = tier_stats[str(t)]["total"]
        dn = tier_stats[str(t)]["done"]
        pct = f"{dn / tot * 100:.1f}%" if tot else "0%"
        lines.append(f"| {tier_names[t]} | {tier_desc[t]} | {tot} | {dn} | {tot - dn} | {pct} |")

    lines += [
        "",
        "## 二、分学段分布",
        "",
        "| 学段 | 语文 | 数学 | 英语 | 合计 |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for st in ("小学", "初中", "高中"):
        c_yu = sum(1 for x in items if x["stage"] == st and x["subject"] == "语文")
        c_ma = sum(1 for x in items if x["stage"] == st and x["subject"] == "数学")
        c_en = sum(1 for x in items if x["stage"] == st and x["subject"] == "英语")
        lines.append(f"| {st} | {c_yu} | {c_ma} | {c_en} | {stage_c[st]} |")

    lines += [
        "",
        "## 三、已完成课程包",
        "",
        "| 梯队 | 学段 | 年级册次 | 学科 | 版本 | 课次数 | 文件数 | 包 ID |",
        "| --- | --- | --- | --- | --- | ---: | ---: | --- |",
    ]
    for x in items:
        if x["status"] == "done":
            gv = f"{x['grade']}年级{x['volume']}" if x["grade"] else x["volume"]
            lines.append(
                f"| T{x['tier']} | {x['stage']} | {gv} | {x['subject']} | {x['edition']} | {x['lessons']} | {x['files']} | `{x['pack_id']}` |"
            )

    lines += [
        "",
        "## 四、第一梯队（统编/人教 101 册）明细队列",
        "",
        "| 状态 | 学段 | 年级 | 册次 | 学科 | 版本 |",
        "| --- | --- | ---: | --- | --- | --- |",
    ]
    for x in items:
        if x["tier"] != 1:
            continue
        st_label = "已完成" if x["status"] == "done" else "待生产"
        lines.append(f"| {st_label} | {x['stage']} | {x['grade'] or '-'} | {x['volume'] or '-'} | {x['subject']} | {x['edition']} |")

    lines += [
        "",
        "完整 591 册明细（含第二、三梯队 490 册与对应 PDF 来源路径）见同目录 `ROADMAP.json`，每次新增课包后运行 `python3 scripts/update_roadmap.py` 自动刷新。",
        "",
    ]
    with open(ROADMAP_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"Updated ROADMAP: total={len(items)}, done={done_cnt}, tiers={tier_stats}")


if __name__ == "__main__":
    main()
