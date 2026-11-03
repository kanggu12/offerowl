#!/usr/bin/env bash
# 저장소 fonts/ 의 글꼴(Pretendard, SIL OFL)을 컨테이너 사용자 글꼴로 등록한다.
# 컨테이너는 매번 새로 뜨므로 LibreOffice 변환 전에 한 번씩 부른다. check.sh 가 맨 앞에서 부른다
mkdir -p "$HOME/.fonts" && cp /work/fonts/*.ttf "$HOME/.fonts/" && fc-cache -f "$HOME/.fonts" >/dev/null
