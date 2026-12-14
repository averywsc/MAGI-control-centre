"""Rei's rules. Never evaluate shell commands, model output, OCR or clipboard text."""
import re
from difflib import SequenceMatcher

def clean(text):
    text = text.lower().replace("’","'").strip(" .!?,\n")
    text = re.sub(r"^(?:yo|hey|hi|hello|okay|ok)[,!. ]+","",text)
    text = re.sub(r"^(?:hey[, ]+)?(?:rei|ray|re[iy]|rae|r[eé]i)\b[, ]*", "", text)
    text = re.sub(r"^(?:(?:please|(?:can|could|would|will) (?:you|u)|i want you to)[, ]+)+","",text)
    text=re.sub(r"\s*,?\s+please$","",text)
    return re.sub(r"\s+"," ",text).strip(" .!?,")

def theme_name(t):
    # Compare only a short theme request. Never fuzzy-match the surrounding command.
    t=re.sub(r"^(?:hey[, ]+)?(?:rei|ray|re|rae|raye|rhea|r[eé]i)[,.! ]+","",t)
    t=re.sub(r"^(?:(?:please|can you|could you|would you)\s+)+","",t)
    prefix=r"^(?:(?:switch|change|set|swap|go)(?: (?:my |the )?(?:theme|mode|interface))?(?: over| back)?(?: to| into)?|turn on|use|enable|activate|enter|put (?:it|magi) (?:in|into))\s+"
    name=re.sub(prefix,"",t)
    switched=name!=t
    name=re.sub(r"^(?:the |my )?","",name)
    name=re.sub(r"(?:\s+(?:theme|mode|miode|mood|mod|node|interface|style))+$","",name)
    key=re.sub(r"[^a-z]","",name)
    if key in ('liquidglass','liquid','liquidglas'):return 'liquid'
    if key in ('tokyoglass','tokyo','glass','clean','normal','default','classic'):return 'glass'
    if key in ('eva','evangelion','neongenesisevangelion','nerv','nerve','nervtactical','tactical','evanglaiton'):return 'nerv'
    if (switched or name!=t) and 6<=len(key)<=15 and key.startswith(('eva','iva','ava','even','evan')):
        if SequenceMatcher(None,key,'evangelion').ratio()>=.61:return 'nerv'
    return None

def plan(text):
    original=text.lower().strip()
    text=clean(text)
    # Questions about our own controls must not be answered from OCR or generated guesses.
    if re.search(r"\b(?:admin(?:istrator)?(?: privileges| rights| access| control| mode)?|elevated|elevation)\b",text) and (
        re.match(r"^(?:do (?:you|u)|are (?:you|u)|does (?:rei|magi)|is (?:rei|magi)|how (?:can|do|to)|what (?:access|permissions)|give (?:rei|magi|you)|enable admin|run as admin|why (?:can|don))\b",text)
        or re.fullmatch(r"(?:have |get |enable |check |show )?(?:admin(?:istrator)?|elevated)(?: status| access| mode| rights| privileges| control)?",text)):
        return [('access',None)]
    if re.fullmatch(r"(?:(?:are (?:you|u) able to|do (?:you|u) have (?:permission|the ability) to) )?(?:open|launch|run) (?:an? |my |any )?(?:apps?|programs?|applications?)(?: directly)?",text) and (text!='open apps' or re.search(r'\b(?:can|could) (?:you|u)\b',original)):
        return [('capabilities',None)]
    if re.fullmatch(r"(?:why (?:can't|can t|cannot|won't|didn't|don't) (?:you|u|rei|magi)|how (?:can|do) (?:you|u|rei|magi)) (?:open|launch|run) .+",text):
        return [('capabilities',None)]
    if re.search(r"\b(don't|do not|never|should i|how (?:to|can i|do i|would i))\b",text):return [('ask',text)]
    if text.startswith(('search ','find ','look for ')) and not re.search(r'\band then\b',text):return [parse(text)]
    parts=re.split(r"\s*(?:,? (?:and then|then|also)\s+|;\s*|\s+and\s+(?=(?:set|open|play|pause|turn|switch|mute|unmute|dim|start|skip|find|lock|show|minimi[sz]e|search|clear|snap|lower|raise|close)\b))",text)
    return [parse(p.strip(' .,')) for p in parts if p.strip(' .,')][:6]

