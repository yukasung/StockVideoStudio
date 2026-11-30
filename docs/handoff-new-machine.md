# โน้ตส่งต่องาน StockVideoStudio ไปเครื่องใหม่

บันทึกวันที่ **2026-11-29 (Asia/Bangkok)** ตามคำขอผู้ใช้ เพื่อเริ่มงานต่อจากเครื่องใหม่โดยไม่ต้องอาศัยความจำของแชตเดิม

## อ่านก่อนเริ่ม

1. [AGENTS.md](../AGENTS.md) — ขอบเขตและการป้องกันไฟล์
2. [README.md](../README.md) — ภาพรวมและเอกสาร
3. [.agents/skills/stock-video-studio/SKILL.md](../.agents/skills/stock-video-studio/SKILL.md) — ทางเข้าหลัก
4. [Blender MCP](blender-mcp.md) — ข้อกำหนดการเชื่อมต่อที่ยังรอพัฒนา
5. [Phase 6–8 readiness](phase-6-8-readiness.md) และ [Manual Upload](phase-8-adobe-upload.md)
6. [EL4CTEO Skills](blender-skills-integration.md) และ [arjun988 Skills](arjun988-blender-skills-integration.md)

เอกสาร setup/readiness บางฉบับเป็นบันทึกย้อนหลังและอาจกล่าวว่า Phase ถัดไปยังไม่เริ่ม ให้ใช้ข้อกำหนดล่าสุดในโน้ตนี้ร่วมกับ AGENTS.md และส่วนอัปเดตท้ายเอกสาร ห้ามตีความข้อความประวัติว่าอนุญาตให้เรียก Blender CLI แทน MCP

## สถานะที่ส่งต่อ

- Repository: https://github.com/yukasung/StockVideoStudio.git — branch `main`
- Baseline ก่อนเพิ่มโน้ตนี้: `d442a48a976fe23cae394d4c19d2a03bec450579` — Skills ทั้งสองแหล่งพร้อม License/provenance ถูก push แล้ว
- โค้ดระบบ Phase 1–8 มีแล้วในขอบเขต services/fixtures; **ยังไม่ผ่าน exit criteria งาน production จริงครบทุก Phase**
- MCP Steps 1–4 พัฒนาแล้ว: offline contracts/fake, read-only SDK capture และ typed Scene/still service integration พร้อม still-before-motion gate. Project-local typed bridge มี source/offline tests แล้ว แต่ยังไม่ติดตั้ง/ตั้งค่า/เปิดใน Blender. Application read-only handshake ผ่านแล้ว แต่ server ปัจจุบันไม่มี typed tools และห้ามใช้ broad execute-code แทน จึงยังไม่มี live mutation/render หรือ production acceptance
- โค้ด BlenderRunner/CLI เดิมยังอยู่เป็น implementation ย้อนหลัง ห้ามเรียกใช้งานจริงหรือใช้เป็น fallback
- Preview package/validation/review มีแล้ว แต่การผลิต Preview จริงยังเป็น handoff; ต้องกำหนดเส้นทางผ่าน MCP และเชื่อมกับ guards เดิม
- ยังไม่มี Concept/Reference งานจริงที่อนุมัติ, Tunnel source/master ที่ตรวจรับ หรือวิดีโอ production
- ตรวจ workspace ตอนส่งต่อ: ไม่มี `assets/`, `templates/`, `projects/` และไม่มี `runtime/studio.sqlite3`
- ไม่มี approved Master Keyword pack; มี seed สถานะ draft และข้อมูลต้นทาง Gemini ที่ยังไม่อนุมัติ
- `runtime/` มี fixtures/หลักฐานทดสอบและ cache ที่เก็บไว้ ไม่ใช่งาน production ที่ผ่านตรวจรับ ห้ามล้างทั้งโฟลเดอร์โดยพลการ

## ข้อกำหนดที่ต้องรักษา

