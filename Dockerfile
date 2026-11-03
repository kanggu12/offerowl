# Resume build/verify toolchain.
# Everything runs in here so the WSL host stays clean.
FROM node:22-bookworm-slim

# python3-pil 은 check_render.py 가 페이지 그림을 재는 데 쓴다.
# python3-pikepdf 는 stamp_meta.py 가 전달용 PDF 메타데이터를 정리하는 데 쓴다.
# fonts-crosextra-carlito is metric compatible with the Calibri the documents
# ask for, so the container renders the same line breaks a reader with Office
# would see. Without a metric match LibreOffice rewraps lines and verify.py
# fails literal string checks on the break rather than on content.
# fonts-texgyre stays for the archived resumes, which are set in Palatino.
# default-jre is deliberately absent: docx to pdf conversion produces
# byte-identical text without it and it costs ~200MB.
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 \
        python3-pil \
        python3-pikepdf \
        poppler-utils \
        libreoffice-writer \
        fonts-nanum \
        fonts-texgyre \
        fonts-crosextra-carlito \
    && rm -rf /var/lib/apt/lists/* \
    && fc-cache -f

# chromium prints the 16:9 portfolio (src/portfolio/) from HTML to PDF and measures
# overflow on every slide. Resumes still go through LibreOffice. Kept as its own
# layer so the LibreOffice layer above stays cached.
RUN apt-get update && apt-get install -y --no-install-recommends chromium \
    && rm -rf /var/lib/apt/lists/*

# tesseract reads scanned PDFs and images for src/ingest.py (Korean and English,
# 2026-10-29). Its own layer at the end so the LibreOffice and chromium layers
# above stay cached and the typeset output does not change.
RUN apt-get update && apt-get install -y --no-install-recommends \
        tesseract-ocr tesseract-ocr-kor tesseract-ocr-eng \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /work
