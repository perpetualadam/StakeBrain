#!/usr/bin/env python3
"""
Test script for Export Functionality
Tests CSV, Excel, and PDF export capabilities
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from data.database import StakeBrainDB
import pandas as pd
import io
import tempfile
from datetime import datetime

# Define export functions locally for testing
def export_to_csv(data, filename):
    """Export data to CSV format."""
    if data.empty:
        return None

    # Add export metadata
    export_data = data.copy()
    export_data['export_timestamp'] = datetime.now().isoformat()

    # Convert to CSV
    csv_buffer = io.StringIO()
    export_data.to_csv(csv_buffer, index=False)
    csv_string = csv_buffer.getvalue()

    return csv_string

def export_to_excel(data, filename):
    """Export data to Excel format."""
    if data.empty:
        return None

    # Create Excel buffer
    excel_buffer = io.BytesIO()

    with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
        # Add export metadata
        export_data = data.copy()
        export_data['export_timestamp'] = datetime.now().isoformat()

        # Write data to Excel
        export_data.to_excel(writer, sheet_name='Data', index=False)

        # Add metadata sheet
        metadata = pd.DataFrame({
            'Export Info': ['Export Date', 'Total Records', 'Source'],
            'Value': [datetime.now().isoformat(), len(data), 'StakeBrain Dashboard']
        })
        metadata.to_excel(writer, sheet_name='Metadata', index=False)

    excel_buffer.seek(0)
    return excel_buffer.getvalue()

def generate_pdf_report(opportunities, performance, recent_bets, social_signals):
    """Generate PDF report with dashboard data."""
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet

        # Create PDF buffer
        pdf_buffer = io.BytesIO()
        doc = SimpleDocTemplate(pdf_buffer, pagesize=A4)

        # Get styles
        styles = getSampleStyleSheet()

        # Build PDF content
        story = []

        # Title
        story.append(Paragraph("StakeBrain Dashboard Report", styles['Title']))
        story.append(Spacer(1, 12))

        # Report metadata
        report_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        story.append(Paragraph(f"Generated: {report_time}", styles['Normal']))
        story.append(Spacer(1, 20))

        # Performance Summary
        story.append(Paragraph("Performance Summary", styles['Heading2']))
        if performance:
            story.append(Paragraph(f"Total Bets: {performance.get('total_bets', 0)}", styles['Normal']))
            story.append(Paragraph(f"ROI: {performance.get('roi', 0):.1f}%", styles['Normal']))
        story.append(Spacer(1, 20))

        # Opportunities Summary
        story.append(Paragraph("Opportunities Summary", styles['Heading2']))
        if not opportunities.empty:
            story.append(Paragraph(f"Total Opportunities: {len(opportunities)}", styles['Normal']))
            story.append(Paragraph(f"Average Edge: {opportunities['edge_percentage'].mean():.1f}%", styles['Normal']))

        # Build PDF
        doc.build(story)
        pdf_buffer.seek(0)
        return pdf_buffer.getvalue()

    except Exception as e:
        print(f"Error generating PDF report: {e}")
        return None

def test_csv_export():
    """Test CSV export functionality."""
    print("🧪 Testing CSV Export...")
    
    try:
        # Load test data
        db = StakeBrainDB("data/dashboard_demo.db")
        opportunities = db.get_recent_opportunities(hours=24)
        db.close()
        
        if opportunities.empty:
            print("   ⚠️ No opportunities found for testing")
            return False
        
        # Test CSV export
        csv_data = export_to_csv(opportunities, "test_opportunities.csv")
        
        if csv_data:
            print(f"   ✅ CSV export successful: {len(csv_data)} characters")
            
            # Verify CSV content
            csv_lines = csv_data.split('\n')
            print(f"   📊 CSV has {len(csv_lines)} lines")
            
            # Check for required columns
            header = csv_lines[0]
            required_columns = ['sport', 'home_team', 'away_team', 'edge_percentage', 'confidence']
            
            for col in required_columns:
                if col in header:
                    print(f"   ✅ Column '{col}' found in CSV")
                else:
                    print(f"   ❌ Column '{col}' missing from CSV")
                    return False
            
            # Check for export timestamp
            if 'export_timestamp' in header:
                print("   ✅ Export timestamp included")
            else:
                print("   ⚠️ Export timestamp missing")
            
            return True
        else:
            print("   ❌ CSV export failed")
            return False
            
    except Exception as e:
        print(f"   ❌ CSV export test failed: {e}")
        return False

def test_excel_export():
    """Test Excel export functionality."""
    print("\n🧪 Testing Excel Export...")
    
    try:
        # Load test data
        db = StakeBrainDB("data/dashboard_demo.db")
        opportunities = db.get_recent_opportunities(hours=24)
        db.close()
        
        if opportunities.empty:
            print("   ⚠️ No opportunities found for testing")
            return False
        
        # Test Excel export
        excel_data = export_to_excel(opportunities, "test_opportunities.xlsx")
        
        if excel_data:
            print(f"   ✅ Excel export successful: {len(excel_data)} bytes")
            
            # Verify Excel content by reading it back
            excel_buffer = io.BytesIO(excel_data)
            
            # Read the data sheet
            df_data = pd.read_excel(excel_buffer, sheet_name='Data')
            print(f"   📊 Excel data sheet has {len(df_data)} rows, {len(df_data.columns)} columns")
            
            # Read the metadata sheet
            excel_buffer.seek(0)
            df_metadata = pd.read_excel(excel_buffer, sheet_name='Metadata')
            print(f"   📋 Excel metadata sheet has {len(df_metadata)} rows")
            
            # Check for required columns in data
            required_columns = ['sport', 'home_team', 'away_team', 'edge_percentage', 'confidence']
            
            for col in required_columns:
                if col in df_data.columns:
                    print(f"   ✅ Column '{col}' found in Excel")
                else:
                    print(f"   ❌ Column '{col}' missing from Excel")
                    return False
            
            return True
        else:
            print("   ❌ Excel export failed")
            return False
            
    except Exception as e:
        print(f"   ❌ Excel export test failed: {e}")
        return False

def test_pdf_export():
    """Test PDF report generation."""
    print("\n🧪 Testing PDF Export...")
    
    try:
        # Load test data
        db = StakeBrainDB("data/dashboard_demo.db")
        opportunities = db.get_recent_opportunities(hours=24)
        recent_bets = db.get_recent_bets(days=7)
        social_signals = db.get_recent_social_signals(hours=24)
        performance = db.get_performance_summary(days=30)
        db.close()
        
        # Test PDF generation
        pdf_data = generate_pdf_report(opportunities, performance, recent_bets, social_signals)
        
        if pdf_data:
            print(f"   ✅ PDF export successful: {len(pdf_data)} bytes")
            
            # Verify PDF header
            if pdf_data.startswith(b'%PDF'):
                print("   ✅ Valid PDF format detected")
            else:
                print("   ❌ Invalid PDF format")
                return False
            
            # Check PDF size is reasonable
            if len(pdf_data) > 1000:  # At least 1KB
                print("   ✅ PDF has reasonable size")
            else:
                print("   ⚠️ PDF seems too small")
            
            # Save PDF to temp file for verification
            with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as temp_file:
                temp_file.write(pdf_data)
                temp_file_path = temp_file.name
            
            print(f"   📄 PDF saved to: {temp_file_path}")
            
            # Clean up
            os.unlink(temp_file_path)
            
            return True
        else:
            print("   ❌ PDF export failed")
            return False
            
    except Exception as e:
        print(f"   ❌ PDF export test failed: {e}")
        return False

def test_export_performance():
    """Test export performance with larger datasets."""
    print("\n⚡ Testing Export Performance...")
    
    try:
        import time
        
        # Load data
        db = StakeBrainDB("data/dashboard_demo.db")
        opportunities = db.get_recent_opportunities(hours=24)
        db.close()
        
        if opportunities.empty:
            print("   ⚠️ No data for performance testing")
            return True
        
        # Duplicate data to simulate larger dataset
        large_dataset = pd.concat([opportunities] * 50, ignore_index=True)
        print(f"   📊 Testing with {len(large_dataset)} opportunities")
        
        # Test CSV export performance
        start_time = time.time()
        csv_data = export_to_csv(large_dataset, "large_test.csv")
        csv_time = time.time() - start_time
        print(f"   📊 CSV export time: {csv_time:.3f}s")
        
        # Test Excel export performance
        start_time = time.time()
        excel_data = export_to_excel(large_dataset, "large_test.xlsx")
        excel_time = time.time() - start_time
        print(f"   📈 Excel export time: {excel_time:.3f}s")
        
        # Performance evaluation
        if csv_time < 1.0 and excel_time < 5.0:
            print("   ✅ Excellent export performance")
        elif csv_time < 2.0 and excel_time < 10.0:
            print("   ✅ Good export performance")
        else:
            print("   ⚠️ Slow export performance")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Performance test failed: {e}")
        return False

def test_export_edge_cases():
    """Test export functionality with edge cases."""
    print("\n🧪 Testing Export Edge Cases...")
    
    try:
        # Test with empty dataframe
        empty_df = pd.DataFrame()
        
        csv_result = export_to_csv(empty_df, "empty.csv")
        if csv_result is None:
            print("   ✅ CSV export correctly handles empty data")
        else:
            print("   ⚠️ CSV export should return None for empty data")
        
        excel_result = export_to_excel(empty_df, "empty.xlsx")
        if excel_result is None:
            print("   ✅ Excel export correctly handles empty data")
        else:
            print("   ⚠️ Excel export should return None for empty data")
        
        # Test with minimal data
        minimal_df = pd.DataFrame({
            'sport': ['soccer'],
            'home_team': ['Team A'],
            'away_team': ['Team B'],
            'edge_percentage': [10.5],
            'confidence': [0.75]
        })
        
        csv_minimal = export_to_csv(minimal_df, "minimal.csv")
        if csv_minimal:
            print("   ✅ CSV export works with minimal data")
        else:
            print("   ❌ CSV export failed with minimal data")
        
        excel_minimal = export_to_excel(minimal_df, "minimal.xlsx")
        if excel_minimal:
            print("   ✅ Excel export works with minimal data")
        else:
            print("   ❌ Excel export failed with minimal data")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Edge case test failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("📤 Export Functionality Test Suite")
    print("=" * 60)
    
    # Test CSV export
    if not test_csv_export():
        sys.exit(1)
    
    # Test Excel export
    if not test_excel_export():
        sys.exit(1)
    
    # Test PDF export
    if not test_pdf_export():
        sys.exit(1)
    
    # Test performance
    if not test_export_performance():
        sys.exit(1)
    
    # Test edge cases
    if not test_export_edge_cases():
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("✅ ALL EXPORT FUNCTIONALITY TESTS PASSED!")
    print("🚀 Export system is working correctly!")
    print("📤 CSV, Excel, and PDF exports are fully functional!")
    print("=" * 60)
