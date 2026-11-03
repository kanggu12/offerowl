# -*- coding: utf-8 -*-
"""chromium --dump-dom 결과에서 덱 측정 결과(#probe-out, portfolio/deck.js PROBE)를 꺼내 .probe.json 으로 둔다.
resume.py(일반 경로 덱)와 확인 화면 서버가 쓴다. 파이프라인(pipeline.print_deck)은 같은 일을 안에서 한다

  python3 src/probe_extract.py <dom 파일> <probe.json>
"""
import html  # 엔티티 풀기
import re  # 찾기
import sys  # 인자


def extract(dom: str) -> str:
    """dom 글에서 측정 결과 JSON 글. 없으면 ValueError"""
    m = re.search(r'<pre id="probe-out">(.*?)</pre>', dom, re.S)
    if not m or not m.group(1).strip():
        raise ValueError("측정 결과(#probe-out)가 비었다")
    return html.unescape(m.group(1))


if __name__ == "__main__":
    src, dst = sys.argv[1:3]
    open(dst, "w", encoding="utf-8").write(extract(open(src, encoding="utf-8").read()))