- **Blender ผ่าน MCP เท่านั้น** โดยอยู่หลัง services/guards เดิม ไม่เรียก CLI/headless/UI automation เป็นทางเลือกเมื่อ MCP ไม่พร้อม
- **Manual Upload เท่านั้น** ระบบเตรียมวิดีโอ/metadata/CSV; ผู้ใช้อัปโหลดและ Submit ใน Adobe Contributor Portal เอง ไม่มี SFTP หรือการตั้งค่า credentials ของบัญชีในโปรเจกต์
- ตอนเริ่มต่อบนเครื่องใหม่ ให้ตรวจและเสนอแผนก่อน **ยังไม่ติดตั้ง packages/Blender/MCP/add-on, ไม่เชื่อมต่อหรือเปิด Blender, ไม่สร้าง Scene/render และไม่เริ่ม production** จนกว่าจะมีคำสั่งขอบเขตนั้น
- ไม่ลบ ย้าย เปลี่ยนชื่อ หรือเขียนทับ originals/masters/reference/videos; ทำงานบนสำเนาและชื่อใหม่ที่ยังไม่มีเท่านั้น
- ต้องมี Reference/แผนรวมที่ยืนยัน, Preview ที่อนุมัติ, งบเวลา/พื้นที่ที่ยืนยัน และ metadata ที่อนุมัติเป็นข้อความ/ลำดับจริง ตามขั้นตอนเดิม
- Python/service layer เป็นเจ้าของ filesystem, hashes, SQLite, jobs, approvals และ audit; Skills ไม่ claim งานหรืออนุมัติเอง
- MVP เริ่ม Eevee, หนึ่ง worker, ฉากเดียว, 16:9, ไม่ต้อง bake; Cycles/simulation/หลายช็อต/สัดส่วนเพิ่มยังต้องมีขอบเขตและหลักฐานแยก
- Loop ส่งออกเฟรม 1..N; N+1 ใช้ตรวจเท่านั้น ไม่ใส่เฟรมซ้ำท้ายคลิป

## Skills ที่มีแล้ว

รวม **131 Skills ในโปรเจกต์**:

- 9 core Skills: stock-video-studio, stock-video-director, stock-video-reference-designer, blender-director, stock-video-renderer, stock-video-validator, stock-video-converter, stock-video-metadata, stock-video-publisher
- 28 auxiliary Skills จาก EL4CTEO — pinned `ab601e27a247c18773924188eb580f81c561b249`
- 94 auxiliary Skills จาก arjun988 — pinned `904f095d8f36a6e72adaebb08d07f884a074743d`; ใช้ชื่อ `arjun988-…` เพื่อไม่ทับ core/ชุดเดิม
- `.agents/skills/arjun988-references/` เป็น shared documents ไม่ใช่ Skill เพิ่ม
- ทุกชุดมีขอบเขต MCP-only/Manual Upload และเก็บ MIT License/source/installed hashes ใน docs/vendor/
- Skills เป็นความรู้/แนวทาง ไม่ใช่หลักฐานว่า Blender/MCP พร้อมหรือทุกเทคนิคได้รับอนุญาต อย่าทำตาม upstream auto-execution/overwrite/install recipes โดยข้าม guards

## สิ่งที่ต้องเตรียมก่อนใช้งานจริง

