#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""扫描 packs/ 下所有预制课本学习包，自动生成每个包的 manifest.json 与仓库根目录 index.json。"""
import datetime
import hashlib
import json
import os
import re

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKS_DIR = os.path.join(REPO_ROOT, "packs")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_title_and_meta(path):
    txt = open(path, encoding="utf-8").read()
    title = ""
    meta = ""
    for line in txt.splitlines():
        s = line.strip()
        if not title and s.startswith("# "):
            title = s[2:].strip()
        elif title and not meta and s.startswith(">"):
            meta = s.lstrip(">").strip()
            break
    return title, meta


def main():
    packs = []
    if not os.path.isdir(PACKS_DIR):
        raise SystemExit("packs/ 目录不存在")

    for stage in sorted(os.listdir(PACKS_DIR)):
        stage_dir = os.path.join(PACKS_DIR, stage)
        if not os.path.isdir(stage_dir) or stage.startswith("."):
            continue
        for grade_vol in sorted(os.listdir(stage_dir)):
            gv_dir = os.path.join(stage_dir, grade_vol)
            if not os.path.isdir(gv_dir) or grade_vol.startswith("."):
                continue
            for subject in sorted(os.listdir(gv_dir)):
                sub_dir = os.path.join(gv_dir, subject)
                if not os.path.isdir(sub_dir) or subject.startswith("."):
                    continue
                for edition in sorted(os.listdir(sub_dir)):
                    ed_dir = os.path.join(sub_dir, edition)
                    if not os.path.isdir(ed_dir) or edition.startswith("."):
                        continue
                    files = []
                    units = []
                    for kind_dir, kind_label, target_folder in (
                        ("preview", "课前预习卡", "预习卡"),
                        ("learn", "学课讲义", "学课记录"),
                    ):
                        kd = os.path.join(ed_dir, kind_dir)
                        if not os.path.isdir(kd):
                            continue
                        for fn in sorted(os.listdir(kd)):
                            if not fn.endswith(".md") or fn.startswith("."):
                                continue
                            fp = os.path.join(kd, fn)
                            title, meta = extract_title_and_meta(fp)
                            um = re.search(r"(第[一二三四五六七八九十]+单元[^\s·｜|]*|Unit\s*\d+[^·｜|]*)", meta)
                            if um:
                                u_str = um.group(1).strip()
                                if u_str not in units:
                                    units.append(u_str)
                            rel = os.path.relpath(fp, REPO_ROOT).replace(os.sep, "/")
                            files.append({
                                "kind": kind_dir,
                                "kind_label": kind_label,
                                "target_folder": target_folder,
                                "filename": fn,
                                "rel": rel,
                                "title": title,
                                "meta": meta,
                                "bytes": os.path.getsize(fp),
                                "sha256": sha256_file(fp),
                            })
                    if not files:
                        continue
                    cn_g = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
                    mg = re.search(r"([一二三四五六七八九])年级", grade_vol)
                    grade_num = cn_g[mg.group(1)] if mg else (10 if "高一" in grade_vol else (11 if "高二" in grade_vol else (12 if "高三" in grade_vol else 0)))
                    vol = "上册" if "上册" in grade_vol else ("下册" if "下册" in grade_vol else grade_vol)
                    pack_id = "%s-%s-%s-%s" % (stage, grade_vol, subject, edition)
                    manifest = {
                        "id": pack_id,
                        "stage": stage,
                        "grade": grade_num,
                        "volume": vol,
                        "grade_volume": grade_vol,
                        "subject": subject,
                        "edition": edition,
                        "units": units,
                        "updated_at": datetime.date.today().isoformat(),
                        "file_count": len(files),
                        "total_bytes": sum(x["bytes"] for x in files),
                        "files": files,
                    }
                    with open(os.path.join(ed_dir, "manifest.json"), "w", encoding="utf-8") as mf:
                        json.dump(manifest, mf, ensure_ascii=False, indent=2)
                    packs.append({
                        "id": pack_id,
                        "stage": stage,
                        "grade": grade_num,
                        "volume": vol,
                        "grade_volume": grade_vol,
                        "subject": subject,
                        "edition": edition,
                        "units": units,
                        "manifest": os.path.relpath(os.path.join(ed_dir, "manifest.json"), REPO_ROOT).replace(os.sep, "/"),
                        "file_count": len(files),
                        "total_bytes": manifest["total_bytes"],
                        "preview_count": sum(1 for x in files if x["kind"] == "preview"),
                        "learn_count": sum(1 for x in files if x["kind"] == "learn"),
                    })

    index = {
        "repo": "shiyuanecho/shiyuan-lessons",
        "updated_at": datetime.date.today().isoformat(),
        "pack_count": len(packs),
        "total_files": sum(p["file_count"] for p in packs),
        "total_bytes": sum(p["total_bytes"] for p in packs),
        "packs": packs,
    }
    with open(os.path.join(REPO_ROOT, "index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)
    print("Built index.json: %d packs, %d files, %.1f KB" % (
        len(packs), index["total_files"], index["total_bytes"] / 1024
    ))


if __name__ == "__main__":
    main()
