#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通用预制课包质量审计脚本：检查禁用词、emoji、美元符号、:::闭合、长度与 render.py 渲染泄漏。"""
import glob
import os
import re
import shutil
import subprocess
import sys

RENDER = "/Users/shiyuanchang/拾元/拾元2026/AI教育/05-工具与工程/shiyuanskill/skills/shiyuanskill/scripts/render.py"
BANNED = [
    "家长", "孩子", "陪同者", "引导者", "口令",
    "小老师", "小帮手", "小体检",
    "下载", "左下角", "体验版", "正式版", "完整版", "小黄车", "点赞", "收藏", "关注我",
]
EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")


def audit_dir(root_dir):
    files = sorted(glob.glob(os.path.join(root_dir, "**", "*.md"), recursive=True))
    files = [f for f in files if "/preview/" in f or "/learn/" in f]
    print(f"Auditing {root_dir} -> {len(files)} .md files")
    issues = []
    for fp in files:
        rel = os.path.relpath(fp, root_dir)
        txt = open(fp, encoding="utf-8").read()
        if len(txt) < 800:
            issues.append((rel, f"TOO_SHORT({len(txt)})"))
        if EMOJI_RE.search(txt):
            issues.append((rel, f"EMOJI:{EMOJI_RE.findall(txt)[:5]}"))
        if "$" in txt:
            issues.append((rel, "DOLLAR_SIGN"))
        for bw in BANNED:
            if bw in txt:
                issues.append((rel, f"BANNED:{bw}"))
        depth = 0
        for ln in txt.splitlines():
            s = ln.strip()
            if s == ":::pagebreak":
                continue
            if s.startswith(":::") and len(s) > 3:
                depth += 1
            elif s == ":::":
                depth -= 1
        if depth != 0:
            issues.append((rel, f"UNCLOSED_CONTAINER(depth={depth})"))
        if not txt.startswith("# "):
            issues.append((rel, "NO_H1"))

    print(f"Total static issues: {len(issues)}")
    for r, msg in issues[:50]:
        print(f"  ISSUE: {r} -> {msg}")

    # Sample render check (up to 10 evenly spaced files)
    if files:
        step = max(1, len(files) // 10)
        sample = files[::step][:10]
        tmp_dir = "/tmp/shiyuan_audit_render"
        shutil.rmtree(tmp_dir, ignore_errors=True)
        os.makedirs(tmp_dir, exist_ok=True)
        r_err, leaks = 0, 0
        for fp in sample:
            dst = os.path.join(tmp_dir, os.path.basename(fp))
            shutil.copy2(fp, dst)
            kind = "课前预习卡" if "/preview/" in fp else "学课讲义"
            p = subprocess.run([sys.executable, RENDER, dst, "--kind", kind], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            h = os.path.splitext(dst)[0] + ".html"
            if p.returncode != 0 or not os.path.isfile(h):
                r_err += 1
                print("  RENDER_ERR:", fp, p.stderr[:200])
            else:
                ht = open(h, encoding="utf-8").read()
                if "### " in ht or ":::grid" in ht or ":::frayer" in ht or ":::def" in ht:
                    leaks += 1
                    print("  HTML_LEAK:", fp)
        shutil.rmtree(tmp_dir, ignore_errors=True)
        print(f"Sample render ({len(sample)} files): errors={r_err}, leaks={leaks}")
        if issues or r_err or leaks:
            return 1
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: audit_pack.py <dir>")
        sys.exit(2)
    sys.exit(audit_dir(sys.argv[1]))
