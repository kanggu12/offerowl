#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""확인 화면 서버. 뽑은 후보를 받아들이거나 빼고, 프로필 초안을 고치고, 이력서를 만든다.

  docker compose -f compose.yaml up -d ui      http://127.0.0.1:8791
  docker compose -f compose.yaml down

컨테이너 안에서 돈다(조판에 node, LibreOffice 가 필요하다). 후보는 호스트에서 만든다(python3 src/resume.py ingest ..., LLM CLI 가 호스트에 있다).
표준 라이브러리만 쓴다. 남의 웹 페이지가 이 서버에 쓰지 못하게 쓰는 요청은 JSON 본문과 같은 출처만 받는다.
"""
import http.server  # 서버
import json  # 요청과 파일
import pathlib  # 경로
import re  # 파일 이름 검사
import subprocess  # 조판
import sys  # 모듈 경로
import threading  # 조판은 한 번에 하나

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent  # 저장소 뿌리
sys.path.insert(0, str(ROOT / "src"))  # review.py
import review  # noqa: E402  후보 합치기 규칙

PORT = 8791  # 컨테이너 안 포트(compose 가 127.0.0.1 에만 연다)
OUT = ROOT / "output"  # 산출물
CANDS = OUT / "_ingest" / "candidates.json"  # 뽑은 후보(src/ingest.py)
DRAFT = OUT / "_profile" / "draft.json"  # 프로필 초안
STATUS = OUT / "_profile" / "review.json"  # 후보마다 받아들임, 뺌
PAGE = pathlib.Path(__file__).with_name("page.html")  # 화면
ALLOWED = {f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"}  # 쓰는 요청을 받는 출처
LOCK = threading.Lock()  # 초안 쓰기와 조판을 하나씩


def load(path, default):
    """JSON 파일 읽기(없으면 기본값)"""
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def save(path, data):
    """JSON 파일 쓰기(임시 파일에 쓰고 바꿔 끼워 반쯤 쓴 파일이 남지 않게)"""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmp.replace(path)


MAX_BODY = 2_000_000  # 요청 본문 상한(바이트)
HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}  # 받는 Host 머리. 다른 이름으로 들어온 요청(DNS 재바인딩)은 읽기도 막는다


def cids_in(draft):
    """초안에 아직 들어 있는 후보 id 들(사람이 초안에서 지운 후보는 '뺌' 으로 돌리려고)"""
    out = set()
    for r in draft["roles"]:
        out |= {p.get("cand") for p in r["projects"]} | set(r.get("filled", {}))
    out |= {e.get("cand") for e in draft["education"]}
    for s in draft["skills"]:
        for owners in s.get("cand_items", {}).values():
            out |= set(owners)
    for s in draft["sections"]:
        out |= set(s.get("cand_text", {}))
    return out - {None}


def state(note=""):
    """화면이 그리는 전부: 후보(id, 받아들임 여부), 초안, 막는 빈칸, 마지막으로 만든 결과"""
    kept = load(CANDS, {"kept": []}).get("kept", [])
    st = load(STATUS, {})
    draft = review.normalize(load(DRAFT, review.empty()))
    cands = [{**c, "cid": review.cid(c), "status": st.get(review.cid(c), "")} for c in kept]
    job = load(OUT / "_profile" / "job.json", {})  # 마지막으로 만든 설정과 검사 결과(열자마자 그 PDF 를 보여 준다)
    out = job.get("out") or ""
    last = out and (OUT / f"{out}.pdf").is_file()
    return {"candidates": cands, "draft": draft, "problems": review.problems(draft), "job": job, "note": note,
            "last_pdf": f"/files/{out}.pdf" if last else None, "last_images": previews(out) if last else [],
            "last_deck": f"/files/{out}_deck.pdf" if last and (OUT / f"{out}_deck.pdf").is_file() else None,
            "last_issues": job.get("issues")}


def run(cmd, timeout=180):
    """조판 도구 한 번. (성공 여부, 사람이 읽을 사연 한 줄). 오류 스택 전체 대신 'Error: ...' 줄만 보인다"""
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    out = (r.stderr or r.stdout or "").strip()
    errs = [l.split("Error:", 1)[1].strip() for l in out.splitlines() if "Error:" in l]
    return r.returncode == 0, (errs[0] if errs else out[-300:])


def build(cfg):
    """초안으로 이력서와 포트폴리오 덱을 만들고 검사한다. 지난 산출물은 먼저 지우고 단계마다 성공을 본다
    (변환이 실패해도 지난 PDF 를 성공으로 돌려줬다)"""
    out = re.sub(r"[^\w가-힣-]", "_", str(cfg.get("out") or "draft_resume"))[:60]  # 산출물 이름(경로 문자 제거)
    job = {"out": out, "lang": cfg.get("lang") if cfg.get("lang") in ("ko", "en") else "ko",
           "skillsFocus": [x for x in (cfg.get("skillsFocus") or []) if isinstance(x, str)] or None,
           "style": re.sub(r"[^\w-]", "", str(cfg.get("style") or "default")), "theme": re.sub(r"[^\w-]", "", str(cfg.get("theme") or "navy"))}
    save(OUT / "_profile" / "job.json", job)
    for f in [OUT / f"{out}{s}" for s in (".pdf", ".docx", "_deck.pdf", "_deck.html", "_deck.probe.json")] + previews_files(out):
        f.unlink(missing_ok=True)
    draft, jobf = str(DRAFT.relative_to(ROOT)), "output/_profile/job.json"
    chrome = ["chromium", "--headless=new", "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage", "--hide-scrollbars", "--virtual-time-budget=30000"]
    steps = [("개요 그림", ["env", f"GENERIC_THEME={job['theme']}", "python3", "src/generic_figs.py", draft, out, job["lang"]]),
             ("이력서 조판", ["node", "src/generic_form.js", draft, jobf]),
             ("PDF 변환", ["soffice", "--headless", "--convert-to", "pdf", "--outdir", "output", f"output/{out}.docx"]),
             ("포트폴리오 조판", ["node", "src/generic_deck.js", draft, jobf]),
             ("포트폴리오 PDF", chrome + ["--user-data-dir=/tmp/ui-chr1", "--no-pdf-header-footer", f"--print-to-pdf=output/{out}_deck.pdf", f"output/{out}_deck.html"])]
    for name, cmd in steps:
        ok, tail = run(cmd)
        if not ok:
            return None, f"{name} 실패: {tail}"
    pdf, deck = OUT / f"{out}.pdf", OUT / f"{out}_deck.pdf"
    if not pdf.exists() or not deck.exists():
        return None, "PDF 가 만들어지지 않았다"
    r = subprocess.run(chrome + ["--user-data-dir=/tmp/ui-chr2", "--window-size=1400,900", "--dump-dom", f"output/{out}_deck.html"],
                       cwd=ROOT, capture_output=True, text=True, timeout=180)
    import probe_extract  # 덱 측정 결과(검사가 읽는다)
    try:
        (OUT / f"{out}_deck.probe.json").write_text(probe_extract.extract(r.stdout), encoding="utf-8")
    except ValueError as e:
        return None, f"포트폴리오 측정 실패: {e}"
    (OUT / "_preview").mkdir(exist_ok=True)
    run(["pdftoppm", "-r", "110", "-png", str(pdf), str(OUT / "_preview" / out)])  # 쪽마다 그림(어느 브라우저든 보인다)
    run(["pdftoppm", "-r", "70", "-png", str(deck), str(OUT / "_preview" / (out + "_deck"))])
    import check_generic as CG  # 일반 검사: 빠진 회사와 과제, 조판 결함, 덱의 넘침과 그림 결함, 문체 묶음
    issues = CG.check_resume(load(DRAFT, review.empty()), str(pdf), job["style"], int(cfg.get("maxPages") or 3)) + CG.check_deck(str(deck), job["style"])
    job["issues"] = issues
    save(OUT / "_profile" / "job.json", job)  # 다시 열 때도 검사 결과를 보인다
    pages = re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout)
    return {"pdf": f"/files/{out}.pdf", "deck": f"/files/{out}_deck.pdf", "pages": int(pages.group(1)) if pages else 0,
            "images": previews(out), "issues": issues}, None


def previews_files(out):
    """이 산출물의 쪽 그림 파일(이름이 정확히 out-N.png 또는 out_deck-N.png 인 것만. 이름이 겹치는 다른 산출물은 섞지 않는다)"""
    pat = re.compile(re.escape(out) + r"(_deck)?-(\d+)\.png")
    fs = [p for p in (OUT / "_preview").glob("*.png") if pat.fullmatch(p.name)] if (OUT / "_preview").is_dir() else []
    return sorted(fs, key=lambda p: (bool(pat.fullmatch(p.name).group(1)), int(pat.fullmatch(p.name).group(2))))


def previews(out):
    """만든 이력서와 덱의 쪽 그림 주소들(이력서 쪽, 그다음 덱 장 순서)"""
    return [f"/files/_preview/{p.name}" for p in previews_files(out)]


class Handler(http.server.BaseHTTPRequestHandler):
    def send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):  # 요청 기록은 오류만(도커 로그가 쌓이지 않게)
        if args and str(args[1])[:1] in "45":
            sys.stderr.write("%s\n" % (fmt % args))

    def host_ok(self):
        """Host 머리가 이 PC 의 주소인가(DNS 재바인딩으로 남의 페이지가 읽는 것을 막는다)"""
        if self.headers.get("Host") in HOSTS:
            return True
        self.send(403, {"error": "주소"})
        return False

    def do_GET(self):
        if not self.host_ok():
            return
        try:
            if self.path == "/":
                return self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            if self.path == "/api/state":
                return self.send(200, state())
            m = re.fullmatch(r"/files/([\w가-힣-]+\.pdf)(\?.*)?", self.path)  # 만든 PDF 만(이력서와 덱)
            if m and (OUT / m.group(1)).is_file():
                return self.send(200, (OUT / m.group(1)).read_bytes(), "application/pdf")
            m = re.fullmatch(r"/files/_preview/([\w가-힣-]+-\d+\.png)(\?.*)?", self.path)  # 쪽 그림만
            if m and (OUT / "_preview" / m.group(1)).is_file():
                return self.send(200, (OUT / "_preview" / m.group(1)).read_bytes(), "image/png")
            return self.send(404, {"error": "없음"})
        except Exception as e:  # 깨진 초안 파일 같은 것. 빈 응답 대신 사연을
            return self.send(500, {"error": f"서버 오류: {e}"})

    def body(self):
        """쓰는 요청 검사: 같은 출처, JSON 본문, 길이 상한"""
        origin = self.headers.get("Origin")
        if origin and origin not in ALLOWED:  # 다른 사이트의 페이지가 보낸 요청
            raise PermissionError("출처")
        if not (self.headers.get("Content-Type") or "").startswith("application/json"):  # 폼 전송으로는 못 쓰게
            raise PermissionError("형식")
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            raise PermissionError("길이")
        if not 0 <= n <= MAX_BODY:  # 음수 길이는 읽기를 멈추게 했다
            raise PermissionError("길이")
        req = json.loads(self.rfile.read(n) or b"{}")
        if not isinstance(req, dict):
            raise ValueError("요청 꼴")
        return req

    def do_POST(self):
        if not self.host_ok():
            return
        try:
            req = self.body()
        except PermissionError as e:
            return self.send(403, {"error": str(e)})
        except ValueError as e:
            return self.send(400, {"error": f"요청을 읽지 못했다: {e}"})
        try:
            with LOCK:
                return self.route(req)
        except ValueError as e:  # 꼴이 틀린 초안 등
            return self.send(400, {"error": str(e)})
        except Exception as e:
            return self.send(500, {"error": f"서버 오류: {e}"})

    def route(self, req):
        if self.path == "/api/candidate":  # 후보 받아들이기, 빼기(후보 id 로)
            kept = {review.cid(c): c for c in load(CANDS, {"kept": []}).get("kept", [])}
            c, act = str(req.get("cid") or ""), req.get("action")
            if c not in kept or act not in ("accept", "reject"):
                return self.send(400, {"error": "없는 후보이거나 모르는 동작"})
            draft, st = review.normalize(load(DRAFT, review.empty())), load(STATUS, {})
            note = review.accept(draft, kept[c], c) if act == "accept" else review.reject(draft, c)
            st[c] = "accepted" if act == "accept" else "rejected"
            save(DRAFT, draft)
            save(STATUS, st)
            return self.send(200, state(note or ""))
        if self.path == "/api/draft":  # 사람이 고친 초안
            draft = review.normalize(req.get("draft"))
            review.merge_roles(draft)  # 같은 회사 이름으로 고친 항목은 합친다
            st, present = load(STATUS, {}), cids_in(draft)
            for c, v in list(st.items()):  # 사람이 초안에서 지운 후보는 '뺌' 으로
                if v == "accepted" and c not in present:
                    st[c] = "rejected"
            save(DRAFT, draft)
            save(STATUS, st)
            return self.send(200, state())
        if self.path == "/api/build":  # 이력서와 포트폴리오 만들기
            bad = review.problems(review.normalize(load(DRAFT, review.empty())))
            if bad:
                return self.send(400, {"error": ", ".join(bad)})
            res, err = build(req)
            return self.send(200, res) if res else self.send(500, {"error": err})
        return self.send(404, {"error": "없음"})


if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()  # 컨테이너 안. 밖으로는 compose 가 127.0.0.1 에만
