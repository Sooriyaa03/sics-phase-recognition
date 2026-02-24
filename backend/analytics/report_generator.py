from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from io import BytesIO
from datetime import datetime
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')
from backend.analytics.clinical_reasons import CLINICAL_REASONS

def create_phase_chart(phases):
    """Generate phase duration bar chart"""
    fig, ax = plt.subplots(figsize=(6, 3))
    
    # Sort by duration
    sorted_phases = sorted(phases, key=lambda x: x['frames'], reverse=True)[:8]
    names = [p['name'][:20] for p in sorted_phases]
    frames = [p['frames'] for p in sorted_phases]
    
    ax.barh(names, frames, color='#4f46e5')
    ax.set_xlabel('Frames')
    ax.set_title('Phase Durations')
    plt.tight_layout()
    
    buf = BytesIO()
    plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
    buf.seek(0)
    plt.close()
    return buf

def create_efficiency_trend_chart(trend_data):
    """Generate efficiency trend line chart"""
    if not trend_data or len(trend_data) < 2:
        return None
    
    fig, ax = plt.subplots(figsize=(6, 2.5))
    ax.plot(range(1, len(trend_data) + 1), trend_data, marker='o', color='#4f46e5', linewidth=2)
    ax.set_xlabel('Surgery Number')
    ax.set_ylabel('Efficiency Score')
    ax.set_title('Efficiency Trend')
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    
    buf = BytesIO()
    plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
    buf.seek(0)
    plt.close()
    return buf

def get_efficiency_rating(score):
    """Convert efficiency score to rating"""
    if score >= 90:
        return "Excellent"
    elif score >= 75:
        return "Good"
    elif score >= 60:
        return "Moderate"
    else:
        return "Needs Review"

def generate_ai_insights(surgery, risks, relative_eff):
    """Generate AI insights based on surgery data"""
    insights = []
    
    # Check for prolonged phases
    sorted_phases = sorted(surgery['phases'], key=lambda x: x['frames'], reverse=True)
    if sorted_phases and sorted_phases[0]['percent'] > 30:
        insights.append(f"• {sorted_phases[0]['name']} phase dominated the procedure ({sorted_phases[0]['percent']}%)")
    
    # Workflow stability
    if len(surgery['predictions']) > 0:
        transitions = sum(1 for i in range(1, len(surgery['predictions'])) 
                         if surgery['predictions'][i] != surgery['predictions'][i-1])
        if transitions > 40:
            insights.append("• High phase switching detected - consider workflow optimization")
        elif transitions < 15:
            insights.append("• Stable workflow with minimal phase transitions")
    
    # Risk-based insights
    if risks:
        insights.append(f"• {len(risks)} workflow risk(s) detected requiring attention")
    
    # Relative efficiency insights
    if relative_eff:
        if relative_eff > 110:
            insights.append("• Significantly faster than average workflow")
        elif relative_eff < 90:
            insights.append("• Slower than average - review phase durations")
    
    return insights if insights else ["• Standard workflow execution"]

