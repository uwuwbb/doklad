import io, re
from datetime import datetime
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
import config as c, drive

bot = Bot(c.BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
r = Router(); dp.include_router(r)
OK_EXT = {"pdf", "docx", "doc", "pptx", "ppt", "xlsx", "xls", "jpg", "jpeg", "png"}
MIME = {"pdf": "application/pdf", "jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "doc": "application/msword",
        "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation", "ppt": "application/vnd.ms-powerpoint",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "xls": "application/vnd.ms-excel"}

class Form(StatesGroup):
    patient = State(); disease = State(); date = State(); note = State()

def kb(rows): return InlineKeyboardMarkup(inline_keyboard=rows)
def today(): return datetime.now(c.TZ).strftime("%Y-%m-%d")
def slug(s): return re.sub(r"[^\w\-]+", "_", s.strip(), flags=re.U).strip("_")[:60] or "Nomalum"
def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

# --- ruxsat: faqat ALLOWED_USER_IDS ---
@r.message(~F.from_user.id.in_(c.ALLOWED_USER_IDS))
async def deny_m(m: Message):
    await m.answer(f"⛔ Sizda ruxsat yo'q. Sizning ID: <code>{m.from_user.id}</code>", parse_mode="HTML")

@r.callback_query(~F.from_user.id.in_(c.ALLOWED_USER_IDS))
async def deny_c(q: CallbackQuery): await q.answer("Ruxsat yo'q", show_alert=True)

@r.message(CommandStart())
async def start(m: Message, state: FSMContext):
    await state.clear()
    await m.answer("👋 Assalomu alaykum!\nDoklad faylini yuboring (PDF, Word, PowerPoint, Excel yoki rasm). Keyin bemor ma'lumotlarini so'rayman.\n\nBekor qilish: /cancel")

@r.message(Command("cancel"))
async def cancel(m: Message, state: FSMContext):
    await state.clear(); await m.answer("❌ Bekor qilindi. Yangi fayl yuborishingiz mumkin.")

@r.message(F.document | F.photo)
async def got_file(m: Message, state: FSMContext):
    if m.document:
        fid, size, name = m.document.file_id, m.document.file_size or 0, m.document.file_name or "fayl"
        ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    else:
        p = m.photo[-1]; fid, size, ext = p.file_id, p.file_size or 0, "jpg"
    if ext not in OK_EXT:
        return await m.answer("⚠️ Bu fayl turi qabul qilinmaydi. PDF, Word, PowerPoint, Excel yoki rasm yuboring.")
    if size > c.MAX_BYTES:
        return await m.answer("⚠️ Fayl 20 MB dan katta. Telegram bot bunday faylni yuklab ola olmaydi. Faylni kichraytirib qayta yuboring.")
    await state.set_data({"fid": fid, "ext": ext})
    await state.set_state(Form.patient)
    await m.answer("✅ Fayl qabul qilindi.\n\n1/4 — <b>Bemor ismi yoki kodini</b> yozing:", parse_mode="HTML")

@r.message(Form.patient, F.text)
async def patient(m: Message, state: FSMContext):
    await state.update_data(patient=m.text.strip()[:80]); await state.set_state(Form.disease)
    rows = [[InlineKeyboardButton(text=d, callback_data=f"d:{d}") for d in c.DISEASES[i:i+2]] for i in range(0, len(c.DISEASES), 2)]
    await m.answer("2/4 — <b>Kasallik turini</b> tanlang:", parse_mode="HTML", reply_markup=kb(rows))

@r.callback_query(Form.disease, F.data.startswith("d:"))
async def disease(q: CallbackQuery, state: FSMContext):
    await state.update_data(disease=q.data[2:]); await state.set_state(Form.date)
    await q.message.edit_text(f"Kasallik: <b>{q.data[2:]}</b>", parse_mode="HTML")
    await q.message.answer(f"3/4 — <b>Sana</b>. Bugun: {today()}\nBoshqa sana bo'lsa yozing (2026-12-03 yoki 03.12.2026).",
        parse_mode="HTML", reply_markup=kb([[InlineKeyboardButton(text="📅 Bugun", callback_data="date:today")]]))
    await q.answer()

async def ask_note(m: Message, state: FSMContext, date: str):
    await state.update_data(date=date); await state.set_state(Form.note)
    await m.answer("4/4 — <b>Qisqa izoh</b> yozing (yo'q bo'lsa «-» yuboring):", parse_mode="HTML")

@r.callback_query(Form.date, F.data == "date:today")
async def date_today(q: CallbackQuery, state: FSMContext):
    await q.answer(); await ask_note(q.message, state, today())

@r.message(Form.date, F.text)
async def date_text(m: Message, state: FSMContext):
    for f in ("%Y-%m-%d", "%d.%m.%Y"):
        try: return await ask_note(m, state, datetime.strptime(m.text.strip(), f).strftime("%Y-%m-%d"))
        except ValueError: pass
    await m.answer("⚠️ Sana noto'g'ri. Misol: 2026-12-03 yoki 03.12.2026")

@r.message(Form.note, F.text)
async def note(m: Message, state: FSMContext):
    d = await state.get_data(); note = "" if m.text.strip() == "-" else m.text.strip()[:300]
    wait = await m.answer("⏳ Drive'ga yuklanmoqda...")
    try:
        buf = io.BytesIO(); await bot.download(d["fid"], destination=buf)
        name = f"{d['date']}_{slug(d['patient'])}_{slug(d['disease'])}.{d['ext']}"
        props = {"date": d["date"], "patient": d["patient"], "disease": d["disease"], "note": note, "by": str(m.from_user.id)}
        f = await drive.upload(name, buf.getvalue(), MIME[d["ext"]], props)
    except Exception as e:
        print("UPLOAD ERROR:", repr(e))
        return await wait.edit_text("❌ Yuklashda xatolik bo'ldi. Fayl saqlanmadi. Bir necha daqiqadan keyin qayta yuboring.\nXato davom etsa, administratorga xabar bering.")
    await state.clear()
    await wait.edit_text(f"✅ <b>Muvaffaqiyatli yuklandi!</b>\n\n📄 <code>{esc(f['name'])}</code>\n👤 {esc(d['patient'])}\n🩺 {esc(d['disease'])}\n📅 {d['date']}"
                         + (f"\n📝 {esc(note)}" if note else ""), parse_mode="HTML")

@r.message()
async def fallback(m: Message): await m.answer("Doklad faylini yuboring (PDF, Word, PowerPoint, Excel yoki rasm) yoki /start bosing.")