- [ ] เครื่องปลายทาง: OS/architecture, CPU, GPU/VRAM, RAM, driver และพื้นที่ว่างจริง
- [ ] ตรวจ Python **3.12.15** ที่ติดตั้งอยู่แล้วตาม `.python-version`; ถ้าไม่มีให้รายงานก่อน ไม่ดาวน์โหลดหรือเปลี่ยนรุ่นอัตโนมัติ
- [ ] เลือก MCP server/add-on พร้อมรุ่นและ tool schemas ที่ตรวจสอบได้; ยังไม่มีตัวที่เลือกไว้
- [ ] ออกแบบ/พัฒนา MCP adapter ผ่าน services เดิม พร้อม fixtures สำหรับ session/scene identity, timeout, cancel, disconnect และ reconciliation
- [ ] ตรวจหา Blender, FFmpeg/FFprobe จากเครื่องใหม่แบบไม่เปิด Blender; อย่าใช้ผลเครื่องเก่าแทนผลเครื่องใหม่
- [ ] Tunnel `.blend` ต้นฉบับ พร้อม textures/HDRI/linked libraries/fonts, โครงสร้างเดิม, รุ่น Blender/add-ons ที่เคยใช้ถ้าทราบ และหลักฐานสิทธิ์
- [ ] Concept/Reference ของ Cybersecurity Tunnel ที่ผู้ใช้ยืนยัน พร้อม provenance/AI-use evidence
- [ ] Master Keywords แยก Category: Cybersecurity กับ Motion: Tunnel; ตรวจคำซ้ำ/คำพ้อง/ความหมายไทย/เงื่อนไข/ข้อห้าม/หลักฐาน ก่อนขออนุมัติเป็นเวอร์ชัน
- [ ] แผนพื้นที่และ production backup แยกจาก Git; กลยุทธ์ Git LFS สำหรับ reusable binaries ยังรออนุมัติ

## ลำดับตรวจรับหลังได้รับอนุญาตให้เริ่มขั้นที่เกี่ยวข้อง

1. ตรวจเครื่องใหม่แบบอ่านอย่างเดียว แล้วเสนอแผน setup/MCP ที่เข้ากับเครื่องจริง
2. เลือกและยืนยันสัญญา MCP adapter; พัฒนา/ทดสอบ fixtures โดยไม่ต้องเปิด Blender ก่อน
3. เมื่อตกลง setup แล้ว จึงเตรียมเครื่องมือและตรวจการเชื่อมต่อ MCP แบบไม่แก้ Scene; ยืนยันเวอร์ชัน/active session/file path
4. นำเข้า Tunnel เป็นสำเนา ตรวจ dependencies/สิทธิ์/ความเข้ากันได้ และอนุมัติ immutable master กับ Concept/Reference/แผนรวม
5. สร้าง Scene/Preview จริงผ่าน MCP; calibrate เกณฑ์จากงานจริงและตัวอย่างเสีย ให้ผู้ใช้ตรวจทั้งคลิป/ภาพขนาดจริง/Loop อย่างน้อย 3 รอบ
6. ทำ sample benchmark ยืนยันงบก่อน render เต็ม; ตรวจ native 4K/HD และทดลองหยุด–resume/เฟรมเสีย/encode ใหม่โดยรักษาต้นฉบับ
7. ตรวจและอนุมัติ English Title/Description/Keywords จากวิดีโอจริง พร้อม metadata.md กลาง; ทดลอง backup/restore งานจริง
8. ให้ Object Reveal และ procedural probe ผ่านระดับ Preview เพื่อพิสูจน์การขยายโครงสร้าง แล้วตรวจรับ MVP จริง
9. ตรวจ Adobe policy/สิทธิ์/AI disclosure ปัจจุบัน เตรียม local video/CSV; ผู้ใช้อัปโหลด/Submit เอง บันทึกผลเมื่อผู้ใช้แจ้งเท่านั้น
10. เพิ่ม Template อีกเก้าประเภทและ batch จริงทีละส่วนหลัง MVP ผ่าน; provider API/ComfyUI และ legacy migration ยังไม่ได้กำหนดใช้งาน

## สิ่งที่ย้ายผ่าน Git และสิ่งที่ต้องแยก

Git clone ได้ source/tests/docs/catalog drafts/131 project Skills พร้อม licenses และ provenance. ไฟล์ ignored **ไม่ได้ตามไปด้วย** เช่น production projects, runtime DB/WAL/logs, source intake, `.blend`/textures/binaries ที่ยังไม่ track, local config และ secrets

