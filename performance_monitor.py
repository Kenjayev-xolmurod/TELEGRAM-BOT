"""
Performance monitoring utilities for the Telegram bot
"""
import time
import asyncio
import logging
from typing import Dict, Any
from functools import wraps
from aiogram.types import Message, CallbackQuery

logger = logging.getLogger(__name__)

class PerformanceMonitor:
    """Monitor bot performance metrics"""
    
    def __init__(self):
        self.metrics: Dict[str, Any] = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'average_response_time': 0,
            'response_times': []
        }
    
    def record_request(self, response_time: float, success: bool = True):
        """Record a request and its response time"""
        self.metrics['total_requests'] += 1
        self.metrics['response_times'].append(response_time)
        
        if success:
            self.metrics['successful_requests'] += 1
        else:
            self.metrics['failed_requests'] += 1
        
        # Update average response time
        self.metrics['average_response_time'] = sum(self.metrics['response_times']) / len(self.metrics['response_times'])
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get current performance metrics"""
        return self.metrics.copy()
    
    def reset_metrics(self):
        """Reset all metrics"""
        self.metrics = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'average_response_time': 0,
            'response_times': []
        }

# Global performance monitor instance
perf_monitor = PerformanceMonitor()

def monitor_performance(func):
    """Decorator to monitor function performance"""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()
        success = True
        
        try:
            result = await func(*args, **kwargs)
            return result
        except Exception as e:
            success = False
            logger.error(f"Error in {func.__name__}: {e}")
            raise
        finally:
            response_time = time.time() - start_time
            perf_monitor.record_request(response_time, success)
            logger.debug(f"{func.__name__} executed in {response_time:.3f}s")
    
    return wrapper

def log_performance_metrics():
    """Log current performance metrics"""
    metrics = perf_monitor.get_metrics()
    logger.info(f"Performance Metrics: {metrics}")

# Example usage in handlers:
# @monitor_performance
# async def some_handler(message: Message):
#     # handler code here
#     pass