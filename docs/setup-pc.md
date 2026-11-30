# Setup บน PC และการย้ายเครื่อง

วันที่ 2026-11-29 — เตรียม repository สำหรับอีกเครื่อง โดยยังไม่ติดตั้งเครื่องมือหรือเริ่ม Phase 1.2 บนเครื่องปัจจุบัน เป้าหมายตั้งต้นคือ Windows PC ตาม path ที่ผู้ใช้เคยระบุ; รุ่น Windows/CPU/GPU/RAM ของเครื่องปลายทางยังรอยืนยัน คำสั่ง PowerShell ด้านล่างเป็นคู่มือให้ทำบน PC ภายหลัง ไม่ใช่คำสั่งที่ได้รันแล้ว

อัปเดต 2026-11-30: เครื่อง Windows 11 AMD64 ปลายทางมี uv-managed CPython 3.12.15 และสร้าง `.venv` สำเร็จแล้ว ชุดทดสอบ repository ผ่าน 336 tests โดยข้าม 8 capability cases; session ที่ไม่ยกระดับสิทธิ์สร้าง symlink ไม่ได้จึงข้ามสามกรณีอย่างชัดเจน Blender ยังไม่พบและ production acceptance ยังไม่เริ่ม รายละเอียดอยู่ใน [Portable setup](setup.md)

## เครื่องมือ setup ที่เพิ่มภายหลัง

มี [คู่มือข้ามแพลตฟอร์ม](setup.md) และ scripts/setup_environment.py สำหรับตรวจเครื่องหรือสร้าง environment เมื่อสั่ง --create-venv โดยไม่ดาวน์โหลด/ติดตั้งแพ็กเกจ มี workspace service ของ Phase 1.2 เพิ่มแล้วตาม [รายงาน](phase-1-2-workspace.md); แอป production และ Phase 1.3 ยังไม่เริ่ม ขั้นตอนด้านล่างเป็นทางเลือกแบบ manual ไม่ต้องทำซ้ำหากใช้ helper แล้ว

## สิ่งที่พร้อมและขอบเขต

- `.python-version` ระบุ **3.12.15** เป็นรุ่นเริ่มต้นที่ผู้ใช้เลือก ใช้เวอร์ชันเดียวกันบน Mac/PC แต่ใช้ binary ตามสถาปัตยกรรมของแต่ละเครื่อง
- โปรเจกต์มี source package และ foundation CLI แล้วตาม [คู่มือ CLI](phase-1-7-cli.md) แต่ยังไม่มี production render executor หรือ dependencies ภายนอก ไม่ต้องรัน `uv init`, `uv sync` หรือ `pip install -e .` ตอนนี้
- package อยู่ที่ src/stock_video_studio และใช้ scripts/studio.py เรียกได้โดยไม่ติดตั้ง; เพิ่ม pyproject/build backend เมื่อจำเป็นจริง ไม่สร้าง package เปล่าเพื่อ setup
- เอกสาร/ข้อมูล portable ใช้ workspace-relative paths ห้ามคัดลอก absolute executable paths ของ Mac มาใช้บน Windows
- การเตรียมไฟล์ครั้งนี้ไม่ได้ทดสอบ Windows จริง และไม่ได้อนุมัติ production, asset migration หรือการติดตั้งเครื่องมือ

## 1. เตรียมเครื่องปลายทาง

ตรวจใน PowerShell ก่อน:

```powershell
git --version
uv --version
Get-ComputerInfo -Property WindowsProductName,OsArchitecture,CsTotalPhysicalMemory
Get-PSDrive -PSProvider FileSystem
```