ณตอนส่งต่อไม่มี production roots/DB ให้ restore ตามที่ตรวจพบ จึงไม่ต้องสร้าง placeholder หรือคัดลอก fixtures ทั้งหมดเพื่อให้ดูเหมือน production พร้อม หากภายหลังพบงานจริงในตำแหน่งอื่น ให้ตรวจเฉพาะพาธที่ผู้ใช้ระบุและทำแผน copy/backup แยก ไม่ย้าย/ลบทิ้งเอง

ห้ามคัดลอก `.venv`, Python/Blender executable หรือ machine-specific config จาก Mac ไปใช้บน Windows/Linux. ไม่คัดลอก `.git/config`, credential helpers, token หรือ global/plugin config ระหว่างเครื่องผ่าน repository. ติดตั้ง/ตั้งค่าเมื่อได้รับอนุญาตเท่านั้น

## เริ่มบนเครื่องใหม่

Clone ลงโฟลเดอร์ว่างที่ผู้ใช้เลือก หรือถ้ามี checkout อยู่แล้วให้ตรวจ working tree/remote ก่อน ห้าม clone ทับ, reset, force-push หรือ pull ทับการแก้ไขในเครื่อง ตรวจด้วย:

```text
git rev-parse --show-toplevel
git status --short --branch
git remote -v
git log -3 --oneline
```

เมื่อพบ interpreter **3.12.15 ที่มีอยู่แล้วจริง** จึงเรียกพาธตรงของ interpreter นั้นเพื่ออ่านรายงาน (ไม่ใช้ Python launcher/uv command ที่อาจดาวน์โหลด interpreter โดยปริยาย):

```text
<existing-python-3.12.15> -B scripts/studio.py doctor
<existing-python-3.12.15> -B scripts/studio.py upload readiness
```

doctor ตรวจ path/configuration เท่านั้น ไม่ใช่การทดสอบ GPU/Blender/MCP. upload readiness ต้องรายงาน manual-only. หาก interpreter/เครื่องมือไม่พร้อม ให้รายงานรายการขาดและรอขอบเขต setup ไม่ติดตั้งเอง. ไม่รัน init/migrate/restore/production เพื่อเช็กว่าเครื่องพร้อมโดยพลการ

ผลเก่าบนเครื่องต้นทางเป็นเพียง snapshot: MacBook Pro Apple M1, RAM 8 GB, Python 3.12.15; ไม่พบ Blender/FFmpeg/FFprobe ในตำแหน่งที่ตรวจ. ความเร็ว/พื้นที่/compatibility ของเครื่องใหม่ต้องตรวจใหม่ ไม่ยกคำแนะนำรุ่น Blender ในเอกสารเก่าเป็นการรับรองรุ่นปลายทาง

## ข้อความสำหรับเริ่มแชตใหม่

> อ่าน AGENTS.md, README.md และ docs/handoff-new-machine.md ใน StockVideoStudio แล้วทบทวนสถานะล่าสุด ช่วยตรวจเครื่องใหม่นี้แบบอ่านอย่างเดียว และเสนอการเลือก Blender MCP กับสัญญา adapter ก่อน โดยคง MCP-only และ Manual Upload ยังไม่ติดตั้ง packages/Blender/MCP/add-on ไม่เชื่อมต่อหรือเปิด Blender ไม่เริ่ม Scene/render และไม่แก้ไฟล์ต้นฉบับ

## อัปเดตล่าสุด: งานเป็นชุดจาก Template (2026-11-29)

อ่าน [แผน Template batch และคิวต่อเนื่อง](batch-template-production.md) เพิ่มก่อนเริ่มงาน ผู้ใช้ต้องการเลือกรูปหลายรูป (เช่น 10 รูป) แล้วสร้างสำเนา Blender จาก Template ทีละงานให้ครบเป็นช่วง: สร้างฉาก/ภาพนิ่ง → ผู้ใช้ตรวจภาพนิ่ง → ทำ animation/วิดีโอ Preview → ผู้ใช้ตรวจไฟล์และอนุมัติรายการ render → render 4K ต่อเนื่องตามรายการและงบที่ยืนยัน เปิดเครื่องทิ้งไว้ได้เมื่อ persistent runner/MCP ผ่านตรวจรับแล้วเท่านั้น

