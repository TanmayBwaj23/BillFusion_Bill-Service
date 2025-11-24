import os
import pandas as pd
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from app.schemas.employee_schema import EmployeeExportRequest

class ExportService:
    @staticmethod
    def generate_excel_report(data: dict, file_path: str):
        """Generate Excel report from employee data"""
        
        # Create a Pandas Excel writer using XlsxWriter as the engine
        with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
            
            # Summary Sheet
            summary_data = {
                'Metric': ['Total Trips', 'Total Incentives', 'Extra Hours', 'Working Days'],
                'Value': [
                    data['summary']['total_trips'],
                    data['summary']['total_incentives'],
                    data['summary']['extra_hours'],
                    data['summary']['working_days']
                ]
            }
            pd.DataFrame(summary_data).to_excel(writer, sheet_name='Summary', index=False)
            
            # Trips Sheet
            if 'trips' in data and data['trips']:
                trips_df = pd.DataFrame(data['trips'])
                # Flatten nested structures if necessary or select specific columns
                # For simplicity, we'll assume the data is already somewhat flat or we select key columns
                
                # Transform for better readability
                formatted_trips = []
                for trip in data['trips']:
                    formatted_trips.append({
                        'Date': trip['date'],
                        'Time': trip['time'],
                        'Vendor': trip['vendor']['name'],
                        'Pickup': trip['route']['pickup'],
                        'Drop': trip['route']['drop'],
                        'Distance (km)': trip['route']['distance'],
                        'Duration (min)': trip['timing']['actual_duration'],
                        'Incentive': trip['incentives']['total'],
                        'Status': trip['status']
                    })
                
                pd.DataFrame(formatted_trips).to_excel(writer, sheet_name='Trips', index=False)
            
            # Breakdown Sheet
            breakdown_data = {
                'Category': list(data['breakdown'].keys()),
                'Amount': list(data['breakdown'].values())
            }
            pd.DataFrame(breakdown_data).to_excel(writer, sheet_name='Incentive Breakdown', index=False)

    @staticmethod
    def generate_pdf_report(data: dict, file_path: str):
        """Generate PDF report from employee data"""
        
        doc = SimpleDocTemplate(file_path, pagesize=letter)
        elements = []
        styles = getSampleStyleSheet()
        
        # Title
        title_style = styles['Heading1']
        title_style.alignment = 1 # Center
        elements.append(Paragraph(f"Employee Monthly Report - {data['month']}", title_style))
        elements.append(Spacer(1, 20))
        
        # Employee Info
        elements.append(Paragraph(f"Employee: {data['employee']['name']} ({data['employee']['emp_id']})", styles['Normal']))
        elements.append(Paragraph(f"Department: {data['employee']['department']}", styles['Normal']))
        elements.append(Paragraph(f"Company: {data['employee']['company']}", styles['Normal']))
        elements.append(Spacer(1, 20))
        
        # Summary Table
        elements.append(Paragraph("Summary", styles['Heading2']))
        summary_data = [
            ['Metric', 'Value'],
            ['Total Trips', str(data['summary']['total_trips'])],
            ['Total Incentives', f"${data['summary']['total_incentives']:.2f}"],
            ['Extra Hours', str(data['summary']['extra_hours'])],
            ['Working Days', str(data['summary']['working_days'])]
        ]
        
        t = Table(summary_data)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(t)
        elements.append(Spacer(1, 20))
        
        # Breakdown Table
        elements.append(Paragraph("Incentive Breakdown", styles['Heading2']))
        breakdown_data = [['Category', 'Amount']]
        for key, value in data['breakdown'].items():
            breakdown_data.append([key.replace('_', ' ').title(), f"${value:.2f}"])
            
        t2 = Table(breakdown_data)
        t2.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(t2)
        
        # Build PDF
        doc.build(elements)
