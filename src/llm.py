#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LLM 연결부.

추출, JD 분석, 초안, 번역,
사실 대조가 이 함수 하나(run)로 LLM 을 부른다. 조판과 검사는 LLM 없이 돈다. 어느 백엔드인지는 환경 변수 하나로 고른다.

  RESUME_LLM=claude-code   로컬에 로그인한 Claude Code CLI(`claude -p`). 구독 그대로, API 키 없음
  RESUME_LLM=codex         Codex CLI(`codex exec`). 설치 없이 쓰려면 RESUME_CODEX_CMD="npx -y @openai/codex", 모델은 RESUME_LLM_MODEL,
                           프로필은 RESUME_CODEX_PROFILE, Codex 로 로컬 모델을 부르려면 RESUME_CODEX_OSS=ollama(또는 lmstudio). 로그인은 `codex login`
  RESUME_LLM=openai-compat OpenAI 호환 주소(로컬 Ollama, vLLM, LM Studio). RESUME_LLM_URL, RESUME_LLM_MODEL, 생각 끄기 RESUME_LLM_REASONING(기본 none)
  RESUME_LLM=none          LLM 없이. run() 이 LLMUnavailable 을 내 사람에게 넘기게 한다
  (정하지 않으면) 상용 AI 가 기본이다: 로그인한 Claude Code, 없으면 Codex, 둘 다 없으면 none.
  로컬 모델(openai-compat)은 선택 사항이라 RESUME_LLM 으로 고를 때만 쓴다

CLI 들은 호스트에 있으므로 이 모듈은 deliver.py 처럼 호스트에서 돈다(컨테이너는 망이 닫혀 있다).

  python3 src/llm.py --list               쓸 수 있는 백엔드
  python3 src/llm.py --probe claude-code  한 줄 시험 호출(작은 비용이 든다. 사용자가 부를 때만)

