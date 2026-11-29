# ผลสัมภาษณ์และข้อกำหนดที่ยืนยันแล้ว

วันที่ 2026-11-29 (Asia/Bangkok) — อัปเดตเอกสารเท่านั้น ยังไม่อนุมัติให้เขียนโค้ด ติดตั้ง dependency สร้างสื่อ หรือย้ายไฟล์ต้นทาง

เอกสารนี้สรุปคำตอบที่ยืนยันในแชต รวมการแก้คำตอบข้อ 1 จาก A เป็น C ใช้ร่วมกับ [architecture](architecture.md), [data model](data-model.md), [workflow](workflow.md), [metadata](metadata.md) และ [แผน Phase 1](phase-1.md) ข้อกำหนดที่อัปเดตในเอกสารเหล่านี้แทนรายละเอียด Phase 0 เดิมที่ขัดกัน

## การสร้าง animation และโครงสร้าง (ข้อ 1–26)

| ข้อ | ข้อตกลง |
| --- | --- |
| 1–2 | รองรับ Template และสร้างฉากใหม่ ระบบเสนอวิธีพร้อมเหตุผลให้ผู้ใช้ยืนยันก่อนสร้างฉาก |
| 3 | Eevee ก่อน เตรียม compatibility สำหรับ Cycles ภายหลัง ไม่ถือว่าทุก asset ใช้ได้ทั้งสอง engine |
| 4 | Loop และคลิปเริ่ม–จบในฉากเดียว เตรียม shot identity สำหรับหลายช็อตภายหลัง |
| 5 | เริ่มงานไม่ต้อง bake simulation เตรียม bake/cache contracts โดยยังไม่สร้างระบบ simulation |
| 6 | คลังส่วนประกอบกลางมีเวอร์ชัน คัดลอกเข้าโปรเจกต์และบันทึกต้นทาง ไม่อ้างอิง library แบบที่อัปเดตแล้วเปลี่ยนงานเก่าเอง |
| 7 | หนึ่ง animation ต่อหนึ่งโปรเจกต์ เชื่อมด้วย collection และ source project; HD/4K อยู่โปรเจกต์เดียว |
| 8 | หลายสัดส่วนในโปรเจกต์เดียว แยกกล้อง Preview และ approval เริ่ม MVP 16:9; 9:16 และ 1:1 ภายหลัง |
| 9 | เก็บเป็นรอบงานที่ตรวจรับได้ ผูก scene ค่าตั้งต้น Preview และ approval; ไม่ทับไฟล์ระหว่างทำ |
| 10 | แนวคิดใหม่มี Reference ที่ผู้ใช้ยืนยัน; variant ใช้สำเนา Reference ต้นทางพร้อมรายการเปลี่ยนแปลงและการยืนยันใหม่ได้; เปลี่ยนองค์ประกอบหลักต้องสร้าง Reference ใหม่ |
| 11 | Category/subcategory, visual style, technique และ motion แยกมิติ ใช้ Template ข้าม category ได้เมื่อ compatible |
| 12 | ใช้ส่วนประกอบเดิมก่อน สคริปต์เฉพาะงานต้องอธิบายและให้ผู้ใช้ยืนยันก่อนเขียน ตรวจและทดลองกับสำเนาฉากใน workspace |
| 13 | เสนอส่วนประกอบเข้าคลังให้ผู้ใช้อนุมัติ พร้อม parameters, compatibility, provenance, tests และ version |
| 14 | มีงบตั้งต้น ทดลอง render ตัวอย่างเพื่อประเมินเวลาและพื้นที่ ผู้ใช้ยืนยันก่อน full render; ถ้าเกินงบเสนอทางเลือกก่อน |
| 15–16 | เกณฑ์พื้นฐานร่วมและเกณฑ์ตาม clip/technique/aspect รวมในแผน; technical failures ต้องแก้ ส่วนภาพที่ตั้งใจให้ยกเว้นเฉพาะงานพร้อมเหตุผลและ approval |
| 17 | projects/<YYYYMM>/<project-id>-<name>/; category/style/collection อยู่ในข้อมูล เปลี่ยนหมวดไม่ย้ายไฟล์ |
| 18 | แยกโฟลเดอร์ตามหน้าที่ exports เก็บ HD/4K ร่วมกัน ไม่แยกโฟลเดอร์ตามความละเอียด |
| 19 | เครื่องเดียว ทำต่อระดับเฟรม ตรวจ scene/settings/toolchain และ checksum ก่อน reuse; เฟรมเสีย render ไปไฟล์ใหม่; encode ใหม่จากเฟรมที่ตรวจแล้ว |
| 20 | ติดตาม dependencies ระดับส่วนร่วมและส่วนเฉพาะ: animation ร่วมกระทบทุก presentation; กล้อง 9:16 กระทบเฉพาะแนวตั้ง; metadata ไม่บังคับ render ใหม่ |
| 21 | Metadata กลางพร้อม overrides ตาม aspect/platform; HD/4K ใช้ข้อความร่วมเมื่อภาพเหมือนกัน แต่ technical properties แยก; metadata.md แสดงภาพรวม |
| 22 | styles มีเวอร์ชัน รวม config, ตัวอย่าง, dependencies, compatibility และเกณฑ์ตรวจ; เทคนิค/สคริปต์ใหม่ต้องอนุมัติ |
| 23 | เสนออัปเดต library เป็นรายโปรเจกต์ ผู้ใช้ยืนยันแล้วสร้าง revision ใหม่ เก็บรอบเก่า ตรวจใหม่เฉพาะผลกระทบ |
| 24 | คง 9 Skills หลัก เพิ่มผู้เชี่ยวชาญเมื่อ workflow ต่างชัดเจน; style ปกติเป็นข้อมูล; studio เป็นทางเข้าหลัก |
| 25 | อนุมัติแผนรวมก่อนสร้างฉาก เปลี่ยนสาระสำคัญยืนยันเฉพาะส่วนที่เปลี่ยน; ยังมี Preview และ budget approval ก่อน full render |
| 26 | Tunnel Loop ครบกระบวนการ; Object Reveal และฉาก procedural สร้างใหม่ทดสอบถึง Preview หลัง Phase 1 |

