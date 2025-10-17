"""
Virus O'yini Telegram Bot
Guruh chatlarida Mafia o'yiniga o'xshash virus o'yini
"""

import logging
import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters

# Logging sozlamalari
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# O'yin fazalari
WAITING_PLAYERS = 0
NIGHT_PHASE = 1
DAY_PHASE = 2


class VirusGame:
    """Virus o'yini klassini boshqaradi"""
    
    def __init__(self, creator_id: int, creator_name: str):
        """O'yin yaratish"""
        self.players = {}
        self.creator_id = creator_id
        self.virus = None
        self.immune = None
        self.dead = []
        self.phase = WAITING_PLAYERS
        self.day_count = 0
        self.votes = {}  # Yangi: {voter_id: target_id}
        
        # Yaratuvchini qo'shish
        self.add_player(creator_id, creator_name)

    def add_player(self, user_id: int, user_name: str) -> bool:
        """Yangi o'yinchi qo'shish"""
        if user_id not in self.players:
            self.players[user_id] = {
                'username': user_name,
                'role': None,
                'status': 'alive'
            }
            logger.info("O'yinchi qo'shildi: %s (ID: %d)", user_name, user_id)
            return True
        return False

    def get_players_list(self) -> list:
        """O'yinchilar ID ro'yxatini qaytarish"""
        return list(self.players.keys())

    def assign_roles(self) -> bool:
        """Rollarni tasodifiy taqsimlash"""
        if len(self.get_players_list()) < 3:
            return False

        players = self.get_players_list()
        self.virus = random.choice(players)

        remaining = [p for p in players if p != self.virus]
        if len(remaining) >= 2 and random.random() > 0.5:
            self.immune = random.choice(remaining)

        for player_id in players:
            if player_id == self.virus:
                self.players[player_id]['role'] = 'virus'
            elif player_id == self.immune:
                self.players[player_id]['role'] = 'immune'
            else:
                self.players[player_id]['role'] = 'healthy'

        logger.info("Rollar tayinlandi. Virus: %d, Immune: %s", self.virus, self.immune)
        return True

    def infect_player(self, target_id: int) -> bool:
        """O'yinchini yuqtirish"""
        if target_id == self.virus:
            return False
        if target_id not in self.players:
            return False
        if self.players[target_id]['status'] != 'alive':
            return False
        if target_id == self.immune:
            return False
            
        self.players[target_id]['status'] = 'infected'
        logger.info("O'yinchi yuqtirildi: %d", target_id)
        return True

    def eliminate_player(self, user_id: int) -> bool:
        """O'yinchini o'yindan chiqarish"""
        if user_id in self.players:
            self.players[user_id]['status'] = 'dead'
            self.dead.append(user_id)
            logger.info("O'yinchi chiqarildi: %d", user_id)
            return True
        return False

    def get_alive_players(self) -> list:
        """Tirik o'yinchilar ro'yxati"""
        return [pid for pid, p in self.players.items() if p['status'] == 'alive']

    def check_win_condition(self):
        """G'alaba shartini tekshirish"""
        alive = self.get_alive_players()
        
        if self.virus not in alive or self.virus in self.dead:
            return 'healthy_win'
        
        alive_healthy = [pid for pid in alive 
                        if self.players[pid]['role'] != 'virus']
        
        if len(alive_healthy) <= 1:
            return 'virus_win'
            
        return None

    # Yangi metodlar ovoz berish uchun
    def add_vote(self, voter_id: int, target_id: int) -> bool:
        """Ovoz qo'shish yoki o'zgartirish"""
        if voter_id not in self.get_alive_players() or target_id not in self.get_alive_players():
            return False
        self.votes[voter_id] = target_id
        logger.info("Ovoz qo'shildi: %d -> %d", voter_id, target_id)
        return True

    def get_vote_results(self):
        """Ovoz natijalarini hisoblash"""
        from collections import Counter
        if not self.votes:
            return None
        vote_counts = Counter(self.votes.values())
        max_votes = max(vote_counts.values())
        candidates = [pid for pid, count in vote_counts.items() if count == max_votes]
        if len(candidates) > 1:
            # Tenglik bo'lsa, tasodifiy tanlash
            return random.choice(candidates)
        return candidates[0]

    def reset_votes(self):
        """Ovozlarni tozalash"""
        self.votes = {}

    def all_voted(self):
        """Barcha tirik o'yinchilar ovoz berganmi?"""
        return len(self.votes) >= len(self.get_alive_players())


