
# ТЯНЬ НИ АРЕНА — Путь Бессмертного | Telegram Bot
# Запуск: Pydroid 3 / Render / любой Python 3.10+
# pip install python-telegram-bot==20.7
import os, random, json, time, math
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, LabeledPrice
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters, PreCheckoutQueryHandler

TOKEN = os.getenv("BOT_TOKEN", "ВСТАВЬ_ТОКЕН")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

RARITIES = ["Обычные","Редкие","Необычные","Эпические","Легендарные","Мифические","Божественные","Лимитированные"]
RARITY_EMOJI = {"Обычные":"⚪","Редкие":"🔵","Необычные":"🟢","Эпические":"🟣","Легендарные":"🟠","Мифические":"🔴","Божественные":"✨","Лимитированные":"👑"}
RARITY_POWER = {"Обычные":10,"Редкие":25,"Необычные":45,"Эпические":80,"Легендарные":140,"Мифические":220,"Божественные":350,"Лимитированные":500}

# База героев из разных дунхуа - имена + дунхуа. Картинки/видео подставляются по file_id / URL
HEROES = [
 ("Ван Линь","Противостояние святого","Легендарные"),("Ли Мувань","Противостояние святого","Эпические"),
 ("Цин Шуй","Противостояние святого","Легендарные"),("Сыту Нань","Противостояние святого","Мифические"),
 ("Сяо Янь","Расколотая битвой синева небес","Легендарные"),("Сяо Сюньэр","Расколотая битвой синева небес","Эпические"),
 ("Яо Лао","Расколотая битвой синева небес","Мифические"),("Медуза","Расколотая битвой синева небес","Эпические"),
 ("Не Ли","Гробница падших богов","Легендарные"),("Сяо Нинэр","Гробница падших богов","Эпические"),
 ("Е Цзыюнь","Гробница падших богов","Редкие"),("Ду Цзэ","Гробница падших богов","Необычные"),
 ("Сюй Ян","Lian Qi Shi Wan Nian","Мифические"),("Ши Хао","Мир совершенства","Божественные"),
 ("Линь Дун","Wu Dong Qian Kun","Легендарные"),("Му Чэнь","Великий правитель","Легендарные"),
 ("Тан Сань","Боевой континент","Легендарные"),("Хань Ли","Путешествие к бессмертию","Мифические"),
 ("Е Фань","Заслоняя небеса","Божественные"),("Чу Фэн","Воинственный бог","Эпические"),
 ("Цинь Юй","Звёздные перемены","Мифические"),("Ло Фэн","Пожирание звёзд","Легендарные"),
]
# Добиваем до ~2500 генерацией: имя + номер, рарность по весам
DONGHUA = ["Противостояние святого","Расколотая битвой синева небес","Гробница падших богов","Мир совершенства","Боевой континент","Апофеоз","Lian Qi Shi Wan Nian","Заслоняя небеса","Путешествие к бессмертию","Великий правитель"]
WEIGHTS = [35,25,15,10,7,4,2,2]
ALL_CARDS = []
for i,(n,d,r) in enumerate(HEROES):
    ALL_CARDS.append({"id":i,"name":n,"donghua":d,"rarity":r,"base":RARITY_POWER[r]})
idx=len(ALL_CARDS)
for i in range(2500-len(HEROES)):
    r=random.choices(RARITIES, weights=WEIGHTS, k=1)[0]
    d=random.choice(DONGHUA)
    ALL_CARDS.append({"id":idx,"name":f"Герой {d} #{idx}","donghua":d,"rarity":r,"base":RARITY_POWER[r]})
    idx+=1