def generate_pdf_report(surgery, risks, averages, relative_eff, surgeon_avg, hospital_avg, efficiency_trend):
    """Generate comprehensive surgical report PDF"""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
    styles = getSampleStyleSheet()
    story = []
    
    # Custom styles
    title_style = ParagraphStyle('CustomTitle', parent=styles['Heading1'], fontSize=20, textColor=colors.HexColor('#1e40af'), alignment=TA_CENTER)
    heading_style = ParagraphStyle('CustomHeading', parent=styles['Heading2'], fontSize=14, textColor=colors.HexColor('#1e40af'), spaceAfter=6)
    
    # ========== HEADER ==========
    story.append(Paragraph("SURGICAL WORKFLOW ANALYSIS REPORT", title_style))
    story.append(Spacer(1, 0.2*inch))
    
    # Metadata table
    meta_data = [
        ['Case ID:', surgery['video_name'], 'Surgeon:', surgery['surgeon']],
        ['Report Date:', datetime.now().strftime('%Y-%m-%d %H:%M'), 'Total Frames:', str(surgery['total_frames'])]
    ]
    meta_table = Table(meta_data, colWidths=[1.2*inch, 2*inch, 1.2*inch, 2*inch])
    meta_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTNAME', (2, 0), (2, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 0.3*inch))
    
    # ========== SURGERY SUMMARY ==========
    story.append(Paragraph("Surgery Summary", heading_style))
    fps = 15
    duration_sec = surgery['total_frames'] / fps
    duration_min = int(duration_sec // 60)
    duration_sec_rem = int(duration_sec % 60)
    
    summary_text = f"""<b>Total Duration:</b> {duration_min}m {duration_sec_rem}s<br/>
    <b>Total Frames:</b> {surgery['total_frames']}<br/>
    <b>Phases Detected:</b> {len(surgery['phases'])}"""
    story.append(Paragraph(summary_text, styles['Normal']))
    story.append(Spacer(1, 0.2*inch))
    
    # ========== PHASE DISTRIBUTION ==========
    story.append(Paragraph("Phase Distribution", heading_style))
    phase_data = [['Phase', 'Frames', 'Duration', '% of Surgery']]
    for phase in sorted(surgery['phases'], key=lambda x: x['frames'], reverse=True):
        dur_sec = phase['frames'] / fps
        dur_str = f"{int(dur_sec//60)}m {int(dur_sec%60)}s"
        phase_data.append([phase['name'], str(phase['frames']), dur_str, f"{phase['percent']}%"])
    
    phase_table = Table(phase_data, colWidths=[2.5*inch, 1*inch, 1.2*inch, 1*inch])
    phase_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e40af')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f3f4f6')])
    ]))
    story.append(phase_table)
    story.append(Spacer(1, 0.2*inch))
    
    # Phase chart
    chart_buf = create_phase_chart(surgery['phases'])
    if chart_buf:
        story.append(Image(chart_buf, width=5*inch, height=2.5*inch))
        story.append(Spacer(1, 0.2*inch))
    
    # ========== WORKFLOW RISKS ==========
    story.append(Paragraph("Workflow Risk Alerts", heading_style))
    if risks:
        for risk in risks:
            story.append(Paragraph(f"⚠ {risk}", styles['Normal']))
    else:
        story.append(Paragraph("✓ No significant workflow risks detected", styles['Normal']))
    story.append(Spacer(1, 0.2*inch))
    
    # ========== RELATIVE EFFICIENCY ==========
    if relative_eff is not None:
        story.append(Paragraph("Relative Efficiency (vs Historical Average)", heading_style))
        rel_text = f"""<b>Score:</b> {relative_eff:.1f}%<br/>
        <b>Interpretation:</b> {'Faster than average' if relative_eff > 100 else 'Slower than average' if relative_eff < 100 else 'At average pace'}<br/>
        <i>100% = average, &gt;100% = faster, &lt;100% = slower</i>"""
        story.append(Paragraph(rel_text, styles['Normal']))
        story.append(Spacer(1, 0.2*inch))
    
    # ========== PHASE SWITCHES (PROFICIENCY) ==========
    story.append(Paragraph("Workflow Proficiency (Phase Switches)", heading_style))
    phase_switches = surgery.get('phase_switches', 0)
    phase_reps = surgery.get('phase_repetitions', {})
    
    # Calculate average if available
    from backend.analytics.surgery_store import SURGERY_DB
    from backend.analytics.dashboard_engine import compute_average_phase_switches
    avg_switches, avg_reps = compute_average_phase_switches(SURGERY_DB) if SURGERY_DB else (None, None)
    
    switch_text = f"<b>Phase Switches:</b> {phase_switches}"
    if avg_switches:
        switch_diff = ((phase_switches - avg_switches) / avg_switches) * 100
        switch_text += f" (Avg: {avg_switches})<br/>"
        if switch_diff > 15:
            switch_text += "<b>Assessment:</b> More switches than average - indicates less proficient workflow"
        elif switch_diff < -15:
            switch_text += "<b>Assessment:</b> Fewer switches than average - indicates more proficient workflow"
        else:
            switch_text += "<b>Assessment:</b> Average proficiency level"
    else:
        switch_text += "<br/><i>No baseline data for comparison</i>"
    
    story.append(Paragraph(switch_text, styles['Normal']))
    story.append(Spacer(1, 0.2*inch))
    
    # ========== SURGEON PERFORMANCE ==========
    if surgeon_avg is not None and hospital_avg is not None:
        story.append(Paragraph("Surgeon Performance Comparison", heading_style))
        perf_text = f"""<b>Surgeon Average:</b> {surgeon_avg:.1f}%<br/>
        <b>Hospital Average:</b> {hospital_avg:.1f}%"""
        story.append(Paragraph(perf_text, styles['Normal']))
        story.append(Spacer(1, 0.2*inch))
    
    # ========== EFFICIENCY TREND ==========
    if efficiency_trend and len(efficiency_trend) > 1:
        story.append(Paragraph("Efficiency Trend", heading_style))
        trend_buf = create_efficiency_trend_chart(efficiency_trend)
        if trend_buf:
            story.append(Image(trend_buf, width=5*inch, height=2*inch))
            story.append(Spacer(1, 0.2*inch))
    
    # ========== AI INSIGHTS ==========
    story.append(Paragraph("AI Insights", heading_style))
    insights = generate_ai_insights(surgery, risks, relative_eff)
    for insight in insights:
        story.append(Paragraph(insight, styles['Normal']))
    story.append(Spacer(1, 0.2*inch))
    
    # ========== CLINICAL INSIGHTS ==========
    if averages:
        prolonged_phases = []
        for phase in surgery['phases']:
            # Normalize phase name for comparison
            phase_name_normalized = phase['name'].lower().replace(' ', '_')
            
            # Check all possible variations
            avg_frames = None
            for avg_key in averages.keys():
                if avg_key.lower().replace(' ', '_') == phase_name_normalized:
                    avg_frames = averages[avg_key]
                    break
            
            if avg_frames and avg_frames > 0:
                diff_pct = ((phase['frames'] - avg_frames) / avg_frames) * 100
                if diff_pct > 15:
                    prolonged_phases.append((phase_name_normalized, phase['name'], diff_pct))
        
        if prolonged_phases:
            story.append(Paragraph("Clinical Insights - Prolonged Phases", heading_style))
            for phase_normalized, phase_display, diff_pct in prolonged_phases:
                if phase_normalized in CLINICAL_REASONS:
                    clinical = CLINICAL_REASONS[phase_normalized]
                    story.append(Paragraph(f"<b>{clinical['title']}</b> (+{diff_pct:.0f}%)", styles['Normal']))
                    story.append(Paragraph("Possible reasons:", styles['Normal']))
                    for reason in clinical['reasons']:
                        story.append(Paragraph(f"  • {reason}", styles['Normal']))
                    if 'note' in clinical:
                        story.append(Paragraph(f"  <i>{clinical['note']}</i>", styles['Normal']))
                    story.append(Spacer(1, 0.1*inch))
    
    # Build PDF
    doc.build(story)
    buffer.seek(0)
    return buffer
