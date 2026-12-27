"""Fixed scam rules. No model is used here, and nothing can lower a verdict.

judge(text) -> {"level": "stop" | "call" | "none", "flags": [...], "parts": [...]}
  stop  several warning signs together, or someone wants an OTP or control of the phone
  call  one warning sign, so call family first
  none  no obvious red flags. This does NOT mean safe.

Patterns match what Saaras really writes: English words inside Kannada, digits for amounts,
and word stems, so both "ಹೇಳಬೇಡ" and "ಹೇಳಬೇಡಿ" are caught. Kannada, Hindi and English have their own
patterns. Messages in other languages are judged on their English translation (see check.py).
"""
import re
import unicodedata

NUMBER = r"(?:one|two|three|four|five|six|seven|eight|nine|ten|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|a)"
MONEY = (r"₹\s?[\d,.]+(?:\s?(?:lakhs?|crores?|thousand))?|\brs\.?\s?\d[\d,]*|\b\d[\d,]*\s?(?:rupees|lakhs?|crores?|thousand)(?: rupees)?\b"
         rf"|\b{NUMBER}(?:[ -]{NUMBER})? (?:thousand|lakhs?|crores?)(?: rupees)?\b|\b(?:money|rupees|cash|upi|google pay|gpay|phonepe|paytm)\b"
         r"|(?:[\u0c80-\u0cff]+\s)?(?:ಸಾವಿರ|ಲಕ್ಷ|ಕೋಟಿ)(?:\s?ರೂಪಾಯಿ)?|ರೂಪಾಯಿ|ದುಡ್ಡ[\u0c80-\u0cff]*|ಹಣ(?![\u0c80-\u0cff])|ಹಣ(?:ವನ್ನ|ದ)[\u0c80-\u0cff]*"
         r"|पैस[\u0900-\u097f]*|रुपय[\u0900-\u097f]*|रुपए|(?:[\u0900-\u097f]+\s)?(?:हज़ार|हजार|लाख)")
ASK = (r"\b(?:send|need|needed|want|wants|require[ds]?|transfer|pay|give|deposit|lend|arrange)\b|ಕಳಿಸ|ಕಳುಹಿಸ|ಕಳ್ಸ|ಬೇಕು|ಬೇಕಾಗಿ|ಕೊಡ[ಿುಬ]|ಹಾಕ[ಿು]|भेज|चाहिए|चाहिये|दे दो|दे दीजि|डाल दो|जमा कर")
OTP = (r"\b(?:otp|o\.t\.p|one[ -]time password|verification code|cvv|upi pin|atm pin|pin number)\b|ಓಟಿಪಿ|ಒಟಿಪಿ|ओटीपी|ओ\s?टी\s?पी"
       r"|ఓటీపీ|ఓటిపి|ஓடிபி|ஓடிபீ|ஒடிபி|ഒടിപി|ഒ\.ടി\.പി|ওটিপি|ઓટીપી|ਓਟੀਪੀ|ଓଟିପି|او ٹی پی")
TELL = r"\b(?:tell|share|send|give|read|say|provide|forward)\b|ಹೇಳಿ|ಹೇಳು|ಕಳಿಸ|ಕಳುಹಿಸ|ಕೊಡ[ಿು]|बताओ|बताइ|बता दो|बता दीजि|भेज|दे दो"
DONT_TELL = (r"\b(?:do not|don'?t|never|not to)\s+(?:\w+\s+){0,2}?(?:share|tell|give|send|provide|forward)\b|ಹೇಳಬೇಡ|ಹೇಳ್ಬೇಡ|ಕೊಡಬೇಡ|ಕಳಿಸಬೇಡ|ಹಂಚಿಕೊಳ್ಳಬೇಡ"
             r"|(?:मत|ना|न)\s(?:बता|भेज|दे)|(?:साझा|शेयर|share)\s(?:न|ना|मत)\s?कर")

