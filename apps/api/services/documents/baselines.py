"""`offerowl baseline show|accept <job>`: an edition's baseline from the command line, through the panel's own API in this
process (POST /api/v1/jobs/baseline, and the reads the panel's band draws from), as `offerowl edition` and `offerowl depth`
call it. Every other `offerowl baseline` command (compare, keep, diff) is the engine's own, src/baseline.py, which this
hands it on to: the engine never calls the API, which sits above it.

    offerowl baseline show <job> [--lang ko|en] [--data DIR]     what the last build of an edition changed
    offerowl baseline accept <job> [--lang ko|en] [--data DIR]   keep that build as the edition's baseline
"""
from __future__ import annotations

import pathlib  # paths
import sys  # the command line

ROOT = pathlib.Path(__file__).resolve().parents[4]  # the repository (or the app's bundle)
if str(ROOT / "src") not in sys.path:  # the engine's flat modules
    sys.path.insert(0, str(ROOT / "src"))
import baseline as BL  # noqa: E402  src/baseline.py: the comparison, its words and the other commands


def job_command(cmd: str, args: list, client) -> int:
    """`show` and `accept`: an edition's baseline through the panel's own API in this process, as the panel's keys use it.
    The job is its id (the general edition is -general). `client` is the in-process client's class, which main() imports."""
    pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in ("--lang", "--data"))]  # the job
    if not pos:  # the job is needed
        print(BL.t("usage"), file=sys.stderr)
        return 2
    job, lang = pos[0], BL.option(args, "--lang", "ko")  # which edition
    data = BL.option(args, "--data")  # another data folder, as `offerowl api --data`
    c = client(pathlib.Path(data) if data else None)  # the API
    if cmd == "accept":  # keep the last build as the baseline
        try:
            got = c.post("/api/v1/jobs/baseline", {"job": job, "lang": lang})  # the same route the panel's key calls
        except (RuntimeError, ValueError) as exc:  # refused: no such job, or no build
            print(BL.t("no_build", job=job, lang=lang) if "not_built" in str(exc) else str(exc), file=sys.stderr)
            return 1
        print(BL.t("accepted", job=job, lang=lang, at=(got.get("baseline") or {}).get("at", "")))
        return 0
    jobs = c.get("/api/v1/jobs").get("jobs") or []  # every job with its editions
    st = c.get("/api/v1/state")  # the general and named editions are in the state
    every = [*jobs, st.get("general") or {}, *(st.get("editions") or [])]  # where an edition may be
    b = next(((x.get("builds") or {}).get(lang) for x in every if x.get("id") == job), None)  # its build record
    if not b:  # never made
        print(BL.t("no_build", job=job, lang=lang), file=sys.stderr)
        return 1
    ch = b.get("changes")  # what the build compared
    if not ch:  # no baseline was kept for it
        print(BL.t("no_baseline", job=job, lang=lang))
        return 0
    print(BL.t("since", job=job, lang=lang, at=ch.get("since", "")))
    if ch.get("reader_changed"):  # another reader drew the baseline
        print(BL.t("other_reader"))
        return 1
    lines = [ln for ln in BL.describe(ch.get("docs") or {}) if ln]  # one line per document
    print("\n".join("  " + ln for ln in lines) if BL.changed(ch.get("docs")) else BL.t("nothing"))
    return 1 if BL.changed(ch.get("docs")) else 0  # 1 when a page changed, as `compare` does


def main(argv=None) -> int:
    """show and accept here, through the API; anything else as src/baseline.py's own command."""
    args = list(sys.argv[1:] if argv is None else argv)  # the arguments
    if not args or args[0] not in ("show", "accept"):  # compare, keep, diff, help: the engine's
        return BL.main(args)
    from ...client import Client  # noqa: E402  the API in this process (a command line's main may import it)
    return job_command(args[0], args[1:], Client)


if __name__ == "__main__":
    BL.utf8_stdio()  # before anything is printed
    sys.exit(main())
