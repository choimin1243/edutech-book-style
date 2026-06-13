#!/usr/bin/env python3
"""
에듀테크 책 단원(챕터)을 책 서식에 맞춘 HWPX로 생성한다.

사용법:
    python build_hwpx.py <chapter.json> <output.hwpx>

JSON 스키마는 references/chapter_schema.md 참고.
스타일(charPr/paraPr) ID는 원본 샘플 원고에서 추출해 assets/template/header.xml 에 정의돼 있다.
이 스크립트는 그 ID들을 재사용하므로 한/글에서 열면 책과 동일한 서식으로 보인다.
"""
import json
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "assets", "template")
FRAG = os.path.join(TEMPLATE, "fragments")

# 원본 샘플에서 확인한 스타일 ID (charPr = 글자 모양, paraPr = 문단 모양)
CP_TITLE = "20"      # 단원 제목 (14pt)
CP_SUBTITLE = "22"   # 부제 괄호줄
CP_STEP = "18"       # Step 제목
CP_MARK = "15"       # ①②③ 동그라미 번호
CP_BODY = "7"        # 본문 (12pt)
CP_EPISODE = "0"     # 박스 안 에피소드 (10pt)
CP_PROMPT_LABEL = "17"   # 【프롬프트】 라벨
CP_PROMPT_BODY = "12"    # 프롬프트 내용
CP_EXTRA_BOLD = "32"     # [이렇게도 활용할 수 있어요!] 굵은 글씨
PP_BODY = "0"
PP_PROMPT_LABEL = "21"   # 프롬프트 라벨 문단(박스형)

LINESEG = ('<hp:linesegarray><hp:lineseg textpos="0" vertpos="0" vertsize="1200" '
           'textheight="1200" baseline="1020" spacing="720" horzpos="0" '
           'horzsize="42520" flags="393216"/></hp:linesegarray>')
LINESEG_EP = ('<hp:linesegarray><hp:lineseg textpos="0" vertpos="0" vertsize="1000" '
              'textheight="1000" baseline="850" spacing="600" horzpos="0" '
              'horzsize="40932" flags="393216"/></hp:linesegarray>')


def esc(t):
    return (t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def frag(name):
    with open(os.path.join(FRAG, name), encoding="utf-8") as f:
        return f.read()


def para(text, charpr, parapr=PP_BODY, lineseg=LINESEG):
    """단순 단락 (하나의 글자 모양)."""
    return (f'<hp:p id="0" paraPrIDRef="{parapr}" styleIDRef="0" pageBreak="0" '
            f'columnBreak="0" merged="0"><hp:run charPrIDRef="{charpr}">'
            f'<hp:t>{esc(text)}</hp:t></hp:run>{lineseg}</hp:p>')


def multirun_para(runs, parapr=PP_BODY, lineseg=LINESEG):
    """여러 글자 모양이 섞인 단락. runs = [(text, charpr), ...]"""
    body = "".join(
        f'<hp:run charPrIDRef="{cp}"><hp:t>{esc(tx)}</hp:t></hp:run>'
        for tx, cp in runs
    )
    return (f'<hp:p id="0" paraPrIDRef="{parapr}" styleIDRef="0" pageBreak="0" '
            f'columnBreak="0" merged="0">{body}{lineseg}</hp:p>')


def episode_box(paragraphs):
    """박스(네모) 안에 에피소드 문단들을 넣는다."""
    inner = "".join(para(p, CP_EPISODE, lineseg=LINESEG_EP) for p in paragraphs)
    return frag("box_head.xml") + inner + frag("box_tail.xml")


def prompt_block(text, analysis=None):
    """【프롬프트】 라벨 + 내용. analysis 가 있으면 해설 문단을 덧붙인다."""
    out = [para("【프롬프트】", CP_PROMPT_LABEL, PP_PROMPT_LABEL)]
    for line in text.split("\n"):
        out.append(para(line, CP_PROMPT_BODY))
    if analysis:
        for a in analysis:
            out.append(para(a, CP_BODY))
    return "".join(out)


def render_blocks(blocks):
    out = []
    for b in blocks:
        t = b.get("type", "text")
        if t == "prompt":
            out.append(prompt_block(b["text"], b.get("analysis")))
        else:
            out.append(para(b["text"], CP_BODY))
    return "".join(out)


def build_section(ch):
    parts = [frag("sec_open.xml")]

    # 제목 문단: title_pre.xml 이 secPr + 제목 run 시작까지 포함한다.
    title = esc(ch["unit_number"].strip().rstrip(".") + ". " + ch["title"].strip())
    sub = esc("(" + ch["subtitle"].strip().lstrip("(").rstrip(")") + ")")
    parts.append(
        frag("title_pre.xml")
        + f'<hp:t>{title}</hp:t></hp:run>'
        + f'<hp:run charPrIDRef="{CP_SUBTITLE}"><hp:t>{sub}</hp:t></hp:run>'
        + LINESEG + '</hp:p>'
    )

    # 박스 에피소드
    ep = ch.get("episode")
    if ep:
        if isinstance(ep, str):
            ep = [ep]
        parts.append(episode_box(ep))

    # 도입 설명
    for p in ch.get("intro", []):
        parts.append(para(p, CP_BODY))

    # Step 들
    for step in ch.get("steps", []):
        parts.append(para(step["heading"], CP_STEP))
        for blk in step.get("blocks", []):
            parts.append(render_blocks([blk]))
        for st in step.get("subtopics", []):
            marker = st.get("marker", "①")
            parts.append(multirun_para([
                (" ", CP_BODY),
                (marker + " ", CP_MARK),
                (st["title"], CP_BODY),
            ]))
            parts.append(render_blocks(st.get("blocks", [])))

    # 이렇게도 활용할 수 있어요!
    extra = ch.get("extra", [])
    if extra:
        parts.append(multirun_para([
            ("[", CP_STEP), ("이렇게도 활용할 수 있어요!", CP_EXTRA_BOLD), ("]", CP_STEP),
        ]))
        for i, item in enumerate(extra, 1):
            parts.append(multirun_para([
                (f"{i}. {item['title']}: ", CP_BODY),
            ]))
            parts.append(para(item["text"], CP_BODY))

    parts.append("</hs:sec>")
    return "".join(parts)


def build_hwpx(chapter_json, out_path):
    with open(chapter_json, encoding="utf-8") as f:
        ch = json.load(f)
    section = build_section(ch)

    # 템플릿 패키지를 복사해 zip 으로 묶고 section0.xml 만 새로 쓴다.
    src_files = []
    for root, _, files in os.walk(TEMPLATE):
        for fn in files:
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, TEMPLATE).replace(os.sep, "/")
            if rel.startswith("fragments/"):
                continue
            src_files.append((full, rel))

    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        # mimetype 은 압축하지 않고 가장 먼저 저장 (HWPX 규약)
        mt = os.path.join(TEMPLATE, "mimetype")
        if os.path.exists(mt):
            z.write(mt, "mimetype", compress_type=zipfile.ZIP_STORED)
        for full, rel in src_files:
            if rel == "mimetype":
                continue
            z.write(full, rel)
        z.writestr("Contents/section0.xml", section)
    return out_path


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("사용법: python build_hwpx.py <chapter.json> <output.hwpx>")
        sys.exit(1)
    out = build_hwpx(sys.argv[1], sys.argv[2])
    print("생성 완료:", out)