# Global o'yinlar ro'yxati
games = {}


def get_main_menu():
    """Asosiy menyu tugmalari"""
    keyboard = [
        [KeyboardButton("🦠 O'yin yaratish"), KeyboardButton("🎮 O'yinga qo'shilish")],
        [KeyboardButton("📊 O'yin holati"), KeyboardButton("❓ Yordam")],
        [KeyboardButton("🚪 O'yinni bekor qilish")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=False)


def get_game_menu():
    """O'yin davomidagi menyu tugmalari"""
    keyboard = [
        [KeyboardButton("📊 O'yin holati"), KeyboardButton("❓ Yordam")],
        [KeyboardButton("🚪 O'yinni bekor qilish")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=False)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """O'yinni boshlash yoki qo'shilish"""
    user_id = update.effective_user.id
    user_name = update.effective_user.username or f"User{user_id}"
    
    # Shaxsiy chatda
    if update.effective_chat.type == 'private':
        # Deep link orqali kelgan bo'lsa
        if context.args and context.args[0].startswith("join_"):
            await handle_join_via_link(update, context, user_id, user_name)
            return
        
        # Oddiy /start
        await send_welcome_message(update)
        return
    
    # Guruh chatida
    await create_new_game(update, context, user_id, user_name)


async def handle_join_via_link(update: Update, context: ContextTypes.DEFAULT_TYPE, 
                               user_id: int, user_name: str) -> None:
    """Link orqali o'yinga qo'shilishni boshqarish"""
    try:
        game_id = context.args[0].split("_")[1]
        
        if game_id not in games:
            await update.message.reply_text("❌ O'yin topilmadi yoki tugagan!")
            return
        
        game = games[game_id]
        
        if game.phase != WAITING_PLAYERS:
            await update.message.reply_text("❌ O'yin allaqachon boshlangan!")
            return
        
        if game.add_player(user_id, user_name):
            await update.message.reply_text(
                f"✅ Siz o'yinga muvaffaqiyatli qo'shildingiz!\n"
                f"O'yinchilar soni: {len(game.players)}",
                reply_markup=get_main_menu()
            )
            
            # Guruhga xabar yuborish
            await notify_group_new_player(context, game_id, game, user_name)
        else:
            await update.message.reply_text("❌ Siz allaqachon o'yindasiz!")
    except (ValueError, IndexError):
        await update.message.reply_text("❌ Noto'g'ri format!")


async def notify_group_new_player(context: ContextTypes.DEFAULT_TYPE, 
                                  game_id: str, game: VirusGame, user_name: str) -> None:
    """Guruhga yangi o'yinchi haqida xabar yuborish"""
    players_list = ', '.join([f"@{game.players[pid]['username']}" 
                             for pid in game.get_players_list()])
    await context.bot.send_message(
        int(game_id),
        f"✅ @{user_name} o'yinga qo'shildi!\n\n"
        f"👥 O'yinchilar ({len(game.players)}): {players_list}"
    )


async def send_welcome_message(update: Update) -> None:
    """Xush kelibsiz xabarini yuborish"""
    await update.message.reply_text(
        "🦠 *VIRUS O'YINI BOTIGA XUSH KELIBSIZ!*\n\n"
        "Guruhingizda o'yin boshlash uchun:\n"
        "1️⃣ Meni guruhga qo'shing\n"
        "2️⃣ Guruhda /start buyrug'ini yuboring\n\n"
        "*Qoidalar:*\n"
        "• Kamida 3 ta o'yinchi kerak\n"
        "• Virus kechasi birovni yuqtiradi\n"
        "• Kunduz ovoz berib, shubhali odamni chiqarasiz\n"
        "• Virusni topsangiz - g'alaba!\n"
        "• Virus hammani yuqtirsa - virus g'alaba qiladi",
        parse_mode='Markdown',
        reply_markup=get_main_menu()
    )


async def create_new_game(update: Update, context: ContextTypes.DEFAULT_TYPE, 
                         user_id: int, user_name: str) -> None:
    """Yangi o'yin yaratish"""
    chat_id = str(update.effective_chat.id)
    
    # Agar bu guruhda o'yin mavjud bo'lsa
    if chat_id in games:
        game = games[chat_id]
        if game.phase == WAITING_PLAYERS:
            await update.message.reply_text(
                "❌ Bu guruhda o'yin allaqachon yaratilgan!\n"
                "O'yinchilar kutilmoqda...",
                reply_markup=get_game_menu()
            )
        else:
            await update.message.reply_text(
                "❌ Bu guruhda o'yin hozir o'ynalmoqda!\n"
                "O'yin tugaguncha kutib turing.",
                reply_markup=get_game_menu()
            )
        return
    
    # Yangi o'yin yaratish
    games[chat_id] = VirusGame(user_id, user_name)
    logger.info("Yangi o'yin yaratildi. Chat: %s, Yaratuvchi: %s", chat_id, user_name)
    
    # Bot username va link
    bot_username = (await context.bot.get_me()).username
    join_link = f"https://t.me/{bot_username}?start=join_{chat_id}"
    
    # Tugmalar
    keyboard = [
        [InlineKeyboardButton("➕ O'yinga qo'shilish", url=join_link)],
        [InlineKeyboardButton("🚀 O'yinni boshlash", callback_data=f"start_game_{chat_id}")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    msg = (
        f"🦠 *VIRUS O'YINI YARATILDI!*\n\n"
        f"👤 Yaratuvchi: @{user_name}\n"
        f"👥 O'yinchilar: {len(games[chat_id].players)}\n\n"
        f"*Qoidalar:*\n"
        f"• Kamida 3 ta o'yinchi kerak\n"
        f"• Virus kechasi yuqtiradi\n"
        f"• Kunduz ovoz berasiz\n\n"
        f"*O'yinga qo'shilish:*\n"
        f"Tugmani bosing yoki linkni bosing ⬇️"
    )
    
    await update.message.reply_text(msg, parse_mode='Markdown', reply_markup=reply_markup)


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Tugma bosilganda ishlovchi"""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    data = query.data
    
    # O'yinni boshlash
    if data.startswith("start_game_"):
        await handle_start_game(query, context, user_id, data)


async def handle_start_game(query, context: ContextTypes.DEFAULT_TYPE, 
                           user_id: int, data: str) -> None:
    """O'yinni boshlashni boshqarish"""
    game_id = data.split("_")[2]
    
    if game_id not in games:
        await query.message.reply_text("❌ O'yin topilmadi!")
        return
    
    game = games[game_id]
    
    # Faqat yaratuvchi boshlashi mumkin
    if user_id != game.creator_id:
        await query.answer("❌ Faqat o'yin yaratuvchisi boshlashi mumkin!", show_alert=True)
        return
    
    if len(game.players) < 3:
        await query.answer(
            f"❌ Kamida 3 ta o'yinchi kerak! Hozir: {len(game.players)}", 
            show_alert=True
        )
        return
    
    if game.phase != WAITING_PLAYERS:
        await query.answer("❌ O'yin allaqachon boshlangan!", show_alert=True)
        return
    
    # Rollarni tayinlash
    if not game.assign_roles():
        await query.message.reply_text("❌ Rol tayinlashda xatolik!")
        return
    
    game.phase = NIGHT_PHASE
    game.day_count = 1
    
    # O'yinchilarga shaxsiy xabar yuborish
    success_count = await send_role_messages(context, game, game_id)
    
    # Guruhga xabar
    await query.message.edit_text(
        f"🌙 *1-KECHA BOSHLANDI!*\n\n"
        f"👥 O'yinchilar: {len(game.players)}\n"
        f"✅ {success_count} kishiga xabar yuborildi\n\n"
        f"Virus o'z qurbonini tanlayapti...\n"
        f"Kechaning tugashini kuting.",
        parse_mode='Markdown'
    )


async def send_role_messages(context: ContextTypes.DEFAULT_TYPE, 
                            game: VirusGame, game_id: str) -> int:
    """O'yinchilarga rol haqida xabar yuborish"""
    success_count = 0
    for pid, player in game.players.items():
        role = player['role']
        role_text = {
            'virus': '🦠 Siz *VIRUS*siz!\nKechasi birovni yuqtiring.',
            'immune': '🛡️ Siz *IMMUN*siz!\nVirus sizni yuqtira olmaydi.',
            'healthy': '💚 Siz *SOG\'LOM*siz!\nVirusni toping!'
        }.get(role, '❓ Rol noma\'lum')
        
        try:
            if role == 'virus':
                other_players = '\n'.join([
                    f"• @{game.players[p]['username']} (ID: `{p}`)" 
                    for p in game.get_players_list() if p != pid
                ])
                await context.bot.send_message(
                    pid,
                    f"🎮 *O'yin boshlandi!*\n\n{role_text}\n\n"
                    f"*O'yinchilar:*\n{other_players}\n\n"
                    f"*Yuqtirish uchun:*\n"
                    f"`/yuqtir {game_id} [user_id]`",
                    parse_mode='Markdown'
                )
            else:
                await context.bot.send_message(
                    pid,
                    f"🎮 *O'yin boshlandi!*\n\n{role_text}\n\n"
                    f"Kunduz shubhali odamni chiqaring!\n"
                    f"*Ovoz berish uchun:*\n"
                    f"`/vote {game_id} [user_id]`",
                    parse_mode='Markdown'
                )
            success_count += 1
        except Exception as e:
            logger.warning("Xabar yuborilmadi %d: %s", pid, e)
    
    return success_count


async def infect_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Yuqtirish buyrug'i"""
    user_id = update.effective_user.id
    
    if not context.args or len(context.args) < 2:
        await update.message.reply_text(
            "❌ *Noto'g'ri format!*\n\n"
            "To'g'ri format:\n"
            "`/yuqtir [game_id] [target_user_id]`",
            parse_mode='Markdown'
        )
        return
    
    try:
        game_id = context.args[0]
        target_id = int(context.args[1])
    except ValueError:
        await update.message.reply_text("❌ User ID raqam bo'lishi kerak!")
        return
    
    if game_id not in games:
        await update.message.reply_text("❌ O'yin topilmadi!")
        return
    
    game = games[game_id]
    
    # Tekshiruvlar
    if game.virus != user_id:
        await update.message.reply_text("❌ Siz virus emassiz!")
        return
    
    if game.phase != NIGHT_PHASE:
        await update.message.reply_text("❌ Hozir kecha emas!")
        return
    
    if target_id not in game.players:
        await update.message.reply_text("❌ Bu o'yinchi o'yinda yo'q!")
        return
    
    if game.players[target_id]['status'] != 'alive':
        await update.message.reply_text("❌ Bu o'yinchi allaqachon o'lgan!")
        return
    
    # Yuqtirish
    if game.infect_player(target_id):
        target_name = game.players[target_id]['username']
        await update.message.reply_text(
            f"✅ @{target_name} yuqtirildi!\n"
            f"Kun boshlanadi..."
        )
        
        # Kun fazasiga o'tish
        game.phase = DAY_PHASE
        game.reset_votes()  # Ovozlarni tozalash
        await notify_day_phase(context, game_id, game)
    else:
        await update.message.reply_text("❌ Bu o'yinchini yuqtira olmaysiz (immun bo'lishi mumkin)!")


async def notify_day_phase(context: ContextTypes.DEFAULT_TYPE, 
                          game_id: str, game: VirusGame) -> None:
    """Kun fazasi haqida xabar yuborish"""
    alive_players = '\n'.join([
        f"{'😷' if game.players[p]['status'] == 'infected' else '💚'} @{game.players[p]['username']} (ID: `{p}`)"
        for p in game.get_alive_players()
    ])
    
    msg = (
        f"☀️ *{game.day_count}-KUN BOSHLANDI!*\n\n"
        f"Kecha birisi yuqtirildi! 😱\n\n"
        f"*Tirik o'yinchilar:*\n{alive_players}\n\n"
        f"*Shubhali odamga ovoz bering:*\n"
        f"`/vote {game_id} [user_id]`\n\n"
        f"Barcha ovoz bergach, natija e'lon qilinadi."
    )
    
    await context.bot.send_message(int(game_id), msg, parse_mode='Markdown')


async def vote_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Ovoz berish buyrug'i"""
    user_id = update.effective_user.id
    
    if not context.args or len(context.args) < 2:
        await update.message.reply_text(
            "❌ *Noto'g'ri format!*\n\n"
            "To'g'ri format:\n"
            "`/vote [game_id] [target_user_id]`",
            parse_mode='Markdown'
        )
        return
    
    try:
        game_id = context.args[0]
        target_id = int(context.args[1])
    except ValueError:
        await update.message.reply_text("❌ User ID raqam bo'lishi kerak!")
        return
    
    if game_id not in games:
        await update.message.reply_text("❌ O'yin topilmadi!")
        return
    
    game = games[game_id]
    
    if game.phase != DAY_PHASE:
        await update.message.reply_text("❌ Hozir kun emas!")
        return
    
    if user_id not in game.get_alive_players():
        await update.message.reply_text("❌ Siz o'yinda emassiz yoki o'lgansiz!")
        return
    
    if target_id not in game.get_alive_players():
        await update.message.reply_text("❌ Bu o'yinchi tirik emas!")
        return
    
    # Ovoz qo'shish
    if game.add_vote(user_id, target_id):
        target_name = game.players[target_id]['username']
        await update.message.reply_text(
            f"✅ Siz @{target_name} ga ovoz berdingiz!\n"
            f"Hozirgi ovozlar: {len(game.votes)} / {len(game.get_alive_players())}"
        )
        
        # Agar barcha ovoz bergan bo'lsa, natijani e'lon qilish
        if game.all_voted():
            suspect_id = game.get_vote_results()
            if suspect_id:
                await process_elimination(context, game_id, game, suspect_id)
            else:
                await context.bot.send_message(
                    int(game_id),
                    "❌ Hech qanday ovoz yo'q, kun tugadi. Kecha boshlanadi...",
                    parse_mode='Markdown'
                )
                await continue_game(context, game_id, game, "")
    else:
        await update.message.reply_text("❌ Ovoz berishda xatolik!")


async def process_elimination(context: ContextTypes.DEFAULT_TYPE, 
                             game_id: str, game: VirusGame, suspect_id: int) -> None:
    """Chiqarishni qayta ishlash"""
    game.eliminate_player(suspect_id)
    suspect_name = game.players[suspect_id]['username']
    suspect_role = game.players[suspect_id]['role']
    
    role_emoji = {
        'virus': '🦠',
        'immune': '🛡️',
        'healthy': '💚'
    }.get(suspect_role, '❓')
    
    msg = f"💀 @{suspect_name} ovoz berish natijasida chiqarildi!\nRoli: {role_emoji} *{suspect_role.upper()}*"
    
    # G'olibni tekshirish
    result = game.check_win_condition()
    
    if result == 'virus_win':
        await handle_virus_win(context, game_id, game, msg)
    elif result == 'healthy_win':
        await handle_healthy_win(context, game_id, game, msg)
    else:
        await continue_game(context, game_id, game, msg)


async def handle_virus_win(context: ContextTypes.DEFAULT_TYPE, 
                          game_id: str, game: VirusGame, msg: str) -> None:
    """Virus g'alabasi"""
    virus_name = game.players[game.virus]['username']
    msg += (
        f"\n\n🦠 *VIRUS G'ALABA QILDI!*\n\n"
        f"Virus: @{virus_name}\n"
        f"Barcha sog'lomlar yuqtirildi! 😱"
    )
    await context.bot.send_message(int(game_id), msg, parse_mode='Markdown')
    del games[game_id]
    logger.info("O'yin tugadi (Virus g'alaba): %s", game_id)


async def handle_healthy_win(context: ContextTypes.DEFAULT_TYPE, 
                            game_id: str, game: VirusGame, msg: str) -> None:
    """Sog'lomlar g'alabasi"""
    virus_name = game.players[game.virus]['username']
    msg += (
        f"\n\n💚 *SOG'LOM ODAMLAR G'ALABA QILDI!*\n\n"
        f"Virus topildi: @{virus_name}\n"
        f"Ajoyib ishladingiz! 🎉"
    )
    await context.bot.send_message(int(game_id), msg, parse_mode='Markdown')
    del games[game_id]
    logger.info("O'yin tugadi (Sog'lomlar g'alaba): %s", game_id)


async def continue_game(context: ContextTypes.DEFAULT_TYPE, 
                       game_id: str, game: VirusGame, msg: str) -> None:
    """O'yinni davom ettirish"""
    game.phase = NIGHT_PHASE
    game.day_count += 1
    game.reset_votes()  # Keyingi kun uchun tozalash
    msg += f"\n\n🌙 *{game.day_count}-KECHA BOSHLANDI!*\n\nVirus yangi qurbonni tanlayapti..."
    await context.bot.send_message(int(game_id), msg, parse_mode='Markdown')


async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """O'yin holati"""
    if not context.args:
        await update.message.reply_text(
            "Format: `/status [game_id]`",
            parse_mode='Markdown'
        )
        return
    
    game_id = context.args[0]
    
    if game_id not in games:
        await update.message.reply_text("❌ O'yin topilmadi!")
        return
    
    game = games[game_id]
    
    phase_text = {
        WAITING_PLAYERS: "⏳ O'yinchilar kutilmoqda",
        NIGHT_PHASE: "🌙 Kecha",
        DAY_PHASE: "☀️ Kun"
    }.get(game.phase, "❓ Noma'lum")
    
    players_info = '\n'.join([
        f"{'💀' if p['status'] == 'dead' else '😷' if p['status'] == 'infected' else '💚'} "
        f"@{p['username']} (ID: `{pid}`)"
        for pid, p in game.players.items()
    ])
    
    if game.phase == DAY_PHASE:
        votes_info = '\n'.join([
            f"• @{game.players[voter]['username']} -> @{game.players[target]['username']}"
            for voter, target in game.votes.items()
        ]) or "Hech qanday ovoz yo'q"
        votes_section = f"\n\n*Ovozlar ({len(game.votes)} / {len(game.get_alive_players())}):*\n{votes_info}"
    else:
        votes_section = ""
    
    msg = (
        f"📊 *O'YIN HOLATI*\n\n"
        f"Game ID: `{game_id}`\n"
        f"Kun: {game.day_count}\n"
        f"Faza: {phase_text}\n\n"
        f"👥 *O'yinchilar ({len(game.players)}):*\n{players_info}{votes_section}"
    )
    
    await update.message.reply_text(msg, parse_mode='Markdown')


async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """O'yinni bekor qilish"""
    user_id = update.effective_user.id
    chat_id = str(update.effective_chat.id)
    
    if chat_id not in games:
        await update.message.reply_text("❌ Bu guruhda o'yin yo'q!")
        return
    
    game = games[chat_id]
    
    if user_id != game.creator_id:
        await update.message.reply_text("❌ Faqat o'yin yaratuvchisi bekor qila oladi!")
        return
    
    del games[chat_id]
    await update.message.reply_text("✅ O'yin bekor qilindi!")
    logger.info("O'yin bekor qilindi: %s", chat_id)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Yordam xabari"""
    help_text = (
        "🦠 *VIRUS O'YINI - YORDAM*\n\n"
        "*Boshlash:*\n"
        "/start - O'yin yaratish\n"
        "/cancel - O'yinni bekor qilish\n\n"
        "*O'yin davomida:*\n"
        "/yuqtir [game_id] [user_id] - Yuqtirish (virus)\n"
        "/vote [game_id] [user_id] - Ovoz berish (kun fazasida)\n"
        "/status [game_id] - O'yin holati\n\n"
        "*Qoidalar:*\n"
        "• 3+ o'yinchi kerak\n"
        "• Virus kechasi yuqtiradi\n"
        "• Kunduz ovoz berasiz, ko'pchilik bilan chiqarasiz\n"
        "• Immun yuqmaydi\n"
        "• Virusni topsangiz yutasiz"
    )
    await update.message.reply_text(help_text, parse_mode='Markdown')


async def handle_text_messages(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Matnli xabarlarni boshqarish (menyu tugmalari)"""
    text = update.message.text
    user_id = update.effective_user.id
    chat_id = str(update.effective_chat.id)
    
    if text == "🦠 O'yin yaratish":
        await create_new_game(update, context, user_id, update.effective_user.username or f"User{user_id}")
    elif text == "🎮 O'yinga qo'shilish":
        await update.message.reply_text(
            "O'yinga qo'shilish uchun o'yin yaratuvchisidan link oling yoki guruhda o'yinga qo'shiling!",
            reply_markup=get_main_menu()
        )
    elif text == "📊 O'yin holati":
        if chat_id in games:
            game = games[chat_id]
            phase_text = {
                WAITING_PLAYERS: "⏳ O'yinchilar kutilmoqda",
                NIGHT_PHASE: "🌙 Kecha",
                DAY_PHASE: "☀️ Kun"
            }.get(game.phase, "❓ Noma'lum")
            
            players_info = '\n'.join([
                f"{'💀' if p['status'] == 'dead' else '😷' if p['status'] == 'infected' else '💚'} "
                f"@{p['username']}"
                for pid, p in game.players.items()
            ])
            
            msg = (
                f"📊 *O'YIN HOLATI*\n\n"
                f"Kun: {game.day_count}\n"
                f"Faza: {phase_text}\n\n"
                f"👥 *O'yinchilar ({len(game.players)}):*\n{players_info}"
            )
            await update.message.reply_text(msg, parse_mode='Markdown', reply_markup=get_game_menu())
        else:
            await update.message.reply_text("❌ Bu guruhda o'yin yo'q!", reply_markup=get_main_menu())
    elif text == "❓ Yordam":
        await help_command(update, context)
    elif text == "🚪 O'yinni bekor qilish":
        await cancel_command(update, context)


def main():
    """Botni ishga tushirish"""
    try:
        with open('config.txt', 'r', encoding='utf-8') as f:
            token = f.read().strip()
        logger.info("✅ TOKEN o'qildi")
    except FileNotFoundError:
        logger.error("❌ config.txt fayli topilmadi!")
        return
    
    app = Application.builder().token(token).build()
    
    # Handlerlar
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("yuqtir", infect_command))
    app.add_handler(CommandHandler("vote", vote_command))
    app.add_handler(CommandHandler("status", status_command))
    app.add_handler(CommandHandler("cancel", cancel_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_messages))
    
    logger.info("🤖 Bot ishga tushdi!")
    logger.info("📊 100+ o'yin parallel ishlashi mumkin")
    app.run_polling()


if __name__ == '__main__':
    main()