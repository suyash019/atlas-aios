"""Build the portable walkthrough from the same modules as the local app."""
from pathlib import Path
import base64
import hashlib
import re

APP = Path(__file__).parent / 'app'
MODULES = ['workspace', 'sky', 'orb', 'narration', 'voice', 'app']


def module(name):
    # These modules only use single-line named imports and const/function exports.
    code = (APP / (name + '.mjs')).read_text(encoding='utf-8')
    names = re.findall(r'^export (?:function|const) (\w+)', code, re.M)
    code = re.sub(r"^import (\{[^}]+\}) from '\./(\w+)\.mjs'$", r'const \1 = modules.\2', code, flags=re.M)
    code = re.sub(r'^export ', '', code, flags=re.M)
    if re.search(r'^\s*(import|export)\b|</script', code, re.I | re.M):
        raise ValueError(f'Unsupported syntax in {name}')
    return f'modules.{name} = (() => {{\n{code}\nreturn {{{", ".join(names)}}}\n}})()\n'


def sha(text):
    return base64.b64encode(hashlib.sha256(text.encode()).digest()).decode()


def build():
    html = (APP / 'index.html').read_text(encoding='utf-8')
    css = (APP / 'style.css').read_text(encoding='utf-8')
    icon = base64.b64encode((APP / 'mark.svg').read_bytes()).decode()
    script = 'const modules = {}\n' + ''.join(module(name) for name in MODULES)
    policy = (f"default-src 'none'; script-src 'sha256-{sha(script)}'; style-src 'sha256-{sha(css)}'; "
              "img-src data:; media-src data:; connect-src 'none'; base-uri 'none'; form-action 'none'")
    html = html.replace('data-run="RUN_ID"', 'data-tour data-run="offline"')
    html = html.replace('/mark.svg', 'data:image/svg+xml;base64,' + icon)
    html = html.replace('<link rel="stylesheet" href="/style.css" />',
                        f'<meta http-equiv="Content-Security-Policy" content="{policy}">\n<style>{css}</style>')
    html = html.replace('    <script type="module" src="/app.mjs"></script>', '')
    html = html.replace('</body>', f'<script>{script}</script>\n</body>')
    return html.replace('Loading sample workspace. If this message stays here, run python3 demo.py from the repository.',
                        'Enable JavaScript to play this offline walkthrough.')


if __name__ == '__main__':
    (APP / 'watch.html').write_bytes(build().encode())
