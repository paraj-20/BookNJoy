# Enhanced Bulk Slot Generation System

## Overview

The Enhanced Bulk Slot Generation System is a sophisticated slot creation system that allows administrators and owners to create multiple time slots across multiple units with advanced pricing options and flexible scheduling. This system is based on the successful implementation from the "nwe crucketklrhw" project but enhanced with additional features and improved logic.

## Key Features

### 🎯 **Multiple Pricing Modes**
- **Auto-pricing**: Uses existing pricing matrix
- **Manual pricing**: Set custom prices for different time periods
- **Template pricing**: Apply time-based multipliers to base rates

### ⏰ **Time-Based Slot Categorization**
- **Morning**: 6:00 AM - 11:59 AM
- **Afternoon**: 12:00 PM - 4:59 PM
- **Evening**: 5:00 PM - 7:59 PM
- **Night**: 8:00 PM - 5:59 AM

### 📅 **Flexible Scheduling**
- Date range selection
- Time range selection
- Multiple slot durations (1-4 hours)
- Weekday/Weekend filtering
- Skip existing slots option

### 🏢 **Multi-Unit Support**
- Create slots for multiple units simultaneously
- Unit-specific pricing
- Individual unit management

## System Architecture

### Models Used
- `Turf`: Turf facility
- `TurfUnit`: Individual units within a turf
- `Slot`: Time slots with pricing and availability
- `Session`: Time periods (Morning, Afternoon, Evening, Night)
- `DayType`: Day categories (Weekday, Weekend)

### Key Functions
- `_do_bulk_create()`: Main bulk creation function
- `calculate_slot_price()`: Price calculation based on mode
- `detect_session_for_time()`: Session detection based on time

## Usage Guide

### 1. Web Interface (Admin Dashboard)

#### Access the Bulk Slot Creation
1. Navigate to Admin Dashboard
2. Go to "Bulk Slots" section
3. Fill in the form with your requirements

#### Form Fields

**Basic Settings:**
- **Turf**: Select the turf facility
- **Units**: Choose one or more units
- **Start Date**: Beginning of slot creation period
- **End Date**: End of slot creation period
- **Start Time**: Daily start time (e.g., 06:00)
- **End Time**: Daily end time (e.g., 22:00)
- **Slot Duration**: Duration in minutes (60, 120, 180, 240)

**Day Type Options:**
- **Include Weekdays**: Create slots for Monday-Friday
- **Include Weekends**: Create slots for Saturday-Sunday

**Pricing Options:**
- **Pricing Mode**: Choose pricing strategy
- **Manual Prices**: Set custom prices for each time period

**Advanced Options:**
- **Skip Existing**: Avoid creating duplicate slots
- **Create Holiday Slots**: Special holiday pricing (future feature)

### 2. Management Command

Use the Django management command for automated slot creation:

```bash
python manage.py create_bulk_slots \
    --turf-id 1 \
    --unit-ids "1,2,3" \
    --start-date "2025-01-01" \
    --end-date "2025-01-31" \
    --start-time "06:00" \
    --end-time "22:00" \
    --duration 60 \
    --pricing-mode manual \
    --morning-price 80.0 \
    --afternoon-price 120.0 \
    --evening-price 150.0 \
    --night-price 200.0 \
    --include-weekdays \
    --include-weekends \
    --skip-existing
```

#### Command Options

**Required Parameters:**
- `--turf-id`: ID of the turf facility
- `--unit-ids`: Comma-separated list of unit IDs
- `--start-date`: Start date (YYYY-MM-DD)
- `--end-date`: End date (YYYY-MM-DD)

**Optional Parameters:**
- `--start-time`: Start time (HH:MM, default: 06:00)
- `--end-time`: End time (HH:MM, default: 22:00)
- `--duration`: Duration in minutes (default: 60)
- `--pricing-mode`: auto/manual/template (default: auto)
- `--morning-price`: Price for morning slots
- `--afternoon-price`: Price for afternoon slots
- `--evening-price`: Price for evening slots
- `--night-price`: Price for night slots
- `--include-weekdays`: Include weekdays (default: True)
- `--include-weekends`: Include weekends (default: True)
- `--skip-existing`: Skip existing slots (default: True)
- `--force`: Force creation even if slots exist

## Pricing Modes Explained

### 1. Auto-Pricing Mode
- Uses existing pricing matrix
- Respects unit-specific pricing rules
- Integrates with session and day type pricing
- **Best for**: Standard pricing scenarios

### 2. Manual Pricing Mode
- Set custom prices for each time period
- Overrides all other pricing rules
- Simple and direct pricing control
- **Best for**: Special events, promotions, or custom pricing

