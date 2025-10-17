"""
Health check endpoint for monitoring bot status
"""
import asyncio
import logging
from aiohttp import web
from performance_monitor import perf_monitor

logger = logging.getLogger(__name__)

async def health_check(request):
    """Health check endpoint"""
    try:
        metrics = perf_monitor.get_metrics()
        
        # Check if bot is responsive
        health_status = {
            "status": "healthy",
            "uptime": "running",
            "metrics": {
                "total_requests": metrics.get("total_requests", 0),
                "successful_requests": metrics.get("successful_requests", 0),
                "failed_requests": metrics.get("failed_requests", 0),
                "average_response_time": round(metrics.get("average_response_time", 0), 3)
            }
        }
        
        return web.json_response(health_status)
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return web.json_response(
            {"status": "unhealthy", "error": str(e)},
            status=500
        )

async def metrics_endpoint(request):
    """Detailed metrics endpoint"""
    try:
        metrics = perf_monitor.get_metrics()
        return web.json_response(metrics)
    except Exception as e:
        logger.error(f"Metrics endpoint failed: {e}")
        return web.json_response(
            {"error": str(e)},
            status=500
        )

def create_health_app():
    """Create health check web application"""
    app = web.Application()
    app.router.add_get('/health', health_check)
    app.router.add_get('/metrics', metrics_endpoint)
    return app