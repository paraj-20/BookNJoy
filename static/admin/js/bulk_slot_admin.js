// Bulk Slot Admin JavaScript
document.addEventListener('DOMContentLoaded', function() {
    const createBulkCheckbox = document.getElementById('id_create_bulk');
    const bulkFields = document.querySelectorAll('.field-start_date, .field-end_date, .field-slot_duration, .field-include_weekdays, .field-include_weekends');
    const smartDistributionCheckbox = document.getElementById('id_smart_distribution');
    const manualOverrideCheckbox = document.getElementById('id_manual_override');
    const manualOverrideFields = document.querySelectorAll('.field-session, .field-day_type');
    
    // Function to toggle bulk fields visibility and requirements
    function toggleBulkFields() {
        const isChecked = createBulkCheckbox.checked;
        
        // Toggle bulk creation fields
        bulkFields.forEach(field => {
            if (isChecked) {
                field.style.display = 'block';
                // Make bulk fields required when checked
                const inputs = field.querySelectorAll('input, select');
                inputs.forEach(input => {
                    if (input.name.includes('start_date') || input.name.includes('end_date') || input.name.includes('slot_duration')) {
                        input.required = true;
                    }
                });
            } else {
                field.style.display = 'none';
                // Remove required attribute when unchecked
                const inputs = field.querySelectorAll('input, select');
                inputs.forEach(input => {
                    input.required = false;
                });
            }
        });
        
        // Toggle single slot fields (Date field specifically)
        const dateField = document.querySelector('.field-date');
        
        if (dateField) {
            const dateInput = dateField.querySelector('input');
            const dateLabel = dateField.querySelector('label');
            
            if (isChecked) {
                // Bulk creation: Hide date field and remove required
                dateField.style.display = 'none';
                if (dateInput) dateInput.required = false;
                if (dateLabel) {
                    // Remove red asterisk
                    dateLabel.innerHTML = dateLabel.innerHTML.replace(' <span style="color: red;">*</span>', '');
                }
            } else {
                // Single slot: Show date field and make required
                dateField.style.display = 'block';
                if (dateInput) dateInput.required = true;
                if (dateLabel && !dateLabel.innerHTML.includes('*')) {
                    // Add red asterisk back
                    dateLabel.innerHTML += ' <span style="color: red;">*</span>';
                }
            }
        }
        
        // Update help text for Turf and Unit fields based on mode
        const turfField = document.querySelector('.field-turf');
        const unitField = document.querySelector('.field-unit');
        
        if (turfField) {
            const turfHelpText = turfField.querySelector('.help');
            if (turfHelpText) {
                if (isChecked) {
                    turfHelpText.innerHTML = '<strong>Step 1:</strong> Select the turf for bulk slot creation.';
                } else {
                    turfHelpText.innerHTML = '<strong>Step 1:</strong> Select the turf first, then the unit will be populated.';
                }
            }
        }
        
        if (unitField) {
            const unitHelpText = unitField.querySelector('.help');
            if (unitHelpText) {
                if (isChecked) {
                    unitHelpText.innerHTML = '<strong>Step 2:</strong> Select the unit for bulk slot creation.';
                } else {
                    unitHelpText.innerHTML = '<strong>Step 2:</strong> Select the playing unit (required)';
                }
            }
        }
    }
    
    // Function to toggle manual override fields
    function toggleManualOverrideFields() {
        const isManualOverride = manualOverrideCheckbox.checked;
        const isSmartDistribution = smartDistributionCheckbox.checked;
        
        manualOverrideFields.forEach(field => {
            if (isManualOverride && !isSmartDistribution) {
                field.style.display = 'block';
                // Make fields required when manual override is enabled
                const inputs = field.querySelectorAll('input, select');
                inputs.forEach(input => {
                    input.required = true;
                });
            } else {
                field.style.display = 'none';
                // Remove required attribute when manual override is disabled
                const inputs = field.querySelectorAll('input, select');
                inputs.forEach(input => {
                    input.required = false;
                });
            }
        });
    }
    
    // Add event listeners
    if (createBulkCheckbox) {
        createBulkCheckbox.addEventListener('change', toggleBulkFields);
        toggleBulkFields(); // Initial state
    }
    
    if (smartDistributionCheckbox) {
        smartDistributionCheckbox.addEventListener('change', function() {
            if (this.checked) {
                manualOverrideCheckbox.checked = false;
            }
            toggleManualOverrideFields();
        });
    }
    
    if (manualOverrideCheckbox) {
        manualOverrideCheckbox.addEventListener('change', function() {
            if (this.checked) {
                smartDistributionCheckbox.checked = false;
            }
            toggleManualOverrideFields();
        });
    }
    
    // Initial state for manual override fields
    toggleManualOverrideFields();
    
    // Method to load units for a specific turf
    window.loadUnitsForTurf = function(turfId) {
        if (turfId) {
            fetch(`/api/turf/${turfId}/units/`)
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        const unitSelect = document.getElementById('id_unit');
                        if (unitSelect) {
                            // Clear current options
                            unitSelect.innerHTML = '<option value="">---------</option>';
                            
                            // Add new options
                            data.units.forEach(unit => {
                                const option = document.createElement('option');
                                option.value = unit.id;
                                option.textContent = unit.name;
                                unitSelect.appendChild(option);
                            });
                        }
                    }
                })
                .catch(error => {
                    console.error('Error loading units:', error);
                });
        }
    };
    
    // Add visual indicators for required fields (only for visible fields)
    function updateRequiredFieldIndicators() {
        const requiredFields = document.querySelectorAll('.field-unit, .field-date, .field-start_time, .field-end_time');
        requiredFields.forEach(field => {
            if (field.style.display !== 'none') { // Only for visible fields
                const label = field.querySelector('label');
                if (label && !label.innerHTML.includes('*')) {
                    label.innerHTML += ' <span style="color: red;">*</span>';
                }
            }
        });
    }
    
    // Update indicators after toggling
    setTimeout(updateRequiredFieldIndicators, 100);
    
    // Add help text for better guidance
    const turfField = document.querySelector('.field-turf');
    if (turfField) {
        const helpText = document.createElement('p');
        helpText.className = 'help';
        helpText.innerHTML = '<strong>Step 1:</strong> Select the turf first, then the unit will be populated.';
        helpText.style.color = '#666';
        helpText.style.fontSize = '12px';
        helpText.style.marginTop = '5px';
        turfField.appendChild(helpText);
    }
    
    // Add smart distribution info
    const timeSettingsSection = document.querySelector('.field-start_time');
    if (timeSettingsSection) {
        const timeSettingsRow = timeSettingsSection.closest('.form-row');
        if (timeSettingsRow) {
            const smartInfo = document.createElement('p');
            smartInfo.className = 'help';
            smartInfo.innerHTML = '<strong>💡 Smart Distribution:</strong> Sessions (Morning/Afternoon/Evening/Night) and Day Types (Weekday/Weekend) will be automatically detected from your time and date selections.';
            smartInfo.style.color = '#28a745';
            smartInfo.style.fontSize = '12px';
            smartInfo.style.marginTop = '5px';
            smartInfo.style.fontWeight = 'bold';
            timeSettingsRow.appendChild(smartInfo);
        }
    }
    
    // Dynamic unit loading based on turf selection
    const turfSelect = document.getElementById('id_turf');
    const unitSelect = document.getElementById('id_unit');
    
    if (turfSelect && unitSelect) {
        turfSelect.addEventListener('change', function() {
            const turfId = this.value;
            if (turfId) {
                // Clear current unit selection
                unitSelect.innerHTML = '<option value="">---------</option>';
                
                // Use the global function to load units
                window.loadUnitsForTurf(turfId);
            } else {
                // Clear units if no turf selected
                unitSelect.innerHTML = '<option value="">---------</option>';
            }
        });
    }
    
    // Add form validation hints
    const form = document.querySelector('form');
    if (form) {
        form.addEventListener('submit', function(e) {
            const createBulk = createBulkCheckbox.checked;
            const isManualOverride = manualOverrideCheckbox.checked;
            
            if (createBulk) {
                // Validate bulk creation fields
                const startDate = document.getElementById('id_start_date').value;
                const endDate = document.getElementById('id_end_date').value;
                const slotDuration = document.getElementById('id_slot_duration').value;
                
                if (!startDate || !endDate || !slotDuration) {
                    e.preventDefault();
                    alert('Please fill in all required fields for bulk creation:\n- Start Date\n- End Date\n- Slot Duration');
                    return false;
                }
                
                if (new Date(startDate) >= new Date(endDate)) {
                    e.preventDefault();
                    alert('End Date must be after Start Date');
                    return false;
                }
            } else {
                // Validate single slot fields
                const unit = document.getElementById('id_unit').value;
                const date = document.getElementById('id_date').value;
                const startTime = document.getElementById('id_start_time').value;
                const endTime = document.getElementById('id_end_time').value;
                
                if (!unit || !date || !startTime || !endTime) {
                    e.preventDefault();
                    alert('Please fill in all required fields for single slot creation:\n- Unit\n- Date\n- Start Time\n- End Time');
                    return false;
                }
                
                // Validate manual override fields if enabled
                if (isManualOverride) {
                    const session = document.getElementById('id_session').value;
                    const dayType = document.getElementById('id_day_type').value;
                    
                    if (!session || !dayType) {
                        e.preventDefault();
                        alert('Please fill in all required fields for manual override:\n- Session\n- Day Type');
                        return false;
                    }
                }
            }
        });
    }
    
    // Add preview functionality for smart distribution
    const startTimeInput = document.getElementById('id_start_time');
    const endTimeInput = document.getElementById('id_end_time');
    const dateInput = document.getElementById('id_date');
    
    function updateSmartDistributionPreview() {
        const startTime = startTimeInput.value;
        const endTime = endTimeInput.value;
        const date = dateInput.value;
        
        if (startTime && endTime && date && smartDistributionCheckbox.checked) {
            // Create preview element
            let previewElement = document.getElementById('smart-distribution-preview');
            if (!previewElement) {
                previewElement = document.createElement('div');
                previewElement.id = 'smart-distribution-preview';
                previewElement.style.cssText = 'background: #e8f5e8; border: 1px solid #28a745; border-radius: 4px; padding: 10px; margin: 10px 0; font-size: 12px;';
                const timeSettingsRow = timeSettingsSection.closest('.form-row');
                if (timeSettingsRow) {
                    timeSettingsRow.appendChild(previewElement);
                }
            }
            
            // Calculate preview info
            const startHour = parseInt(startTime.split(':')[0]);
            const endHour = parseInt(endTime.split(':')[0]);
            const selectedDate = new Date(date);
            const isWeekend = selectedDate.getDay() === 0 || selectedDate.getDay() === 6;
            
            let sessionInfo = '';
            if (startHour >= 5 && startHour < 12) sessionInfo = '🌅 Morning (05:00-12:00)';
            else if (startHour >= 12 && startHour < 17) sessionInfo = '☀️ Afternoon (12:00-17:00)';
            else if (startHour >= 17 && startHour < 21) sessionInfo = '🌆 Evening (17:00-21:00)';
            else if (startHour >= 21) sessionInfo = '🌙 Night (21:00-23:59)';
            else sessionInfo = '🌅 Morning (default)';
            
            const dayTypeInfo = isWeekend ? '🏖️ Weekend' : '💼 Weekday';
            
            previewElement.innerHTML = `
                <strong>🎯 Smart Distribution Preview:</strong><br>
                📅 Date: ${date} → ${dayTypeInfo}<br>
                ⏰ Start Time: ${startTime} → ${sessionInfo}<br>
                💰 Pricing: Will use ${dayTypeInfo} rates for ${sessionInfo} session
            `;
        }
    }
    
    // Add event listeners for preview updates
    if (startTimeInput) startTimeInput.addEventListener('change', updateSmartDistributionPreview);
    if (endTimeInput) endTimeInput.addEventListener('change', updateSmartDistributionPreview);
    if (dateInput) dateInput.addEventListener('change', updateSmartDistributionPreview);
    
    // Initial preview
    updateSmartDistributionPreview();
});
