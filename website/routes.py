import io
import os
import json
import datetime
from urllib.parse import urlparse
from flask import Blueprint, render_template, send_file, request
from dotenv import load_dotenv
from google import genai
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

# Load Environment Variables
load_dotenv()

# Initialize Modern Google GenAI Client
# Ensure GEMINI_API_KEY is set in your .env file
client = genai.Client(api_key=os.getenv('GEMINI_API_KEY'))
MODEL_ID = 'gemini-2.0-flash'  # Stable and fast for 2026

main = Blueprint('main', __name__)


def normalize_link(link):
    if not link:
        return ''
    if link.startswith('//'):
        return 'https:' + link
    if link.startswith('/'):
        return 'https://' + link.lstrip('/')
    return link


def query_genai_for_listings(niche, count=100):
    if not niche or not os.getenv('GEMINI_API_KEY'):
        return []

    prompt = (
        f"Research exactly {count} current internship and early-career job opportunities in the '{niche}' sector. "
        "Return a JSON array of objects. Each object must contain: "
        "title, company, description, role, salary, type, registration_date, deadline, "
        "mode_of_attempt, company_rating, apply_link. "
        "Use real companies and active URLs. Do not include any text outside the JSON array."
    )

    try:
        # Use the modern SDK's JSON mode
        response = client.models.generate_content(
            model=MODEL_ID,
            contents=prompt,
            config={
                'response_mime_type': 'application/json',
                'temperature': 0.2,
                'max_output_tokens': 8000  # High limit to accommodate ~100 items
            }
        )

        # The SDK's .text attribute contains the raw JSON string in JSON mode
        if not response or not response.text:
            return []

        listings = json.loads(response.text)

        if not isinstance(listings, list):
            return []

    except Exception as e:
        print(f"API Error: {e}")
        return []

    normalized = []
    for item in listings[:count]:
        if not isinstance(item, dict):
            continue

        # Build clean data objects
        normalized.append({
            'title': item.get('title', 'Opportunity').strip(),
            'company': item.get('company', 'Unknown Company').strip(),
            'description': item.get('description', 'Research-derived opportunity.').strip(),
            'role': item.get('role', 'Intern').strip(),
            'salary': item.get('salary', 'Competitive').strip(),
            'type': item.get('type', 'Internship').strip(),
            'registration_date': item.get('registration_date') or datetime.date.today().strftime('%b %d, %Y'),
            'deadline': item.get('deadline') or (datetime.date.today() + datetime.timedelta(days=30)).strftime('%b %d, %Y'),
            'mode_of_attempt': item.get('mode_of_attempt', 'Online').strip(),
            'company_rating': item.get('company_rating', 'N/A').strip(),
            'apply_link': normalize_link(item.get('apply_link', '').strip())
        })

    return [item for item in normalized if item['apply_link']]


def get_discovered_sites(listings):
    seen = set()
    sites = []
    for item in listings:
        domain = urlparse(item['apply_link']).netloc
        if domain and domain not in seen:
            seen.add(domain)
            sites.append({'domain': domain, 'url': item['apply_link']})
            if len(sites) >= 12:
                break
    return sites


def fetch_listings(niche=None, count=100):
    if niche:
        listings = query_genai_for_listings(niche, count)
        return listings, get_discovered_sites(listings)
    return [], []


@main.route('/')
def home():
    niche = request.args.get('niche', '').strip()
    listings, discovered_sites = fetch_listings(niche if niche else None, 100)
    return render_template('index.html', listings=listings, niche=niche, discovered_sites=discovered_sites)


@main.route('/download-pdf')
def download_pdf():
    niche = request.args.get('niche', '').strip()
    listings, _ = fetch_listings(niche if niche else None, 100)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(letter),
        leftMargin=0.4*inch, rightMargin=0.4*inch,
        topMargin=0.5*inch, bottomMargin=0.5*inch
    )

    title_style = ParagraphStyle(
        'title', fontSize=18, leading=22, alignment=1,
        spaceAfter=14, textColor=colors.HexColor('#8B0000')  # Brand Dark Red
    )

    # Table Header
    data = [[
        'Job Title', 'Company', 'Role', 'Salary', 'Type',
        'Deadline', 'Mode', 'Rating'
    ]]

    # Table Content
    for item in listings:
        data.append([
            item['title'], item['company'], item['role'], item['salary'],
            item['type'], item['deadline'], item['mode_of_attempt'], item['company_rating']
        ])

    # Dynamic Column Widths for Landscape
    table = Table(data, repeatRows=1, colWidths=[2.2*inch, 1.5*inch, 1.0*inch, 1.0*inch, 1.0*inch, 1.2*inch, 1.3*inch, 0.8*inch])

    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#8B0000')),  # Brand Header
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#F5F5F5'), colors.white])
    ]))

    topic = niche if niche else 'InLegacy'
    content = [Paragraph(f'InLegacy Research: {topic.title()} Opportunities', title_style), Spacer(1, 12), table]
    doc.build(content)

    buffer.seek(0)
    filename = f'InLegacy_{topic.replace(" ", "_")}.pdf'
    return send_file(buffer, as_attachment=True, download_name=filename, mimetype='application/pdf')