호출마다 output/_llm/calls.jsonl 에 백엔드, 작업 이름, 걸린 시간, 글자 수를 남긴다(본문은 남기지 않는다). 1MB 를 넘으면 한 벌만 돌려 둔다.
"""
import http.client  # 끊긴 연결
import json  # JSON 출력 읽기와 기록
import os  # 환경 변수
import pathlib  # 경로
import re  # 응답에서 JSON 덩어리 찾기
import shlex  # Codex 실행 명령(RESUME_CODEX_CMD) 나누기
import shutil  # CLI 가 있는지
import subprocess  # CLI 호출
import sys  # 명령줄
import time  # 걸린 시간
import urllib.request  # OpenAI 호환 HTTP

ROOT = pathlib.Path(__file__).resolve().parent.parent  # 저장소 뿌리
LOG = ROOT / "output" / "_llm" / "calls.jsonl"  # 호출 기록
LOG_MAX = 1_000_000  # 기록 상한(바이트). 넘으면 calls.jsonl.1 로 돌리고 새로 쓴다
BACKENDS = ("claude-code", "codex", "openai-compat", "none")  # 고를 수 있는 이름


def default_backend() -> str:
    """RESUME_LLM 을 정하지 않았을 때: 상용 AI(Claude Code, 그다음 Codex). 둘 다 없으면 none"""
    if shutil.which("claude"):
        return "claude-code"
    if codex_cmd():
        return "codex"
    return "none"


class LLMUnavailable(RuntimeError):
    """백엔드가 없거나 꺼져 있다. 부르는 쪽은 사람이 채우는 길로 넘어간다"""


def available() -> dict:
    """백엔드마다 지금 쓸 수 있는지와 그 이유"""
    url = os.environ.get("RESUME_LLM_URL", "")  # OpenAI 호환 주소
    return {
        "claude-code": (bool(shutil.which("claude")), shutil.which("claude") or "claude CLI 없음"),
        "codex": (bool(codex_cmd()), " ".join(codex_cmd()) or "codex CLI 없음(RESUME_CODEX_CMD 로 npx 도 된다)"),
        "openai-compat": (bool(url), url or "RESUME_LLM_URL 없음"),
        "none": (True, "LLM 없이(사람이 채움)"),
    }


def codex_cmd() -> list:
    """Codex 실행 명령. RESUME_CODEX_CMD(예: "npx -y @openai/codex")가 있으면 그것, 없으면 PATH 의 codex. 둘 다 없으면 빈 목록"""
    env = os.environ.get("RESUME_CODEX_CMD", "").strip()
    if env:
        try:
            cmd = shlex.split(env)
        except ValueError:  # 따옴표가 틀린 값: 쓸 수 없는 것으로(LLMUnavailable 로 알려진다)
            return []
        return cmd if cmd and shutil.which(cmd[0]) else []
    return ["codex"] if shutil.which("codex") else []


def codex_login_status(timeout: int = 60) -> str:
    """`codex login status` 를 읽어 '로그인됨' 또는 '로그인 필요'. 부르지 못하면 그 사연"""
    cmd = codex_cmd()
    if not cmd:
        return "codex CLI 없음"
    try:
        r = _run(cmd + ["login", "status"], None, timeout)
    except LLMUnavailable as e:
        return f"상태를 못 읽음({e})"
    out = (r.stdout + r.stderr).strip()
    if re.search(r"not logged in", out, re.I):
        return "로그인 필요(codex login)"
    return "로그인됨" if re.search(r"logged in", out, re.I) else f"상태를 못 읽음: {out[:80]}"


def _run(cmd: list, text_in: str | None, timeout: int, cwd: str | None = None) -> subprocess.CompletedProcess:
    """명령 한 번. 시간을 넘기면 자식까지 묶어 끈다(npx 는 npm -> sh -> 실제 실행 파일로 이어져, 맨 위만 끄면 아래가 끝까지 돌았다)"""
    import signal  # 묶음 끄기
    try:
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE if text_in is not None else None, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             text=True, cwd=cwd, start_new_session=True)
    except OSError as e:
        raise LLMUnavailable(f"{cmd[0]} 를 실행하지 못했다: {e}")
    try:
        out, err = p.communicate(text_in, timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)  # 새 세션의 묶음 전체
        except ProcessLookupError:
            pass
        p.communicate()
        raise LLMUnavailable(f"{cmd[0]} 가 {timeout}초 안에 답하지 않았다")
    return subprocess.CompletedProcess(cmd, p.returncode, out, err)


def _log(rec: dict) -> None:
    """호출 한 건을 기록하고, 상한을 넘으면 한 벌만 돌린다"""
    LOG.parent.mkdir(parents=True, exist_ok=True)  # 기록 폴더
    if LOG.exists() and LOG.stat().st_size > LOG_MAX:  # 상한을 넘었으면
        LOG.replace(LOG.with_suffix(".jsonl.1"))  # 지난 것은 한 벌만 남긴다
    with LOG.open("a", encoding="utf-8") as f:  # 한 줄씩 덧붙인다
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _claude(prompt: str, system: str | None, timeout: int) -> str:
    """로컬 로그인한 Claude Code 를 한 번 부른다. 도구는 끈다(글만 받는다)"""
    cmd = ["claude", "-p", "--output-format", "text", "--tools", "", "--no-session-persistence"]  # 한 번 묻고 끝나는 꼴
    if system:  # 작업별 시스템 지시
        cmd += ["--system-prompt", system]
    r = _run(cmd, prompt, timeout)  # 프롬프트는 표준 입력으로(길이 제한 없음)
    if r.returncode != 0:  # 로그인 만료 같은 실패
        raise LLMUnavailable(f"claude 실패({r.returncode}): {r.stderr.strip()[:200]}")
    return r.stdout.strip()


def _codex(prompt: str, system: str | None, timeout: int, schema: dict | None = None) -> str:
    """Codex CLI 를 한 번 부른다. 인자는 실제 `codex exec --help`(codex-cli 0.166, 2026-10-30 npx 로 확인)를 따랐다:
    git 저장소 밖에서도 돌게 --skip-git-repo-check, 세션 파일을 남기지 않게 --ephemeral, 명령은 못 쓰게 -s read-only,
    표준 출력에는 진행 기록이 섞여 마지막 답만 -o 파일로 받는다. 프롬프트는 '-' 로 표준 입력에서 읽힌다.
    schema 를 주면 --output-schema 로 답의 꼴을 강제하고(로컬 모델이 JSON 모드에서 형식 실패가 사라진 것과 같은 장치), Codex 가 그 스키마를
    받지 못해 실패하면 스키마 없이 한 번 더 묻는다(로그인 전이라 스키마가 실제로 받아지는지는 확인하지 못했다). 로그인 전에는 401 로 실패한다"""
    import tempfile  # 마지막 답과 스키마 파일
    text = (system + "\n\n" + prompt) if system else prompt  # exec 에는 시스템 지시 칸이 없어 앞에 붙인다
    base = codex_cmd()
    if not base:
        raise LLMUnavailable("codex CLI 없음")
    with tempfile.TemporaryDirectory() as tmp:
        last = pathlib.Path(tmp) / "last.txt"
        cmd = base + ["exec", "--skip-git-repo-check", "--ephemeral", "-s", "read-only", "-o", str(last)]
        if os.environ.get("RESUME_LLM_MODEL"):  # 모델을 고를 때만
            cmd += ["-m", os.environ["RESUME_LLM_MODEL"]]
        if os.environ.get("RESUME_CODEX_PROFILE"):  # ~/.codex 의 프로필
            cmd += ["-p", os.environ["RESUME_CODEX_PROFILE"]]
        if os.environ.get("RESUME_CODEX_OSS"):  # Codex 로 로컬 모델(ollama, lmstudio)
            cmd += ["--oss", "--local-provider", os.environ["RESUME_CODEX_OSS"]]
        tries = [True, False] if schema else [False]  # 스키마를 붙여 한 번, 받지 못하면 빼고 한 번
        for with_schema in tries:
            extra = []
            if with_schema:
                sf = pathlib.Path(tmp) / "schema.json"
                sf.write_text(json.dumps(schema, ensure_ascii=False), encoding="utf-8")
                extra = ["--output-schema", str(sf)]
            last.unlink(missing_ok=True)
            r = _run(cmd + extra + ["-"], text, timeout, cwd=tmp)
            if r.returncode == 0 and last.exists():
                return last.read_text(encoding="utf-8").strip()
            err = (r.stderr or r.stdout).strip()
            if re.search(r"\b401\b|Unauthorized|not logged in", err, re.I):  # 로그인 문제는 다시 물어도 같다(401 은 낱말로만: '14012 tokens' 에 걸렸다)
                raise LLMUnavailable(f"codex 실패({r.returncode}) (codex login 이 필요하다): {err[-200:]}")
        raise LLMUnavailable(f"codex 실패({r.returncode}): {err[-200:]}")


def _openai_compat(prompt: str, system: str | None, timeout: int, json_mode: bool = False) -> str:
    """OpenAI 호환 /v1/chat/completions 에 한 번 묻는다(로컬 Ollama, vLLM 등).
    생각하는 모델은 생각 칸(reasoning)에 시간을 다 쓰고 본문을 비워 보낼 수 있다(2026-10-30 gemma4 26b: 번역 묶음 하나에 189초, 생각 5만 자,
    본문 0자. reasoning_effort none 이면 7.7초에 본문이 왔다). 그래서 기본으로 생각을 끈다(RESUME_LLM_REASONING 으로 바꾼다, 빈 값이면 보내지 않음).
    그 옵션을 모르는 서버가 400 으로 거절하면 옵션 없이 한 번 더 묻는다"""
    import urllib.error  # 거절 응답
    base = os.environ.get("RESUME_LLM_URL", "").strip().rstrip("/")
    if not re.match(r"https?://", base):  # 'localhost:11434' 처럼 http 를 빼고 적은 주소
        base = "http://" + base
    base = re.sub(r"/v1$", "", base)  # OpenAI SDK 관례대로 /v1 까지 적은 주소
    url = base + "/v1/chat/completions"  # 주소
    msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]  # 대화
    req = {"model": os.environ.get("RESUME_LLM_MODEL", "default"), "messages": msgs, "temperature": 0}  # 결정적으로
    if json_mode:  # JSON 모드(Ollama, vLLM 이 받는다). 로컬 gemma4 26b 가 이것 없이 조각 하나에서 두 번 다 형식을 어겼다
        req["response_format"] = {"type": "json_object"}
    effort = os.environ.get("RESUME_LLM_REASONING", "none")
    headers = {"Content-Type": "application/json"}  # 기본 머리
    if os.environ.get("RESUME_LLM_KEY"):  # 키가 필요한 주소만
        headers["Authorization"] = "Bearer " + os.environ["RESUME_LLM_KEY"]
    for with_effort in ([True, False] if effort else [False]):
        body = dict(req, **({"reasoning_effort": effort} if with_effort else {}))
        r = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers)
        try:
            with urllib.request.urlopen(r, timeout=timeout) as resp:  # 보내고 받기
                return (json.loads(resp.read())["choices"][0]["message"].get("content") or "").strip()
        except urllib.error.HTTPError as e:
            if e.code in (400, 422) and with_effort:  # 생각 옵션을 모르는 서버: 빼고 다시
                continue
            raise LLMUnavailable(f"openai-compat 실패({e.code}): {e.read()[:200]!r}")
    raise LLMUnavailable("openai-compat: 응답 없음")


def extract_json(text: str):
    """응답에서 JSON 을 꺼낸다. 코드 울타리(```json)가 있으면 그 안, 없으면 여는 괄호마다 그 자리부터 읽어 처음 읽히는 것.
    (앞말에 '[참고]' 같은 괄호가 있어도 뒤의 맞는 JSON 을 찾는다)"""
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)  # 울타리 안
    if fence:
        text = fence.group(1)
    dec = json.JSONDecoder()
    for i, ch in enumerate(text):
        if ch in "{[":
            try:
                return dec.raw_decode(text[i:])[0]
            except json.JSONDecodeError:
                continue
    raise ValueError("응답에 JSON 이 없다")


def run(task: str, prompt: str, *, system: str | None = None, want_json: bool = False, required: tuple = (),
        backend: str | None = None, timeout: int = 300, retries: int = 1, schema: dict | None = None):
    """LLM 에 한 번 묻는다. want_json 이면 JSON 으로 받아 required 키가 다 있는지 보고, 없으면 retries 만큼 다시 묻는다.
    schema(JSON Schema)는 그것을 받는 백엔드(codex 의 --output-schema)에만 넘긴다. 다른 백엔드는 프롬프트와 JSON 모드로 꼴을 맞춘다"""
    name = backend or os.environ.get("RESUME_LLM") or default_backend()  # 어느 백엔드(정하지 않으면 상용 AI)
    if name not in BACKENDS:  # 설정 오류는 형식 실패가 아니다(과제마다 '응답 형식' 으로 넘어가며 성공처럼 끝났다)
        raise LLMUnavailable(f"모르는 백엔드 {name} (고를 수 있는 것: {', '.join(BACKENDS)})")
    ok, why = available()[name]  # 쓸 수 있나
    if name == "none" or not ok:  # LLM 없이 가는 길
        raise LLMUnavailable(f"{name}: {why}")
    call = {"claude-code": _claude, "codex": _codex, "openai-compat": _openai_compat}[name]  # 백엔드 함수
    for attempt in range(retries + 1):  # 처음 한 번과 다시 묻기
        t0 = time.time()  # 시간 재기
        try:
            if name == "openai-compat":  # JSON 모드
                out = call(prompt, system, timeout, want_json)
            elif name == "codex":  # 출력 스키마
                out = call(prompt, system, timeout, schema if want_json else None)
            else:
                out = call(prompt, system, timeout)  # 묻기
        except (OSError, http.client.HTTPException, json.JSONDecodeError, KeyError, IndexError) as e:  # 연결 실패, 끊김, 시간 초과, 깨진 응답
            raise LLMUnavailable(f"{name}: {type(e).__name__}: {e}")
        _log({"t": int(t0), "backend": name, "task": task, "sec": round(time.time() - t0, 1),
              "in_chars": len(prompt), "out_chars": len(out), "attempt": attempt})  # 기록(본문 없음)
        if not want_json:  # 글로 받으면 끝
            return out
        try:
            data = extract_json(out)  # JSON 꺼내기
            if required and not isinstance(data, dict):  # 키를 요구했는데 객체가 아니다(목록 등)
                raise ValueError("JSON 객체가 아니다")
            if isinstance(data, dict) and not all(k in data for k in required):  # 필요한 키가 빠졌으면
                raise ValueError("빠진 키: " + ", ".join(k for k in required if k not in data))
            return data
        except ValueError as e:  # 형식이 틀리면 이유를 붙여 다시 묻는다(json.JSONDecodeError 도 ValueError)
            prompt = prompt + f"\n\n앞 답은 형식이 틀렸다({e}). JSON 만 다시 내라."
    raise ValueError(f"{task}: {retries + 1}번 물었지만 JSON 형식을 맞추지 못했다")


def main() -> int:
    if "--list" in sys.argv:  # 쓸 수 있는 백엔드
        cur = os.environ.get("RESUME_LLM") or default_backend()  # 지금 쓰일 백엔드(* 표시)
        for name, (ok, why) in available().items():
            extra = f"  [{codex_login_status()}]" if name == "codex" and ok else ""  # 로그인 상태(codex login status)
            print(f"{'*' if name == cur else ' '} {name:14} {'쓸 수 있음' if ok else '없음':8} {why}{extra}")
        return 0
    if "--probe" in sys.argv:  # 한 줄 시험
        i = sys.argv.index("--probe")
        if i + 1 >= len(sys.argv):
            print("쓰는 법: python3 src/llm.py --probe <백엔드>  (" + ", ".join(BACKENDS) + ")")
            return 1
        try:
            print(run("probe", 'Reply with exactly this JSON: {"ok": true}', want_json=True, required=("ok",), backend=sys.argv[i + 1], timeout=120))
        except (LLMUnavailable, ValueError) as e:
            print(f"시험 호출 실패: {e}")
            return 2
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
