# 이력서·포트폴리오 만들기 도구

프로필 파일 하나(JSON)로 경력기술서형 이력서(DOCX, PDF)와 16:9 포트폴리오 덱(PDF)을 만든다. 조판과 검사는 도커 컨테이너에서 돈다.

## 처음 한 번
```bash
RESUME_NET=1 ./run.sh npm ci                 # 조판 라이브러리(네트워크가 필요한 유일한 단계)
python3 src/resume.py selftest               # 예제 프로필로 끝까지 시험
```

## 쓰는 순서
```bash
python3 src/resume.py init ~/my-resume       # 예제 프로필과 설정을 복사(여기서부터 고친다)
python3 src/resume.py ingest ~/내자료/        # (선택) 이력서, 보고서, 슬라이드에서 사실 후보 뽑기. LLM 필요
docker compose up -d ui                      # (선택) 확인 화면 http://127.0.0.1:8791 에서 후보를 넣고 빼고 고치고 만든다
python3 src/resume.py draft write ~/my-resume/profile.json --cands output/_ingest/candidates.json   # (선택) LLM 문장 초안 -> profile.draft.json
python3 src/resume.py draft jd ~/my-resume/profile.json 공고.txt      # (선택) 공고에 맞춘 강조 분류, 뒤로 보낼 역량, 과제 순서 제안
python3 src/resume.py draft translate ~/my-resume/profile.json        # (선택) 영문 프로필 -> profile.en.json
python3 src/resume.py draft figures ~/my-resume/profile.json          # (선택) 포트폴리오 그림 데이터 제안 -> profile.figs.json
python3 src/resume.py build ~/my-resume/profile.json ~/my-resume/job.json   # 이력서와 덱 만들고 검사
```
LLM 제안은 입력 파일을 덮지 않고 새 파일로 나온다. 근거에 없는 숫자, 도구 이름, 없는 분류 이름이 든 제안은 규칙이 버리고 사연을 `output/_draft/` 에 남긴다.
검사 결과의 "다듬을 거리"(외톨이 줄, 거의 빈 마지막 쪽)는 글을 다듬으면 풀리는 경고이고, "결함"(빠진 과제, 넘침, 그림 결함)은 고쳐야 한다.
칸 설명은 `docs/profile.schema.md`, 예제는 `examples/sample_ko.json`.

## LLM(사실 뽑기에만 쓴다. 조판과 검사는 LLM 없이)
- `RESUME_LLM=claude-code`: 로그인한 Claude Code CLI
- `RESUME_LLM=codex`: Codex CLI(`codex login` 뒤). 설치 없이 `RESUME_CODEX_CMD="npx -y @openai/codex"`
- `RESUME_LLM=openai-compat RESUME_LLM_URL=http://127.0.0.1:11434 RESUME_LLM_MODEL=<모델>`: 로컬 Ollama, vLLM, LM Studio
- `python3 src/llm.py --list` 로 쓸 수 있는 것과 로그인 상태를 본다

## 색과 문체
- 색 묶음: `src/themes.json`, 내 색은 `RESUME_THEME_FILE=<json>`
- 문체 묶음: `src/style/default.json`(비어 있음). 금지 글자와 꼴을 적은 묶음을 만들어 job.json 의 `style` 에 이름을 적는다
