# Surgical Report Generation - Implementation Summary

## Dependencies Required

Install these Python packages:
```bash
pip install reportlab matplotlib
```

## Backend Structure

### Files Created/Modified:

1. **backend/analytics/report_generator.py**
   - Comprehensive PDF generation with ReportLab
   - Matplotlib chart generation (phase durations, efficiency trend)
   - AI insights generation based on surgery data

2. **backend/router/report_router.py**
   - Single endpoint: GET /report/generate/{video_name}
   - Integrates all analytics functions
   - Returns PDF as downloadable file

3. **backend/app.py**
   - Already includes report_router

## Frontend Structure

### Files Modified:

1. **frontend/src/components/Report.jsx**
   - Clean UI showing report contents
   - Single download button
   - Error handling

2. **frontend/src/App.jsx**
   - Already includes Report tab

## API Endpoint

### GET /report/generate/{video_name}

**Response**: PDF file download

**Example Usage**:
```javascript
const res = await fetch(`http://127.0.0.1:8000/report/generate/BL_0101`);
const blob = await res.blob();
// Download file
```

## PDF Report Contents

✅ **Header Section**
- System title
- Case ID / Video name
- Surgeon name
- Report date
- Total frames

✅ **Surgery Summary**
- Total duration (minutes:seconds)
- Total frames
- Number of phases detected

✅ **Phase Distribution**
- Table with: Phase | Frames | Duration | % of Surgery
- Bar chart visualization (top 8 phases)

✅ **Workflow Risk Alerts**
- Lists phases exceeding safe thresholds
- Uses existing detect_risks() function

✅ **Workflow Efficiency**
- Score (0-100)
- Rating: Excellent / Good / Moderate / Needs Review

✅ **Relative Efficiency**
- Comparison vs historical average
- Interpretation (faster/slower/average)
- Excludes background phase

✅ **Surgeon Performance**
- Surgeon average efficiency
- Hospital average efficiency

✅ **Efficiency Trend**
- Line chart showing trend across surgeries
- Only shown if 2+ surgeries exist

✅ **AI Insights**
- Prolonged phase detection
- Workflow stability analysis
- Risk-based insights
- Efficiency recommendations

## Analytics Integration

Reuses existing functions:
- `compute_average_phase_durations()` - from dashboard_engine
- `compute_relative_efficiency()` - from dashboard_engine
- `compute_surgeon_relative_performance()` - from dashboard_engine
- `detect_risks()` - from risk_detection
- Efficiency scores from surgery storage

## Safety Features

✅ Background phase excluded from efficiency metrics
✅ Handles missing historical data gracefully
✅ Safe division (checks for zero)
✅ Fallback messages when data insufficient

## Usage Flow

1. User runs prediction on video
2. Surgery stored in SURGERY_DB
3. User clicks "Report" tab
4. Clicks "Download Surgical Report"
5. PDF generated with all analytics
6. File downloads automatically

## File Naming

Downloaded file: `{video_name}_surgical_report.pdf`
Example: `BL_0101_surgical_report.pdf`

## Notes

- Charts generated as PNG images embedded in PDF
- Professional styling with blue theme (#1e40af)
- Alternating row colors in tables
- All durations shown in minutes:seconds format
- FPS assumed as 15 (from config)
