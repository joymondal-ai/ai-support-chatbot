"""Demo page: a sample business website with the chat widget installed."""

from html import escape


def demo_page(business_name: str, bot_name: str) -> str:
    name, bot = escape(business_name), escape(bot_name)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{name} - AI Support Chatbot demo</title>
<style>
body{{margin:0;font:16px/1.6 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#0f172a;background:#f8fafc}}
.hero{{background:linear-gradient(135deg,#0f766e,#0e7490);color:#fff;padding:72px 20px}}
.wrap{{max-width:900px;margin:0 auto;padding:0 20px}}h1{{font-size:40px;margin:0 0 8px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px;margin:32px 0}}
.card{{background:#fff;border:1px solid #e2e8f0;border-radius:14px;padding:20px}}
code{{background:#e2e8f0;padding:2px 6px;border-radius:6px}}
</style></head>
<body>
<section class="hero"><div class="wrap"><h1>{name}</h1>
<p>This is a demo website. Click the chat button in the corner and ask anything about
classes, prices, memberships or policies. {bot} answers from the documents in the
<code style="background:rgba(255,255,255,.2)">knowledge/</code> folder.</p></div></section>
<div class="wrap"><div class="grid">
<div class="card"><b>Try asking</b><br>"How much is a monthly membership?"</div>
<div class="card"><b>Or</b><br>"Can I cancel my membership?"</div>
<div class="card"><b>Or</b><br>"Do you have parking?"</div>
<div class="card"><b>Unknown topic?</b><br>It says so and hands off to a human.</div>
</div></div>
<script src="/static/chat-widget.js" data-endpoint="/api/chat" data-title="{bot}"
        data-greeting="Hi! I can answer questions about {name}. What would you like to know?"></script>
</body></html>"""
