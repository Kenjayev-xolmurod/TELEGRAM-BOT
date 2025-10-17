#!/usr/bin/env python3
"""
Optimized startup script for the Telegram bot
"""
import asyncio
import logging
import signal
import sys
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web

from config import TOKEN, LOG_LEVEL, MAX_CONNECTIONS, REQUEST_TIMEOUT
from performance_monitor import perf_monitor, log_performance_metrics

# Configure logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL.upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Global variables for graceful shutdown
bot = None
dp = None
app = None

async def on_startup():
    """Bot startup handler"""
    logger.info("Bot is starting up...")
    # Log performance metrics every 5 minutes
    asyncio.create_task(periodic_metrics_log())

async def on_shutdown():
    """Bot shutdown handler"""
    logger.info("Bot is shutting down...")
    log_performance_metrics()
    if bot:
        await bot.session.close()

async def periodic_metrics_log():
    """Log performance metrics periodically"""
    while True:
        await asyncio.sleep(300)  # 5 minutes
        log_performance_metrics()

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    logger.info(f"Received signal {signum}, shutting down...")
    if app:
        asyncio.create_task(app.shutdown())
    sys.exit(0)

async def main():
    """Main function with performance optimizations"""
    global bot, dp, app
    
    try:
        # Initialize bot with performance settings
        bot = Bot(
            token=TOKEN,
            parse_mode='HTML',
            disable_web_page_preview=True,
            request_timeout=REQUEST_TIMEOUT
        )
        
        dp = Dispatcher()
        
        # Register startup and shutdown handlers
        dp.startup.register(on_startup)
        dp.shutdown.register(on_shutdown)
        
        # Import handlers after dispatcher is created
        from bot_handlers import register_handlers
        register_handlers(dp)
        
        # Set up signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        logger.info("Starting bot polling...")
        await dp.start_polling(
            bot,
            allowed_updates=["message", "callback_query"],
            drop_pending_updates=True
        )
        
    except Exception as e:
        logger.error(f"Error starting bot: {e}")
        raise
    finally:
        if bot:
            await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Bot crashed: {e}")
        sys.exit(1)