- MCP adapter และ persistent runner สำหรับกระบวนการนี้ยังรอพัฒนา/ตรวจรับ; `batch run-one` ไม่ใช่หลักฐาน unattended readiness
- รักษา gate ตรวจวิดีโอสุดท้าย; HD สร้างจากวิดีโอ 4K ที่ตรวจผ่านเท่านั้น ห้าม render HD ใหม่ และไม่ใช้ frame cache แทนต้นทางวิดีโอ 4K
- ผู้ใช้ตรวจ Title/Description/Keywords ทีละ animation; HD/4K เนื้อหาเดียวกันตรวจร่วมกัน หลังอนุมัติจึงสร้างสำเนาส่งออกตาม Title พร้อม mapping metadata/CSV ไม่เปลี่ยนชื่อหรือเขียนทับต้นฉบับ
- การแก้ `.blend` เองทำให้ต้องตรวจ hash/ผลกระทบและยืนยันเฉพาะส่วนที่เปลี่ยน; เก็บงานเสีย/บางส่วนและ resume อย่างปลอดภัย
- B01–B10 เป็นรายการตรวจรับที่ยังไม่ได้รัน คง Manual Upload ไม่ติดตั้ง ไม่เปิด Blender ไม่เชื่อม MCP และไม่เริ่ม production ด้วยคำขออัปเดตเอกสารนี้

## ผลตรวจตัวเลือก MCP (ยังไม่ติดตั้ง/เชื่อมต่อ)

อ่าน [รายงานเปรียบเทียบ server และแผน adapter/tests](blender-mcp-evaluation.md) ตัวเลือกที่เสนอสำหรับพัฒนาแบบมีเงื่อนไขคือ djeada/blender-mcp-server commit bdab41ed9571e23a83771fcd1dd674039ec9e51c ยังไม่เลือกใช้จริง จุดค้างสำคัญคือ native render แบบ synchronous/cancel, compositing ที่ถูกปิดใน restricted policy, save ที่อาจเขียนทับ active path และ compatibility บนเครื่องจริง ขั้นถัดไปที่เสนอคือ contracts/fixtures และ read-only adapter ด้วย fake transport เท่านั้นหลังได้รับคำสั่งพัฒนา M01–M14 ยังไม่รันทดสอบ ไม่มีการติดตั้ง เปิด Blender หรือเชื่อม MCP

## MCP ขั้นแรกที่พัฒนาแล้ว

[Contracts, read-only SDK capture และ typed Step 4](blender-mcp-contracts.md) พัฒนาแล้ว: Step 1 ผ่าน 19 tests, Step 2 ผ่าน 11, Step 3 ผ่าน 4 และ Step 4 เพิ่ม 8 tests สำหรับ typed Scene/save/still, SceneExecutor guards, uncertainty และ still-before-motion approval. MCP SDK 2.3.0 ถูก hash-lock เฉพาะ `.venv`; read-only application handshake กับ Blender 5.3.0/protocol 17 ผ่านแล้ว. Project-local `stock-video-studio-blender-bridge` source/offline protocol tests มีแล้วตาม [blender-bridge-runtime.md](blender-bridge-runtime.md) แต่ extension ยังไม่ติดตั้ง/ตั้งค่า/เริ่มทำงาน; `blender mcp-scene-readiness` จึง blocked/production_ready=false และห้ามใช้ execute_code แทน. ยังไม่มี live mutation/render หรือ production DB. คง MCP-only, HD จาก 4K, ตรวจ metadata ทีละงาน และ Manual Upload

## อัปเดตการส่งไฟล์: ไม่ใช้ CSV

