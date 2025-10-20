# booking/progress_tracker.py
import json
import time
from django.core.cache import cache
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

class ProgressTracker:
    """Track progress of long-running operations"""
    
    @staticmethod
    def create_progress(operation_id, total_steps, operation_name="Operation"):
        """Create a new progress tracking session"""
        progress_data = {
            'operation_id': operation_id,
            'total_steps': total_steps,
            'current_step': 0,
            'operation_name': operation_name,
            'status': 'running',  # running, completed, error
            'start_time': time.time(),
            'current_step_name': 'Starting...',
            'error_message': None,
            'result_data': None
        }
        
        # Store in cache for 1 hour
        cache.set(f'progress_{operation_id}', progress_data, 3600)
        logger.info(f"Created progress tracker for {operation_name} (ID: {operation_id})")
        return progress_data
    
    @staticmethod
    def update_progress(operation_id, current_step, step_name="Processing...", result_data=None):
        """Update progress for an operation"""
        progress_data = cache.get(f'progress_{operation_id}')
        if not progress_data:
            logger.warning(f"Progress data not found for operation {operation_id}")
            return None
        
        progress_data['current_step'] = current_step
        progress_data['current_step_name'] = step_name
        if result_data:
            progress_data['result_data'] = result_data
        
        # Calculate percentage
        if progress_data['total_steps'] > 0:
            progress_data['percentage'] = min(100, (current_step / progress_data['total_steps']) * 100)
        else:
            progress_data['percentage'] = 0
        
        # Update cache
        cache.set(f'progress_{operation_id}', progress_data, 3600)
        logger.debug(f"Updated progress for {operation_id}: {current_step}/{progress_data['total_steps']} ({progress_data['percentage']:.1f}%)")
        return progress_data
    
    @staticmethod
    def complete_progress(operation_id, result_data=None, success_message="Operation completed successfully"):
        """Mark operation as completed"""
        progress_data = cache.get(f'progress_{operation_id}')
        if not progress_data:
            logger.warning(f"Progress data not found for operation {operation_id}")
            return None
        
        progress_data['status'] = 'completed'
        progress_data['current_step'] = progress_data['total_steps']
        progress_data['percentage'] = 100
        progress_data['current_step_name'] = success_message
        progress_data['end_time'] = time.time()
        progress_data['duration'] = progress_data['end_time'] - progress_data['start_time']
        
        if result_data:
            progress_data['result_data'] = result_data
        
        # Update cache
        cache.set(f'progress_{operation_id}', progress_data, 3600)
        logger.info(f"Completed progress for {operation_id} in {progress_data['duration']:.2f} seconds")
        return progress_data
    
    @staticmethod
    def error_progress(operation_id, error_message):
        """Mark operation as failed"""
        progress_data = cache.get(f'progress_{operation_id}')
        if not progress_data:
            logger.warning(f"Progress data not found for operation {operation_id}")
            return None
        
        progress_data['status'] = 'error'
        progress_data['error_message'] = error_message
        progress_data['end_time'] = time.time()
        progress_data['duration'] = progress_data['end_time'] - progress_data['start_time']
        
        # Update cache
        cache.set(f'progress_{operation_id}', progress_data, 3600)
        logger.error(f"Error in progress for {operation_id}: {error_message}")
        return progress_data
    
    @staticmethod
    def get_progress(operation_id):
        """Get current progress for an operation"""
        progress_data = cache.get(f'progress_{operation_id}')
        if not progress_data:
            return None
        
        # Calculate elapsed time
        if progress_data['status'] == 'running':
            progress_data['elapsed_time'] = time.time() - progress_data['start_time']
        
        return progress_data
    
    @staticmethod
    def cleanup_progress(operation_id):
        """Remove progress data from cache"""
        cache.delete(f'progress_{operation_id}')
        logger.info(f"Cleaned up progress data for {operation_id}")
