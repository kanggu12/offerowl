# 프로필 스키마 `resume-profile/0.1`

한 사람의 사실을 담는 파일 하나의 꼴이다. 지금은 `src/profile_export.py` 가 원본(facts/profile.md,
confirmed.md, career.json, overview.json, 보유기술 표)에서 만들어 `output/_profile/profile.json` 에 둔다(개인정보라 git 밖).
빌드는 아직 옛 원본을 읽는다. 빌드를 이 파일로 옮길 때는 옛 경로와 새 경로 산출물이 기준선(`src/golden.py`)까지 같아야 한다.

| 키 | 꼴 | 뜻 |
|---|---|---|
| `schema` | 문자열 | `resume-profile/0.1` |
| `person` | 객체 | `name`, `email` 필수. `birth`, `phone`, `linkedin`, `scholar` 선택 |
| `summary` | 객체 | `intro`, `highlights`, `layers` (요약 문단과 대표 카드, 개요 그림 층) |
| `roles[]` | 목록 | 회사 하나. `key`, `heading`, `period`, `career`(기간과 국영문 표기, 짧은 이력은 null), `context[]`(사업 개요 같은 맥락 절), `projects[]` |
| `roles[].projects[]` | 목록 | 과제 하나. `id`(회사 key + 번호), `title`, `period`, `body_md`(근거 본문), `source`(원본 파일과 줄) |
| `education[]`, `service[]` | 목록 | 학력, 병역(기간과 국영문 표기) |
| `skills[]` | 목록 | `category`, `items[]`. 공고별 판의 `skillsFocus` 가 이 분류 이름을 쓴다 |
| `sections[]` | 목록 | 논문, 특허, 수상, 자격증, 교육, 언론, 대외 활동 같은 나머지 절(`title`, `body_md`, `source`) |
| `confirmed[]` | 목록 | 사용자가 확인한 사실 절. 원본 우선순위는 대화 > confirmed > profile > _raw |

모든 본문 칸에는 `source` 가 붙는다. 다음 단계(추출)에서 LLM 이 만든 주장도 근거 `source` 없이는 들어오지 못한다.

## 일반 경로 칸(다른 사람, 2026-10-29)

`src/generic_form.js`(이력서)와 `src/generic_deck.js`(포트폴리오 덱)가 읽는 칸이다. 예제는 `examples/sample_ko.json`(가상의 사람). 시작은 `python3 src/resume.py init <폴더>`.

| 키 | 꼴 |
|---|---|
| `person` | `name`, `email` 필수. `name_en`, `phone`, `tagline`, `links[]`([이름, 보이는 글, 주소]) |
| `summary` | `headline`(한 줄), `intro.{ko,en}`(문단) |
| `roles[]` | `org`, `title`, `dept`, `place`, `start`, `end`(재직 중이면 null, 모르면 빈 글이나 칸 없음), `projects[]` |
| `roles[].projects[]` | `id`, `title`, `period`, `summary`(한두 문장. `==구절==` 은 노란 강조). 포트폴리오용 `points[]`(장 왼쪽 불릿), `figure`(`{type:"flow", steps:[[제목, 설명]]}`, `{type:"compare", unit, beforeLabel, afterLabel, rows:[[지표, 전, 후]]}`, `{type:"layers", rows:[[계층, 내용]]}`, 모두 `caption` 선택). 그림이 있는 과제는 덱에서 한 장을 차지한다 |
| `education[]` | `school`, `major`, `degree`, `start`, `end`(재학 중이면 null, 모르면 빈 글이나 칸 없음) |
| `skills[]` | `category`, `items[]` |
| `sections[]` | `title`, `title_en`, `items[]`(자격증, 수상 같은 목록) |
| `service` | (선택) `{label, start, end}` 병역 같은 기간 하나. 개요 시간축의 셋째 줄 |
| `summary.cards` | (선택) `[[제목, 글], ...]` 짝수 개. 개요의 두 칸 카드(기본 판의 지향 직무, 주력 분야, 강점, 산업 도메인) |
| `summary.highlights` | (선택) `[{title, where, rows: [[칸 이름, 글], ...]}, ...]` 넷까지. 대표 프로젝트 카드(문제, 한 일, 결과). 포트폴리오 표지 카드도 이것을 쓴다 |
| `summary.layers` | (선택) `[[계층, 기술, 자리], ...]`. 핵심역량의 계층도 그림 |
| `competencies` | (선택) `[[머리, 글], ...]`. 핵심역량 불릿. 설정의 `competencyWeak` 에 적은 이름은 뒤로 옅게(없는 이름이면 멈춘다) |
| `about` | (선택) `[[제목, 문단 또는 문단 목록], ...]`. 자기소개 띠 |
| `motivation` | (선택) 지원 동기 문단(설정의 `motivation` 이 먼저) |

언어별로 다른 글은 `{ "ko": ..., "en": ... }` 로 둘 수 있다(`summary.intro`, `cards`, `highlights`, `layers`, `competencies`, `about`, `motivation`).
영문판은 `python3 src/resume.py draft translate` 로 만든 `<이름>.en.json` 을 `lang: "en"` 설정으로 빌드한다(영문 이름이 앞에 온다).
개요 그림(시간축, 계층도)은 `src/generic_figs.py` 가 빌드 전에 그린다(기본 판 그림과 같은 크기, 글꼴, 색).

설정(job.json): `out`, `lang`(ko, en), `theme`(색 묶음 이름), `skillsFocus`(보유기술 앞 층 분류 목록), `competencyWeak`, `projectOrder`(과제 id 순서), `motivation`, `photo`, `style`(문체 묶음 `src/style/<이름>.json`, 기본 default), `maxPages`(이력서 쪽 상한, 기본 3). `python3 src/resume.py draft jd` 가 앞의 둘을 공고에서 제안한다.
기본 프로필(내보내기 결과)은 문장 대신 대장 본문(`body_md`)을 담고 있어 일반 경로가 아니라 기본 판(build_base_form.js)으로 간다.

연월은 `2022.03`, `2022-03`, `2022/3`, `2022년 3월`, `2022` 를 읽는다. 그림에서 못 읽은 항목은 빼고 알린다(빌드는 이어 간다).
언어별 칸(`{ko, en}`)에 만들려는 언어의 글이 없으면 빌드가 멈춘다(말없이 빠지지 않게). 영문판은 `draft translate` 로 en 을 채운다.

LLM: `RESUME_LLM` 을 정하지 않으면 상용 AI 가 기본이다(로그인한 Claude Code, 없으면 Codex). 로컬 모델(`openai-compat`)은 선택 사항이다.
LLM 이 쓰는 곳은 사실 뽑기(`ingest`)와 제안(`draft`)뿐이고, 모든 결과는 `src/factcheck.py` 규칙(근거에 없는 숫자와 단위, 숫자 낱말,
영문 낱말, 회사·기관 이름)을 지나야 프로필에 들어간다.
