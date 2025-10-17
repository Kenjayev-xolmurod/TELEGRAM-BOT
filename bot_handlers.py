"""
Bot handlers module - organized and optimized
"""
import logging
from aiogram import Dispatcher
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.exceptions import TelegramAPIError
from performance_monitor import monitor_performance

logger = logging.getLogger(__name__)

def register_handlers(dp: Dispatcher):
    """Register all bot handlers"""
    
    @dp.message(CommandStart())
    @monitor_performance
    async def cmd_start(message: Message):
        """Handle /start command with inline keyboard"""
        try:
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="Salomlashish", callback_data="salom")],
                [InlineKeyboardButton(text="Xolmurod haqida", callback_data="xolmurod")],
                [InlineKeyboardButton(text="Yordam", callback_data="yordam")]
            ])
            await message.answer(
                "Assalomu alaykum!\nKerakli bo'limni tanlang", 
                reply_markup=keyboard
            )
        except TelegramAPIError as e:
            logger.error(f"Error sending start message: {e}")
            await message.answer("Xatolik yuz berdi. Iltimos, qaytadan urinib ko'ring.")

    @dp.message(Command('xolmurod_qanday'))
    @monitor_performance
    async def cmd_xolmurod_qanday(message: Message):
        """Handle /xolmurod_qanday command"""
        try:
            await message.reply('Xolmurod yaxshi, oziz qandaysz?')
        except TelegramAPIError as e:
            logger.error(f"Error in xolmurod_qanday handler: {e}")

    @dp.message(Command('isming'))
    @monitor_performance
    async def cmd_isming(message: Message):
        """Handle /isming command"""
        try:
            await message.reply('Mening ismim bot')
        except TelegramAPIError as e:
            logger.error(f"Error in isming handler: {e}")

    @dp.message(Command('seni_kim_yaratgan'))
    @monitor_performance
    async def cmd_yaratgan(message: Message):
        """Handle /seni_kim_yaratgan command"""
        try:
            await message.reply('Meni KENJAYEV XOLMUROD YARATGAN')
        except TelegramAPIError as e:
            logger.error(f"Error in yaratgan handler: {e}")

    @dp.message(Command('qalesan'))
    @monitor_performance
    async def cmd_qalesan(message: Message):
        """Handle /qalesan command"""
        try:
            await message.reply('Yaxshi, oziz qandaysz?')
        except TelegramAPIError as e:
            logger.error(f"Error in qalesan handler: {e}")

    @dp.callback_query()
    @monitor_performance
    async def handle_callback(callback: CallbackQuery):
        """Handle inline keyboard callbacks"""
        try:
            if callback.data == "salom":
                await callback.message.edit_text("Salom! Qanday yordam bera olaman?")
            elif callback.data == "xolmurod":
                await callback.message.edit_text(
                    "Xolmurod haqida:\n"
                    "• Bot yaratuvchisi\n"
                    "• Dasturchi\n"
                    "• Telegram botlar yaratishda tajribali"
                )
            elif callback.data == "yordam":
                await callback.message.edit_text(
                    "Yordam:\n"
                    "• /start - Botni qayta ishga tushirish\n"
                    "• /xolmurod_qanday - Xolmurod haqida so'rosh\n"
                    "• /isming - Bot ismini bilish\n"
                    "• /seni_kim_yaratgan - Yaratuvchi haqida\n"
                    "• /qalesan - Holatni so'rosh"
                )
            await callback.answer()
        except TelegramAPIError as e:
            logger.error(f"Error handling callback: {e}")
            await callback.answer("Xatolik yuz berdi!")