### 3. Template Pricing Mode
- Applies time-based multipliers to base rates
- Morning: Base rate (1.0x)
- Afternoon: 20% premium (1.2x)
- Evening: 50% premium (1.5x)
- Night: 80% premium (1.8x)
- Weekend: Additional 30% premium (1.3x)
- **Best for**: Dynamic pricing based on demand

## Time Period Definitions

| Period | Time Range | Default Multiplier |
|--------|------------|-------------------|
| Morning | 6:00 AM - 11:59 AM | 1.0x |
| Afternoon | 12:00 PM - 4:59 PM | 1.2x |
| Evening | 5:00 PM - 7:59 PM | 1.5x |
| Night | 8:00 PM - 5:59 AM | 1.8x |

## Examples

### Example 1: Standard Weekly Slots
```bash
# Create slots for next week with auto-pricing
python manage.py create_bulk_slots \
    --turf-id 1 \
    --unit-ids "1,2" \
    --start-date "2025-01-06" \
    --end-date "2025-01-12" \
    --start-time "06:00" \
    --end-time "22:00" \
    --duration 60 \
    --pricing-mode auto
```

### Example 2: Special Event Pricing
```bash
# Create slots for a special event with manual pricing
python manage.py create_bulk_slots \
    --turf-id 1 \
    --unit-ids "1,2,3" \
    --start-date "2025-01-15" \
    --end-date "2025-01-15" \
    --start-time "10:00" \
    --end-time "18:00" \
    --duration 120 \
    --pricing-mode manual \
    --morning-price 150.0 \
    --afternoon-price 200.0 \
    --evening-price 250.0
```

### Example 3: Weekend Only with Template Pricing
```bash
# Create weekend slots with template pricing
python manage.py create_bulk_slots \
    --turf-id 1 \
    --unit-ids "1" \
    --start-date "2025-01-01" \
    --end-date "2025-01-31" \
    --start-time "08:00" \
    --end-time "20:00" \
    --duration 60 \
    --pricing-mode template \
    --include-weekdays false \
    --include-weekends true
```

## Testing

### Run the Test Script
```bash
python test_enhanced_bulk_slots.py
```

The test script will:
1. Create test data (turf, units, sessions, day types)
2. Test all pricing modes
3. Verify slot creation and pricing
4. Test skip existing functionality
5. Test day type filtering

### Test Coverage
- ✅ Auto-pricing mode
- ✅ Manual pricing mode
- ✅ Template pricing mode
- ✅ Skip existing slots
- ✅ Day type filtering
- ✅ Multi-unit creation
- ✅ Time-based session detection

## Error Handling

### Common Issues and Solutions

1. **"Turf not found"**
   - Ensure the turf ID exists in the database
   - Check turf permissions

2. **"No units found"**
   - Verify unit IDs belong to the selected turf
   - Ensure units are active

3. **"Invalid date range"**
   - Start date must be before or equal to end date
   - Dates must be in YYYY-MM-DD format

4. **"Invalid time range"**
   - Start time must be before end time
   - Times must be in HH:MM format

5. **"No pricing set"**
   - For manual mode, at least one price must be set
   - Check pricing matrix configuration

## Performance Considerations

### Large Scale Operations
- For large date ranges, consider running during off-peak hours
- Use the management command for batch operations
- Monitor database performance during bulk creation

### Memory Usage
- The system processes slots in batches to manage memory
- Large operations are logged for monitoring

## Future Enhancements

### Planned Features
1. **Holiday Slot Creation**: Special pricing for holidays
2. **Recurring Slots**: Weekly/monthly recurring slot patterns
3. **Bulk Slot Templates**: Save and reuse slot configurations
4. **Advanced Pricing Rules**: More complex pricing algorithms
5. **Slot Analytics**: Reporting and analysis tools

### Integration Points
- Payment system integration
- Booking system synchronization
- Email notification system
- Calendar integration

## Support

For issues or questions:
1. Check the test script output
2. Review error messages in the logs
3. Verify data integrity in the database
4. Test with smaller date ranges first

## Changelog

### Version 2.0 (Current)
- Enhanced pricing modes (auto, manual, template)
- Improved time-based categorization
- Multi-unit support
- Skip existing slots functionality
- Management command support
- Comprehensive testing suite

### Version 1.0 (Previous)
- Basic bulk slot creation
- Simple pricing matrix integration
- Single unit support
- Web interface only

---

**Note**: This enhanced system maintains backward compatibility with existing slot data while providing new advanced features for better slot management and pricing control.