ผู้ใช้อัปโหลดผ่านหน้าเว็บทีละไฟล์และกรอก metadata เอง ให้ stock-video-publisher เตรียมวิดีโอกับ Title/Description/Keywords ภาษาอังกฤษที่อนุมัติแล้วใน metadata.md พร้อมชื่อไฟล์/hash และ Keywords คั่นด้วย comma สำหรับคัดลอก ไม่สร้าง CSV หรือเรียก upload csv การอ้างถึง CSV ในบันทึกเก่าเป็นประวัติ โค้ด/tests เดิมยังเก็บไว้ ไม่ได้แก้หรือลบในงานนี้ คงการตรวจทีละ animation, MCP-only และ Manual Upload

## Skills ที่จัด routing แล้ว

อ่าน [Skill routing](skill-routing.md) และ [รายการครบ 131 ตัว](skill-routing.json): core 9, primary technical 17, secondary 18, conditional style 43, reference-only 4, reserve 40 ไม่มีการลบ/ย้าย/เปลี่ยนชื่อ Skills ใช้ stock-video-studio เป็นทางเข้าเดียว เลือกตัวหลักต่อเทคนิคและอ่านตัวเสริมเมื่อมีช่องว่างเฉพาะ ห้ามใช้ vendor director หรือ pipeline automation เป็นผู้ควบคุมคิว คง MCP-only และผู้ใช้อัปโหลดผ่านเว็บทีละไฟล์ ไม่สร้าง CSV ยังไม่ติดตั้ง/เชื่อมต่อ/เปิด Blender

## ไฟล์ Blender เก่าและสถานะรอจัดหมวด (แผนใหม่)

อ่าน [Legacy Blender intake](legacy-blender-intake.md) เมื่อผู้ใช้ระบุโฟลเดอร์งานเก่า ยังไม่มีพาธไฟล์จริงให้สำรวจในคำขออัปเดตเอกสารนี้ ไม่ได้อ่าน/คัดลอก/เปิดไฟล์ Blender ใด ๆ ขั้นรับเข้าจะเก็บ awaiting_category และ confirmed_category_id=null ก่อนสร้าง Project โดยไม่เพิ่มหมวดสมมติหรือข้าม validation แยก Category, Motion, Style และ Technique ให้ระบบเสนอหมวดพร้อมเหตุผลจากหลักฐานฉาก/Preview แล้วผู้ใช้ยืนยันทีละงานได้

รักษาต้นฉบับ คัดลอกเฉพาะขอบเขตที่อนุญาต ตรวจด้วย MCP บนสำเนาเท่านั้น ไม่เดาประวัติ Reference/สิทธิ์ และไม่ถือว่าการอนุมัติหมวดเป็นการอนุมัติ render หรือ Template ใหม่ แผน L01–L10 ยังไม่ implement/ทดสอบ ข้อมูลที่ขาดให้รอตรวจได้ คง HD จาก 4K, ตรวจ metadata ทีละงาน และ Manual Upload ผ่านเว็บไม่ใช้ CSV

## วิดีโอที่ render เสร็จแล้ว (แผนรับเข้าเพิ่ม)

อ่าน [Existing rendered video intake](existing-render-intake.md) สำหรับไฟล์วิดีโอที่มีอยู่แล้ว เริ่มสถานะรอตรวจวิดีโอ แยกจากรอจัดหมวด ตรวจ properties/decode ทั้งไฟล์และให้ผู้ใช้ตรวจคลิปจริง ไม่เปิด `.blend` หรือ render ใหม่โดยอัตโนมัติ ไฟล์ 4K ที่ตรวจผ่านและอนุมัติแล้วจึงเป็นต้นทางสร้าง HD; HD เดิมที่พิสูจน์ lineage ไม่ได้ให้เก็บไว้และเสนอแปลงสำเนาใหม่ ส่วน HD-only ไม่ upscale แล้วอ้าง native 4K

