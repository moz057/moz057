"""Writes README.md, so each picture gets all of its versions."""
import hashlib, pathlib
R = "(prefers-reduced-motion: reduce)"; D = "(prefers-color-scheme: dark)"; P = "(max-width: 600px)"

ROOT = pathlib.Path(__file__).parent.parent


def new(file):
    """Adds a mark that changes with the picture, so browsers don't keep showing an old one. The daily activity panel goes without."""
    return file if "/activity" in file else f"{file}?v={hashlib.sha256((ROOT / file).read_bytes()).hexdigest()[:8]}"


def pic(name, alt, looks=False):
    out = []
    for phone in (True, False):
        for still in (True, False):
            for look in (("dark", "light") if looks else ("",)):
                media = [q for q, on in ((P, phone), (R, still), (D, look == "dark")) if on]
                file = f"assets/{name}{'-phone' * phone}{'-still' * still}{'-' + look if look else ''}.svg"
                file = new(file)
                out.append(f'<source media="{" and ".join(media)}" srcset="{file}">' if media else f'<img src="{file}" width="100%" alt="{alt}">')
    return "<picture>" + "".join(out) + "</picture>"


card = lambda name, link, alt: f'<a href="{link}"><img src="{new(f"assets/{name}.svg")}" width="392" alt="{alt}"></a>'
head = lambda key, title: f'<h2>{pic("heading-" + key, title, True)}</h2>'

pathlib.Path(__file__).parent.parent.joinpath("README.md").write_text(f"""<!-- Pictures are drawn by scripts/build.py and this file by scripts/readme.py. The activity panel updates itself every day. -->

{pic("banner", "Ramson Granada. I build simple websites. Open for website projects. Bohol, Philippines. University of San Carlos. On the right, a portrait of me made of dots.")}

I’m a second-year Computer Science student who makes landing pages, online shops and booking websites. **[Message me on Instagram](https://ig.me/m/rmsn_grnd)** if you need one.

{head("activity", "Activity")}

{pic("activity", "My GitHub activity over the past year: contributions, active days, a calendar with one dot a day, and the languages I use most")}

{head("work", "Work")}

<p align="center">
{card("project-last-shot", "https://last-shot.dcism.org/", "Last Shot: a Western party game for two to six players. JavaScript, Node.js, Socket.IO.")}
{card("project-campus-connect", "https://campus-connect-lyart-gamma.vercel.app/", "CampusConnect: campus events, waitlists and QR check-in. React, TypeScript, Supabase.")}
{card("project-noteloop", "https://noteloop-ais.vercel.app/", "Noteloop: a group course project that turns lecture notes into a practice quiz. JavaScript, Node.js, Gemini.")}
{card("project-portfolio", "https://github.com/moz057/portfolio-2.0", "My portfolio: my own site in black and white, still in progress. HTML, CSS, JavaScript.")}
</p>

<p align="center">See the code: <a href="https://github.com/moz057/LAST-SHOT">Last Shot</a>, <a href="https://github.com/moz057/campus-connect">CampusConnect</a>, <a href="https://github.com/moz057/noteloop-ais">Noteloop</a>, <a href="https://github.com/moz057/portfolio-2.0">my portfolio</a></p>

{head("tools", "Tools")}

{pic("tools", "Languages: JavaScript, TypeScript, HTML, CSS, SQL. Frameworks: React, Node.js, Express, Socket.IO, Tailwind CSS. Data and hosting: Supabase, Vite, Vercel, Git.")}

{head("contact", "Contact")}

<p align="center">
{card("contact-instagram", "https://ig.me/m/rmsn_grnd", "Instagram: @rmsn_grnd")}
{card("contact-email", "mailto:ramsonmaxwell57@gmail.com", "Email: ramsonmaxwell57@gmail.com")}
</p>

{pic("footer", "")}
""")
