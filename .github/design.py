"""Check standalone declarations against this site’s own CSS variables."""
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'css/custom.css'
ROLES = {'--site-accent': ('color', 'background-color', 'background', 'border-color')}


def rules(css):
    def clean(match):
        text = match.group()
        if not text.startswith("/*"):
            return '""'
        note = re.fullmatch(r'design-allow (--[\w-]+):\s*(.+)', text[2:-2].strip())
        return f'/*{note[1]}*/' if note and len(note[2].strip()) >= 12 else ' '

    css = re.sub(r'''"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|/\*.*?\*/''', clean, css, flags=re.S)
    for match in re.finditer(r'([^{}]+)\{([^{}]*)\}', css):
        selector = ' '.join(match[1].split())
        for declaration in match[2].split(';'):
            prop, _, value = declaration.partition(':')
            yield selector, prop.strip(), re.sub(r'\s*!important$', '', value.strip(), flags=re.I).lower()


def palette(css):
    result = {}
    for selector, name, value in rules(css):
        if selector == ':root' and name in ROLES:
            result[name] = value
    if result.keys() != set(ROLES):
        raise ValueError(f'Missing design tokens in {SOURCE}: {set(ROLES) - result.keys()}')
    return result


def copies(css, tokens):
    for selector, prop, value in rules(css):
        allow = re.match(r'/\*(--[\w-]+)\*/\s*', prop)
        if allow:
            prop = prop[allow.end():]
        for token, literal in tokens.items():
            if value == literal and prop.lower() in ROLES[token] and not (allow and allow[1] == token):
                yield f'{selector} | {prop.lower()}: {value} → var({token})'


def check():
    css = (ROOT / SOURCE).read_text()
    tokens = palette(css)
    found = Counter(copies(css, tokens))
    legacy = Counter(Path(__file__).with_name('design-baseline.txt').read_text().splitlines())
    if found != legacy:
        for label, rows in [('Use the token', found - legacy), ('Remove fixed baseline entry', legacy - found)]:
            for row in rows.elements():
                print(f'{label}: {row}')
        raise SystemExit(1)
    print(f'{SOURCE}: {len(tokens)} tokens, {sum(found.values())} existing declarations')


if __name__ == '__main__':
    check()