หากเครื่องมือไม่มี ให้หยุดและจัดทำรายการติดตั้งก่อน ใช้ [Git](https://git-scm.com/downloads) และ [uv official installation](https://docs.astral.sh/uv/getting-started/installation/) ตาม OS/architecture ของ PC ไม่คัดลอก executable จาก Mac ไม่ต้องใช้ Homebrew บน Windows

เครื่องมือสำหรับ foundation: Git, Python 3.12.15, และ uv เป็นตัวช่วยที่แนะนำ SQLite มากับ Python; Phase 1 ใช้ standard library/unittest ก่อน ไม่มี database server, Docker หรือแพ็กเกจ Python ภายนอกที่ต้องติดตั้งตอนนี้ บัญชี Codex/connected tools บนเครื่องใหม่ต้องตั้งผ่านแอปตามที่มีจริง ไม่ถ่ายโอน token ผ่าน repository

## 2. นำ repository ไปยังโฟลเดอร์ว่าง

ต้อง commit/push ไฟล์เตรียม setup จากเครื่องต้นทางก่อน จึงจะได้รับไฟล์ใหม่ผ่าน clone ตรวจ commit ที่ทั้งสองเครื่องเพื่อไม่เข้าใจว่า clone เอกสารล่าสุดทั้งที่ยังไม่ได้ push

ตัวอย่าง root สำหรับ Windows เท่านั้น ไม่ hardcode ใน application:

```powershell
# ใช้เมื่อ D:\Projects มีอยู่แล้ว และปลายทาง StockVideoStudio ยังไม่มี
Set-Location D:\Projects
if (Test-Path .\StockVideoStudio) { throw 'ปลายทางมีอยู่แล้ว: ตรวจไฟล์/repository เดิมก่อน ห้าม clone ทับ' }
git clone https://github.com/yukasung/StockVideoStudio.git StockVideoStudio
Set-Location .\StockVideoStudio
git rev-parse --show-toplevel
git status --short --branch
git remote -v
git log -1 --oneline
Get-Content .python-version
```

ถ้ามี repository อยู่แล้ว ให้ตรวจ root/status/origin ก่อน อย่า clone ซ้อน อย่า reset หรือ pull ทับการแก้ไขในเครื่อง ใช้ `git fetch origin` เพื่อดูการเปลี่ยนแปลงเมื่ออนุญาตให้ติดต่อ remote แล้วใช้ `git pull --ff-only` เฉพาะเมื่อ working tree สะอาดและตั้งใจอัปเดต หากประวัติแยกกัน ให้หยุดตรวจแทน force/reset

ตรวจ author name/email บน PC; ตั้งค่าเฉพาะ repository ด้วยข้อมูลที่ผู้ใช้เลือก ไม่คัดลอก `.git/config` หรือ credential helper ของ Mac:

```powershell
git config --get user.name
git config --get user.email
```

## 3. ตรวจ Python โดยไม่ดาวน์โหลด

```powershell
uv python list --only-installed --offline
uv python find 3.12.15 --no-python-downloads --offline
```

หากไม่พบ 3.12.15 ให้หยุดก่อนสร้าง environment การที่ Mac มี Python แล้วไม่ได้แปลว่า PC มีด้วย เมื่อได้รับอนุญาตให้ติดตั้ง Python บน PC จึงใช้ `uv python install 3.12.15` โดยตรวจแหล่งที่มา/เวอร์ชัน uv และสถาปัตยกรรมก่อน ไม่เปลี่ยนไปใช้ Python รุ่นอื่นเงียบ ๆ หากรุ่นที่ pin ไม่มีใน provider ของเครื่องนั้น ให้แจ้งก่อนเลือกวิธีติดตั้งหรือแก้ baseline

`.python-version` เป็น version request ไม่ใช่ตัว Python และไม่ได้บังคับ `python` ของระบบ ต้องเรียก interpreter ของโปรเจกต์โดยตรงหลังสร้าง environment

## 4. สร้าง environment ใหม่บน PC เมื่ออนุญาต setup แล้ว

ห้ามคัดลอก `.venv` จาก Mac มาใช้ และไม่ลบ environment ที่มีอยู่:

```powershell
if (Test-Path .venv) { throw '.venv มีอยู่แล้ว ให้ตรวจรุ่นและที่มาก่อน ห้ามสร้างทับ' }
uv venv --python 3.12.15 --no-python-downloads --offline .venv
```

ใช้ path ตรงเพื่อไม่ต้องเปลี่ยน PowerShell execution policy หรือ activate:

```powershell
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -B -c "import sys,sqlite3; print(sys.executable); print(sys.version); print(sqlite3.sqlite_version); print(hasattr(sqlite3.Connection,'backup'))"
```

ตรวจว่ารุ่นเป็น 3.12.15, executable อยู่ใน workspace .venv และ sqlite3/backup API ใช้ได้ ไม่มีการสร้าง production database จากคำสั่งตรวจนี้ Windows อาจใช้ SQLite build ต่างจาก Mac ต้องบันทึกเวอร์ชันจริง

บน Mac ภายหลังใช้แนวทางเดียวกันแต่ executable คือ `.venv/bin/python` และ `.venv` สร้างจาก Python ของ Mac เอง ห้ามใช้ `--clear` หรือแทนที่ environment เดิมโดยอัตโนมัติ

## 5. Blender และเครื่องมือผลิตสื่อ

ยังไม่ต้องติดตั้งเพื่อทำ foundation โปรไฟล์ Blender 5.2.4 LTS Apple Silicon ที่เสนอไว้ใช้กับ Mac เท่านั้น สำหรับ PC ต้องยืนยัน Windows version, CPU architecture, GPU รุ่น/VRAM, driver, RAM และพื้นที่ว่างก่อนเลือก Windows build และทดสอบ Eevee ไม่เลือก binary macOS หรืออ้างว่าทำ 4K ได้จากข้อมูล RAM เพียงอย่างเดียว

เพื่อผลิตซ้ำข้ามเครื่อง ให้เริ่มจาก exact Blender version เดียวกันหาก source compatibility อนุญาต แต่ไม่รับรอง pixel-identical output ข้าม GPU/OS โดยไม่ทดสอบ บันทึก Blender build, engine, GPU/driver และ seed; cache ที่สร้างจากอีก toolchain ต้องตรวจ compatibility ก่อน reuse

FFmpeg/FFprobe และ Git LFS ยังเป็นขั้นภายหลังตามแผน ไม่ต้องติดตั้งโดยปริยาย ไฟล์ Tunnel .blend/texture inspection ยังคงเลื่อนไปก่อน Phase 3

## 6. อะไรส่งผ่าน Git และอะไรต้องสำรองแยก

| ส่งผ่าน Git | ส่งผ่าน backup/สำเนาที่ได้รับอนุญาต |
| --- | --- |
| Docs, AGENTS, .python-version, portable config/catalog/prompt/skills/source/tests เมื่อมี | projects/, runtime SQLite/history, platform records, source .blend, textures, masters/assets ที่ยังไม่ได้ทำ LFS |

`.gitignore` ปัจจุบันไม่รวม production projects/runtime และกัน Blender binaries ไว้ ดังนั้น clone อย่างเดียวจะไม่ได้ production library/history ทั้งหมด ตอนนี้ยังไม่มี production assets ที่ต้องย้าย

เมื่อมีงานจริง: หยุด worker/การเขียนข้อมูลก่อน ทำ consistent SQLite snapshot พร้อม manifest/checksum ของ project dependencies/artifacts ตาม [backup plan](roadmap.md) แล้ว restore เป็น workspace บน PC โดยรักษา relative paths ตรวจ hash/DB integrity ก่อน resume ไม่คัดลอก live DB เพียงไฟล์หลักขณะมี WAL และไม่ใช้ database ที่ sync พร้อมกันสองเครื่อง

ไม่คัดลอก .venv, caches ของ package manager, OS files หรือ credentials ให้สร้าง local settings/secret configuration บน PC ใหม่ เก็บ executable paths ใน ignored config/local.* เมื่อถึงขั้น configuration; ยังไม่สร้าง dummy local config ตอนนี้

## 7. เกณฑ์พร้อมส่งต่อไป Phase 1.2

- Confirm destination OS/architecture/specs and actual workspace root.
- Both machines have the intended repository commit and clean tracked content.
- PC's exact Python 3.12.15 and local environment pass the checks above after authorized setup.
- Machine-local paths/secrets are untracked; no production binaries staged unintentionally.
- Phase 1.2 path/file guards are implemented under authorization; run tests on this destination before claiming support; environment-helper and Phase 1.2 workspace tests exist; production acceptance tests are not complete.

References: [uv Python management](https://docs.astral.sh/uv/guides/install-python/), [uv environments](https://docs.astral.sh/uv/pip/environments/). Commands/options checked against installed uv 0.13.5 help on Mac; Windows execution is untested.