Category และ Title/Description/Keywords ตรวจยืนยันทีละ animation ใช้ภาพ/วิดีโอจริงและหลักฐาน ไม่เดาประวัติ scene/Reference/สิทธิ์จากชื่อไฟล์ เก็บต้นฉบับและสำเนาส่งออกตาม Title พร้อม metadata.md สำหรับกรอกเว็บ ไม่สร้าง CSV V01–V12 ยังเป็นแผน ไม่ได้ implement/ทดสอบ คำขอนี้ไม่ได้อนุญาตตรวจ/คัดลอก/แปลงไฟล์จริง ติดตั้ง เชื่อม MCP หรือเปิด Blender

## 16:9 และ 9:16 ในโปรเจกต์เดียว (อัปเดต 2026-11-30)

อ่าน [Dual-aspect presentations](dual-aspect-presentations.md) แผนขยายให้หนึ่ง animation มีฉาก/การเคลื่อนไหวร่วม แต่แยกกล้อง ภาพนิ่ง/วิดีโอ Preview และการอนุมัติตามสัดส่วน เลือก render แนวนอน/แนวตั้งแยกได้เมื่อผ่าน gate และงบแล้ว สร้าง HD จากวิดีโอ 4K ของสัดส่วนนั้นเท่านั้น ไม่ render HD ใหม่หรือใช้ 4K อีกสัดส่วนแทน

โมเดล Presentation รู้จัก 9:16 แล้ว แต่ config/Scene/Preview/Delivery ปัจจุบันยังจำกัด 16:9 ต้องพัฒนาและตรวจรับ A01–A12 ก่อนใช้จริง คำขอนี้ปรับเฉพาะแผน ไม่เปลี่ยน defaults/guards ไม่ติดตั้ง เชื่อมต่อ หรือเปิด Blender ข้อมูล 16:9-only ในเอกสารเก่าเป็นสถานะ implementation ไม่ใช่ขอบเขตแผนใหม่ เก็บ exports ร่วมกันโดยชื่อแยก aspect/resolution ตรวจ metadata ทีละ animation โดยแยกข้อความเฉพาะสัดส่วนเมื่อจำเป็น คง MCP-only และ Manual Upload ไม่ใช้ CSV; 1:1/หลายช็อตยังรอ

## ล่าสุด: แยกไฟล์แนวนอน 4K / แนวตั้ง Full HD (2026-11-30)

[แผนที่แก้ล่าสุด](dual-aspect-presentations.md) ใช้โปรเจกต์เดียวและรอบต้นทางร่วม แต่บันทึกไฟล์พร้อม render แยก เช่น scene-r003-16x9-4k.blend (3840×2160/100%) กับ scene-r003-9x16-fhd.blend (1080×1920/100%) ใช้กล้อง/Preview/การอนุมัติ/hash ของแต่ละไฟล์ ห้ามแก้ไฟล์หนึ่งแล้วถือว่าอีกไฟล์แก้ตามเอง

แนวนอนยังต้องสร้าง HD 1920×1080 จากวิดีโอ 4K ที่ตรวจผ่าน ส่วนแนวตั้ง render Full HD โดยตรง ไม่ต้องมีต้นทาง 4K หรือ job แปลง ข้อนี้แทนกฎ HD-from-4K แบบครอบจักรวาลและแผน portrait 4K เดิม ผลส่งครบหนึ่ง animation จึงเป็นแนวนอน 4K + แนวนอน HD + แนวตั้ง FHD ตรวจ saved camera/resolution/percentage ให้ตรงแผนก่อน render ตรวจ metadata ทีละงาน คง MCP-only และ Manual Upload ไม่ใช้ CSV A01–A12 ยังเป็นแผน ไม่ได้แก้โค้ด/config ติดตั้ง เชื่อมต่อ หรือเปิด Blender

## เลือกสัดส่วนและการหมุนโดยลูกค้าที่ซื้อ stock