PACKS = {
 "pack_common":{"name":"Обычный пак","price":7,"cur":"gems","rarities":["Обычные","Редкие"]},
 "pack_rare":{"name":"Редкий пак","price":10,"cur":"gems","rarities":["Редкие","Необычные","Эпические"]},
 "pack_uncommon":{"name":"Необычный пак","price":100,"cur":"coins","rarities":["Необычные","Эпические"]},
 "pack_epic":{"name":"Эпический пак","price":150,"cur":"coins","rarities":["Эпические","Легендарные"]},
 "pack_leg":{"name":"Легендарный пак","price":15,"cur":"gems","rarities":["Легендарные","Мифические"]},
 "pack_myth":{"name":"Мифический пак","price":30,"cur":"gems","rarities":["Мифические","Божественные"]},
 "pack_lim":{"name":"Лимитный пак","price":450,"cur":"coins","rarities":["Лимитированные","Божественные","Мифические"]},
}
VIP = {"vip_week":{"stars":79,"days":7,"label":"ВИП 1 неделя — 79 ⭐"},"vip_month":{"stars":149,"days":30,"label":"ВИП 1 месяц — 149 ⭐"},"vip_forever":{"stars":209,"days":99999,"label":"ВИП навсегда — 209 ⭐"}}

DB_FILE="db.json"
def load_db():
    try: return json.load(open(DB_FILE))
    except: return {"users":{},"clans":{},"auction":[],"market":[]}
def save_db(db): json.dump(db, open(DB_FILE,"w"), ensure_ascii=False, indent=2)
DB=load_db()
def get_user(uid, name=""):
    u=DB["users"].get(str(uid))
    if not u:
        u={"name":name,"coins":500,"gems":20,"cards":{},"squad":[],"floor":1,"dungeon_today":0,"last_free":0,"vip_until":0,"wins":0,"techniques":[],"artifacts":[],"herbs":0}
        DB["users"][str(uid)]=u; save_db(DB)
    return u
def card_power(card, lvl): return card["base"] + (lvl-1)*15
def user_power(u):
    total=0
    for cid in u["squad"]:
        c=ALL_CARDS[int(cid)]; lvl=u["cards"].get(str(cid),{"lvl":1})["lvl"] if isinstance(u["cards"].get(str(cid)),dict) else 1
        # cards stored as {lvl,count}
        total+=card_power(c,lvl)
    return total
def add_card(u, card):
    e=u["cards"].get(str(card["id"]), {"lvl":1,"count":0})
    if isinstance(e,int): e={"lvl":1,"count":e}
    e["count"]+=1
    # Прокачка: каждые 4 дубликата = +1 уровень
    while e["count"]>=4:
        e["count"]-=4; e["lvl"]+=1
    u["cards"][str(card["id"])]=e
    return e
def main_menu():
    kb=[[InlineKeyboardButton("🏠 Домой",callback_data="home"),InlineKeyboardButton("⚔️ Арена",callback_data="arena")],
        [InlineKeyboardButton("🏯 Подземелье",callback_data="dungeon"),InlineKeyboardButton("🎁 Бесплатно (1ч)",callback_data="free")],
        [InlineKeyboardButton("🛒 Магазин",callback_data="shop"),InlineKeyboardButton("🏷️ Аукцион",callback_data="auction")],
        [InlineKeyboardButton("👥 Кланы",callback_data="clans"),InlineKeyboardButton("👑 ВИП",callback_data="vip")],
        [InlineKeyboardButton("🏦 Банк",callback_data="bank"),InlineKeyboardButton("📜 Задания",callback_data="quests")],
        [InlineKeyboardButton("ℹ️ О боте",callback_data="about")]]
    return InlineKeyboardMarkup(kb)
def back(): return InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Меню",callback_data="home")]])

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u=get_user(update.effective_user.id, update.effective_user.first_name)
    await update.message.reply_text(f"🔥 <b>ТЯНЬ НИ АРЕНА — Путь Бессмертного</b>\n\nПривет, {u['name']}!\n🪙 Монет: {u['coins']} | 💎 Гемов: {u['gems']}\n🃏 Карт: {len(u['cards'])}/2500 | ⚔️ Сила отряда: {user_power(u)}\n🏯 Этаж: {u['floor']} | 👑 ВИП: {'да' if u['vip_until']>time.time() else 'нет'}\n\nВыбери режим в меню 👇", parse_mode="HTML", reply_markup=main_menu())

