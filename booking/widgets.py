# booking/widgets.py
from django import forms
from django.utils.safestring import mark_safe


class Time24HourWidget(forms.Widget):
    """Custom time widget that displays 24-hour format (0:00 to 24:00) using select dropdowns"""
    
    def __init__(self, attrs=None, max_hour=24):
        default_attrs = {'class': 'time-24hour-widget'}
        if attrs:
            default_attrs.update(attrs)
        super().__init__(default_attrs)
        self.max_hour = max_hour  # Maximum hour to show (24 for start_time, 23 for end_time)
    
    def format_value(self, value):
        """Format time value for display"""
        if value is None:
            return '00:00'
        if isinstance(value, str):
            # Handle '24:00' specially
            if value == '24:00':
                return '24:00'
            return value
        # Assume it's a time object
        return value.strftime('%H:%M')
    
    def render(self, name, value, attrs=None, renderer=None):
        """Render the widget as select dropdowns for hours and minutes"""
        if attrs is None:
            attrs = {}
        
        # Parse the time value
        hour = 0
        minute = 0
        
        if value:
            if isinstance(value, str):
                if value == '24:00':
                    hour = 24
                    minute = 0
                elif ':' in value:
                    parts = value.split(':')
                    hour = int(parts[0]) if parts[0] else 0
                    minute = int(parts[1]) if len(parts) > 1 and parts[1] else 0
            elif hasattr(value, 'hour') and hasattr(value, 'minute'):
                hour = value.hour
                minute = value.minute
        
        # Generate hour options (0 to max_hour)
        # Cap hour at max_hour if it exceeds (e.g., if value is 24:00 but max_hour is 23)
        if hour > self.max_hour:
            hour = self.max_hour
            minute = 59  # If capping to 23, set minute to 59 for 23:59
        
        hour_options = ''.join([
            f'<option value="{h:02d}" {"selected" if h == hour else ""}>{h:02d}</option>'
            for h in range(0, self.max_hour + 1)  # 0 to max_hour
        ])
        
        # Generate minute options (0-59, in 15-minute intervals or all minutes)
        minute_options = ''.join([
            f'<option value="{m:02d}" {"selected" if m == minute else ""}">{m:02d}</option>'
            for m in range(0, 60)  # 0 to 59
        ])
        
        # Get widget ID
        widget_id = attrs.get('id', name)
        base_class = attrs.get('class', '')
        
        html = f'''
        <div class="time-24hour-widget-container flex gap-2 items-center {base_class}">
            <select name="{name}_hour" id="{widget_id}_hour" class="w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200" required>
                {hour_options}
            </select>
            <span class="text-gray-600 font-medium">:</span>
            <select name="{name}_minute" id="{widget_id}_minute" class="w-full px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200" required>
                {minute_options}
            </select>
            <input type="hidden" name="{name}" id="{widget_id}" value="{hour:02d}:{minute:02d}">
        </div>
        <script>
        (function() {{
            const hourSelect = document.getElementById('{widget_id}_hour');
            const minuteSelect = document.getElementById('{widget_id}_minute');
            const hiddenInput = document.getElementById('{widget_id}');
            
            function updateHiddenInput() {{
                const hour = hourSelect.value;
                const minute = minuteSelect.value;
                hiddenInput.value = hour + ':' + minute;
            }}
            
            hourSelect.addEventListener('change', updateHiddenInput);
            minuteSelect.addEventListener('change', updateHiddenInput);
        }})();
        </script>
        '''
        
        return mark_safe(html)
    
    def value_from_datadict(self, data, files, name):
        """Extract time value from form data"""
        # Try to get from the hidden input first
        time_value = data.get(name)
        if time_value:
            return time_value
        
        # Otherwise, construct from hour and minute
        hour = data.get(f'{name}_hour', '0')
        minute = data.get(f'{name}_minute', '0')
        
        try:
            hour = int(hour)
            minute = int(minute)
            
            # Validate
            if hour < 0 or hour > 24:
                hour = 0
            if minute < 0 or minute > 59:
                minute = 0
            
            # Format as HH:MM
            return f"{hour:02d}:{minute:02d}"
        except (ValueError, TypeError):
            return '00:00'
    
    class Media:
        css = {}
        js = []

