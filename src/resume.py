#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""다른 사람이 쓰는 입구. 호스트에서 돈다. 조판은 컨테이너(./run.sh), LLM 은 호스트 CLI.

  python3 src/resume.py init <폴더> [--force]            예제 프로필과 설정을 <폴더> 에 복사(여기서부터 고쳐 쓴다. 저장소 밖도 된다)
  python3 src/resume.py ingest <원자료 폴더나 파일>...    원자료에서 사실 후보 뽑기(RESUME_LLM=claude-code 등, src/ingest.py)
  python3 src/resume.py draft write|jd|translate|figures <프로필.json> [...]   LLM 제안을 새 프로필 파일로(src/draft.py, 입력은 덮지 않음)
  python3 src/resume.py build <프로필.json> [설정.json]  이력서(docx, pdf)와 포트폴리오 덱(pdf)을 output/ 에(generic_form.js, generic_deck.js)
  python3 src/resume.py selftest [--if-changed]          예제 프로필로 끝까지 시험(./check.sh 는 범용 입력이 바뀌었을 때만)
  python3 src/resume.py llm                              쓸 수 있는 LLM 백엔드
"""
import hashlib  # 저장소 밖 입력의 복사 이름
import json  # 설정
import pathlib  # 경로
import re  # 산출물 이름 거르기
import shutil  # 예제 복사
import subprocess  # 컨테이너와 도구
import sys  # 인자

ROOT = pathlib.Path(__file__).resolve().parent.parent  # 저장소 뿌리
EXAMPLE = ROOT / "examples" / "sample_ko.json"  # 예제 프로필(가상의 사람)


def in_container() -> bool:
    """컨테이너 안이면 ./run.sh 없이 바로 부른다"""
    return pathlib.Path("/.dockerenv").exists()


def sh(cmd: list[str]) -> subprocess.CompletedProcess:
    """조판 도구 실행. 호스트면 ./run.sh 로 감싼다(LibreOffice, 글꼴이 컨테이너에 있다)"""
    full = cmd if in_container() else [str(ROOT / "run.sh")] + cmd
    return subprocess.run(full, cwd=ROOT, capture_output=True, text=True)


def rel(p: str) -> str:
    """컨테이너는 저장소를 /work 로 붙이므로 저장소 안 상대 경로로 넘긴다. 저장소 밖 파일은 output/_inputs/ 로 복사해 넘긴다
    (init 은 아무 폴더에나 시작 파일을 만들어 주는데 build 가 저장소 밖이라고 멈췄다. 사용자에게 옮기는 일을 넘기지 않는다)"""
    path = pathlib.Path(p).resolve()
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        dst = ROOT / "output" / "_inputs" / (hashlib.sha1(str(path).encode()).hexdigest()[:8] + "_" + re.sub(r"[^\w가-힣.-]", "_", path.name))
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(path, dst)
        return str(dst.relative_to(ROOT))


def out_name(profile: str, cfg: dict, suffix: str = "") -> str:
    """산출물 이름: 글자, 숫자, 한글, - 와 _ 만(경로 문자와 셸 문자를 걸러 output 밖에 쓰거나 명령이 섞이지 않게, 서버와 같은 규칙)"""
    return re.sub(r"[^\w가-힣-]", "_", cfg.get("out") or pathlib.Path(profile).stem)[:60] + suffix


def load_cfg(cfg: str | None) -> dict:
    """설정 파일(없으면 빈 설정)"""
    return json.loads(pathlib.Path(cfg).read_text(encoding="utf-8")) if cfg else {}


def job_file(profile: str, cfg: str | None) -> tuple:
    """(산출물 이름, 저장소 안 실제 설정 경로). 산출물 이름을 늘 적어 넘긴다(저장소 밖 프로필은 복사하며 이름이 바뀌어
    조판기가 다른 이름으로 썼다). 실제 설정은 output/_inputs/<이름>.job.json"""
    c = load_cfg(cfg)
    out = out_name(profile, c)
    c["out"] = out
    f = ROOT / "output" / "_inputs" / f"{out}.job.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(c, ensure_ascii=False), encoding="utf-8")
    return out, str(f.relative_to(ROOT))


# 컨테이너 안에서 도는 셸 조각. 파일 이름은 문자열에 끼우지 않고 위치 인자($1, $2, $3)로만 넘긴다
# (설정의 out 에 넣은 명령이 실제로 실행됐고, 띄어쓰기 든 파일 이름이 갈렸다)
FONTS = "bash src/fonts.sh >/dev/null 2>&1; "
CHROME = "chromium --headless=new --no-sandbox --disable-gpu --disable-dev-shm-usage --hide-scrollbars --virtual-time-budget=30000 "


def build(profile: str, cfg: str | None = None) -> pathlib.Path:
    """프로필로 docx 를 만들고 PDF 로 바꾼다. PDF 경로를 돌려준다. 지난 산출물을 먼저 지워 실패가 옛 파일로 가려지지 않게 한다"""
    out, job = job_file(profile, cfg)
    pdf = ROOT / "output" / f"{out}.pdf"
    pdf.unlink(missing_ok=True)
    c = load_cfg(cfg)
    # 개요 그림(시간축, 계층도)을 먼저 그린다(src/generic_figs.py). 색 묶음 이름은 GENERIC_THEME 로
    script = (FONTS + 'GENERIC_THEME="$5" python3 src/generic_figs.py "$1" "$3" "$4" >/dev/null && '
              'node src/generic_form.js "$1" "$2" && soffice --headless --convert-to pdf --outdir output "output/$3.docx" >/dev/null')
    r = sh(["bash", "-c", script, "_", rel(profile), job, out, c.get("lang") or "ko", c.get("theme") or "navy"])
    if r.returncode != 0 or not pdf.exists():
        raise SystemExit("빌드 실패:\n" + r.stdout[-1500:] + r.stderr[-1500:])
    return pdf


def build_deck(profile: str, cfg: str | None = None) -> pathlib.Path:
    """프로필로 포트폴리오 덱 HTML 을 만들고 chromium 으로 PDF 를 찍는다(src/generic_deck.js). 같은 쪽을 한 번 더 열어
    브라우저가 장마다 잰 결과를 .probe.json 으로 둔다(src/probe_extract.py, 검사가 읽는다). 지난 산출물은 먼저 지운다"""
    base, job = job_file(profile, cfg)
    out = base + "_deck"  # generic_deck.js 가 out 뒤에 _deck 을 붙여 쓴다
    for suf in (".pdf", ".probe.json"):
        (ROOT / "output" / f"{out}{suf}").unlink(missing_ok=True)
    script = (FONTS + 'node src/generic_deck.js "$1" "$2" >/dev/null && '
              + CHROME + '--user-data-dir=/tmp/chr --no-pdf-header-footer --print-to-pdf="output/$3.pdf" "output/$3.html" 2>/dev/null && '
              + CHROME + '--user-data-dir=/tmp/chr2 --window-size=1400,900 --dump-dom "output/$3.html" 2>/dev/null > "output/$3.dom" && '
              + 'python3 src/probe_extract.py "output/$3.dom" "output/$3.probe.json"; rc=$?; rm -f "output/$3.dom"; exit $rc')
    r = sh(["bash", "-c", script, "_", rel(profile), job, out])
    pdf = ROOT / "output" / f"{out}.pdf"
    if r.returncode != 0 or not pdf.exists():
        raise SystemExit("덱 빌드 실패:\n" + r.stdout[-1500:] + r.stderr[-1500:])
    return pdf


def check(profile: str, cfg: str | None, pdf: pathlib.Path, deck: pathlib.Path | None) -> int:
    """일반 경로 검사(src/check_generic.py)를 컨테이너에서. 설정의 style(문체 묶음), maxPages(쪽 상한)"""
    c = load_cfg(cfg)
    cmd = ["python3", "src/check_generic.py", rel(profile), rel(str(pdf))] + ([rel(str(deck))] if deck else []) + \
          ["--style", c.get("style") or "default", "--max-pages", str(c.get("maxPages") or 3)]
    r = sh(cmd)
    print((r.stdout + r.stderr).strip())
    return r.returncode


# 일반 경로 자체 시험이 보는 입력(이것이 바뀌지 않았으면 지난 통과를 그대로 믿는다). 범용 조판기와 그것이 부르는 모듈, 검사기,
# 색 묶음, 예제, 글꼴, 이미지. 기본 문서 내용(문장 표, 대장)은 넣지 않아 기본 문서를 고칠 때는 다시 돌지 않는다
SELFTEST_INPUTS = ["src/generic_form.js", "src/generic_deck.js", "src/generic_figs.py", "src/resume.py", "src/check_generic.py", "src/check_render.py",
                   "src/probe_extract.py", "src/ocr_selfcheck.py", "src/draft.py", "src/factcheck.py", "src/blind_metrics.json",
                   "src/fonts.sh", "run.sh", "src/theme_load.js", "src/themes.json", "src/layout.js", "src/save.js", "src/blind.js",
                   "src/blind.json", "src/portfolio/deck.js", "src/portfolio/draw.js", "src/portfolio/i18n.js", "src/portfolio/en.js",
                   "src/portfolio/theme.css", "src/portfolio/theme_en.css", "src/ingest.py", "src/llm.py", "src/style",
                   "examples", "fonts", "Dockerfile", "package-lock.json", "tests/test_rules.py"]
SELFTEST_MARK = ROOT / "output" / ".selftest.json"  # 지난 통과 때의 입력 해시


def selftest_inputs_hash() -> str:
    """자체 시험 입력의 해시(파일 이름과 내용, 조판 이미지 id)"""
    h = hashlib.sha256()
    tag = hashlib.md5((ROOT / "Dockerfile").read_bytes()).hexdigest()[:12]  # run.sh 와 같은 이미지 이름 규칙
    img = subprocess.run(["docker", "image", "inspect", "-f", "{{.Id}}", f"offerowl:{tag}"], capture_output=True, text=True)
    h.update(img.stdout.strip().encode())  # 같은 Dockerfile 로 다시 만든 이미지도 가른다(파이프라인 지문과 같은 뜻)
    for rel_path in SELFTEST_INPUTS:
        p = ROOT / rel_path
        files = sorted(x for x in p.rglob("*") if x.is_file()) if p.is_dir() else ([p] if p.exists() else [])
        for f in files:
            h.update(str(f.relative_to(ROOT)).encode() + b"\0" + f.read_bytes() + b"\0")
    return h.hexdigest()[:16]


def selftest() -> int:
    """예제 프로필로 끝까지: 쪽 수 1, 이름과 회사, 강조 구절이 글자층에 있나"""
    pdf = build(str(EXAMPLE))
    text = sh(["pdftotext", rel(str(pdf)), "-"]).stdout  # 글자층(컨테이너의 pdftotext. 호스트에 없어도 된다)
    pages = text.count("\f")  # 쪽 나눔 수 = 쪽 수
    # 기본 판과 같은 짜임: 개요(시간축, 카드, 대표 프로젝트), 핵심역량, 자기소개, 지원 동기까지 두 쪽
    want = ["한서윤", "알파페이", "베타커머스", "승인 경로를 독립 배포 단위로", "정보처리기사", "Kubernetes",
            "개요", "대표 프로젝트", "핵심역량", "자기소개", "지원 동기", "주문 이벤트 파이프라인"]
    miss = [w for w in want if w not in text]
    figs = [ROOT / "output" / "_fig_generic" / f"sample_ko_{k}.png" for k in ("timeline", "stack")]
    miss += [f"그림 {f.name}" for f in figs if not f.exists()]
    if miss or pages != 2:
        print(f"일반 경로 자체 시험: 쪽 {pages}(2 이어야), 빠진 것 {miss}  실패")
        return 1
    # 덱: 표지, 개요, 그림 장 셋, 끝 장 = 6장. 그림 세 종류(전후 비교, 흐름도, 계층도)의 글이 PDF 글자층에 있나
    deck = build_deck(str(EXAMPLE))
    dt = sh(["pdftotext", rel(str(deck)), "-"]).stdout
    dwant = ["한서윤", "경력 한눈에", "분리 전", "Argo CD 동기화", "Kafka", "END OF DOCUMENT", "주문 조회 캐시 도입"]
    dmiss, dpages = [w for w in dwant if w not in dt], dt.count("\f")
    if dmiss or dpages != 6:
        print(f"일반 경로 덱 자체 시험: 쪽 {dpages}, 빠진 글 {dmiss}  실패")
        return 1
    # 일반 검사가 예제를 통과하고, 일부러 심은 결함(프로필에만 있는 과제, 금지 글자 묶음)은 잡는지
    if check(str(EXAMPLE), None, pdf, deck) != 0:
        print("일반 경로 자체 시험: 예제가 일반 검사를 통과하지 못했다  실패")
        return 1
    planted = ROOT / "output" / "_selftest_planted.json"  # 출력과 같은 폴더(컨테이너가 읽는다)
    prof = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    prof["roles"][0]["projects"].append({"id": "x", "title": "이력서에 없는 과제", "summary": ""})
    planted.write_text(json.dumps(prof, ensure_ascii=False), encoding="utf-8")
    caught = sh(["python3", "src/check_generic.py", rel(str(planted)), rel(str(pdf)), "--style", "default"])
    planted.unlink()
    # 빠진 과제를 결함으로 잡았는지(다른 사연의 실패, 예를 들어 없는 문체 묶음으로 통과한 것으로 읽히지 않게 사연까지 본다)
    if caught.returncode == 0 or "과제가 빠졌다: 이력서에 없는 과제" not in caught.stdout or "문체 묶음이 없다" in caught.stdout:
        print("일반 경로 자체 시험: 심은 결함(빠진 과제)을 검사가 못 잡았다  실패\n" + caught.stdout)
        return 1
    # 스캔 PDF OCR(tesseract). 7초 걸려 매 검사의 회귀 시험에서 빼고 여기서만 돌린다
    r = sh(["python3", "src/ocr_selfcheck.py", rel(str(pdf))])  # 회귀 시험 파일 없이도 돈다(내보낸 사본)
    if r.returncode != 0:
        print("일반 경로 자체 시험: 스캔 PDF OCR 시험 실패  실패\n" + (r.stdout + r.stderr)[-800:])
        return 1
    print(f"일반 경로 자체 시험: 예제 이력서 2쪽, 덱 6장, 확인 낱말 {len(want) + len(dwant)}개, 일반 검사 통과, 심은 결함 잡음, OCR  통과")
    return 0


def main() -> int:
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        return 1
    if a[0] == "init" and len(a) in (2, 3):  # 시작 폴더. 이미 있는 파일은 --force 없이 덮어쓰지 않는다
        d = pathlib.Path(a[1])
        d.mkdir(parents=True, exist_ok=True)
        targets = [d / "profile.json", d / "job.json"]
        if any(t.exists() for t in targets) and "--force" not in a:
            print(f"{d} 에 이미 profile.json 이나 job.json 이 있다. 덮어쓰려면 --force")
            return 1
        shutil.copy(EXAMPLE, targets[0])
        targets[1].write_text(json.dumps({"out": "my_resume", "lang": "ko", "theme": "navy", "skillsFocus": None},
                                         ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{d}/profile.json, job.json 을 만들었다. 고친 뒤: python3 src/resume.py build {d}/profile.json {d}/job.json")
        return 0
    if a[0] == "draft":  # LLM 제안(문장 쓰기, JD 분석, 번역, 그림 제안). 입력 프로필은 덮지 않는다(src/draft.py)
        return subprocess.run([sys.executable, str(ROOT / "src" / "draft.py")] + a[1:]).returncode
    if a[0] == "ingest":  # 원자료 추출
        return subprocess.run([sys.executable, str(ROOT / "src" / "ingest.py")] + a[1:]).returncode
    if a[0] == "build" and len(a) in (2, 3):  # 이력서와 포트폴리오 만들기
        cfg = a[2] if len(a) == 3 else None
        pdf, deck = build(a[1], cfg), build_deck(a[1], cfg)
        print(pdf)
        print(deck)
        return check(a[1], cfg, pdf, deck)  # 만들고 바로 검사
    if a[0] == "selftest":
        key = selftest_inputs_hash()
        if "--if-changed" in a and SELFTEST_MARK.exists() and json.loads(SELFTEST_MARK.read_text(encoding="utf-8")).get("inputs") == key:
            print("일반 경로 자체 시험: 범용 쪽 입력이 지난 통과 뒤 그대로라 건너뜀")
            return 0
        rc = selftest()
        if rc == 0:  # 통과했을 때만 적는다(실패하면 다음에 다시 돈다)
            SELFTEST_MARK.write_text(json.dumps({"inputs": key}) + "\n", encoding="utf-8")
        return rc
    if a[0] == "llm":
        return subprocess.run([sys.executable, str(ROOT / "src" / "llm.py"), "--list"]).returncode
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