def parse(text):
    t=clean(text)
    has=lambda pattern: re.search(pattern,t,re.I)
    if has(r"\b(don't|do not|never|should i|how (?:to|can|do|would)|why (?:did|is|does))\b") and 'screen' not in t:
        return ('ask',text)
    if t in ('choose a program','browse for an app','browse for a program','open program picker','run a program from disk'):
        return ('picker',None)
    if has(r"^(?:what(?:'s| is| apps? (?:are|is))|which apps? (?:are|is)|list(?: my)?(?: running| open)? apps|show(?: my)?(?: running| open)? apps).*(?:running|open|apps)$|^(?:running|open) apps$"):return ('running',None)
    if has(r"^(?:close|quit|exit) (?!.*(?:background|heavy|distracting|memory|apps|bloat))(.+)"):return ('close',t.split(' ',1)[1])
    if has(r"^(?:read|explain|what|summari[sz]e|tell me|describe|help|check|why|look|interpret|analyse|analyze)\b") and has(r"(my screen|on (?:the |this )?screen|what i(?:'m| am) looking at|this error|read (?:the |this )?screen|summari[sz]e (?:this|what i see)|what am i looking at)") and not has(r'^(?:clear|dim|brighten|lock|set|lower|raise|turn)\b'):
        return ('screen',text)
    if has(r"(?:search|find|look).*?(?:clipboard|copied|what i just copied)"):
        return ('clipboard',None)
    m=has(r"^(?:find|look for|search(?: for)?|search (?:my |the )?(?:files|laptop)(?: for)?|show me)\s+(.+)")
    if has(r"^(?:find|show|list|search)(?: me)?(?: my| the)? (?:large|largest|biggest|big) files"):return ('large',None)
    if m:
        term=re.sub(r"^(?:my |the )?(?:files|laptop) (?:for |about |called |named )?",'',m[1])
        return ('search',term.removeprefix('my '))
    theme=theme_name(t)
    if theme:return ('theme',theme)
    if t in ('performance','system performance'):return ('stats',None)
    if has(r"^(?:turn on |start |run |enable |activate |switch to |enter |launch )?(?:my |the )?(?:focus|night|gaming|game|performance)(?: mode| routine)?$"):
        return ('routine','focus' if 'focus' in t else 'night' if 'night' in t else 'gaming')
    if has(r"^(?:undo (?:the |last )?routine|restore (?:my )?(?:previous )?settings|end (?:focus|night|gaming) mode)$"):return ('restore',None)
    if has(r"^(?:stop|pause|resume|reset)(?: (?:my|the))? (?:focus )?timer$"):return ('timer',t.split()[0])
    if has(r"^(?:start|set|run|begin).*(?:timer|minutes?)"):
        x=has(r"\b(\d{1,2})\b")
        return ('timer',max(1,int(x[1])) if x else 25)
    cache=has(r"^(?:clear|clean|scan|remove|check|empty)(?: the)? (?:(.+?)(?:'s)? cache|cache (?:for|of) (.+))$")
    if cache:
        name=cache[1] or cache[2]
        return ('scan',None if name in ('my','app','all','browser','temp','the','all app','all apps') else name)
    if has(r"^(?:clear|clean|scan|free|remove|check|empty).*(cache|temp|junk)|^clean up$|^free.*(?:disk|space|storage)"):return ('scan',None)
    if has(r"^(?:open |show |check )?(?:my |the )?(?:laptop |system )?(?:usage|performance|status|memory|cpu|ram|battery|storage)(?: usage| level)?$|^(?:how much|what's my).*(?:memory|battery|disk|storage|ram|space|cpu)"):return ('stats',None)
    if has(r"^close .*(?:background|heavy|distracting|memory|apps|bloat)|^free up (?:ram|memory)"):return ('close',None)
    if has(r"^lock (?:my |the |this )?(?:laptop|computer|pc|screen|windows)$"):return ('lock',None)
    if has(r"^(?:clear my screen|minimi[sz]e (?:everything|all(?: windows)?)|show (?:the |my )?desktop)$"):return ('desktop',None)
    if has(r"^(?:move|snap|put).*\b(left|right)\b"):return ('snap','left' if 'left' in t else 'right')
    if t in ('toggle windows theme','toggle dark mode','toggle windows dark mode'):return ('windows','toggle')
    if has(r"^(?:turn on |switch (?:windows )?to |use |set (?:windows to )?|enable )?(?:windows )?(light|dark)(?: mode| theme)(?: on windows)?$"):return ('windows','dark' if 'dark' in t else 'light')
    if has(r"^(?:what(?:'s| is| song is| track is)|which song is).*(?:playing|song)|^now playing"):return ('media','title')
    if has(r"^(pause|play|resume|next|skip|previous|stop)(?: (?:my |the )?(?:music|track|song|video|media|playback))?$"):return ('media',t.split()[0])
    if has(r"^(?:it's|it is|that's|that is|the sound is) too loud"):return ('volume',{'app':'','value':'-10'})
    if has(r"^(?:it's|it is|that's|that is|the screen is) too bright"):return ('brightness','-10')
    if has(r"^(turn|mute|unmute|set|dim|brighten|raise|lower|increase|decrease|reduce|adjust|volume|brightness|make)\b"):
        number=has(r"\b(\d{1,3})(?:\s*%|\s*percent)?")
        value=min(100,int(number[1])) if number else None
        relative=has(r"\bby\b") or value is None or (has(r'\b(?:down|up|raise|lower|reduce|decrease|increase)\b') and not has(r'\bto\b'))
        lower=has(r"\b(down|lower|reduce|decrease|dim|quieter|dimmer)\b")
        if relative and has(r"\b(up|down|lower|reduce|decrease|increase|raise|brighten|dim|quieter|louder|brighter|dimmer)\b"):
            value=('+' if not lower else '-')+str(value if value is not None else 10)
        if has(r"\b(?:screen|brightness|display|brighter|dimmer|dim|brighten)\b") and value is not None:return ('brightness',value)
        if t.startswith(('mute','unmute')):value=t.split()[0]
        if value is not None:
            if not has(r"\b(?:audio|sound|volume|mute|unmute|turn|down|up|louder|quieter)\b"):return ('ask',text)
            name=re.sub(r"\b(set|make|adjust|change|by|the|my|increase|raise|lower|reduce|decrease|turn|mute|unmute|down|up|audio|system|computer|master|laptop|volume|sound|for|of|to|on|please|quieter|louder|percent|\d+)\b|%|'s"," ",t)
            name=" ".join(name.split())
            return ('volume',{'app':name,'value':value})
    m=has(r"^(?:open(?: up)?|launch|start|run|bring up|pull up|go to|switch to) (?:the |my )?(.+?)(?: app| application)?(?: for me)?$")
    if m:return ('open',m[1].removesuffix(' folder'))
    return ('ask',text)