จุดตรวจที่ตกลง: (1) ดูวิดีโอ Preview ทั้งคลิปและมุมหมุนก่อนอนุมัติรายการ render เพื่อเลือกว่าจำเป็นต้องทำแนวตั้งหรือไม่ (2) ตรวจซ้ำกับวิดีโอแนวนอน 4K และ HD ที่ส่งจริงก่อนอนุมัติ metadata/เตรียมส่ง ผล Preview ไม่แทนผลตรวจไฟล์สุดท้าย หากไม่ผ่านให้หยุดข้ออ้าง/การเตรียมส่งที่เกี่ยวข้องและเสนอทางเลือกให้ยืนยัน ไม่ render แนวตั้งเอง งานที่มีวิดีโอแล้วตรวจระหว่างรับเข้าและตรวจ HD ภายหลังได้ ไม่ต้อง render ใหม่ ภาพนิ่งใช้คัดกรองได้แต่ไม่ยืนยันทั้ง animation

[แผนที่แก้ความหมายแล้ว](dual-aspect-presentations.md#per-job-aspect-selection-and-portrait-suitability): “หมุนเอง” หมายถึงลูกค้าที่ซื้อวิดีโอแนวนอนจาก stock หมุน 90°/270° เพื่อใช้แนวตั้ง ไม่ใช่ผู้ผลิตหมุนแล้วส่งกลับมารับเข้า Codex ต้องเสนอผลตรวจทั้ง animation ในทิศที่ใช้ได้ พร้อมข้อจำกัดเรื่องตัวอักษร/วัตถุ/แรงโน้มถ่วง/การเคลื่อนไหว/Loop ให้ผู้ใช้ยืนยันก่อนตัดสินว่าไม่ต้องผลิตแนวตั้ง

เมื่อยืนยัน buyer_rotation_sufficient ให้ส่งเฉพาะแนวนอน 4K และ HD ที่แปลงจาก 4K ไม่สร้างไฟล์ Blender/render/สินค้าแนวตั้ง ไม่รอไฟล์หรือพฤติกรรมลูกค้าเป็นเกณฑ์จบงาน ห้าม metadata อ้างว่ามีไฟล์แนวตั้งส่งให้ หากยังไม่ทราบ/หมุนแล้วไม่เหมาะให้เสนอทางเลือกและรอการเลือกขอบเขต เปลี่ยน scene/video ต้องตรวจผลกระทบต่อผลประเมินนี้ใหม่ คง MCP-only และ Manual Upload ไม่ใช้ CSV ไม่ได้ติดตั้ง เปิด Blender หรือหมุน/แปลงวิดีโอจริง

## ล่าสุด: สร้างแนวนอนครบชุดก่อนค่อยตรวจแนวตั้งทีละงาน

ตัวอย่างเลือกรูป 10 รูป ให้สร้างไฟล์ Blender แนวนอนและภาพนิ่ง Preview ครบชุดก่อน จากนั้นผู้ใช้ตรวจภาพนิ่งแล้วจึงทำ animation/วิดีโอ Preview ของงานที่ผ่านให้ครบช่วงงาน หลังจากนั้นค่อยกลับมาไล่ทีละไฟล์ว่าแนวนอนอย่างเดียว ลูกค้าหมุนใช้ได้ ต้องทำแนวตั้ง FHD แยก หรือรอแก้ ยังไม่ต้องตัดสินแนวตั้งก่อนสร้างชุดแนวนอน และไม่สร้างแนวตั้งเพิ่มเอง

งานที่เลือกทำแนวตั้งจึงสร้างอีกไฟล์พร้อม Preview/การอนุมัติแยก เมื่อทุกงานที่เลือกพร้อมแล้วผู้ใช้ยืนยันรายการไฟล์/งบก่อน render ต่อเนื่อง ต้องรายงานจำนวนขาด/งานเสียจริง ไม่อ้างว่าครบสิบหากยังไม่ครบ ตรวจการหมุนจาก motion Preview และตรวจซ้ำ final 4K/HD ก่อน metadata ตามเดิม B11–B13/A16 เป็นแผน ไม่มีการติดตั้ง เชื่อม MCP เปิด Blender หรือเปลี่ยน runtime ในคำขอนี้ คง Manual Upload ไม่ใช้ CSV
