"""What recruiters ask, and what I say.

Each answer is short, in my own words, and rests on one of three things: my resume, my GitHub, or something
only I can say, such as when I can start. The agent finds the answer that fits (runtime/questions.py), checks it
word for word like any other quote, and shows where it comes from.

`ask` is the question as the page lists it. `when` is a pattern that settles it; `like` holds other wordings.
`under` names answers that go first when both fit, and a `broad` answer is only used when nothing sharper fits.
Questions I have not answered are in OPEN: the agent says so and points to my email. To answer one, move it up.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from .content import EMAIL, GITHUB, JOBS, LINKEDIN, NEWER, PROJECTS, Newer, total_tests

ALL, TESTS, DRAWN = len(PROJECTS) + len(NEWER), f"{total_tests():,}", len(PROJECTS)
BUSINESS = sum(p.group == "business" for p in PROJECTS)
# tools I haven't used, each with the closest one I have. A tool leaves the list when a new project on GitHub uses it
LACK = {tool: near for tool, near in {"Kafka": "Pub/Sub", "Spark": "Flume", "Terraform": "Kubernetes", "PyTorch": "a small transformer I wrote from scratch"}.items()
        if not any(tool.lower() in f"{p.repo} {p.does}".lower() for p in NEWER)}
SOURCES = {"resume": "From my resume", "github": "From my GitHub", "me": "My own answer", "page": "About this page"}


def listed(names, after: bool = True) -> str:
    """'A, B and C are', or 'are A, B and C'."""
    *most, last = names
    words, verb = f"{', '.join(most)} and {last}" if most else last, "are" if most else "is"
    return f"{words} {verb}" if after else f"{verb} {words}"


@dataclass(frozen=True)
class Answer:
    id: str
    topic: str                       # its heading in the list on the page; empty keeps it off the list
    ask: str
    say: str
    basis: str = "resume"            # resume | github | me | page
    href: str = ""                   # where a reader can check it
    when: str = ""
    like: tuple[str, ...] = ()
    under: tuple[str, ...] = ()
    skills: tuple[str, ...] = ()     # skills this answer already covers (labels in runtime/lexicon.py)
    broad: bool = False


A = Answer
# places a job might be, other than where I am
PLACES = (r"(?:alabama|alaska|arizona|arkansas|california|colorado|connecticut|delaware|florida|georgia|hawaii|idaho|illinois|indiana|iowa|kansas|kentucky|louisiana|maine|maryland|massachusetts|michigan|minnesota|mississippi|missouri|montana"
          r"|nebraska|nevada|new hampshire|new mexico|north carolina|north dakota|ohio|oklahoma|oregon|pennsylvania|rhode island|south carolina|south dakota|tennessee|texas|utah|vermont|virginia|washington|wisconsin|wyoming|atlanta|austin|baltimore|bay area"
          r"|bentonville|boston|charlotte|chicago|cincinnati|cleveland|columbus|dallas|denver|detroit|houston|indianapolis|irvine|jacksonville|kansas city|las vegas|los angeles|miami|milwaukee|minneapolis|mountain view|nashville|orlando|palo alto|philadelphia"
          r"|phoenix|pittsburgh|plano|portland|raleigh|redmond|richmond|sacramento|salt lake city|san antonio|san diego|san francisco|san jose|santa clara|sf|dc|d\.c|seattle|silicon valley|st\.? louis|sunnyvale|tampa|toronto|vancouver|london)")
CALL, CAREER, WAY, AI, SCHOOL, CODE = "The first call", "Where I've worked", "How I work", "AI and engineering", "Education", "My code and this page"
AT = r"(?:walmart|google|microsoft)"

ANSWERS: tuple[Answer, ...] = (
    # ------------------------------------------------------------------ the first call
    A("visa", CALL, "Do you need visa sponsorship?",
      f"I need visa sponsorship to work in the US. For my exact status and dates, please email me at {EMAIL}.", "me", "#contact",
      r"\bvisas?\b|\bsponsor\w*|\bh1b\b|\bf1\b|\bcpt\b|\bead\b|\bi-?(?:140|797|485|94)\b|\buscis\b|\btn visa\b|\bl-?1\b|\be-?3\b|\bopt\b(?! (?:for|to|in|out)\b)|\bgreen ?cards?\b|\bgc\b|\bcitizen\w*"
      r"|\bpermanent resident\w*|\bwork (?:auth|authori[sz]ation|permits?|permission|status|eligibility)\b|\b(?:authori[sz]ed|eligible|allowed|legal|legally|able) (?:\w+ )?to work\b|\bimmigration\b"
      r"|\bright to work\b|\bwork (?:legally )?in (?:the )?us\b|\blegally\b|\bpaperwork\b|\bh4\b|\bimmigrant\b|\bpetition\w*|\bfile (?:anything|something|\w+ for (?:you|me))\b|\bwithout (?:us|our|you|any) (?:\w+ )?(?:filing|paperwork|sponsor\w*)\b",
      ("are you authorized to work in the us", "what is your work authorization", "are you a us citizen or green card holder", "do you require sponsorship now or in the future", "what visa are you on",
       "will you need an h1b transfer", "when does your visa expire", "can you work without sponsorship")),
    A("start", CALL, "When could you start?", "I need to give two weeks' notice at my current job.", "me", "#contact",
      r"\bnotice(?: period)?\b|\blead time\b|\b(?:start|joining) (?:date|time|period)\b|\bhow soon\b|\bhow (?:quickly|fast)\b.{0,40}\b(?:start|join|begin|available|onboard|come)\b|\bwhen\b.{0,24}\b(?:start|join|begin|available|onboard|come on ?board)\b"
      r"|\b(?:can|could|able to|ready to|free to) (?:you )?(?:start|join|begin)\b|\b(?:earliest|soonest)\b|\bimmediate(?:ly)?\b(?! (?:requirements?|needs?|openings?|roles?|positions?|hiring|opportunit\w+|vacanc\w+|reqs?|jobs?)\b)|\basap\b|\bfor you to (?:start|join)\b|\bfirst day\b(?! (?:of|at) (?:a|your|the|google|walmart|microsoft)\b)|\bcome aboard\b|\b(?:made|make|extend\w*|gave|give) (?:you )?an offer\b|\b(?:available|free) from\b|\bready to go\b"
      r"|(?:^|[,.;:] ?|\b(?:you|your|current|and|with|immediately|share|status) )availab(?:le|ility)\b(?!.{0,30}\b(?:interviews?|calls?|talk|chat|meet|speak|discuss)\b)(?! (?:on|for|as) (?:a |an )?(?:c2c|w2|1099|contract))",
      ("what is your notice period", "how soon can you join", "when are you available to start", "are you available immediately", "earliest start date", "what is your availability"),
      under=("talk", "dates")),
    A("salary", CALL, "What are your salary expectations?", "It depends on the role, so let's talk.", "me", "#contact",
      r"\bsalar\w+|\bcompensation\b|\bcomp\b|\bwhat rates?\b|\bctc\b|\blpa\b|\bremuneration\b|\bwages?\b|\bpay\b(?! attention)|\bpaid\b|\b(?:hourly|bill|billing|day|daily|contract|expected|target) rates?\b|\brates?\b(?= (?:expect|range|per|are you|do you|for (?:a |this )?(?:contract|role)))"
      r"|\byour (?:best |hourly |expected |target )?(?:rate|price)\b|\b\d{2,3} ?(?:/|per |an? )(?:hr|hour|h)\b|\brate\s*\?|(?:^|, ?|\band )(?:bill |pay |c2c |w2 )?rate(?=,|\.|$)|\b(?:per|an) hour\b|\bexpected package\b|\bpackage\b(?= (?:expect|are you|do you))|\bhow much\b.{0,24}\b(?:want|expect\w*|charge|cost|ask\w*|looking)\b|\b\$?\d{2,3} ?k\b|\$ ?\d|\b\d{2,3},\d{3}\b|\bbudget\b"
      r"|\bexpensive\b|\bafford\b|\bball ?park\b|\bbonus\b|\bequity\b|\bstock options?\b|\bbenefits\b|\bmoney\b|\bwhat (?:number|figure)\b(?!.{0,14}\b(?:call|text|ring|reach|dial)\b)|\byour (?:ask|figure|asking price|minimum)\b|\bhourly\b|\bannually\b|\bper (?:annum|year)\b|\bin the range of\b|\bpay ?range\b",
      ("how much do you want to earn", "what compensation are you looking for", "what is your hourly rate", "what is your expected ctc", "is our pay range ok", "what are your pay expectations"),
      under=("pay-now",)),
    A("setup", CALL, "Are you open to remote, hybrid or on-site work?", "Yes to all three: remote, hybrid in New York, or on-site in New York.", "me", "#contact",
      r"\bremote\b(?! (?:config|sensing|team))|\bhybrid\b(?! (?:search|retriev))|(?<!customers )(?<!clients )(?<!customer )(?<!client )\bonsite\b(?! with)|\bcom(?:e|ing) in\b|\b(?:once|twice|(?:\d|one|two|three|four|five) (?:days?|times?)) (?:a|per|each) week\b|\bcommut\w+|\bdays? (?:a|per) week\b|\bwork(?:ing)? (?:setup|arrangement|model|location preference)s?\b|\bcome (?:in ?)?to (?:the|our|an) office\b|\breturn to office\b|\brto\b|\b(?:in|into|from|at) (?:an|our|your) offices?\b|\boffice (?:days?|based|attendance|work)\b|\bdays? (?:in|at) (?:the )?office\b|\bfrom home\b",
      ("can you work from the office", "would you work hybrid", "do you want to work remotely", "are you okay coming to the office three days a week", "what is your work location preference")),
    A("relocate", CALL, "Would you relocate?", "I'd relocate anywhere in the US.", "me", "#contact",
      r"\brelocate\b|\b(?:willing|open|able|happy|like) to (?:move|moving|live)\b|\bflexible on (?:the )?location\b|\b(?:would|could|can|will) you (?:\w+ )?move\b(?! (?:data|files|records|things))|(?<!the )(?<!data )\bmove (?:to|for)\b(?! (?:prod\w*|the cloud|gcp|aws|azure))|\buproot\b|\bgeographic\w*|\bother (?:cities|states|locations)\b|\b(?:consider|mind|up for|fine with|ok(?:ay)? with|about) (?:\w+ )?(?:moving|a move)\b|\b(?:could|would|can) you live in\b|\b(?:you would|you'd|chance you) (?:\w+ )?move\b|\boutside (?:of )?new york\b|\btied to\b(?! an? (?:employer|visa|company))|\b(?:go|live|work|be|based) elsewhere\b|\bsomewhere else\b|\b(?:new|another|different) (?:city|state|coast)\b|\bstay(?:ing)? in new york\b|\b(?:open|move|moving|come|living|based|be|yourself|office is|hq is|sits|are|is|position|role|job|hybrid|onsite|engineer|developer|scientist|architect|openings?|opportunity|client|located|office|team|project|requirement) (?:to |in |near |at |out of |out in |(?:our|the) \w+ in |\d days? (?:(?:a|per) week )?)*" + PLACES + r"\b",
      ("are you open to relocation", "would you move to california", "can you relocate for this job", "are you willing to move to texas"), under=("relocation-help",)),
    A("where", CALL, "Where are you based?", "I'm in New York, NY.", "resume", "#top",
      r"\bwhere (?:are|do|is|abouts are) you(?:r)? (?:currently |now |presently )?(?:located|based|live|living|from|stay\w*|resid\w+|home|location)\b|\bwhere you (?:are|live)\b|\b(?:current|your|present|home) (?:location|city|address|zip ?code|state)\b"
      r"|\b(?:which|what)\b.{0,20}\b(?:city|state|location)\b|\bwhere is (?:your )?home\b|\bhome ?(?:town|base)\b|\bare you (?:currently |already )?(?:local|in (?:new york|the us|us|america|india|the country|california|texas|seattle|the bay area|new jersey))\b|\blocal to\b|(?<!we are )(?<!is )(?<!company )\bbased in\b|\bdo you live in\b|\bphysically\b|(?<!on )\blocation\s*\?|\byour location\b|\blocated\b",
      ("where do you live", "what is your current location", "are you local to new york", "which city are you in"), under=("setup-now",)),
    A("contract", CALL, "Are you open to contract work?", "I'm open to full-time roles and to contracts, on W2 or corp-to-corp.", "me", "#contact",
      r"\bfull[- ]time\b|\bpart[- ]time\b|(?<!data )(?<!schema )(?<!shared )(?<!versioned )\bcontract(?:s|or|ing|ual)?\b(?! test)|\bc2c\b|\bw2\b|\b1099\b|\bc2h\b|\bfte\b|\bperm(?:anent)?\b(?! resident)|\bfreelanc\w+|\bconsult(?:ant|ing|ancy)\b(?! (?:with|for|or|experience|background|work))"
      r"|\bemployment type\b|\btax terms?\b|\binternships?\b|\bgig\b",
      ("do you do c2c", "can you work on w2", "are you looking for full time or contract", "would you take a contract to hire role", "are you open to a six month contract"), under=("vendor",)),
    A("why", CALL, "Why are you looking for a new job?", "I want to build AI systems with customers, as a forward deployed engineer.", "me", "#contact",
      r"\bwhy\b.{0,44}\b(?:on the market|open to|leav\w+|look\w*|chang\w+|quit\w*|switch\w*|mov(?:e|ing)|new (?:job|role|opportunit\w+|position|challenge))\b|\breasons? (?:for|of|behind|to) (?:your )?(?:leav\w+|chang\w+|look\w*|mov\w+|switch\w*|quit\w*)"
      r"|\bwhat (?:is |are )?(?:the |your )?(?:motivat\w+|making|prompt\w+|driv\w+|push\w*)\b.{0,24}\b(?:chang\w+|leav\w+|look\w*|mov\w+|job|you)\b|\b(?:unhappy|dissatisfied|not happy)\b|\bwant to leave\b|\bleaving walmart\b|\bwants? out\b|\b(?:move|moving) on\b|^why now\b|\bwhy\b.{0,30}\b(?:forward[- ]deployed|fde)\b|\bwhy do you want to (?:be|become)\b|\bmissing (?:in|from|at) (?:your )?(?:current )?(?:job|role|work)\b|\bwrong with (?:your|walmart|the) ?(?:current )?(?:job|role)?\b",
      ("why do you want to leave walmart", "what is making you look for a change", "why are you open to new roles", "reason for leaving your current job", "what motivates your move"), under=("moves",)),
    A("looking", CALL, "What kind of role do you want?", "Forward deployed engineer first, because I want to build AI systems with customers. I'm open to AI/ML engineer roles too.", "me", "#contact",
      rf"^(?!.*\b(?:{AT}|hyderabad|(?:last|previous|past|former|prior|first|before) (?:jobs?|roles?|positions?|this))\b)(?:.*\b(?:what|which|ideal|target|next|dream|preferred|kind of|type of|sort of)\b.{{0,34}}\b(?:roles?|jobs?|positions?|titles?|opportunit\w+|(?:kind|type|sort) of work)\b.{{0,40}}(?:look\w*|want|interest\w*|seek\w*|open|ideal|prefer\w*|next|after|\?|$)"
      r"|.*\bwhat (?:are|do) you (?:looking|want|searching) (?:for|to do|in a)\b|.*\blooking for (?:a |an |any |new )*(?:job|role|work|opportunit\w+|position|change)s?\b|.*\bopen to (?:work|new|other|any|opportunit\w+|a new|roles|offers)\b(?!.*\bcontract)"
      r"|.*\b(?:on|in) the (?:job )?market\b|.*\bactively (?:looking|interviewing|searching|seeking)\b|.*\bjob (?:search|hunt|seek)\w*|.*\binterested in (?:a |this |our |any |new |the |an )*(?:role|position|job|opportunit\w+)s?\b)",
      ("what is your ideal job", "what position are you looking for", "are you open to new opportunities", "what are you looking for in your next role", "which roles interest you", "are you interested in a new role"),
      under=("why", "fit", "employed", "offers", "company", "contract", "relocate", "setup", "salary", "start", "visa", "travel", "dates", "strengths", "culture", "likes")),
    A("employed", CALL, "Are you working now?", "Yes. I've been a Data & ML Engineer at Walmart Global Tech since May 2025, working remotely.", "resume", "#walmart",
      r"^(?!.*\b(?:tell|describe|explain|more about|built|responsib\w+|details?)\b.*\bwalmart\b)(?!.*\bwalmart\b.*\b(?:built|responsib\w+|details?)\b)(?:.*)(?:\bare you (?:currently |still |now |presently )*(?:employed|working|with walmart|at walmart)\b(?! on)|\b(?:current|present|latest|most recent) (?:job|role|employer|company|position|title|employment|designation)\b|\bwhere (?:do|are) you (?:currently |now )?(?:work|working|employed)\b"
      r"|\bwho (?:do|are|is) you (?:currently )?(?:work|working) for\b|\bwho (?:are|is) you (?:currently )?(?:with|at)\b|\bhave a job\b|\bat the moment\b|\b(?:in|on) a project\b.{0,16}\b(?:currently|now|today)\b|\b(?:currently|now) (?:in|on) a project\b|\byour (?:job )?title\b|\byour employer\b|\bstill (?:at|with|in|working|employed)\b|\bwork(?:ing)? (?:now|currently|these days)\b)",
      ("what is your current job", "who is your current employer", "do you have a job now", "what is your current title", "are you between jobs"), under=("why", "pay-now", "start", "learning", "manager", "offers", "vendor")),
    A("contact", CALL, "How do I reach you?", f"Email is best: {EMAIL}. I'm also on LinkedIn, at {LINKEDIN.removeprefix('https://www.').rstrip('/')}.", "me", "#contact",
      r"\bcontact (?:you|details|info\w*)\b|\bhow (?:do|can|should|could) (?:i|we) (?:\w+ )?(?:contact|reach|message|get)\b|\breach (?:you|out)\b|\be-?mail (?:address|id|you|for you)\b|\bbest e-?mail\b|\bmail id\b|\byour e-?mail\b|\bget in touch\b|\blinkedin\b|\bmessage you\b|\bdm you\b|\bget (?:a )?hold of\b|\bsend (?:an? |you an? )?e-?mail\b|\bwhere (?:do|can|should) (?:i|we) (?:send|write|e-?mail)\b|\bconnect with you\b|\bbest way to\b.{0,20}\b(?:reach|contact)\b",
      ("what is your email", "how can i contact you", "are you on linkedin", "how do we get in touch"), under=("phone",)),
    A("phone", CALL, "What's your phone number?", f"I don't publish my number. Email me at {EMAIL} and we'll set up a call.", "me", "#contact",
      r"\b(?:phone|mobile|cell|telephone|whatsapp)\b(?! (?:screen|interview|app|dev))|\byour (?:number|contact number)\b|\bbest number\b|\bnumber to (?:reach|call|text)\b|\b(?:can|may|could) (?:i|we) (?:call|text|ring) you\b(?!.*\b(?:when|time|today|tomorrow|week)\b)",
      ("can i have your phone number", "what number can i call", "do you have whatsapp")),
    A("talk", CALL, "When can we talk?", f"Email me at {EMAIL} with a few times that suit you. I'm on New York time.", "me", "#contact",
      r"\b(?:when|what times?|what days?|slots?|availab\w+|schedule|free|set up|arrange|book|open)\b.{0,50}\b(?:interviews?|calls?|chat|talk|meet|meeting|speak|discuss|connect)\b(?! (?:me|us) through)|\b(?:interview|call|chat|talk|meet|meeting|speak|discuss|connect)\b(?! (?:me|us) through).{0,40}\b(?:when|times?|slots?|availab\w+|today|tomorrow|this week|next week|monday|tuesday|wednesday|thursday|friday|schedule)\b"
      r"|\b(?:good|best|convenient|suitable) times?\b|\btime ?zone\b|\bcalend\w+\b|\bquick (?:call|sync|chat)\b|\bhop on\b|\b(?:\d+|ten|fifteen|twenty|thirty) min(?:ute)?s?\b|\bbook (?:some |a )?(?:time|slot|meeting|call)\b|\b(?:today|tomorrow|monday|tuesday|wednesday|thursday|friday|next week|this week)\b.{0,16}\b\d{1,2}(?::\d\d)? ?(?:am|pm)?\b|\b(?:phone|video|recruiter|intro\w*) (?:screen|call|chat)\b|\bwork for a (?:screen|call|chat|quick)\b|\b(?:zoom|teams|google meet) (?:call|link|invite|meeting)\b",
      ("when are you free for a call", "are you available for an interview tomorrow", "can we schedule a chat", "what is your time zone", "do you have time to talk this week")),
    A("resume", CALL, "Can I get your resume?", f"This page follows my resume, in the same order. Email me at {EMAIL} for the file.", "me", "#walmart",
      r"\b(?:send\w*|shar\w+|get|see|download\w*|attach\w*|forward\w*|latest|updated|copy of|pdf|e-?mail)\b.{0,24}\b(?:resume|cv|curriculum vitae)\b(?!.{0,12}\b(?:gap|say|mention|list)\w*)|\b(?:got|have) (?:a|an|any|your|the) (?:\w+ ){0,2}(?:resume|cv)\b|\b(?:resume|cv) (?:in |as )?(?:a )?(?:pdf|file|link|copy|please|word)\b|^(?:your )?(?:resume|cv)\??$|\bpdf\b|\bword (?:doc\w*|version|file|format)\b|\bprintable\b|\bdownload (?:this|it)\b",
      ("send me your cv", "do you have an updated resume", "where can i download your resume", "please share your resume"), under=("about", "break")),

    # ------------------------------------------------------------------ where I've worked
    A("about", CAREER, "Tell me about yourself",
      "I'm an AI/ML engineer in New York with five years at Walmart, Google and Microsoft. I built the event streaming behind Walmart's store orders in two countries, and raised Google Maps' lane-change recall by 20%. "
      "Next, I want to build AI systems with customers, as a forward deployed engineer.", "resume", "#walmart",
      rf"^(?!.*\b(?:{AT}|project|experience with)\b)(?:.*\b(?:tell|say|share|give|know|hear|learn)\b.{{0,24}}\b(?:about (?:you|yourself)\b(?! project)|something about you|your (?:background|story|journey|profile|career|self)|yourself|(?:a |an |quick |brief |short )+(?:intro\w*|summary|overview|bio|rundown|pitch))"
      r"|.*\bintroduce\b|.*\btell (?:me|us) who you are\b|.*\b(?:should|must) (?:i|we) know about you\b|.*\bbio\b|.*\bwho (?:are|is) you\b(?! (?:currently |now )?(?:work|report|employ|talk|with|at)\w*)|.*\bwalk (?:me|us) through (?:your|the|you)\b|.*\bbrief (?:me|us)\b|.*\bdescribe yourself\b|.*\bpitch\b|.*\b(?:short|second|minute|quick|long) version\b|.*\bnutshell\b|.*(?<!in )(?<!of )\b(?:your|quick|brief|short|career|professional) (?:background|summary|bio|overview|introduction|intro)\b(?! (?:in|with)\b)"
      r"|.*\bwhat is your (?:story|background|deal)\b(?! (?:in|with)\b)|.*\bwhat do you do\b\s*(?:for a living|for work|exactly)?\s*\??$|.*\bsum(?:marize|marise| up)\b.{0,20}\b(?:you|your|career|experience|background|resume)\b|about(?: you)?\??$)",
      ("who are you", "walk me through your resume", "give me your elevator pitch", "what is your background", "describe yourself in a few sentences", "summarize your career", "what do you do"), under=("bot", "bot-how", "hire", "rating", "others", "extra")),
    A("years", CAREER, "How many years of experience do you have?", "Five years, at Microsoft, Google and Walmart, in data and machine learning.", "resume", "#walmart",
      r"\bhow (?:many|much)\b.{0,30}\b(?:years?|experience)\b|\byears of\b|\btotal (?:years|experience)\b|\bhow long have you (?:been|worked|working)\b.{0,20}(?:(?:in|as|doing|with)\b|\?|$)|\bhow (?:senior|experienced|junior) are you\b|\bwhat (?:level|seniority)\b|\bare you (?:a )?(?:senior|junior|mid|entry)\b|\bseniority\b|\blevel of experience\b|\bexperience level\b|\bentry[- ]level\b|\b\d+\+? years\b.{0,20}\bexperience\b",
      ("how much experience do you have", "years of experience", "how experienced are you", "how long have you been an engineer", "are you senior"), under=("dates",)),
    A("companies", CAREER, "Which companies have you worked for?", "Walmart Global Tech as a Data & ML Engineer, Google as a Machine Learning Engineer, and Microsoft as a Data Engineer.", "resume", "#walmart",
      rf"\bbefore (?:joining )?walmart\b|^(?!.*\b{AT}\b).*(?:\b(?:which|what|name|list)\b.{{0,12}}\b(?:companies|clients|employers|firms|organi[sz]ations)\b|\bwhere (?:have|did) you work(?:ed)?\b|\bwho have you worked (?:for|with)\b|\b(?:previous|past|former|last|prior|other|earlier) (?:compan\w+|employers?|jobs?|roles?|positions?|experience|work)\b|\b(?:work|employment|job|career) (?:history|experience)\b|\b(?:faang|big tech)\b)",
      ("where have you worked before", "what is your work history", "previous employers", "have you worked at big tech companies"), broad=True),
    A("dates", CAREER, "When did you work where?", "Microsoft from August 2020 to January 2023, Google from May 2024 to April 2025, and Walmart since May 2025.", "resume", "#walmart",
      rf"^(?=.*\b(?:{AT}|each|jobs?|compan\w+|employ\w+|roles?|there)\b)(?=.*\b(?:when did|when have|how long (?:did|were|have|was|are)|dates?|duration|tenure|timeline|since when|from when|start(?:ed)? at|join(?:ed)? (?:at )?{AT}|stay(?:ed)? at)\b)",
      ("when did you join google", "how long were you at microsoft", "what are your employment dates", "how long have you been at walmart", "how long did you stay at each company")),
    A("break", CAREER, "Is there a gap in your resume?", "I left Microsoft in January 2023 and joined Google in May 2024. I also completed a Master of Science in Data Science at Webster University, in December 2024.", "resume", "#about",
      r"\b(?:employment|career|resume|work|job|cv) gaps?\b|\bgaps? (?:in|on|between|after|from|of)\b(?!.*\b(?:skills?|knowledge)\b)|\bany gaps?\b|\b2023\b|\bbetween (?:microsoft and google|google and microsoft)\b|\bafter microsoft\b|\bbefore google\b|\bcareer break\b|\btime off\b|\bunemployed\b",
      ("why is there a gap between microsoft and google", "what did you do in 2023", "explain your career gap", "were you unemployed")),
    A("results", CAREER, "What results have you had?",
      "At Google, 20% more recall and 14% more accuracy on lane changes, worldwide. At Walmart, streaming for two countries, a schema change across 7 services with nothing broken, and 34 security vulnerabilities cleared.", "resume", "#walmart",
      r"\b(?:impact|results?|accomplish\w+|achiev\w+|outcomes?|metrics|kpis?|business value|contributions?)\b|\bnumbers behind\b|\bvalue (?:have|did) you\b|\b(?:a|what) difference\b",
      ("what have you accomplished", "what impact have you had", "show me numbers", "what have you delivered"), under=("achievement", "walmart", "google", "microsoft"), broad=True),
    A("walmart", CAREER, "What do you do at Walmart?",
      "I build the platforms behind Walmart's Store Feature Order Tool and Feature Space Planning, for stores in the US and Canada. So far that means event streaming for 2 markets, a schema change across 7 services, and 34 security vulnerabilities cleared.",
      "resume", "#walmart", r"\bwalmart\b|\bsfot\b|\bfsp\b|\bstore feature order\b|\bspace planning\b",
      ("tell me about your work at walmart", "what is your role at walmart", "what are your responsibilities at walmart", "walmart"), broad=True),
    A("google", CAREER, "What did you do at Google?",
      "I was a Machine Learning Engineer on the Google Maps pipeline that finds changed road lanes, worldwide. I led the integration of two new trace sources, which raised recall by 20% and accuracy by 14%. I also built LLM-based detection, and led the redesign of trace processing into Flume.",
      "resume", "#google", r"\bgoogle\b(?! cloud)|\bgoogle maps\b|\blane[- ](?:churn|chang|level)\w*|\bmaps\b(?! data)",
      ("tell me about your work at google", "what was your role at google", "what did you build at google", "google"), under=("walmart",), broad=True),
    A("microsoft", CAREER, "What did you do at Microsoft?",
      "I was a Data Engineer in Hyderabad, India. I ran root-cause analysis on cluster incidents with KQL, tracked service levels for management in Power BI, wrote the team's guides and mentored engineers.",
      "resume", "#microsoft", r"\bmicrosoft\b(?! (?:office|sql|power|azure|excel|teams))|\bhyderabad\b",
      ("tell me about your work at microsoft", "what was your role at microsoft", "microsoft"), under=("walmart", "google"), broad=True),
    A("industries", CAREER, "Which industries do you know?", "Retail at Walmart, maps at Google and cloud operations at Microsoft. On GitHub I've also built for healthcare, banking, field service and chip design, on synthetic data.", "resume", "#walmart",
      r"(?<!in the )(?<!in this )\bindustr(?:y|ies)\b|\bdomains?\b(?! (?:name|driven))|\bsectors?\b|\bverticals?\b",
      ("what domains have you worked in", "which sectors do you know")),

    # ------------------------------------------------------------------ how I work
    A("hire", WAY, "Why should we hire you?",
      "I've shipped data and machine learning systems at Walmart, Google and Microsoft, and the results are measured: 20% more recall on Google Maps lane changes, a schema change across 7 services with nothing broken, 34 security vulnerabilities cleared. "
      f"The code I can show is public, with {TESTS} passing tests.", "resume", "#walmart",
      r"\bwhy (?:should|would|must) (?:we|i|anyone|they|a company|someone)\b.{0,24}\b(?:hire|choose|pick|select|consider|interview|take|go with|recruit)\b|\bwhy you\b|\bsell (?:me|us|yourself)\b|\bconvince\b|\bwhat (?:can|would|will|do) you (?:bring|offer|add|contribute)\b|\bvalue (?:do|would|can|will) you\b|\bbest candidate\b"
      r"|\bbetter than\b|\bworth (?:interviewing|hiring|talking|a call|a look|meeting)\b|\bother (?:applicants|candidates)\b|\bwhat do we get\b|\bif we (?:hire|hired)\b|\b(?:good|great|strong|right) (?:hire|candidate|choice)\b|\bstand out\b|\bset you apart\b|\bsets you apart\b|\bmakes you (?:unique|different|special)\b|\bunique selling\b|\busp\b|\breasons? to (?:pick|hire|choose|interview|consider|select|submit|put|present|recommend)\b|\bhow (?:do|would|should|can) i (?:pitch|present|sell|describe|position) you\b|\bwhat makes you (?:a|the|worth)\b|\bmake your case\b|\b(?:bring|have) to (?:the|our) table\b|\bshort-?list you\b",
      ("why should i pick you over other candidates", "what makes you different", "what would you bring to the team", "are you a good candidate")),
    A("strengths", WAY, "What are your strengths?", "Getting data and machine learning work into production without breaking what's already there. At Walmart I shipped a schema change across 7 services without breaking any of them, and at Google I led the work that raised recall by 20%.", "resume", "#walmart",
      r"\bstrengths?\b|\bwhat\b.{0,24}\bstrong(?:est)? (?:in|at|with)\b\s*\??$|\bstrong(?:est)? (?:point|suit|skill|area)s?\b|\bwhat\b.{0,44}\b(?:best|great|good|excel) (?:at|in)\b(?! (?:google|walmart|microsoft))|\bexpertise\b|\bspeciali[sz]\w+|\bsuperpower\b|\bshine\b|\bareas?\b.{0,20}\bexperts?\b|\bexpert\s*\??$|\b(?:best|top) skills?\b|\bcore competenc\w+|\bwhat\b.{0,44}\byou (?:do )?(?:the )?best\b\s*\??$|\bwhat do you do (?:really )?well\b|\bknown for\b|\bfinest\b|\bqualities\b|\bskills?\b.{0,16}\bproudest\b",
      ("what are you best at", "what is your strongest skill", "what do you specialize in", "what is your area of expertise"), under=("hire", "rating")),
    A("weaknesses", WAY, "What are your weaknesses?", f"On tools, {listed(LACK)} not on my record. The closest I've used {listed(LACK.values(), after=False)}." if LACK else f"That's better said than written. Email me at {EMAIL} and we'll talk.", "resume", "#about",
      r"\bweak\w*|\bstruggl\w+|\bareas? (?:of|for|to) (?:improve\w*|growth|development)\b|\bimprove (?:on|in|about)\b|\bnot good at\b|\bwhat do (?:you not|not you) know\b|\bmissing (?:skill|from)\w*|\bskills?\b.{0,24}\b(?:missing|lack\w*)\b|\black\w*\b.{0,24}\bskills?\b|\bgaps? in your (?:skill|knowledge)\w*|\bskill gaps?\b|\bshortcoming\w*|\bwhat (?:cannot you|can you not)\b|\bred flags?\b|\bwhat (?:is|are) (?:you )?(?:lacking|missing)\b(?! (?:in|from|at) (?:your )?(?:current )?(?:job|role|work))|\bneed to learn\b|\b(?:still )?developing\b\s*\??$|\b(?:need|have|like|want) to (?:work on|get better at)\b(?! (?:weekends?|nights?|holidays?|site|onsite|w2|c2c))|\bget better at\b|\bgrowth areas?\b",
      ("what is your biggest weakness", "what skills are you missing", "what are you not good at", "where do you need to improve")),
    A("achievement", WAY, "What are you most proud of?", "At Google, I led the integration of two new trace sources into the lane-change pipeline for Google Maps. Worldwide recall rose by 20% and accuracy by 14%.", "resume", "#google",
      r"\b(?:biggest|greatest|proudest|best|top|most (?:significant|important|impressive|impactful|notable))\b.{0,34}\b(?:achievements?|accomplishments?|wins?|success\w*|results?|moment|contribution|impact)\b|(?<!skill are you )\bproud(?:est)?\b|\bbest thing\b|\bcareer highlights?\b|\bhighlight of\b",
      ("what is your biggest achievement", "what is your greatest accomplishment", "which project are you most proud of")),
    A("challenge", WAY, "Tell me about a hard problem you solved", "Changing a schema that 7 services at Walmart depend on, without breaking any of them. I put versioned migrations with rollback first, then released the shared models, the clients and the services in that order.", "resume", "#walmart-rollout",
      r"\b(?:hard(?:est)?|tough(?:est)?|biggest|difficult|challenging|complex|complicated|trick(?:y|iest))\b.{0,34}\b(?:problems?|challenges?|projects?|bugs?|things?|tasks?|issues?|technical|situations?)\b(?! (?:coworker|colleague|person|people))|\bchallenges?\b|\bproblem[- ]solving\b|\bmost (?:difficult|challenging|complex)\b",
      ("what is the hardest thing you have built", "describe a challenging project", "what was your toughest technical problem"), under=("coding-test", "achievement")),
    A("lead", WAY, "Have you led projects or people?", "Projects, yes: at Google I led the integration of two new trace sources and the redesign of trace processing into Flume. At Microsoft I mentored engineers. My resume doesn't list a people-management role.", "resume", "#google",
      r"(?<!to )(?<!senior )(?<!executive )\blead(?:er|ers|ership|ing|s)?\b(?! (?:time|to|you to))|\bled\b|\bmanag(?:e|ed|er|ing|ement)\b.{0,24}\b(?:teams?|people|person|engineers?|reports?|experience|others|anyone)\b|\b(?:teams?|people|engineers?)\b.{0,24}\bmanag(?:e|ed|ing)\b|\bpeople manage\w*|\brun(?:ning)? (?:a |the |your own )?(?:teams?|projects?)\b|\b(?:direct|have|any) reports\b|\bmentor\w*|\bcoach\w*|\bsupervis\w+|\bin charge of\b|\bownership\b|\bteam lead\b|\bown (?:a |the |an )?(?:project|product|system)\b|\bunder you\b|\bresponsible for (?:other )?(?:people|others)\b",
      ("do you have leadership experience", "have you managed a team", "do you mentor people", "have you been a tech lead"), under=("explain",), skills=("Mentoring",)),
    A("team", WAY, "How do you work with a team?", "I make it easy for others to build on my work. At Walmart I moved schemas, entities and clients into shared libraries, so the services that use them stay in step. At Microsoft I wrote the SOPs and troubleshooting guides, and mentored engineers.", "resume", "#microsoft-team",
      r"\bto work with\b(?! (?:gpt|claude|an? llm|llms|data|models?|sql|python|apis?)\b)|\bget along\b|\bteam ?(?:player|work\w*)\b|\bwork(?:ing|ed)? (?:well )?(?:in|with|on|as part of) (?:a |an |other |cross\S* |your |the |agile )*(?:teams?|people|others|colleagues|engineers)\b|\bcollaborat\w+|\bcross[- ]functional\b|\bindependent(?:ly)?\b|\b(?:alone|solo)\b|\bwork(?:ing)? style\b|\bremote team\b",
      ("are you a team player", "do you collaborate well", "how do you work with others", "can you work independently")),
    A("customers", WAY, "Have you worked with customers?", f"Not as a job title yet, and it's the move I want to make. The closest so far is Microsoft, where I gave management a running view of service levels. On GitHub I've built {BUSINESS} systems around customer problems, such as dispatch, churn and billing.", "resume", "#systems",
      r"(?<!which )(?<!what )(?<!name the )(?<!direct )(?<!my )(?<!our )\b(?:customers|clients|end[- ]users?)\b(?!.{0,12}\b(?:library|libraries|sdk|server|churn)\b)|\b(?:customer|client)[- ](?:facing|side|work|experience|engagements?)\b|\b(?:with|of|to|for|at) (?:a |an |real |actual )*(?:customer|client)\b(?! (?:in|of|based|located|who|that|is|has|needs?|looking|team|and)\b)|\bforward[- ]deployed\b|\bfde\b|\bpre-?sales\b|\bsolutions? (?:engineer|architect)\w*|\bfield engineer\w*",
      ("do you have customer facing experience", "have you worked directly with clients", "are you comfortable in front of customers", "do you have forward deployed experience"), under=("looking", "why", "real-data", "travel", "spoken"),
      skills=("Working directly with customers", "Forward deployed style projects")),
    A("explain", WAY, "Can you explain technical work to non-technical people?", "That was part of my job at Microsoft. I gave management a continuous view of service levels in Power BI, and wrote up unresolved incidents with their full technical and business impact.", "resume", "#microsoft-levels",
      r"\bnon-? ?technical\b|\bexplain(?:ing)?\b.{0,44}\b(?:to|for)\b|\bstakeholders?\b|\bpresent(?:ed|ing|ations?)\b|\bpresent to\b|\bexecutives?\b|\bbusiness (?:side|people|users|teams?)\b|\bcommunicat\w+",
      ("how are your communication skills", "how do you work with stakeholders", "do you present to executives"), skills=("Stakeholder communication",)),
    A("pressure", WAY, "How do you handle pressure?", "I've done it with production incidents. At Microsoft I took cluster incidents from alert to root cause against targets for time to acknowledge and time to mitigate, and escalated only what was left.", "resume", "#microsoft-incident",
      r"\bpressure\b|\bstress\w*|\bprod(?:uction)? (?:fires?|incidents?|issues?|outages?|problems?)\b|\bdeadlines?\b|\bprioriti[sz]\w+|\bmulti-?task\w*|\bfast[- ]paced\b|\burgen\w+\b(?! (?:requirements?|needs?|openings?|roles?|positions?|hiring|opportunit\w+|vacanc\w+|reqs?|jobs?)\b)|\bunder the gun\b|\bthings (?:break|go wrong|are on fire)\b|\bgo(?:es)? wrong\b|\boutages?\b|\bfirefight\w*|\b(?:goes|go|went|going|is) down\b|\bmiddle of the night\b|\bcrash\w*",
      ("how do you deal with tight deadlines", "how do you prioritize your work", "can you work in a fast paced environment")),
    A("learning", WAY, "How do you keep learning?", f"I build in public: one tested improvement a day, on GitHub. I also finished a master's in data science in December 2024, and I'm a Claude Certified Architect.", "github", GITHUB,
      r"\b(?:keep|stay|keeping|staying)\b.{0,24}\b(?:up[- ]to[- ]date|current|learning|updated|sharp|fresh|up with)\b|(?<!machine )(?<!deep )(?<!reinforcement )(?<!transfer )\blearn(?:ing|er|s|ed|t)?\b(?! (?:engineer|model|pipeline))|\bself[- ]taught\b|\bpick(?:ing)? up\b.{0,20}\b(?:new|tech\w*|things|tools|skills)\b|\bramp(?:ing)? up\b|\badapt(?:s|ing|able|ability)?\b|\bside projects?\b|\bcurious\b|\bcuriosity\b|\bin your own time\b|\bup to speed\b|\bteach(?:ing)? yourself\b",
      ("how do you stay up to date with ai", "do you learn new things quickly"), under=("weaknesses", "projects", "first")),
    A("future", WAY, "Where do you see yourself in five years?", "Building AI systems with customers. That's the direction I'm taking now, as a forward deployed engineer.", "me", "#contact",
      r"\b(?:five|5|ten|10|three|3|two|2|few)[- ]years? (?:from now|time|plan|down|ahead)\b|\bin (?:the next )?(?:five|5|ten|10|three|3|a few) years\b|\blong[- ]term\b|\bcareer (?:plan|path|goals?|objective|aspiration|direction)s?\b|\bsee yourself\b(?! (?:in|at|near) " + PLACES + r")|\bcareer\b.{0,12}\b(?:heading|going)\b|\bfuture plans?\b|\bambiti\w+|\bnext step\b",
      ("what are your career goals", "what is your five year plan", "what are your long term goals"), under=("visa",)),
    A("fit", WAY, "Do you fit our role?", "Paste the job post under the first tab, Job post. The agent checks every requirement against my record, and shows what's missing too.", "page", "#agent",
      r"\b(?:fit|match|qualified|qualif(?:y|ications? for)|suitable|suit|right person|a good match)\b.{0,34}\b(?:role|job|position|us|team|description|posting|company|opening|requirements?|this)\b|\b(?:our|this|the|my) (?:job description|role|position|opening|vacancy|job post(?:ing)?)\b|\bjob description\b|\bwork (?:here|for us|with us)\b|\bjoin (?:us|our)\b|\bdo (?:the|this|that) job\b|\bwe (?:are|'re) (?:hiring|looking for)\b|\bwhat we (?:need|want)\b|\b(?:meet|match|cover|have) (?:all )?(?:our|the|your|these|all) (?:requirements?|needs|criteria|qualifications)\b|\bright for (?:this|the|our|us|it|a|an)\b",
      ("are you a fit for this job", "do you match our job description", "are you qualified for this position", "can you do this job"), under=("salary", "start", "visa", "relocate", "setup", "contract", "company", "hire", "travel", "privacy", "contact", "heard")),
    A("company", "", "Why do you want to work here?", "The agent doesn't know which company you're with. Paste the job post under the first tab and it will show where my record meets it, or email me and I'll answer that one myself.", "page", "#agent",
      r"\bwhy (?:us|our company|this company|this (?:role|job|position|opportunity)|do you want (?:to (?:work|join)|this|our))\b|\bwhat do you know about (?:us|our)\b|\bwhy .{0,20}\bwork (?:here|for us|with us|at our)\b|\binterests? you (?:about|in) (?:us|our|this)\b",
      ("why do you want to join our company", "what do you know about our company", "why this role")),

    # ------------------------------------------------------------------ AI and engineering
    A("stack", AI, "What's your tech stack?", "Python first, then SQL, Java, KQL and R. For data, GCP Pub/Sub, Flume, Liquibase and data contracts. For the rest, GCP, AWS and Azure, with Kubernetes, Docker, CI/CD, FastAPI and Django.", "resume", "#about",
      r"\b(?:tech(?:nology|nical)?|tool) ?(?:stack|skills?|set|tools|expertise|background|proficienc\w+)\b|\bstack\b|\bskill ?sets?\b|\b(?:key|main|core|primary|top|your|which|all|other|hard) (?:technical )?skills?\b|\bwhat (?:tools|technologies|tech|software|skills)\b|\btools (?:do|have) you\b|\bwhat do you (?:know|use)\b\s*\??$|\btechnologies\b|\bwhich tools\b|\bcode with\b|\btool ?(?:box|kit|belt)\b",
      ("what technologies do you use", "list your skills", "what tools do you know", "what are your main skills"), under=("databases", "cloud"), broad=True),
    A("languages", AI, "Which programming languages do you know?", "Python, SQL, Java, KQL and R. Python is the one I use most.", "resume", "#about",
      r"\b(?:programming|coding|scripting|computer) languages?\b|\blanguages?\b.{0,24}\b(?:code|coding|program\w*|write|use|used|know|work|stack)\b(?!.*\bspeak)|\b(?:which|what|preferred|favou?rite|main|strongest) languages?\b(?!.*\b(?:speak|spoken|fluent)\b)",
      ("what do you code in", "what languages can you program in", "which language are you strongest in")),
    A("cloud", AI, "Which clouds have you used?", "GCP, AWS with S3, RDS, Lambda and SQS, and Azure with Data Explorer and DevOps.", "resume", "#about",
      r"\bclouds?\b(?! ?(?:computing fundamentals|sql))(?<!google cloud)",
      ("which cloud platforms do you know", "do you have cloud experience", "are you good with aws gcp or azure"), broad=True),
    A("databases", AI, "Which databases do you know?", "SQL Server, PostgreSQL, MySQL, MongoDB and Redis.", "resume", "#about",
      r"(?<!vector )(?<!graph )\bdatabases?\b(?! migration)|\bdata ?stores?\b|\bdbs\b|\brdbms\b|\brelational\b",
      ("what databases have you worked with", "sql or nosql"), broad=True),
    A("ml", AI, "What's your machine learning experience?", "At Google I worked on the global Google Maps pipeline that finds changed road lanes, where recall rose by 20% and accuracy by 14%. My resume also covers NLP, feature engineering, predictive analytics, time series and geospatial data.", "resume", "#google",
      r"(?<!opinion on )(?<!think of )(?<!think about )(?<!view on )(?<!take on )\b(?:machine learning|ml|data science|ai)\b(?!/)(?!.{0,24}\b(?:roles?|jobs?|positions?|systems with|engineer roles)\b)",
      ("do you know machine learning", "how strong is your ml", "what ai experience do you have", "have you trained models", "what models have you built"), broad=True, skills=("Machine learning",)),
    A("llm", AI, "Have you worked with LLMs?", "Yes, at work and in the open. At Google I designed and implemented LLM-based detection inside the lane-change pipeline. On GitHub I've built agents, RAG, an LLM gateway, an eval harness and LoRA fine-tuning.", "resume", "#google-read",
      r"\bllms?\b(?! gateway)|\blarge language models?\b|\blanguage models?\b|\bgen(?:erative)?[- ]?ai\b|\bgpt\S*|\bfoundation models?\b",
      ("what is your experience with large language models", "do you have generative ai experience", "have you built anything with gpt"), under=("agents", "rag", "evals", "bot", "bot-how", "gateway", "tuning"), skills=("Large language models",)),
    A("agents", AI, "Have you built AI agents?", "Yes. In my agent orchestration system a supervisor plans, specialist agents call only the tools they're allowed, and anything risky waits for a person to approve it. The agent answering you runs on it.", "github", "#sys-agent-orchestration-system",
      r"\bai agents?\b|\b(?:built|build|building|made|create[ds]?|develop\w*|worked|work|experience|with|know|multi|orchestrat\w+|llm|autonomous)\b.{0,24}\bagents?\b|\bagentic\b|\bmulti-?agent\b|\btool[- ]calling\b|\bfunction[- ]calling\b|\bhuman[- ](?:in[- ]the[- ]loop|approval|oversight|review)\b|\bguardrails?\b|\bagents?\b.{0,24}\b(?:experience|built|production|approval|work)\b",
      ("do you have experience with agentic ai", "have you built agents with human approval"), under=("bot", "bot-how"), skills=("Agents", "Human oversight and guardrails")),
    A("rag", AI, "Have you built RAG?", "Yes. My pipeline merges keyword and vector search, checks every quote against its source, and refuses when nothing supports an answer. The agent answering you uses it.", "github", "#sys-rag-hybrid-search-pipeline",
      r"\brag\b|\bretrieval\b|\bsemantic search\b|\bhybrid search\b|\bhallucinat\w+|\bgrounded\b|\bcitations?\b|\bmak(?:e|es|ing) (?:things|stuff|it|facts|answers) up\b|\binvent\w* (?:answers|facts|things)\b",
      ("do you have rag experience", "how do you stop hallucinations", "have you built a retrieval augmented generation system"), skills=("Retrieval-augmented generation",)),
    A("tuning", AI, "Have you fine-tuned models?", "In the open, yes. I wrote a small transformer with its own backpropagation, then fine-tuned it with LoRA adapters while training 8.71% of the weights.", "github", "#sys-lora-finetuning-from-scratch",
      r"\bfine[- ]?tun\w+|\bq?lora\b|\bpeft\b|\btrain(?:ed|ing)? (?:a |an |your |any |own )*(?:llm|language model|transformer|neural network)s?\b",
      ("do you know lora", "have you trained a transformer"), skills=("Fine-tuning", "Transformers and deep learning")),
    A("evals", AI, "How do you test AI systems?", "With evals that can fail a build. My eval harness scores answers against a dataset, compares two runs, names every case that got worse, and returns an exit code to CI.", "github", "#sys-llm-eval-harness",
      r"\bevals?\b|\bmetrics\b.{0,24}\b(?:llms?|models?|ai)\b|\bmodels?\b.{0,16}\b(?:worse|degrad\w+|drift\w*)\b|\bgood enough to (?:ship|launch|release)\b|\b(?:outputs?|answers?)\b.{0,16}\b(?:is|are) (?:good|right|correct|reliable|accurate)\b|\bevaluat\w+\b.{0,34}\b(?:llms?|models?|ai|outputs?|quality|prompts?|agents?|answers?|systems?|chatbots?)\b|\b(?:llms?|models?|ai|prompts?|agents?)\b.{0,24}\b(?:evaluat\w+|quality|testing|tested|test)\b|\b(?:test|testing|measure)\b.{0,24}\b(?:llms?|models?|ai|prompts?|agents?)\b",
      ("how do you evaluate llms", "how do you measure model quality", "do you write evals"), skills=("LLM evaluation",)),
    A("production", AI, "Have you put models into production?", "Yes. At Google I worked on the global lane-change pipeline for Google Maps, and designed and implemented LLM-based detection inside it.", "resume", "#google",
      r"\b(?:in|into|to) prod(?:uction)?\b(?!.{0,16}\b(?:incident|bug)s?\b)|\bproduction (?:experience|systems?|ml|models?|grade|level|environments?)\b|\bdeploy\w*\b.{0,24}\b(?:models?|ml|ai|systems?)\b|\bmodels? deploy\w*|\bmlops\b|\bship(?:ped|ping)?\b.{0,20}\b(?:models?|ml|ai|production|software|code|products?|anything|features?)\b|\b(?:go|goes|going|gone|went) live\b|\b(?:real|actual) users\b|\breach(?:ed)? (?:real )?(?:customers|users)\b|\bprototyp\w+\b",
      ("do you have mlops experience", "have you deployed machine learning models", "have you shipped anything to production"), skills=("Shipping to production", "MLOps and monitoring")),
    A("pipelines", AI, "Have you built data pipelines?", "Yes, at Walmart and Google. At Walmart I built a multi-tenant Pub/Sub pipeline in Python that streams events for two countries, and at Google I led the redesign of trace processing into Flume.", "resume", "#walmart-streams",
      r"\b(?:data )?pipelines?\b|\betl\b|\belt\b|\bdata engineer\w*|\bbatch (?:process\w*|jobs?)\b|\bbig data\b",
      ("do you have data engineering experience", "tell me about a pipeline you built", "have you done etl"), under=("agents", "rag", "llm"), skills=("Data pipelines",)),
    A("tests", AI, "Do you write tests?", f"Yes. My streaming pipeline at Walmart has 100% coverage with more than 45 unit tests, and my projects on GitHub have {TESTS} passing tests.", "resume", "#walmart-streams",
      r"(?<!coding )(?<!drug )(?<!home )(?<!a/b )(?<!technical )\btests?\b|\btesting\b|\btested\b|\bcoverage\b|\btdd\b|\bcode quality\b|\bqa\b",
      ("how do you test your code", "what is your test coverage", "do you write unit tests"), under=("evals", "coding-test", "projects", "background"), skills=("Automated testing",)),
    A("scale", AI, "How much data have you worked with?", "My resume gives scope, not volumes: a worldwide pipeline for Google Maps, and event streaming for Walmart stores in two countries. Email me for the rest.", "resume", "#google",
      r"\b(?:scale|volume|size|terabytes?|petabytes?|tb|pb|millions?|billions?|throughput|qps|rps)\b.{0,34}\b(?:data|traffic|events?|requests?|records?|rows|traces?|handled?|process\w*|pipelines?|systems?|models?|work\w*)\b|\bhow (?:much|big|large)\b.{0,24}\b(?:data|traffic|datasets?|pipeline)\b|\b(?:at|large|massive) scale\b|\bdata volumes?\b|\bscalab\w+|\b(?:large|big|huge|high)[- ](?:volumes?|scale|datasets?)\b|\bvolumes? of data\b|\b(?:largest|biggest) (?:data\w*|tables?|pipelines?)\b",
      ("what scale have you worked at", "how big were the datasets", "how many events per day did you process")),
    A("design", AI, "Have you designed systems?", "Yes. At Walmart I built the event streaming so that a new market needs only configuration. At Google I led the redesign of trace processing, from in-memory collections to a flattened Flume pipeline that handles each trace on its own.", "resume", "#google-flume",
      r"\b(?:system|software|solution) design\w*|(?<!certified )\barchitect(?:ure|ed|ing)?\b(?!.*\bcertifi)|\bdesign(?:ed|ing)?\b.{0,24}\b(?:systems?|architectures?|platforms?|services?|apis?)\b",
      ("do you do system design", "what architectures have you designed", "tell me about a system you designed"), under=("site",)),
    A("rating", "", "How would you rate your skills?", "I'd rather show the work than give a score.", "me", "#about",
      r"\b(?:rate|rank|score) (?:your\w*|you (?:in|at|on|as))\b|\b(?:would|do|can) you (?:rate|rank|score)\b|\bout of (?:10|ten|5|five|100)\b|\byourself a (?:score|rating|grade)\b|\bon a scale\b|\bhow (?:good|strong|proficient|comfortable|well|advanced|skilled) (?:are|is|do|would) (?:you|your)\b|\bproficiency\b|\byour level (?:of(?! experience)|in|with)\b|\bskill level\b",
      ("rate yourself", "how good are you"), under=("ml", "explain", "evals", "lead", "team", "customers", "pressure", "learning", "languages", "design", "tests", "agents", "rag", "llm", "tuning", "production", "pipelines", "databases", "cloud", "fit", "spoken")),

    # ------------------------------------------------------------------ education
    A("degree", SCHOOL, "What's your degree?", "A Master of Science in Data Science from Webster University, completed in December 2024.", "resume", "#about-school",
      r"\bdegrees?\b|\beducation\w*|(?<!case )\bstud(?:y|ied|ies|ying)\b(?! in your own)|\bstudent\b(?! visa)|\buniversit\w+|\bcolleges?\b|\bschool(?:ing)?\b|\bmaster(?:'?s| of)\b|\bmasters\b|\bgraduat\w+|\bacademic\w*|\bmajor(?:ed)?\b|\bph\.?d\b|\bdoctorate\b|\bwebster\b|\bhighest qualification\b|\bacademic qualifications?\b|\bqualifications\s*\??$",
      ("where did you go to school", "what did you study", "do you have a masters", "when did you graduate", "educational background"), under=("bachelor", "gpa")),
    A("bachelor", SCHOOL, "Do you have a bachelor's degree?", f"My resume lists my master's, from Webster University. It doesn't list my bachelor's, so please ask me about it at {EMAIL}.", "resume", "#about-school",
      r"\bbachelor\w*|\bunder-?grad\w*|\bb\.?(?:tech|sc)\b|\bb\.e\b|\bbs\b(?= (?:in|degree|from))|\bfirst degree\b|\b4[- ]year degree\b",
      ("where did you do your undergrad", "do you have a bs in computer science", "bachelors degree")),
    A("certs", SCHOOL, "Are you certified?", "Yes. I'm a Claude Certified Architect at the Foundations level, from Anthropic. I also have certificates in Microsoft Power BI, Advanced Data Analysis and Cloud Computing Fundamentals.", "resume", "#about-school",
      r"\bcertif\w+|\bcerts?\b|\baccredit\w+|\bcredentials?\b|\bcertified\b", ("what certifications do you have", "do you have any certificates"), skills=("AWS", "Azure", "Google Cloud", "Claude or Anthropic")),

    # ------------------------------------------------------------------ my code and this page
    A("projects", CODE, "What have you built on GitHub?", f"{ALL} open-source projects in Python, with {TESTS} passing tests at the last look: agents and LLM systems, business tools, healthcare, banking and hardware. {DRAWN} of them have a dashboard further down this page.", "github", "#systems",
      r"\b(?:see|look at|read|view|check|find|share) (?:your |the |some |any )?(?:source )?code\b|\bwhere is your code\b|\bpublic (?:code|repo\w*)\b|\b(?:projects?|portfolio|github|repos?|repositor\w+|open[- ]source|code samples?|sample code|work samples?|personal projects?)\b|\bwhat (?:have|did|do) you (?:built|build|made|make|created?)\b\s*\??$",
      ("show me your projects", "where can i see your code", "what is your github", "how many projects do you have", "do you have code samples", "do you contribute to open source"), under=("first", "site", "real-data", "achievement", "challenge"), broad=True),
    A("first", CODE, "Which project should I look at first?", "Agent orchestration. It's the one running the agent you're talking to, and its dashboard shows a run stopping to wait for approval.", "github", "#sys-agent-orchestration-system",
      r"\b(?:which|what)\b.{0,24}\b(?:projects?|repos?|demos?|one)\b.{0,34}\b(?:first|start|best|favou?rite|recommend|look|see|check|highlight|relevant)\b|\b(?:favou?rite|best|top|strongest|most interesting) (?:\w+ )?(?:project|repo|demo)\b",
      ("what is your best project", "what is your favourite project", "which repo should i check"), under=("achievement",)),
    A("real-data", CODE, "Is this real company data?", "No. There is no employer code or data here. The projects run on synthetic data, and the page says so.", "page", "#systems",
      r"\b(?:real|actual|confidential|proprietary|synthetic|simulated|fake|company|employer|customer) (?:\w+ )?(?:data|code|numbers|systems)\b|\bndas?\b|\b(?:walmart|google|microsoft)(?:'?s)? (?:code|data)\b|\bis (?:this|the|that) (?:data|code) (?:real|yours)\b|\bconfidential\b",
      ("is the data on this page real", "is this walmart code", "did you use confidential data")),
    A("bot", CODE, "Am I talking to an AI?", "This is a small agent in Python, not a chatbot. There is no language model behind it: it finds the answer I've written, or a sentence from my record, and checks it word for word before you see it.", "page", "#sys-agent-orchestration-system",
      r"\bare you (?:a |an |really |the )*(?:bot|robot|ai|real|human|chatgpt|gpt|claude|llm|agent|machine|person|chatbot)\b(?! (?:engineer|architect|certified))|\bis this (?:a |an |really |the )*(?:ai|chatgpt|bot|llm|chatbot|person|automated|real person|real human)\b|\bis this real\s*\??$|\bwho am i (?:talking|speaking|chatting|writing)\b|\bwhich (?:model|llm)\b.{0,30}\b(?:this|you|powers|behind|running)\b|\bwhat (?:model|llm) (?:is|are|do|powers)\b.{0,24}\b(?:this|you|using|running)\b|\bam i (?:talking|speaking|chatting)\b|\ba chatbot\s*\??$|\b(?:chatting|talking|speaking) (?:with|to) you\b|\b(?:person|human|someone|anyone) (?:answering|behind|typing|replying|reading|there)\b",
      ("are you chatgpt", "is this a real person", "is this an ai", "which model is this"), under=("evals",)),
    A("bot-how", CODE, "How does this agent work?", "It runs in your browser, in Python, on two of my own packages: one plans the steps and keeps the log, the other searches my record and checks the quotes. A small classifier matches your question to the answers I've written. The log of every step is under Audit trail.", "page", "#sys-agent-orchestration-system",
      r"\bhow (?:do|does|is|was) (?:this|the|your|that) (?:agent|bot|thing|chat|assistant|tool|page|demo)\b.{0,20}\b(?:work|built|made|answer|know)\w*|\bwhat is (?:this|the) (?:agent|bot|thing|chat|assistant|tool)\b|\bhow (?:do|does) (?:this|it) work\b|\bhow do you (?:work|answer|know (?:this|that|all))\b\s*\??$|\bwhat powers\b|\baudit trail\b",
      ("how was this agent built", "how does the agent answer"), under=("site",)),
    A("site", CODE, "How was this site made?", "Press Inspect at the top, or X on your keyboard, and each section shows the Python that wrote it. For who did what, please ask me.", "page", "#top",
      r"\b(?:who|how|did you|do you|have you|what)\b.{0,24}\b(?:built|build|made|make|design\w*|created?|wrote|coded?|develop\w*)\b.{0,24}\b(?:this|the|your) (?:web ?)?(?:site|website|page|portfolio)\b|\bthis (?:site|website|page|portfolio)\b.{0,24}\b(?:built|made|designed|created|template)\b|\bdid you (?:build|make|design|code) this\b",
      ("did you build this website yourself", "what is this site built with")),
    A("privacy", CODE, "Do you keep what I type?", "No. The agent runs in your browser, and nothing you type leaves it.", "page", "#agent",
      r"\bprivacy\b|\bmy (?:job post|posting|post|job description)\b.{0,20}\b(?:stored|saved|kept|sent|shared|logged)\b|\b(?:store|stored|save|saved|keep|kept|log|logged|track|tracked|tracking|record|recorded|collect|collected|send|sent)\b.{0,34}\b(?:question|questions|my data|my information|what i|i type|anything i|job post|this chat|conversation)\b|\bis (?:this|it) (?:private|secure|safe)\b|\bmy (?:data|information|question)\b|\bwho (?:sees|reads|can see)\b|\bwhat i (?:type|write|enter|paste|ask)\b|\b(?:logging|recording|saving|storing|tracking|keeping) (?:this|my|me|our|what|the (?:chat|conversation))\b",
      ("is my job post stored", "do you save my questions", "is this private")),

    # ------------------------------------------------------------------ small talk
    A("hello", "", "Hello", "Hi. Ask what you'd ask me on a first call: experience, skills, visa, salary, when I can start.", "page", "#contact",
      r"^(?:hi|hello|hey|hiya|hola|namaste|greetings|howdy|yo|good (?:morning|afternoon|evening|day))\b[^a-z]*(?:there|you|agent|all|shashank)?[^a-z]*$|^(?:hi |hello |hey )?(?:there )?[, ]*how are you\b(?: doing| today)?\s*\??$|\bwhat is up\b", ("hi there", "good morning")),
    A("thanks", "", "Thank you", f"You're welcome. If this looks like a fit, email me at {EMAIL}.", "me", "#contact",
      r"^(?:ok(?:ay)?[,. ]*)?(?:many |great[,. ]*)?(?:thanks?|thank you|thx|ty|cheers|great|cool|nice|awesome|perfect|got it|good(?! (?:morning|afternoon|evening|day))|wow|impressive|love it|amazing|bye|goodbye|see you|talk soon)\b[^?]{0,40}$", ("thanks a lot", "that is helpful")),
    A("help", "", "What can I ask?", "Anything you'd ask on a first call: experience, skills, visa, salary, location, when I can start, or a project. The list below has the questions I've answered already.", "page", "#agent",
      r"\bwhat (?:can|should|could|do|else can) i ask\b|\bwhat (?:questions |things |else )?can you (?:do|answer|tell)\b|^(?:help|options|menu|\?+)$|\bgive me (?:examples?|ideas)\b", ("help", "what questions can you answer")),
    A("personal", "", "A personal question", "That's personal and has nothing to do with the work, so the agent leaves it out.", "page", "",
      r"\bhow old\b|\byour (?:age|race|gender|sex|caste|ethnicity|nationality|religion|wife|husband|spouse|girlfriend|boyfriend|kids|children|family|birthday|weight|height|politics)\b|\bdate of birth\b|\bdob\b|\b(?:married|marital|pregnan\w+|religio\w+|hindu|muslim|christian|jewish|ethnic\w*|nationality|national origin|disabilit\w+|disabled|sexual\w*|transgender)\b"
      r"|\bare you (?:single|gay|straight|white|black|asian|indian|sick|healthy|a (?:man|woman))\b|\bdo you have (?:a )?(?:kids|children|family|wife|husband|girlfriend|boyfriend)\b|\bhealth (?:conditions?|issues?|problems?)\b|\bmedical (?:conditions?|history)\b|\b(?:ssn|social security|passport number)\b|\bwho (?:did|do|will) you vote\b|\bdemocrat|\brepublican",
      ("are you married", "what is your religion", "do you have kids")),
)

# questions I have not answered yet: the agent says so, and points to my email
OPEN: tuple[tuple[str, str, str, tuple[str, ...]], ...] = (
    ("pay-now", "my current pay", rf"\b(?:current|currently|present|last|previous|existing|now|past|drawn)\b[^,;?]{{0,28}}?\b(?:salary|pay|paid|payslip|compensation|ctc|package|rate|making|earning|earn|make|wage)\b(?! (?:expect|range|a |an |the |it|mistake|sure|you))|\bhow much (?:do|are|did|were) you (?:currently )?(?:make|earn|making|earning|get paid|paid)\b|\bwhat (?:are|do) you (?:\w+ )?(?:earn\w*|make|making|paid)\b(?! (?:sure|of))|\bsalary history\b|\bpayslip\b|\b{AT}\b.{{0,20}}\b(?:pay|salary)\b|\bpaid (?:at|by) {AT}\b", ("what is your current salary", "how much do you make now")),
    ("travel", "travel", r"\btravel\w*", ("are you willing to travel", "how much can you travel", "are you ok with 50 percent travel")),
    ("clearance", "a security clearance", r"\b(?:security )?clearances?\b|\bts/?sci\b|\bpolygraph\b|\bpublic trust\b|\btop secret\b", ("do you have a security clearance",)),
    ("references", "references", r"\breferences?\b(?! (?:letter|implementation|architecture))|\breferees?\b|\brecommendation letters?\b|\bvouch\b|\b(?:talk|speak|contact|call|reach)\b.{0,12}\byour (?:\w+ )?(?:managers?|boss\w*|colleagues?|supervisors?)\b|\bon your behalf\b|\bcall about you\b", ("can you provide references",)),
    ("background", "background checks", r"\bbackground (?:check|verification|screen\w*)s?\b|\bverif\w+ (?:of )?(?:your )?employment\b|\bemployment verification\b|\bdrug (?:tests?|screen\w*)\b|\bcriminal\b|\bconvict\w+|\bfelon\w*|\be-?verify\b", ("will you pass a background check",)),
    ("offers", "other offers or interviews", r"\b(?:other|any|competing|pending|multiple|counter) (?:job )?(?:offers?|interviews?|processes|applications?)\b|\boffers? in hand\b|\binterviewing (?:elsewhere|with|anywhere|at)\b|\bcounter-?offer\b|\bhow is (?:your|the) (?:job )?search\b|\b(?:talking|speaking|interviewing|in process|in talks) (?:to|with) (?:any )?(?:other|another|anyone|anybody|someone)\b|\b(?:other|another) (?:recruiters?|agenc\w+|vendors?)\b", ("do you have any other offers", "are you interviewing elsewhere")),
    ("gpa", "my grades", r"\bgpa\b|\bcgpa\b|\bgrades?\b(?! (?:python|code|software|quality|system))|\bhonou?rs\b|\bpercentage\b|\bclass rank\b", ("what was your gpa",)),
    ("spoken", "the languages I speak", r"(?<!to )(?<!we )(?<!can )(?<!i )\bspeak\b(?! (?:to|with|about|at|on|for|soon|today|tomorrow))|\bspoken\b|\bfluent\b(?! in (?:python|sql|java|r)\b)|\bmother tongue\b|\bnative (?:language|speaker)\b|\benglish\b|\bhindi\b|\btelugu\b|\bspanish\b|\bbilingual\b|\bmultilingual\b", ("what languages do you speak", "how is your english")),
    ("vendor", "whether I was hired directly or through a vendor", rf"\b(?:contractors?|contract|vendors?|direct(?:ly)?|full[- ]time|fte|third[- ]party|payroll|agency|employee)\b.{{0,44}}\b(?:at|for|by|with|of) {AT}\b|\b{AT}\b.{{0,44}}\b(?:contractors?|contract|vendors?|directly|direct|fte|agency|payroll|full[- ]time|employee)\b|\bend client\b|\bemployer of record at\b", ("were you a contractor at google", "did google hire you directly")),
    ("team-size", "team sizes", r"\bteam size\b|\bhow (?:big|large|many)\b.{0,24}\b(?:team|people|engineers|developers|reports|members)\b|\bsize of (?:your|the) team\b", ("how big was your team",)),
    ("manager", "who I report to", r"\bwho (?:did|do|was|is|were) you(?:r)? (?:report\w*|boss|manager|supervisor)\b|\breport(?:ed|ing)? to\b(?! work)|\byour (?:boss|manager|supervisor)\b", ("who did you report to",)),
    ("moves", "why I made each move", rf"\bwhy\b.{{0,20}}\b(?:leave|left|leaving)\b.{{0,12}}\b(?:google|microsoft)\b|\breasons? for leaving (?:google|microsoft)\b|\bshort (?:stints?|tenures?)\b|\bjob[- ]hopp\w+|\bso many (?:job |company )?(?:jobs|changes|moves|companies)\b|\bonly (?:a|one|1) year\b|\bwhy .{{0,20}}\b(?:switch|chang)\w+ (?:jobs|companies) so\b|\blaid off\b|\blay-?offs?\b|\bfired\b|\blet go\b", ("why did you leave google", "why did you leave microsoft", "why do you change jobs so often", "were you laid off")),
    ("shifts", "shifts or hours", r"\b(?:night|weekend|evening|rotating|day) (?:shifts?|work|hours)\b|\bshifts?\b|\bovertime\b|\bwork(?:ing)? (?:on )?weekends?\b|\bhours (?:a|per) week\b|\bworking hours\b|\b24/7\b|\bon[- ]call\b", ("can you work weekends", "are you ok with night shifts")),
    ("hobbies", "life outside work", r"\bhobb\w+|\boutside (?:of )?(?:work|the office)\b|\bfor fun\b|\b(?:free|spare) time\b|\bon weekends\b|\bfavou?rite (?:food|movie|book|colou?r|music|team|sport|song|show)\b|\bsports?\b|\bpersonal interests?\b", ("what are your hobbies", "what do you do for fun")),
    ("relocation-help", "relocation costs", r"\brelocate (?:assistance|package|support|help|budget|costs?|expenses|allowance|bonus)\b", ("do you need relocation assistance",)),
    ("coding-test", "coding tests and interview rounds", r"\b(?:coding|take[- ]?home|technical|online|skills?|aptitude|live coding) (?:tests?|assessments?|challenges?|assignments?|interviews?|exercises?|rounds?|screens?)\b|\bleetcode\b|\bhacker ?rank\b|\bwhiteboard\w*|\blive coding\b|\bpair program\w*", ("would you do a take home test", "are you ok with a coding interview")),
    ("story", "that kind of story", r"\b(?:time|situation|example|instance|moment)\b.{0,34}\b(?:fail\w*|mistakes?|conflicts?|disagree\w*|wrong)\b|\b(?:biggest|worst) (?:failure|mistake|regret)\b|\bfail(?:ed|ure)\b.{0,20}\?|\b(?:conflicts?|disagreements?)\b.{0,24}\b(?:team|coworkers?|colleagues?|manager|boss|someone|people)\b|\bdifficult (?:coworkers?|colleagues?|person|people|boss|manager)\b", ("tell me about a time you failed", "how do you handle conflict", "describe a disagreement with a coworker")),
    ("feedback", "how I take feedback", r"\bfeedback\b|\bcriticism\b|\bcritique\b", ("how do you take feedback", "how do you handle criticism")),
    ("culture", "what I look for in a team or a company", r"\bcultures?\b|\bwork environments?\b|\blook(?:ing)? for in an? (?:manager|boss|team|company|leader)\b|\bideal (?:environment|company|team|manager|boss)\b|\b(?:size|kind|type|sort) of (?:company|manager|team)\b|\bdeal[- ]?breakers?\b",
     ("what is your ideal work environment", "what do you look for in a manager", "what company culture suits you", "what are your deal breakers")),
    ("likes", "what I like and dislike about my jobs", r"\b(?:like|liked|enjoy\w*|love[ds]?|dislike[ds]?|hate[ds]?|frustrat\w+|favou?rite (?:part|thing))\b.{0,24}\b(?:about|part of|at)\b.{0,24}\b(?:jobs?|roles?|company|walmart|google|microsoft|work)\b",
     ("what did you like about your last job", "what do you dislike about your work", "do you like working at walmart")),
    ("others", "what others say about me", r"\b(?:managers?|boss\w*|coworkers?|co-workers?|colleagues?|peers?|teammates?|friends?|others)\b.{0,16}\b(?:say|describe|think|call)\b", ("how would your coworkers describe you", "what would your last manager say about you")),
    ("questions", "the questions I'd ask you", r"\b(?:any|have|got|your) questions? for (?:me|us|our)\b|\bwhat would you (?:like to )?ask (?:me|us)\b", ("do you have any questions for me", "what questions do you have for us")),
    ("first-90", "what I'd do in the first months", r"\bfirst (?:\d+|thirty|sixty|ninety|few|three) (?:days|weeks|months)\b|\b30[- /]60[- /]90\b", ("what would you do in your first 90 days",)),
    ("ambiguity", "how I deal with ambiguity", r"\bambigu\w+|\bunclear requirements?\b|\bvague requirements?\b", ("are you comfortable with ambiguity", "how do you handle unclear requirements")),
    ("extra", "what my resume leaves out", r"\bnot on (?:your|the) resume\b|\bresume (?:does not|cannot|doesn't) (?:say|tell|show)\b", ("tell me something that is not on your resume",)),
    ("heard", "how I heard about you", r"\bhow did you (?:hear|find out|learn) about\b|\bwho referred you\b", ("how did you hear about this position",)),
    ("before", "past applications", r"\b(?:appl(?:y|ied)|submitted|interviewed)\b.{0,40}\b(?:before|previously|already|in the past|elsewhere|with us|here)\b|\b(?:already|previously|ever|been) (?:been )?(?:submitted|applied)\b", ("have you applied here before", "have you been submitted to this client already")),
    ("rtr", "a right to represent", r"\brtr\b|\bright to represent\b|\brepresent you\b|\bexclusiv\w+\b", ("can you send me an rtr", "do you give us the right to represent you")),
    ("noncompete", "a non-compete", r"\bnon-? ?competes?\b|\bnon-? ?solicit\w*", ("do you have a non-compete",)),
    ("name", "how to say my name", r"\bpronounc\w+|\bsay your name\b|\bpronouns\b", ("how do you pronounce your name",)),
    ("skill-years", "years for each skill", r"$^", ()),
)


# how people name a project when they ask about it
CALLED = {
    "agent-orchestration-system": "agent orchestrat(?:ion|or)", "rag-hybrid-search-pipeline": "(?:rag|hybrid[- ]search) (?:pipeline|system)", "llm-gateway-fallback-routing": "(?:llm )?gateway|fallback routing",
    "hnsw-vector-database": "hnsw|vector (?:database|db|index)", "mcp-server-toolkit": "mcp|model context protocol", "lora-finetuning-from-scratch": "lora", "llm-eval-harness": "eval(?:uation)? harness", "ml-drift-detection-monitor": "drift(?: monitor| detection)?",
    "semantic-cache-llm": "semantic cache|llm cache", "field-service-dispatch-optimizer": "dispatch(?: optimi[sz]er)?|field service", "support-ticket-triage-copilot": "(?:support )?ticket(?:s| triage)?|triage(?: copilot)?", "revenue-leakage-detection-engine": "revenue leak\\w*",
    "supply-chain-delay-risk-engine": "supply[- ]chain|delay risk", "customer-churn-save-playbook-engine": "customer churn|churn (?:playbook|model|engine)", "enterprise-data-migration-validator": "(?:data )?migration validator",
    "google-maps-lane-churn-detection": "lane[- ]churn rebuild", "llm-based-detection-maps-data": "llm detection", "event-driven-streaming-data-platform": "(?:event[- ])?(?:driven )?streaming (?:data )?platform", "azure-data-explorer-sla-reporting": "(?:incident and )?sla (?:analytics|reporting tool\\w*)",
    "containerized-data-services-cicd": "containeri[sz]ed (?:data )?services?", "chip-floorplan-placer": "floor ?plan\\w*|chip (?:placer|design)", "gpu-fleet-telemetry-monitor": "gpu (?:fleet|monitor)\\w*", "gpu-kernel-performance-simulator": "(?:gpu )?kernel (?:performance )?simulator",
    "riscv-cpu-emulator": "risc-?v|cpu emulator|emulator", "hardware-verification-testbench": "(?:verification )?test ?bench", "connected-systems-telemetry-platform": "(?:connected (?:systems|devices?)|iot|firmware)(?: platform)?",
    "claims-anomaly-detection": "claims?(?: anomaly)?(?: detection)?", "prior-authorization-llm-pipeline": "prior[- ]authori[sz]ation", "sepsis-early-warning-engine": "sepsis", "readmission-risk-predictor": "readmission\\w*", "clinical-nlp-deidentification": "de-?identification|clinical (?:nlp|notes?)",
    "fhir-data-quality-pipeline": "fhir", "identity-risk-mfa-engine": "mfa|login risk|identity risk", "iam-policy-engine": "iam", "double-entry-ledger-core": "ledger", "banking-transaction-fraud-engine": "fraud(?: detection)?(?: engine)?",
}
ABOUT = r"(?:project|repos?|repository|about|what is|what are|what does|how does|how did|explain|describe|show|demo|walk|details)"


def projects(newer: tuple[Newer, ...] = NEWER) -> list[dict]:
    """Every project can introduce itself."""
    from .corpus import DETAIL
    out = []
    for p in (*PROJECTS, *newer):
        called = CALLED.get(p.repo) or re.escape(p.name.lower())
        text = DETAIL.get(p.repo) or f"{p.name}: {p.does}"
        say = " ".join(re.findall(r"[^.!?]+[.!?]+", text)[:2]).replace("  ", " ").strip()
        out.append({"source": f"answer-{p.repo}", "kind": "answer", "title": p.name, "href": p.url, "text": f"# {p.name}\n{say}\n", "id": p.repo, "topic": "", "ask": f"Tell me about {p.name}", "say": say,
                    "when": rf"\b{ABOUT}\b.*\b(?:{called})\b|\b(?:{called})\b.*\b(?:projects?|repos?|demo)\b|^(?:the )?(?:{called})\s*\??$", "like": [], "under": ["vendor", "visa"] if p.repo == "iam-policy-engine" else ["vendor"], "skills": ["*"], "broad": False, "email": False, "called": called, "apart": False})
    return out


def opened(what: str) -> str:
    return f"My record doesn't cover {what}, and the agent won't guess. Please ask me at {EMAIL}."


def answers(newer: tuple[Newer, ...] = NEWER) -> list[dict]:
    """Every answer as a document the agent can quote, with the ways of asking for it."""
    out = []
    for a in ANSWERS:
        title = f"{SOURCES[a.basis]}{', ' + JOBS[a.href[1:].split('-')[0]].company if a.basis == 'resume' and a.href[1:].split('-')[0] in JOBS else ''}"
        out.append({"source": f"answer-{a.id}", "kind": "answer", "title": title, "href": a.href, "text": f"# {a.ask}\n{a.say}\n",
                    "id": a.id, "topic": a.topic, "ask": a.ask, "say": a.say, "when": a.when, "like": list(a.like), "under": list(a.under), "skills": list(a.skills), "broad": a.broad, "email": a.basis == "me" or EMAIL in a.say,
                    "apart": a.topic == CALL,                 # nothing to do with any project, so it still counts in a message that names one
                    "terms": a.id in ("contract", "setup", "relocate"), "alone": a.id in ("hello", "thanks"), "again": a.id == "salary"})
    for id_, what, when, like in OPEN:
        say = opened(what) if id_ != "skill-years" else "My resume counts five years in data and machine learning, and doesn't split them by skill."
        out.append({"source": f"answer-{id_}", "kind": "answer", "title": SOURCES["resume"] if id_ == "skill-years" else "", "href": "#walmart" if id_ == "skill-years" else "#contact", "text": f"# {what}\n{say}\n",
                    "id": id_, "topic": "", "ask": like[0] if like else what, "say": say, "when": "" if id_ == "skill-years" else when, "like": list(like), "under": {"manager": ["references", "weaknesses", "strengths"], "team-size": ["lead"], "spoken": ["languages"], "others": ["weaknesses", "strengths", "references"], "culture": ["setup"]}.get(id_, []), "skills": [], "broad": False, "open": id_ != "skill-years", "email": id_ != "skill-years", "apart": id_ != "skill-years"})
    return out + projects(newer)


TOPICS = (CALL, CAREER, WAY, AI, SCHOOL, CODE)


def recruiters() -> Iterator[tuple[str, str]]:
    """What recruiters ask, each with what must come back (data/recruiter_questions.txt)."""
    want = ""
    for line in (Path(__file__).resolve().parent.parent / "data" / "recruiter_questions.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("["):
            want = line.strip("[]")
        elif line and not line.startswith("#"):
            yield want, line