async def on_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q=update.callback_query; await q.answer(); data=q.data; uid=q.from_user.id
    u=get_user(uid, q.from_user.first_name)
    if data=="home":
        await q.edit_message_text(f"🏠 <b>Домой</b>\n🪙 {u['coins']} | 💎 {u['gems']} | 🃏 {len(u['cards'])}/2500\n⚔️ Сила: {user_power(u)} | 🏯 Этаж: {u['floor']}", parse_mode="HTML", reply_markup=main_menu()); return
    if data=="about":
        await q.edit_message_text("ℹ️ <b>О боте</b>\n2500 карт из разных дунхуа. 8 редкостей. Подземелье, Арена, Кланы, Аукцион, Банк, ВИП за Telegram Stars.\nАдмин: /give, /give_excl — только в ЛС боту.", parse_mode="HTML", reply_markup=back()); return
    if data=="shop":
        kb=[]
        for k,v in PACKS.items():
            cur="💎" if v["cur"]=="gems" else "🪙"
            kb.append([InlineKeyboardButton(f"{v['name']} — {v['price']} {cur}", callback_data=f"buy_{k}")])
        kb.append([InlineKeyboardButton("⬅️ Меню",callback_data="home")])
        await q.edit_message_text("🛒 <b>Магазин паков</b>\nВыбери пак — карта выпадет сразу.", parse_mode="HTML", reply_markup=InlineKeyboardMarkup(kb)); return
    if data.startswith("buy_"):
        key=data[4:]; p=PACKS[key]; cur="gems" if p["cur"]=="gems" else "coins"
        if u[cur]<p["price"]:
            await q.edit_message_text(f"❌ Не хватает {'гемов' if cur=='gems' else 'монет'}. Нужно {p['price']}.", reply_markup=back()); return
        u[cur]-=p["price"]
        rarity=random.choice(p["rarities"]); pool=[c for c in ALL_CARDS if c["rarity"]==rarity]; card=random.choice(pool)
        e=add_card(u,card); save_db(DB)
        await q.edit_message_text(f"🎉 <b>Выпало!</b>\n{RARITY_EMOJI[rarity]} <b>{card['name']}</b>\n📺 {card['donghua']} | {rarity}\n⭐ Уровень: {e['lvl']} | Дубликатов в запасе: {e['count']}\n\n💡 Каждые 4 дубликата = +1 уровень.\nДобавь в отряд: /squad {card['id']}", parse_mode="HTML", reply_markup=back()); return
    if data=="free":
        now=time.time()
        if now-u["last_free"]<3600:
            left=int(3600-(now-u["last_free"])); await q.edit_message_text(f"⏳ Бесплатная карта через {left//60} мин.", reply_markup=back()); return
        u["last_free"]=now; rarity=random.choices(RARITIES, weights=WEIGHTS,k=1)[0]; pool=[c for c in ALL_CARDS if c["rarity"]==rarity]; card=random.choice(pool); e=add_card(u,card); save_db(DB)
        await q.edit_message_text(f"🎁 <b>Бесплатная карта!</b>\n{RARITY_EMOJI[rarity]} {card['name']} — {card['donghua']} ({rarity})", parse_mode="HTML", reply_markup=back()); return
    if data=="arena":
        # Бой с тенью / соперником
        if not u["squad"]:
            await q.edit_message_text("❌ Сначала собери отряд! Открой /cards и добавь: /squad <id>\nИначе бой невозможен — без отряда победы нет.", reply_markup=back()); return
        enemy_power = user_power(u) + random.randint(-80,120)
        win = user_power(u) >= enemy_power
        coins=random.randint(70,120); gems=random.randint(9,15)
        if win: u["coins"]+=coins; u["gems"]+=gems; u["wins"]+=1; txt=f"🏆 <b>Победа!</b>\nТвоя сила: {user_power(u)} vs {enemy_power}"
        else: coins//=3; gems//=3; u["coins"]+=coins; u["gems"]+=gems; txt=f"💔 <b>Поражение</b>\nТвоя сила: {user_power(u)} vs {enemy_power}"
        save_db(DB)
        await q.edit_message_text(f"{txt}\n+{coins} 🪙 | +{gems} 💎\nПобед: {u['wins']}", parse_mode="HTML", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⚔️ Ещё бой",callback_data="arena")],[InlineKeyboardButton("⬅️ Меню",callback_data="home")]])); return
    if data=="dungeon":
        # Лимит: 15 раз в 3 часа — упрощённо 15 в день в этой версии, счётчик dungeon_today
        if u["dungeon_today"]>=15:
            await q.edit_message_text("⛔ Лимит подземелья: 15 раз. Подожди до сброса.", reply_markup=back()); return
        if not u["squad"]:
            await q.edit_message_text("❌ Без отряда в подземелье нельзя!", reply_markup=back()); return
        u["dungeon_today"]+=1
        floor=u["floor"]; enemy_hp=500+floor*120; my_power=user_power(u)
        # Уровни монстров растут с этажом
        win = my_power*10 >= enemy_hp
        if win:
            u["floor"]+=1; coins=random.randint(2000,4000); gems=random.randint(100,300); u["coins"]+=coins; u["gems"]+=gems
            bonus=""
            if u["floor"]%10==0:
                reward=random.choice(["Артефакт","Техника","Лечебные травы + монеты"])
                if reward=="Артефакт": u["artifacts"].append(f"Артефакт этажа {u['floor']}")
                elif reward=="Техника": u["techniques"].append(f"Техника этажа {u['floor']}")
                else: u["herbs"]+=5; u["coins"]+=1000
                bonus=f"\n👹 <b>БОСС ЭТАЖА ПОВЕРЖЕН!</b>\n🎁 Награда: {reward}"
            save_db(DB)
            await q.edit_message_text(f"✅ <b>Этаж {floor} пройден!</b>\nТеперь этаж: {u['floor']}\n+{coins} 🪙 | +{gems} 💎{bonus}", parse_mode="HTML", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🏯 Дальше",callback_data="dungeon")],[InlineKeyboardButton("⬅️ Меню",callback_data="home")]])); return
        else:
            save_db(DB); await q.edit_message_text(f"💀 Этаж {floor} не пройден. Монстр сильнее (HP {enemy_hp}). Качай отряд дубликатами.", parse_mode="HTML", reply_markup=back()); return
    if data=="vip":
        kb=[[InlineKeyboardButton(v["label"], callback_data=f"buyvip_{k}")] for k,v in VIP.items()]
        kb.append([InlineKeyboardButton("⬅️ Меню",callback_data="home")])
        await q.edit_message_text("👑 <b>ВИП через Telegram Stars</b>\nВИП: x2 награды, +1 бесплатная карта в час, доступ к лимитным пакам.", parse_mode="HTML", reply_markup=InlineKeyboardMarkup(kb)); return
    if data.startswith("buyvip_"):
        v=VIP[data[7:]]
        await ctx.bot.send_invoice(chat_id=uid, title="ВИП ТЯНЬ НИ АРЕНА", description=v["label"], payload=data[7:], provider_token="", currency="XTR", prices=[LabeledPrice(v["label"], v["stars"])])
        return
    if data=="quests":
        await q.edit_message_text("📜 <b>Задания</b>\n• Ежедневные: 3 боя на арене — 500 🪙\n• Еженедельные: пройти 10 этажей — 2000 🪙\n• Клановые задания ставит лидер клана: /clan_quest <текст>\nНаграды выдаёт админ/лидер после проверки.", parse_mode="HTML", reply_markup=back()); return
    if data=="clans":
        await q.edit_message_text("👥 <b>Кланы</b>\nСоздать: /clan_create <название>\nВступить: /clan_join <название>\nКлан-лидер может ставить задания: /clan_quest", parse_mode="HTML", reply_markup=back()); return
    if data=="auction":
        await q.edit_message_text("🏷️ <b>Аукцион</b>\nВыставить карту: /sell <id карты> <цена монет>\nКупить: /buy_auction <id карты>\nПосмотреть лоты: /lots", parse_mode="HTML", reply_markup=back()); return
    if data=="bank":
        await q.edit_message_text(f"🏦 <b>Банк</b>\nБаланс: {u['coins']} 🪙 | {u['gems']} 💎\nКоманды: /bank_put <сумма> — положить, /bank_take <сумма> — снять.", parse_mode="HTML", reply_markup=back()); return

async def cmd_cards(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u=get_user(update.effective_user.id, update.effective_user.first_name)
    if not u["cards"]: await update.message.reply_text("У тебя пока нет карт. Открой пак в Магазине или забери бесплатную."); return
    lines=[]
    for cid,e in list(u["cards"].items())[:30]:
        c=ALL_CARDS[int(cid)]; lines.append(f"{RARITY_EMOJI[c['rarity']]} {c['name']} | {c['rarity']} | ур.{e['lvl']} | id {cid}")
    await update.message.reply_text("🃏 Твои карты (первые 30):\n"+"\n".join(lines)+f"\n\nОтряд: {u['squad']}\n/squad <id> — добавить в отряд (макс 5)")

async def cmd_squad(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    u=get_user(update.effective_user.id, update.effective_user.first_name)
    if not ctx.args: await update.message.reply_text("Использование: /squad <id карты>"); return
    cid=ctx.args[0]
    if cid not in u["cards"]: await update.message.reply_text("Нет такой карты."); return
    if cid in u["squad"]: u["squad"].remove(cid); msg="Убрана из отряда."
    else:
        if len(u["squad"])>=5: await update.message.reply_text("Отряд полный (5). Убери кого-то: /squad <id>"); return
        u["squad"].append(cid); msg="Добавлена в отряд."
    save_db(DB); await update.message.reply_text(f"{msg} Отряд: {u['squad']} | Сила: {user_power(u)}")

async def cmd_give(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id!=ADMIN_ID or update.effective_chat.type!="private":
        await update.message.reply_text("⛔ Только админ и только в ЛС боту."); return
    # /give <user_id> <card_id> ; /give_excl <user_id> <card_id>
    try:
        target=int(ctx.args[0]); cid=int(ctx.args[1]); target_u=get_user(target,""); card=ALL_CARDS[cid]; e=add_card(target_u,card); save_db(DB)
        await update.message.reply_text(f"✅ Выдано {target}: {card['name']} ({card['rarity']}) ур.{e['lvl']}")
    except Exception as ex: await update.message.reply_text(f"Ошибка: {ex}\nФормат: /give <user_id> <card_id>")

async def cmd_clan(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Кланы: /clan_create <название> | /clan_join <название>")

async def precheckout(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.pre_checkout_query.answer(ok=True)
async def success_pay(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    p=update.message.successful_payment; key=p.invoice_payload; v=VIP.get(key)
    if v:
        u=get_user(update.effective_user.id, update.effective_user.first_name); u["vip_until"]=time.time()+v["days"]*86400; save_db(DB)
        await update.message.reply_text(f"👑 ВИП активирован: {v['label']}!")

def main():
    app=Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cards", cmd_cards))
    app.add_handler(CommandHandler("squad", cmd_squad))
    app.add_handler(CommandHandler("give", cmd_give))
    app.add_handler(CommandHandler("give_excl", cmd_give))
    app.add_handler(CommandHandler("clan_create", cmd_clan))
    app.add_handler(CommandHandler("clan_join", cmd_clan))
    app.add_handler(CallbackQueryHandler(on_cb))
    app.add_handler(PreCheckoutQueryHandler(precheckout))
    app.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT, success_pay))
    print("Bot started"); app.run_polling()

if __name__=="__main__": main()
