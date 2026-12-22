"""Renders the two free-sample PDFs into email-assets/ using headless Chrome (Playwright)."""
import asyncio, pathlib
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
CSS = """body{font-family:Georgia,serif;color:#1d1a16;margin:0;padding:0.6in;font-size:12pt;line-height:1.45}
h1{font-size:22pt;margin:0 0 .1in;color:#6b0f1a}h2{font-size:12pt;letter-spacing:.12em;text-transform:uppercase;color:#6b0f1a;border-bottom:1px solid #6b0f1a;margin:.2in 0 .06in}
.sub{font-style:italic;margin:0 0 .15in}.bar{height:12pt;background:#1d1a16;margin:5pt 0}.foot{margin-top:.3in;font-size:10pt;color:#555}
ul{margin:0;padding-left:.25in}li{margin:3pt 0}.box{display:inline-block;width:10pt;height:10pt;border:1px solid #1d1a16;margin-right:6pt}"""
SAMPLE = f"""<style>{CSS}</style><p style="letter-spacing:.16em;text-transform:uppercase;font-size:10pt;color:#6b0f1a">Blood at the Crimson Gala · Free sample page</p>
<h1>Duchess Odalys Marchetti</h1><p class="sub">A Visiting Noblewoman: Old History</p>
<h2>Look</h2><p>Antique, opulent gown a century out of fashion, dripping with real (or real-looking) jewels.</p>
<h2>Your Story</h2><p>Two centuries ago, Alistair loved you (or said he did) before abandoning you for political advantage and, eventually, for Seraphina. You've carried the humiliation ever since.</p>
<h2>Your Secret</h2><div class="bar"></div><div class="bar" style="width:92%"></div><div class="bar" style="width:78%"></div><div class="bar" style="width:55%"></div>
<h2>Your Goal</h2><p>Finally get the apology (or satisfaction) you came for, and make sure everyone knows exactly how Alistair wronged you. Reputation matters more to you than discretion tonight.</p>
<h2>Relationships</h2><p>Alistair (old wound). Seraphina (the woman who "won"). Everyone else (an audience for your grievance).</p>
<h2>Ask</h2><ul><li>Seraphina: the woman who "won." Does she know what Alistair said to you tonight?</li><li>Isolde: is she really Alistair's, or only performing for the clan?</li><li>Lucian: did Alistair promise him anything? He's the one who looks cheated.</li></ul>
<p class="foot">This is one page from a full kit. The Secret is blacked out, and What You Noticed and the round notes are in the full booklet. Murder Mystery Vault · murdermysteryvault.com</p>"""
ITEMS = {"Three weeks out": ["Pick the date and send invitations. Ask for a firm yes or no by one week out.", "Choose a game with a tested player count that matches your head count.", "Check whether the game needs props, and what they cost."],
 "Two weeks out": ["Send each guest their character, or at least a name and a costume idea.", "Tell guests to keep their secret and not to text each other about it.", "Give anyone short on time an easy role."],
 "One week out": ["Print single-sided. Separate guest pages from the host pages that hold the solution.", "Recount. If anyone cancelled, use the cut order and print the host sheet for the new count."],
 "The day before": ["Name cards, pens, vote slips, a bowl to collect them, a phone timer.", "Clear a spot for the host pile that guests can't reach.", "Pick where you will stand to read each round."],
 "During the game": ["Give the room a job in the first thirty minutes: tell guests who to question first.", "Keep each round to the time in the guide. Never skip the vote.", "If the room stalls, ask a question out loud instead of explaining the plot.", "Collect vote slips before anyone speaks. Read the solution straight from the guide."],
 "The morning after": ["Write down what dragged, what confused people and who needed a bigger part."]}
CHECK = f"<style>{CSS}</style><p style=\"letter-spacing:.16em;text-transform:uppercase;font-size:10pt;color:#6b0f1a\">Murder Mystery Vault</p><h1>Murder mystery host checklist</h1><p class='sub'>One page, from invitations to the morning after.</p>" + "".join(f"<h2>{k}</h2><ul style='list-style:none;padding:0'>" + "".join(f"<li><span class='box'></span>{i}</li>" for i in v) + "</ul>" for k, v in ITEMS.items()) + "<p class='foot'>murdermysteryvault.com</p>"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        for name, html in (("free-sample-booklet-page.pdf", SAMPLE), ("host-checklist.pdf", CHECK)):
            pg = await b.new_page(); await pg.set_content(html)
            await pg.pdf(path=str(ROOT / "email-assets" / name), format="Letter", print_background=True); await pg.close()
        await b.close()
asyncio.run(main())