## Metadata (ข้อ 27–49)

| ข้อ | ข้อตกลง |
| --- | --- |
| 27 | เริ่ม metadata กลาง ยังไม่เลือกแพลตฟอร์มหลัก; กฎ Adobe ที่ยืนยันภายหลังเป็น profile เฉพาะ ไม่เท่ากับเลือก Adobe เป็นปลายทาง MVP |
| 28–29 | Title ภาษาอังกฤษสองแนว: เชิงภาพ/เชิงแนวคิด พร้อมเหตุผลไทยให้เลือก; Description บรรยายภาพและ motion เสริมแนวคิดที่ภาพรองรับ; technical properties แยก |
| 30–33 | Keywords จากภาพและแนวคิดที่รองรับ มีหลัก/เสริม ใช้คำเดี่ยวและวลีที่มีความหมาย ลดคำซ้ำ; จัดอันดับตามจุดเด่นพร้อมเหตุผล ไม่อ้าง search volume โดยไม่มีหลักฐาน |
| 34–35 | ตรวจ metadata ทั้งชุดพร้อม Preview จาก final video; ผู้ใช้เลือก/แก้และยืนยัน; เสนอความชอบหรือกฎใช้ซ้ำให้อนุมัติแยกจากการแก้เฉพาะงาน |
| 36–39 | แก้เฉพาะ metadata ที่กระทบ เก็บ user edits และชี้ความขัดแย้ง; เปลี่ยน codec/resolution อัปเดต technical metadata; ข้อความอังกฤษ เหตุผลไทย; seamless/3D ต้องมีหลักฐาน; 4K อยู่ technical เป็นหลัก; factual errors ต้องแก้ก่อน export ส่วน interpretation บันทึกเหตุผลผู้ใช้ |
| 40 | Variant เริ่มจาก metadata ต้นทางเป็นร่าง ตรวจวิดีโอใหม่ เสนอ Title สองแนวและ diff; ไม่สืบทอด approval |
| 41–43 | แสดงหลัก/เสริมพร้อมเหตุผลและ comma-separated English export; main เป็น default ผู้ใช้เลือกเพิ่ม supplementary และยืนยันลำดับจริง; คำเฉพาะมาก่อน คำกว้างใช้เมื่อเพิ่มความหมาย |
| 44–45 | Title สั้นตรงประเด็น Description 1–2 ประโยค ไม่มี hype/keyword stuffing; filename บรรยายภาพคงที่แยกจาก Title และผูก metadata กับไฟล์จริง |
| 46–48 | ตรวจวิดีโอทั้งคลิปร่วมกับภาพตัวอย่างและ properties; ระบุข้อจำกัดเครื่องมือให้ผู้ใช้ตรวจ; common metadata อ้างสิ่งที่เห็นร่วมในทุก aspect ที่เตรียมส่ง; แยก conceptual depiction ออกจาก factual guarantees |
| 49 | MVP ไม่ใช้แบรนด์ บุคคล ผลิตภัณฑ์ หรือ IP ของผู้อื่น พบในภาพหรือข้อความต้องแจ้งตรวจแก้; ลบ keyword ไม่แก้ปัญหาสิทธิ์ที่ยังอยู่ในภาพ |

## Master Keywords (ข้อ 50–55 และคำยืนยันภายหลัง)

