# Installing Offerowl

Offerowl runs on your own PC, in one of four ways. Pick the one that fits you; they all run the same panel, and
`offerowl open` brings it up in your browser.

| Way | For | You need | Section |
|---|---|---|---|
| The desktop app | people who never open a terminal | the file for your system, and Chrome or Edge for PDFs | [1](#1-the-desktop-app) |
| A container | one PC or a home server, nothing else installed | Docker with Compose | [2](#2-a-container-docker-compose) |
| A Helm chart | a Kubernetes cluster | Kubernetes 1.25 or newer, Helm 3.8 or newer | [3](#3-a-kubernetes-cluster-helm) |
| A Python package | the command line, scripts, working on the code | Python 3.10 or newer | [4](#4-the-python-package) |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/diagram-ways-dark.svg">
  <img alt="Four ways to run Offerowl. The app is one file that starts the panel and its server on your PC and typesets with the browser you already have. The container runs the panel, the engine, the interview view and the typesetting tools together, with a volume for your files. The Helm chart runs the same in one pod with a volume claim, reached by a port-forward. The Python package gives the offerowl command and the panel, and typesets with Docker or with the browser already on your PC" src="assets/diagram-ways-light.svg" width="100%">
</picture>

On a network with no route to the internet, see [closed networks](OFFLINE.md).

Whichever you pick, run the doctor once. It checks what Offerowl needs and says, for each thing that is missing, what to
do about it ([5](#5-the-doctor)).

## What you need

**Making documents.** The resume, the deck and the cover letter are typeset one of two ways:

- With the browser that is already on your PC: Microsoft Edge, Google Chrome or Chromium. The desktop app always works this way
  and carries everything else it needs. The Python package works this way on a PC with no Docker; it then also needs Node.js 22 or
  newer, Pillow for Python, and poppler or pypdfium2 (`pipx inject offerowl pypdfium2`) to read PDFs. (`offerowl doctor` says which way is in use.)
- In a Docker container, where LibreOffice and Chromium run. The container and the Helm chart carry them. The Python package
  works this way where Docker is installed (Docker Desktop on Windows and macOS, with WSL 2 on Windows; Docker Engine on
  Linux). The first build of that image takes several minutes.

`OFFEROWL_RENDERER=html` or `container` chooses one of them. Both give the same pages and the same lines ([how they compare](ARCHITECTURE.md#the-renderer)).

The Python package installs the typesetting libraries once, with the network (section 4 shows how). Without a way to typeset, the
panel starts and you can add material, confirm facts and add jobs, but "Make PDFs" says that typesetting is missing.

**The AI.** Optional. Offerowl uses one AI backend at a time (docs/USAGE.md, "The AI backend"):

- Claude Code or Codex that you are already signed in to, on the PC where you run the desktop app or the Python package;
- a local model server with an OpenAI-compatible address (Ollama, vLLM, LM Studio), for any of the four ways;
- none. The AI steps stop and you fill in the facts yourself. Documents are still made and checked.

The container and the chart carry no Claude Code or Codex (they stay on the PC where you are signed in), so they use a local
model server or none.

**The computer.**

| | |
|---|---|
| System | Windows 10 or 11 (64-bit); macOS on Apple silicon or Intel; Linux on x86-64 with glibc 2.35 or newer (Ubuntu 22.04, Debian 12 or newer). The published Docker image is built for x86-64 and for ARM |
| Memory | 8 GB, of which typesetting uses up to 4 GB while it runs |
| Disk | 4 GB free: the image of the typesetting tools is about 1.5 GB, and your files stay small |
| Network | Only to download the app or an image, to install the typesetting libraries once (the package), and to reach a model server that is not on your PC. Making documents works offline |

## 1. The desktop app

One file with its own Python, for Windows, macOS and Linux. It starts the panel, opens it in your browser and puts an icon in
the notification area.

1. Download the file for your system from the [Releases page](https://github.com/kanggu12/offerowl/releases):

   | System | File |
   |---|---|
   | Windows | `Offerowl-windows-x64.exe` |
   | macOS, Apple silicon | `Offerowl-macos-arm64.zip` |
   | macOS, Intel | `Offerowl-macos-x64.zip` |
   | Linux | `Offerowl-linux-x64` |

   The files are built and checked on Windows Server 2025, macOS 26 (Apple silicon), macOS 15 (Intel) and Ubuntu 22.04.
   An older system may not start them.
2. Check the download. The files are not code-signed yet. The release lists a SHA-256 for each in `SHA256SUMS`: in the
   download folder run `sha256sum -c --ignore-missing SHA256SUMS` (on Windows, compare `Get-FileHash Offerowl-windows-x64.exe`
   in PowerShell with its line). GitHub also records where each file was built:
   `gh attestation verify Offerowl-linux-x64 --repo kanggu12/offerowl`.
3. Start it.
   - Windows: double-click `Offerowl-windows-x64.exe`. Windows may warn about an unknown publisher: choose **More info**, then
     **Run anyway**.
   - macOS: open the zip and double-click **Offerowl**. macOS refuses an app from the internet that is not signed, and you say
     once that you trust it: open **System Settings**, then **Privacy & Security**, and choose **Open Anyway** at the bottom. (On
     macOS 14 or older, right-click the app, choose **Open**, then **Open** again.)
   - Linux: right-click the file, open **Properties**, turn on **Allow executing as a program**, then double-click it or choose
     **Run as a Program**. In a terminal: `chmod +x Offerowl-linux-x64 && ./Offerowl-linux-x64`.
4. The panel opens in your browser. The icon by the clock opens it again, opens the data folder, or quits. Sign in to Claude
   Code or Codex first if you want the AI steps: the app finds them in the folders your login shell uses. The first start unpacks the app's Node.js into the data folder, which takes a few
   seconds and about 125 MB, and happens once.

Options: `--no-browser`, `--no-tray` (a system with no notification area), `--port N`, and `--check` (starts a throwaway copy
with a stand-in agent, reads one file, makes the example's documents, and stops). docs/APP.md describes the panel and the app.

**Your files** are in the data folder: `%LOCALAPPDATA%\Offerowl` on Windows, `~/Library/Application Support/Offerowl` on
macOS, `~/.local/share/offerowl` on Linux. It holds the settings, the workspace (your profile, jobs and documents) and the
logs. `OFFEROWL_DATA_DIR` names another folder.

**Update.** Quit the app, download the new file, and start that one instead. The data folder is left as it is.

**Uninstall.** Quit the app from its icon and delete the file (on macOS, the app). To remove your files too, delete the data folder: that deletes
your profile and documents for good.

## 2. A container (Docker Compose)

The panel, the engine, the interview view and the typesetting tools in one container, with a volume for your files. It needs
Docker 24 or newer with the Compose plugin (`docker compose version`). Nothing else is installed on the PC.

From a checkout of the repository:

```bash
docker compose -f deploy/docker/compose.yaml up -d --build
./offerowl open        # the panel, in your browser (python3; on Windows `python offerowl open`)
```

The first build downloads the tools and takes several minutes; after that it starts in seconds. `./offerowl open` says so when
the panel is not up yet.
To run a published image instead of building one, name it (use a version from the Releases page):

```bash
OFFEROWL_APP_IMAGE=ghcr.io/kanggu12/offerowl-app OFFEROWL_APP_TAG=0.1.0 \
  docker compose -f deploy/docker/compose.yaml up -d
```

The project is called `offerowl-app`, so it runs beside `render/compose.yaml` (the fact review screen, project `offerowl`). Both ports are opened on your PC's loopback only (127.0.0.1): the panel has no login and holds
your documents, so nobody else on your network can reach it. Nothing restarts by itself.

Settings come from your shell or from a `.env` file next to `deploy/docker/compose.yaml`:

| Setting | Meaning | Default |
|---|---|---|
| `OFFEROWL_PANEL_PORT`, `OFFEROWL_INTERVIEW_PORT` | the panel's port and the interview view's port, on your PC and in the container (one number each: both answer only requests addressed to their own port) | 8797 and 8796 |
| `OFFEROWL_LLM`, `OFFEROWL_LLM_URL`, `OFFEROWL_LLM_MODEL`, `OFFEROWL_LLM_KEY` | the AI backend: `none`, or `openai-compat` with a local model server's address, model and key (docs/USAGE.md). From a container, a server on your PC is reached at `http://host.docker.internal:11434` | none |
| `OFFEROWL_LANG` | `ko` or `en`, for the messages in the logs | from the locale |
| `OFFEROWL_DATA` | where the data folder lives: a Docker volume name (the default `offerowl-data`) or the absolute path of a folder, such as `/home/me/offerowl-data` | a volume |
| `OFFEROWL_UID`, `OFFEROWL_GID` | the user the container runs as; with a folder in `OFFEROWL_DATA`, use `$(id -u)` and `$(id -g)` | 10001 |
| `OFFEROWL_CPUS`, `OFFEROWL_MEM` | the caps of the container | 6 and 4g |
| `OFFEROWL_APP_IMAGE`, `OFFEROWL_APP_TAG` | the image to run | `offerowl-app` and `local` |
| `TZ` | the time zone of dates and logs | UTC |

The container runs as a user that is not root, with a read-only root filesystem, no added privileges and a memory-backed
`/tmp`. Your files are in the `offerowl-data` volume. The doctor inside it is
`docker compose -f deploy/docker/compose.yaml exec app offerowl-doctor`, and any command of docs/USAGE.md runs the same way
(`exec app offerowl llm`).

**Update.** From a checkout: `git pull`, then run the `up -d --build` command again. With a published image: set the new
`OFFEROWL_APP_TAG` and run `up -d`. The volumes are kept.

**Uninstall.** `docker compose -f deploy/docker/compose.yaml down` stops and removes the container and keeps your files. Add
`--volumes` to delete the volumes too, which deletes your profile and documents for good. `docker image rm offerowl-app:local`
removes the image.

## 3. A Kubernetes cluster (Helm)

One pod with a volume for your files. You need a cluster (Kubernetes 1.25 or newer), `kubectl` and Helm 3.8 or newer, and a
default storage class (or a claim you name).

From the published chart (the version is on the Releases page):

```bash
helm install offerowl oci://ghcr.io/kanggu12/charts/offerowl --version 0.1.0 \
  --namespace offerowl --create-namespace
```

From a checkout, with an image you built and pushed where the cluster can pull it:

```bash
docker build -f deploy/docker/Dockerfile -t registry.example.com/offerowl-app:0.1.0 .
docker push registry.example.com/offerowl-app:0.1.0
helm install offerowl deploy/helm/offerowl --namespace offerowl --create-namespace \
  --set image.repository=registry.example.com/offerowl-app
```

The panel has no login and holds your documents, so the chart exposes nothing. Reach it with a port-forward that uses the same
port number on both sides (the panel answers only requests addressed to its own port):

```bash
kubectl --namespace offerowl port-forward svc/offerowl 8797:8797 8796:8796
```

and open the panel with `offerowl open`, or the address Helm's notes print. The second port is the search view that
an application's **Interview** tab opens. `helm test offerowl
--namespace offerowl` asks the panel's health check through the Service.

Put your settings in a file and pass it with `-f`. Every value is described in `deploy/helm/offerowl/values.yaml`:

```yaml
# my-values.yaml
ai:
  backend: openai-compat                      # none (the default) or openai-compat
  url: http://ollama.models.svc:11434         # the model server the pod can reach
  model: my-model
  existingSecret: offerowl-model-key          # only for a server that asks for a key; the Secret has a key named "key"
persistence:
  size: 10Gi
resources:
  limits:
    memory: 6Gi
```

- **Storage.** The data folder is a claim (`persistence`, 5Gi by default). `helm uninstall` leaves the claim, because it holds
  your documents.
- **The pod.** It runs as user 10001 with a read-only root filesystem, no capability and the runtime's seccomp profile, so the
  `restricted` Pod Security level accepts it. A NetworkPolicy lets no pod connect to the panel (a port-forward is not affected).
- **The AI.** The chart writes the choice into the panel's settings at every start, so change it with `helm upgrade`, not in
  the panel's menu. The key of a model server is read from the Secret you name and is not stored anywhere else.
- **An Ingress** (`ingress.enabled`) is off by default. The panel has no login of its own, so put one in front of it (your
  Ingress controller's basic-auth or OAuth annotations, or an authenticating proxy) and use TLS. The panel answers only requests
  addressed to a host name it knows, and the chart gives it the Ingress hosts as `OFFEROWL_ALLOWED_HOSTS`. The interview view
  is reached by port-forward in any case.

**Update.** `helm upgrade offerowl oci://ghcr.io/kanggu12/charts/offerowl --version <new> --namespace offerowl` (or the checkout's
path). The claim and your files stay.

**Uninstall.** `helm uninstall offerowl --namespace offerowl`. To delete your files too:
`kubectl --namespace offerowl delete pvc offerowl-data`, which deletes your profile and documents for good.

## 4. The Python package

An `offerowl` command on your PATH: every command of docs/USAGE.md, the panel, and the doctor. It needs Python 3.10 or newer
and pip 21.3 or newer. Install it in a virtual environment that you own (pipx makes one for you), because the engine writes
its output next to its own files:

```bash
pipx install ./offerowl-0.1.0-py3-none-any.whl     # the wheel from the Releases page
# or, from a checkout, in a virtual environment:
python3 -m venv ~/offerowl-venv && ~/offerowl-venv/bin/pip install .
```

(On Windows the virtual environment's command is `offerowl-venv\Scripts\offerowl.exe`.)

Then:

```bash
offerowl doctor            # what is missing and how to fix it
offerowl panel --open      # starts the panel and brings it up in your browser
offerowl --help            # every command
```

The first time, the doctor lists the typesetting libraries as missing and prints the exact command that installs them: with
Docker it runs `npm ci` in the typesetting container, with the browser it runs `npm ci` on your PC. It needs the
network and is the only step that does. Run it once; run it again after an update if the doctor asks.

`offerowl-app` starts the panel with an icon in the notification area (`pipx inject offerowl pystray pillow` adds the icon's
libraries), `pipx inject offerowl pypdfium2` adds PDFium for reading PDFs on a PC with no poppler, and `pipx inject offerowl playwright`
adds Playwright for the interview page checks. In a virtual environment, `pip install` the same names.

The package carries the engine as data: the commands, the panel, the prompts and styles, the fonts, the schemas, the
example, the render container's recipe and starter (`render/`), the license and the third-party notices. `OFFEROWL_ENGINE_ROOT=<folder>` makes the command use the engine in a checkout instead.

**Update.** Take the new wheel from the Releases page: `pipx install --force ./offerowl-<version>-py3-none-any.whl`, or `pip install` it in
the virtual environment. Then run the doctor.

**Uninstall.** `pipx uninstall offerowl`, or delete the virtual environment. The engine's output and the typesetting libraries
live inside it and go with it. Your files are in the data folder (section 1 lists it for each system) and stay until you
delete it.

## 5. The doctor

`offerowl doctor` (in the container: `offerowl-doctor`) changes nothing: it creates no folder, installs nothing,
calls no model, and prints no key or address of yours. Each row ends in `OK`, `WARN` (a feature is missing; Offerowl still
runs) or `FAIL` (documents cannot be made yet), and a row that is not `OK` has a `Fix:` line. The exit code is 0 when no row
fails and 1 otherwise.

| Row | What it looks at |
|---|---|
| Python | 3.10 or newer |
| Data folder | exists or can be created, a file can be written in it, 1 GB is free |
| Engine folders | the engine can write its output folder (a read-only install cannot) |
| Typesetting libraries | the resume and deck writers' libraries are installed |
| Typesetting | the renderer in use works: Docker answers and the typesetting image is built, or, with the browser, a browser, Node.js 22 or newer, Pillow and the fonts are there, or, inside the container, its tools are there |
| Browsers | the Chromium-based browsers found (Edge, Chrome, Chromium, Playwright's Chromium), Playwright for Python, and a default browser to open the panel with |
| AI backend | Claude Code and Codex installed and signed in, a local model server answering, and which one is in use |
| Fonts | the Pretendard files of the panel and the documents |
| Ports | 8796 and 8797 (or `OFFEROWL_PANEL_PORT`) are free, or taken by a running Offerowl |
| PDF reader | poppler or pypdfium2, for your old PDFs, the page previews, the checks and the interview kit |

`offerowl doctor --json` prints the same rows for a script, `--only python,render` limits the rows (the names are in `--help`),
and `OFFEROWL_LANG=ko` prints Korean.

## If something does not work

- Run the doctor first.
- The panel logs are in the data folder's `logs/` (`panel.log`); in a container, `docker compose -f deploy/docker/compose.yaml
  logs`; in a cluster, `kubectl --namespace offerowl logs deploy/offerowl`.
- "Port in use": another program holds 8797 or 8796. Stop it, or use another port: `--port N` for the app and the package,
  `OFFEROWL_PANEL_PORT` for the container, `service.panelPort` for the chart. The interview view has its own port the same
  way: `OFFEROWL_INTERVIEW_PORT`, `service.interviewPort` (8796 by default).
- The panel answers 403 in a browser: the address bar must say `127.0.0.1` or `localhost` and the panel's own port. A
  port-forward or a published port with another number on your side is refused on purpose.
- The container cannot write to a folder you gave as `OFFEROWL_DATA`: run it as the folder's owner
  (`OFFEROWL_UID=$(id -u) OFFEROWL_GID=$(id -g)`), or give user 10001 write access.
