#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""스캔 PDF OCR 자체 확인. 예제 이력서 첫 쪽을 그림만 있는 PDF 로 바꿔 ingest.to_text(tesseract)가 읽는지 본다.
resume.py selftest 가 컨테이너 안에서 부른다(회귀 시험 파일 없이도 돌게. 내보낸 사본에는 내 회귀 시험이 들어가지 않는다)

  python3 src/ocr_selfcheck.py output/sample_ko.pdf
"""
import pathlib  # 경로
import subprocess  # pdftoppm, pdftotext
import sys  # 인자
import tempfile  # 그림과 PDF 를 잠깐 둘 곳

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # src
import ingest  # noqa: E402  OCR 이 들어 있는 글 변환

WANT = ("알파페이", "베타커머스", "Kubernetes", "대표 프로젝트")  # 예제 첫 쪽에 있는 낱말(2026-10-30 두 쪽이 되며 자격증은 2쪽으로)


def main() -> int:
    from PIL import Image  # 그림을 PDF 로
    src = pathlib.Path(sys.argv[1])
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-r", "200", "-f", "1", "-l", "1", "-png", str(src), f"{tmp}/s"], check=True)  # 첫 쪽 그림
        pdf = pathlib.Path(tmp) / "scan.pdf"
        Image.open(next(pathlib.Path(tmp).glob("s*.png"))).convert("RGB").save(pdf)  # 글자층 없는 PDF
        if subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True, text=True).stdout.strip():
            print("OCR 자체 확인: 시험 PDF 에 글자층이 남았다  실패")
            return 1
        text = ingest.to_text(pdf)  # 글자층이 없으니 OCR 로 읽힌다
    miss = [w for w in WANT if w not in text]
    print(f"OCR 자체 확인: 낱말 {len(WANT) - len(miss)}/{len(WANT)}" + ("  통과" if not miss else f", 못 읽음 {miss}  실패"))
    return 1 if miss else 0


if __name__ == "__main__":
    sys.exit(main())