- แยกคลัง Category, subcategory, visual style, technique และ motion; Cybersecurity ใช้ชุดร่วม ส่วน Tunnel/Wave ใช้คนละ motion pack และนำไปใช้ข้าม category ได้
- แต่ละคำมีความหมายไทย usage conditions, prohibitions, required evidence, synonyms และตัวอย่างเฉพาะคำกำกวม; คำเทคนิคต้องมี production evidence
- เตรียมคำพื้นฐานครบรายชื่อหมวดที่วางแผนไว้ แต่ลงรายละเอียด/ตรวจ Cybersecurity ก่อน หมวดอื่นรอตรวจ ไม่เสนอใช้จากคลังจนพร้อม ไม่ต้องตรวจครบทุกหมวดก่อน MVP
- ระบบตรวจครบถ้วนแล้วผู้ใช้อนุมัติเป็นชุด โดยเลือกบางคำ/ส่งกลับแก้ได้; approved library term ยังต้องตรวจ relevance ต่อวิดีโอ
- คลังใหม่ไม่แก้ metadata เก่าอัตโนมัติ เก็บเวอร์ชัน แจ้งงานที่กระทบ ให้ยืนยันรายงาน; factual error ระงับ export ของ metadata ชุดนั้นจนแก้
- คำใหม่ใช้เฉพาะงานได้เมื่อผู้ใช้อนุมัติพร้อม evidence; การเลื่อนเข้าคลังเสนอและอนุมัติแยก
- ผู้ใช้ส่งชุดคำต้นฉบับเป็น input: เก็บไว้ครบและไม่ทับ ตรวจ duplicate/spelling/meaning แล้วเสนอ normalized draft พร้อม change log ก่อนยืนยันเป็น Master
- ยังไม่มี Master Cybersecurity/Tunnel/Wave ที่อนุมัติแล้ว ร่าง 16 คำของระบบและชุด Gemini เป็น candidates เท่านั้น
- Gemini input ไม่มีแหล่ง buyer-search/search-volume ที่ตรวจสอบได้ จึงไม่ใช้รับรองความนิยม ข้อเสนอเพิ่มคลัง visual elements/technical properties จากการตอบ Gemini ยังไม่ได้รับคำยืนยันแยก ให้คงเป็นข้อเสนอรอตัดสิน ไม่ถือเป็น taxonomy ใหม่ที่อนุมัติแล้ว
- Adobe Stock: 10 อันดับแรกต้องสำคัญและตรงกับงาน คัดจาก Category/Motion และรายละเอียดจริง แสดงเหตุผลไทยให้ตรวจ ไม่เติมคำเพื่อครบ ส่งออกตาม approved order ไม่เรียงตัวอักษรใหม่

## Blender file — เลื่อนการตรวจ

ผู้ใช้มีไฟล์ Tunnel .blend (เลือก A) แต่ยังไม่ได้ส่ง path/ไฟล์หรือ texture รายละเอียดภายใน, Blender version, license และ dependencies จึงยังไม่ทราบ เลื่อนการรับเข้าและตรวจแบบ read-only ไปก่อน Phase 3; ไม่เป็น blocker ของ Phase 1

เมื่อพร้อมให้คัดลอกโดยรักษาโครงสร้างต้นทางไป assets/intake/tunnel-source-001/ รวม textures/linked libraries และ source notes เท่าที่มี ไม่ย้าย/เปลี่ยนชื่อ/แก้ originals และไม่ execute embedded scripts อัตโนมัติ หลังตรวจและอนุมัติจึงสร้าง master version จากสำเนา ไม่มีการรับรองความพร้อมจากชื่อไฟล์เพียงอย่างเดียว

## สถานะและจุดรอตัดสิน

Git main ถูก initialize และ push initial commit b594e73 แล้ว; ไม่ต้องทำซ้ำ การอนุญาตแก้เอกสารครั้งนี้ไม่รวม commit/push ใหม่

ยังต้องเลือก Python รุ่นจริง, provider/สิทธิ์/ข้อยกเว้น external image staging, ตัวเลข budget, final codec/color profile, backup destination และ target platform ก่อนขั้นที่เกี่ยวข้อง ค่า 10 วินาที 30 fps silent SDR 4K/HD ยังเป็นค่าที่เสนอไว้ ไม่ใช่ผลการยืนยันเพิ่มจาก interview

ขั้นต่อไปคือผู้ใช้ตรวจเอกสารที่ปรับแล้วและอนุมัติขอบเขต implementation แยกต่างหาก

## Latest operator workflow update — 2026-11-29

The user selects multiple images and uses Blender Templates for all members of this workflow. Build the set in passes, with actual-scene still previews approved before animation, then motion Previews and exact `.blend` revisions reviewed before releasing a selected continuous render queue. The user may edit scene copies; detect changed hashes and renew affected reviews. The target is leaving the computer running during authorized passes, using a future persistent local worker through MCP-only, finite budgets/retries and safe recovery. HD must be derived from encoded validated 4K, never separately rendered. Review Title/Description/Keywords one animation at a time; create delivery copies from approved Titles while preserving internal originals. This supersedes the delivery naming portion of decisions 44–45; Master Keyword, rights, per-item approval and Manual Upload rules remain. See [complete contract and pending acceptance](batch-template-production.md). This is a planning update, not implementation or production approval.