SIGNS = {
    "hurry": r"\burgent(?:ly)?\b|\burgency\b|\bimmediately\b|\bright (?:now|away)\b|\bat once\b|\basap\b|\bas soon as possible\b|\bwithin (?:\d+|an?|one|two|half an) (?:minutes?|hours?)\b"
             r"|\b(?:send|transfer|pay|deposit)(?: (?:it|them|that|this|the (?:money|amount)|money))?(?: to me)? (?:now|quickly|fast)\b|ಅರ್ಜ[ೆಂ]?ಂ?ಟ್[\u0c80-\u0cff]*|ಈಗಲೇ|ಈಗ್ಲೇ|ತಕ್ಷಣ|ಬೇಗ (?=ಕಳ)|तुरंत|फ़?ौरन|अर्जेंट|अभी (?=भेज|के अभी)|जल्दी (?=भेज|पैस)",
    "secrecy": r"\b(?:do not|don'?t|never) (?:tell|inform|say (?:anything |this |it )?to|let|mention (?:this |it )?to) (?:this to |it to )?(?:any(?:one|body)|no one|mom|mum|mummy|mother|dad(?:dy)?|father|papa|baba|bapu|appa|amma|your|my|the family|him|her|them)\b(?: (?:father|mother|dad|mom|family|husband|wife|son|daughter|brother|sister|know))?"
               r"|\bkeep (?:it|this) (?:a )?secret\b|\bbetween (?:us|you and me)\b|\bno one should know\b|\bwithout telling\b"
               r"|(?:[\u0c80-\u0cff]+\s)?(?:ಹೇಳಬೇಡ|ಹೇಳ್ಬೇಡ)[\u0c80-\u0cff]*|ಗುಟ್ಟಾಗಿ|(?:किसी को|पापा को|घर (?:पर|में))\s(?:मत|ना|नहीं)\s?बता[\u0900-\u097f]*",
    "new_number": r"\b(?:new|friend'?s?|different|another|someone else'?s?) (?:(?:mobile|phone) )?number\b|\b(?:friend'?s?|someone else'?s?) (?:mobile|phone)\b|\bnumber (?:is|of|belongs to) (?:a |my |the )?friend\b"
                  r"|\b(?:phone|mobile)(?: has| is| was| got)?(?: been| gone| got| become| completely)*,? (?:broken|broke|lost|damaged|stolen|spoiled|spoilt|ruined|bad|faulty|not working|out of order|stopped working|malfunction(?:ed|ing))\b"
                  r"|(?:phone|ಫೋನ್|ಮೊಬೈಲ್)\s(?:ಹಾಳ|ಕಳೆದ|ಕಳ್ಳತನ|ಒಡೆದ)[\u0c80-\u0cff]*|(?:ಫ್ರೆಂಡ್|ಹೊಸ|ಸ್ನೇಹಿತನ|ಬೇರೆ)\s(?:ನಂಬರ್|number)"
                  r"|(?:phone|फ़?ोन|फोन)\s(?:खराब|ख़राब|टूट|खो)[\u0900-\u097f]*|(?:दोस्त का|नया|दूसरा|दूसरे)\s(?:नंबर|number)",
    "authority": r"\b(?:police|cbi|customs|narcotics|income tax|digital arrest|arrest(?:ed)?|warrant|jail)\b|ಪೊಲೀಸ್|ಪೋಲಿಸ್|ಬಂಧನ|ಅರೆಸ್ಟ್|पुलिस|गिरफ़?्?तार[\u0900-\u097f]*|सीबीआई|डिजिटल अरेस्ट",
    "remote": r"\b(?:anydesk|any desk|teamviewer|team viewer|quicksupport|rustdesk|screen ?shar(?:e|ing)|share your screen|\w+\.apk)\b|ಸ್ಕ್ರೀನ್ ಶೇರ್|स्क्रीन शेयर",
}
SIGNS["account"] = (
    r"\bkyc\b|\bclick (?:on )?(?:the|this|below|that)(?: \w+)? link\b|\b(?:account|card|sim|number|connection)(?: \w+)? (?:will|is|has|is going to|is about to) (?:be |been |being )?(?:permanently )?(?:blocked|closed|clos(?:e|ing)|suspended|frozen|deactivated|disconnected)\b"
    r"|ಕೆವೈಸಿ|(?:ಖಾತೆ|ಅಕೌಂಟ್|account)\s(?:ಬಂದ್|ಬ್ಲಾಕ್|ಮುಚ್ಚ)[\u0c80-\u0cff]*|केवाईसी|(?:खाता|अकाउंट|account)\s(?:बंद|ब्लॉक)")
SIGNS = {k: re.compile(v, re.I) for k, v in SIGNS.items()}
MONEY, ASK, OTP, TELL, DONT_TELL = (re.compile(p, re.I) for p in (MONEY, ASK, OTP, TELL, DONT_TELL))
ORDER = ["otp", "remote", "account", "authority", "money", "hurry", "secrecy", "new_number"]


def judge(text):
    text = unicodedata.normalize("NFC", text or "").replace("’", "'").strip()
    hits = {name: [m.span() for m in p.finditer(text) if m.end() > m.start()] for name, p in SIGNS.items()}
    # Money counts only when someone asks for it: "lunch was ₹200" is not a request.
    hits["money"] = [m.span() for m in MONEY.finditer(text)] if ASK.search(text) else []
    hits["otp"] = [m.span() for m in OTP.finditer(text)]
    flags = [name for name in ORDER if hits.get(name)]
    wants_otp = "otp" in flags and bool(TELL.search(DONT_TELL.sub(" ", text)))
    return {"level": decide(flags, wants_otp), "flags": flags, "wants_otp": wants_otp, "parts": split(text, hits)}


def decide(flags, wants_otp):
    found = set(flags)
    if (wants_otp or "remote" in found or ("money" in found and found & {"hurry", "secrecy", "new_number", "authority", "account"})
            or ("authority" in found and found & {"hurry", "secrecy"}) or ("account" in found and "hurry" in found)
            or {"hurry", "secrecy", "new_number"} <= found):
        return "stop"
    return "call" if flags else "none"


def combine(first, second):
    """Two readings of one message. Signs add up, so the answer is never milder than either reading."""
    flags = [f for f in ORDER if f in first["flags"] or f in second["flags"]]
    wants_otp = first["wants_otp"] or second["wants_otp"]
    return {"level": decide(flags, wants_otp), "flags": flags, "wants_otp": wants_otp}


def split(text, hits):
    """The message cut into pieces, so the screen can underline the exact words."""
    marks = sorted((a, b, name) for name, spans in hits.items() for a, b in spans)
    parts, at = [], 0
    for a, b, name in marks:
        if b <= at:
            continue
        a = max(a, at)
        while a < b and text[a] == " ":
            a += 1
        while b > a and text[b - 1] == " ":
            b -= 1
        if a > at:
            parts.append({"text": text[at:a], "flag": None})
        if b > a:
            parts.append({"text": text[a:b], "flag": name})
            at = b
    if at < len(text):
        parts.append({"text": text[at:], "flag": None})
    return parts
