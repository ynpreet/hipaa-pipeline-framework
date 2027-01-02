"""De-identification helpers (Safe Harbor style).

hash_member_id: one-way SHA-256 hash, truncated to 16 hex chars for
readability in demos. A hash is not encryption: treat hashed IDs as
still sensitive and keep them behind the same access controls.
strip_identifiers: removes direct-identifier columns from a record.

Safe Harbor generalization helpers (45 CFR 164.514(b)(2)):
generalize_zip keeps only the first three ZIP digits, and returns
"000" for the restricted three-digit prefixes HHS lists as having
20,000 or fewer residents; date_to_year reduces a full date to its
year (Safe Harbor allows year only); generalize_age aggregates every
age over 89 into "90+". safe_harbor_record applies all of these to a
record dict without mutating the input, and also strips the other
Safe Harbor identifier categories when they appear under their usual
column names (SAFE_HARBOR_STRIP_COLUMNS: names, geography below
state, phone/fax, email, SSN, medical-record / health-plan / account
/ certificate / license numbers, vehicle and device identifiers,
URLs, IP addresses, biometric and full-face-photo fields), and
reduces every date field (service_date, admission_date, dob, ...)
to its year. Column-name matching is case-insensitive; a column
under an unlisted name is not detected by name, so
find_identifier_values additionally scans string *values* for
identifier-shaped patterns (SSN, email, phone, URL, IP address, device/MAC address)
wherever they hide — e.g. inside a free-text notes field — and
safe_harbor_record(scan_values=True) fails closed on any hit.
Common email obfuscations match too (spaced "@"/".", "[at]"/"[dot]"
bracket forms, and word-form "jane dot doe at example dot com" for
common TLDs), as do HTML-entity-encoded identifiers
("jane&#64;example.com", "123&#45;45&#45;6789"), including
double-encoded forms, as do percent-encoded identifiers
("jane%40example.com", "123%2D45%2D6789"), including
double-encoded and mixed entity/percent forms,
Unicode-folded forms (fullwidth "ｊａｎｅ＠ｅｘａｍｐｌｅ．ｃｏｍ",
circled digits, zero-width-split "jane\\u200b@example.com"),
reversed forms ("moc.elpmaxe@enaj", "9876-54-321"),
Caesar-shifted forms at any shift ("kwwsv://hadpsoh.frp",
"00:1d:2e:3f:4g:5h" for a MAC, incl. ROT13), base64-encoded forms
("amFuZUBleGFtcGxlLmNvbQ==", incl. URL-safe, unpadded, and
double-encoded), hex-encoded forms
("6a616e65406578616d706c652e636f6d", incl. spaced/colon/hyphen
byte pairs, "\\x" escapes, and double-encoded), and
base32-encoded forms ("NJQW4ZKAMV4GC3LQNRSS4Y3PNU======",
incl. base32hex alphabet, lowercase, unpadded, and
double-encoded), base58-encoded forms
("E8ucQ83yR94s3GJMCyFyRE", Bitcoin alphabet, incl.
double-encoded and reversed-token forms), and
base85-encoded forms ("YGH0=KxKGgZE$R5E@N+P" in the
RFC 1924 alphabet, "C12!k5\\51KD/a<&/n8g:" in Ascii85,
incl. double-encoded and reversed-token forms), and
base45-encoded forms ("8KD1/DF68$9FQ$DTVD+%5+3E",
RFC 9285 alphabet, incl. double-encoded and
reversed-token forms), and base62-encoded forms
("3EjiCE5PqBH2FWBbhjaGs9", digits/uppercase/lowercase
and uppercase/lowercase/digits alphabets, incl.
double-encoded and reversed-token forms), and
base36-encoded forms ("6aq6y5ayucfmuzlot6gl7idf1",
digits/lowercase alphabet, case-insensitive, incl.
double-encoded and reversed-token forms), and
base26-encoded forms ("wzfmzsotrpfhiwqetgfniigmtyr",
letters-only alphabet, case-insensitive, incl.
double-encoded and reversed-token forms),
including a
Caesar shift applied to a base64 or hex token after encoding,
and Atbash-mirrored forms ("sggkh://vcznkov.xln",
"qzmv wlg wlv zg vcznkov wlg xln"), including an Atbash
mirror applied to a base64/hex token after encoding, and
QWERTY keyboard-shifted forms one key left or right
("jyy[d://rcs,[;r/vp,", "ksmr fpy fpr sy rcs,[;r fpy vp,"),
including a keyboard shift applied to a hex token after
encoding (a shift after base64 encoding is lossy at
punctuation boundaries -- "l" and "L" both shift to ";" --
so that form is not claimed), and Dvorak-layout forms in
either direction ("dyylo:zz.qamln.vjrm",
"hab. ery er. ay .qamln. ery jrm"), including a Dvorak
transform applied to a hex token after encoding (a layout
transform after base64 encoding is lossy -- an uppercase
letter whose layout target is punctuation, e.g. "Z", stays
put while "z" moves to ";" -- so that form is not claimed),
and Colemak-layout forms in either direction
("hgg;r://fxam;if.cym", "nakf syg syf ag fxam;if syg cym"),
including a Colemak transform applied to a hex token after
encoding (a Colemak transform after base64 encoding is
lossy -- "P" stays put while "p" moves to ";" -- so that
form is not claimed), and Workman-layout forms in either
direction ("ybb;s://rxal;or.mpl",
"nakr hpb hpr ab rxal;or hpb mpl"), including a Workman
transform applied to a hex token after encoding (a Workman
transform after base64 encoding is lossy the same way, so
that form is not claimed), and QWERTZ-layout forms in
either direction ("123ß45ß6789", "123/45/6789",
"https:--mzßclinic.example.org-visit"), including
base64/hex-encoded QWERTZ forms (a QWERTZ transform after
base64 encoding is lossy at "+" -- it stays put while the
inverse mapping sends "+" to "]" -- so that form is not
claimed; the hex alphabet is unchanged by QWERTZ, so a
transform after hex encoding is already plain hex), and
AZERTY-layout forms in either direction
("&é\")'()-è_ç", "12364567890",
"jqne)doe@exq,ple:co,", "https:!!,w)clinic:exq,ple:org!visit"),
including base64/hex-encoded AZERTY forms and a
QWERTY->AZERTY transform applied to a base64/hex token
after encoding (that direction is exactly reversible on
both alphabets; the reverse transform after encoding is
lossy at digits and "/", which AZERTY carries shifted,
so that form is not claimed, and AZERTY->QWERTY digit
forms containing "6" are ambiguous with the hyphen and
are not claimed either), and Norman-layout forms in either
direction ("ykk;s://mj-corprc.dxam;od.lfg/vrsrk",
"napd elk eld ak dxam;od elk clm"), including a Norman
transform applied to a hex token after encoding (a Norman
transform after base64 encoding is lossy the same way, so
that form is not claimed), and Halmak-layout forms in
either direction (".zzjh:yypf-vouguvkrmspjorkdb,ycuhuz",
"asgr ndz ndr sz rmspjor ndz vdp"), including a Halmak
transform applied to a hex token after encoding (a Halmak
transform after base64 encoding is lossy the same way, so
that form is not claimed), and Engram-layout forms in
either direction (original Engram v2.0, 2021;
".''vi:pprg]jsd?djfoxcrvsofwu,pkdid'",
"hc?o ew' ewo c' oxcrvso ew' jwr",
"hc?ofewo@oxcrvsofjwr"), including an Engram transform
applied to a hex token after encoding (an Engram
transform after base64 encoding is lossy the same way, so
that form is not claimed), and Engram-en-layout forms in
either direction (the 2025 rebuild, a different layout
with the same name; ".''vi:ppmk]xsn?nxfojhmvsofgu,pwnin'",
"th?o ag' ago h' ojhmvso ag' xgm",
"th?ofago@ojhmvsofxgm"), including an Engram-en transform
applied to a hex token after encoding (an Engram-en
transform after base64 encoding is lossy the same way, so
that form is not claimed), and Graphite-layout forms in
either direction ("yzzjr://p'[meokom-dxnpjed-uwg/coroz",
"hnkd tuz tud nz dxnpjed tuz mup"), including a Graphite
transform applied to a hex token after encoding (a Graphite
transform after base64 encoding is lossy the same way, so
that form is not claimed), and Canary-layout forms in
either direction (standard row-staggered Canary, angle-mod
bottom row; "fkk;r:..hz-diomod,yvch;iy,upb.gorok",
"ncmy suk suy ck yvch;iy suk duh"), including a Canary
transform applied to a hex token after encoding (a Canary
transform after base64 encoding is lossy the same way, so
that form is not claimed), and APT-layout forms in either
direction (APT v3, official angle-mod form;
"jbbys://,g-pauzup'dmr,yad'ofk/vusub",
"nrzd tob tod rb dmr,yad tob po,"), including an APT
transform applied to a hex token after encoding (an APT
transform after base64 encoding is lossy the same way, so
that form is not claimed), and Colemak-DH-layout forms in
either direction (unified Colemak-DH, ANSI angle-mod
bottom row; "mbb;r://hj-diukud.fcah;if.ypg/vurub",
"nakf syb syf ab fcah;if syb dyh"), including a
Colemak-DH transform applied to a hex token after
encoding (a Colemak-DH transform after base64 encoding
is lossy the same way, so that form is not claimed), and
Neo-layout forms (Neo 2 letter rows aligned to ANSI
QWERTY positions; "swwqi:jjnubl-afl.löumqtl.äfmjpgigwi",
"nubl afw afl uw löumqtl afw äfm"), including a Neo
transform applied to a hex token after encoding in
either direction and a QWERTY->Neo transform applied
to a base64 token after encoding (the Neo->QWERTY
direction is lossy where the plain text contains ";",
"'", "[", or "/", so that direction's URL and
after-base64 forms are not claimed), and Sturdy-layout
forms in either direction (angle-mod bottom row;
".ppjt:,,hx-geobog;lqshjel;ucy,wotop",
"nsbl rul sp lqshjel rup guh"), including a Sturdy
transform applied to a hex token after encoding (a
Sturdy transform after base64 encoding is lossy the
same way, so that form is not claimed), and
BÉPO-layout forms in either direction (French
ergonomic rows aligned to ANSI QWERTY positions;
"cèèju:ffxrd'dx=pyaqjrphlo,f.dudè",
"ta'p ilp aè pyaqjrp ilè xlq"), including a BÉPO
transform applied to a hex token after encoding in
either direction (a BÉPO transform after base64
encoding is lossy at uppercase letters whose target
is punctuation, and BÉPO->QWERTY digit forms are
ambiguous where a hyphen lands as "8", so those
forms are not claimed), and QGMLWY-layout forms in
either direction (Carpalx QGMLWY, ZXCV shortcuts
preserved; "iww;s://adkm-tbm.mxdp;om.cbp/;blwdo",
"adkm tbm dw mxdp;om tbw cbp"), including a QGMLWY
transform applied to a hex token after encoding (a
QGMLWY transform after base64 encoding is lossy the
same way, so that form is not claimed), and
QFMLWY-layout forms in either direction (Carpalx
QFMLWY, only letter keys move;
"iwwjs://adpm-tbm.mvdkjhm.gbk/jblwdh",
"adpm tbm dw mvdkjhm tbw gbk"), including a QFMLWY
transform applied to a base64 or hex token after
encoding in either direction (only letters move, so
uppercase maps to uppercase and the transform is
reversible on encoded tokens too), and QGMLWB-layout
forms in either direction (Carpalx QGMLWB, the
Colemak-like full optimization;
"iww;s://adkm-tvm.mxdp;om.cvp/;vlwdo",
"adkm tvm dw mxdp;om tvw cvp"), including a QGMLWB
transform applied to a hex token after encoding (a
QGMLWB transform after base64 encoding is lossy the
same way, so that form is not claimed), and MTGAP-layout
forms in either direction (Michael Dickens's MTGAP,
punctuation optimized too;
"mjjwn:xxhibo-ecovozifwsov/cfxhiboeco",
"hibo eco ij ozifwso ecj /cf"), including an MTGAP
transform applied to a hex token after encoding (an
MTGAP transform after base64 encoding is lossy the
same way, so that form is not claimed; the
QWERTY->MTGAP MAC form is ambiguous where ":" is both
separator and the image of "b", so only the reverse
MAC form is claimed), and BEAKL-layout forms in
either direction (BEAKL 15, vowels left / consonants
right, punctuation on letter keys too;
"dxxzi:vvmh-,nrwr,po/ymznopfu.vkrirx",
"sywo efx efo yx o/ymzno efx ,fm"), including a BEAKL
transform applied to a hex token after encoding (a
BEAKL transform after base64 encoding is lossy the
same way, so that form is not claimed), and Capewell-layout forms in
either direction (Michael Capewell's evolved Capewell
0.9.3, ZXCV shortcuts kept near their QWERTY spots;
"bffqe:''takw[ruw,wzamqiw,udg'qaflwkf",
"takw ruw af wzamqiw ruf udg"), including a Capewell
transform applied to a hex token after encoding (a
Capewell transform after base64 encoding is lossy the
same way, so that form is not claimed), and Arensito-layout
forms in either direction (Håkon Hallingstad's Arensito,
named for its home row, in the ANSI adaptation;
"g;;kr:xxsav,-ed,m,wackt,mdpbxsav,ed,",
"sav, ed, a; ,wackt, ed; .dc"), including an Arensito
transform applied to a hex token after encoding (an
Arensito transform after base64 encoding is lossy the
same way, so that form is not claimed), and Klausler-layout
forms in either direction (Peter M. Klausler's Evolved
layout, a.k.a. K,UYP; "rppca:jjnoxu-efubu.ovchub'fvj;mamp",
"noxu efu op u.ovchu efp 'fv"), including a Klausler
transform applied to a hex token after encoding (a
Klausler transform after base64 encoding is lossy the
same way, so that form is not claimed), and ISRT-layout
forms in either direction (ISRT, named for its home row,
ANSI no-angle-mod form; "pkk's:xxnibl-r,l.lvih'al.w,hxslwmlk",
"nibl r,l ik lvih'al r,k w,h"), including an ISRT
transform applied to a hex token after encoding (an ISRT
transform after base64 encoding is lossy the same way, so
that form is not claimed), and Gallium-layout forms in
either direction (Gallium v2 / row-staggered form by
GalileoBlues; "yvv,r:..hnkd-tud;dqnp,ed;mup.sueeulf,",
"hnkd tud nv dqnp,ed tuv mup"), including a Gallium
transform applied to a hex token after encoding (a Gallium
transform after base64 encoding is lossy the same way, so
that form is not claimed), and Semimak JQ-layout forms in
either direction (Semimak by Semi, JQ variant;
"czzyr://docp-noh.hjsgyah.bog/yvotuah",
"docp noh sz hjsgyah noz bog"), including a Semimak JQ
transform applied to a hex token after encoding (a Semimak
JQ transform after base64 encoding is lossy the same way,
so that form is not claimed), and Recurva-layout forms in
either direction (Recurva by GalileoBlues, 2023, full stop
on the home row; ".vvyn:,,ldlwdp-dxslyad'kol,ysvudmvn",
"hsmd tov tod sv dxslyad tov kol"), including a Recurva
transform applied to a hex token after encoding (a Recurva
transform after base64 encoding is lossy the same way, so
that form is not claimed), and Soul-layout forms in
either direction (Soul, formerly Solemak, from the
Symmetric Typing Project; "fpp;s://lxah;il.cyh/;apulbp",
"nabl ryp ryl ap lxah;il ryp cyh"), including a Soul
transform applied to a hex token after encoding (a Soul
transform after base64 encoding is lossy the same way, so
that form is not claimed), and Semimak-original-layout
forms in either direction (Semimak by Semi, 2021
original, before the JQ cycle;
"czzyr://dsph-noh.h'sgyah.ovk/yszuhpz",
"dsph noh sz h'sgyah noz ovk"), including a Semimak
transform applied to a hex token after encoding (a
Semimak transform after base64 encoding is lossy the
same way, so that form is not claimed), and Minimak-layout
forms in either direction (Ted Lilley's Minimak, 2012,
in its 4-, 8-, and 12-key variants;
"hkkps://my-coijic.dxampod.lrg/visik",
"najd tlk tld ak dxampod tlk clm"), including a Minimak
transform applied to a hex token after encoding and, for
the 4- and 8-key variants (only letters move), to a
base64 token after encoding in either direction (the
12-key variant moves ";" onto the "p" key, so a 12-key
transform after base64 encoding is lossy -- "P" stays
put while "p" moves to ";" -- and that form is not
claimed), and Asset-layout forms in either direction
(David Piepgrass's Asset, 2006, named for its ASET
home row; "hgg;s://my-coukuc.jxam;oj.lfd/vusug",
"nakj elg elj ag jxam;oj elg clm"), including an Asset
transform applied to a hex token after encoding (an Asset
transform after base64 encoding is lossy -- "P" stays
put while "p" moves to ";" -- so that form is not
claimed), and Niro-layout forms in either direction
(Niro, from the Symmetric Typing Project, Asset- and
Colemak-inspired; "hpp;s://mj-crykyc.uxam;ru.ldg/vysyp",
"naku elp elu ap uxam;ru elp clm"), including a Niro
transform applied to a hex token after encoding (a Niro
transform after base64 encoding is lossy -- "P" stays
put while "p" moves to ";" -- so that form is not
claimed).
Pattern scanning is still a safety net, not proof of absence:
other split or encoded identifiers (e.g. a transform on
another keyboard layout, such as RSTHD)
will not match, so the caller still has to check the dataset as a
whole.

These helpers implement individual Safe Harbor rules; they do not by
themselves certify a dataset as de-identified. All 18 identifier
categories and the actual-knowledge standard still have to be
checked for the dataset as a whole. Invalid inputs raise ValueError
(fail closed) rather than passing through ungeneralized.
"""

import base64
import binascii
import hashlib
import html
import ipaddress
import re
import unicodedata
from urllib.parse import unquote
from datetime import datetime

IDENTIFIER_COLUMNS = ("patient_name", "member_id", "ssn", "email", "phone")

# Usual column names for the Safe Harbor identifier categories that
# safe_harbor_record strips outright (45 CFR 164.514(b)(2)(i) names,
# (ii) geography below state, (iv) phone/fax, (v) email, (vi) SSN,
# (vii) medical-record numbers, (viii) health-plan beneficiary
# numbers, (ix) account numbers, (x) certificate/license numbers,
# (xi) vehicle identifiers, (xii) device identifiers, (xiii) URLs,
# (xiv) IP addresses, (xv) biometric identifiers, (xvi) full-face
# photographs, (xvii) any other unique identifying number).
# Matched case-insensitively. State and ZIP-3 are kept: Safe Harbor
# allows state and the first three ZIP digits.
SAFE_HARBOR_STRIP_COLUMNS = frozenset({
    # names
    "patient_name", "member_name", "name", "first_name", "last_name",
    "full_name",
    # geography below state
    "street_address", "address", "address_line_1", "address_line_2",
    "city", "county", "precinct", "latitude", "longitude", "lat",
    "lng", "geocode",
    # phone / fax / email
    "phone", "phone_number", "telephone", "mobile", "fax",
    "fax_number", "email", "email_address",
    # SSN and record / account numbers
    "ssn", "social_security_number", "member_id", "medical_record_number",
    "mrn", "health_plan_beneficiary_number", "beneficiary_id",
    "account_number", "account_id", "certificate_number",
    "license_number", "drivers_license", "passport_number",
    # vehicle / device identifiers
    "vehicle_id", "vin", "license_plate", "plate_number",
    "device_id", "device_serial", "serial_number", "mac_address",
    "mac",
    # URLs / IPs / biometrics / photos / other unique numbers
    "url", "website", "ip_address", "ip", "biometric_id",
    "fingerprint", "voiceprint", "photo", "photograph",
    "full_face_photo", "unique_id", "other_id",
})

# Date fields that do not end in "_date" but still carry a full date.
_EXTRA_DATE_COLUMNS = {"dob": "birth_year",
                       "date_of_birth": "birth_year"}

# Three-digit ZIP prefixes HHS restricts under Safe Harbor because
# their combined population is 20,000 or fewer: these must be shown
# as "000" instead of the real prefix.
RESTRICTED_ZIP3 = frozenset({
    "036", "059", "063", "102", "203", "556", "692",
    "821", "823", "878", "879", "884", "893",
})

_ZIP_RE = re.compile(r"^(\d{5})(?:-(\d{4}))?$")

# Email shapes, including the common obfuscations people write to
# dodge naive scanners: spaces around "@" and ".", bracketed
# "[at]"/"(at)"/"{at}" and "[dot]" forms, and word-form
# "jane dot doe at example dot com". The "@"/bracket forms are
# unambiguous, so any final TLD of 2+ letters matches. The word
# form is weaker evidence ("look at example dot com" is prose, not
# an address), so it is restricted to common TLDs and a domain
# whose first label starts with a letter — "at 3.5 mg" and
# "seen at Boston. Come back" do not match. A word-form hit is
# still only "identifier-shaped": it quarantines for review.
_EMAIL_LOCAL_LABEL = r"[A-Za-z0-9_%+-]+"
_EMAIL_DOMAIN_LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
_EMAIL_DOT_SEP = (r"(?:\s*\.\s*|\s*[\[({]\s*dot\s*[\])}]\s*"
                  r"|\s+dot\s+)")
_EMAIL_LOCAL = _EMAIL_LOCAL_LABEL + r"(?:" + _EMAIL_DOT_SEP \
    + _EMAIL_LOCAL_LABEL + r")*"
_EMAIL_DOMAIN = (_EMAIL_DOMAIN_LABEL + r"(?:" + _EMAIL_DOT_SEP
                 + _EMAIL_DOMAIN_LABEL + r")*" + _EMAIL_DOT_SEP
                 + r"[A-Za-z]{2,}")
_EMAIL_AT = r"(?:\s*@\s*|\s*[\[({]\s*at\s*[\])}]\s*)"
# A numeric-only local part is weaker evidence: layout
# mapping plus percent-decoding manufactures one from
# ordinary text ("discount 50%40 stores" maps under AdNW
# to "eci-lgbj 50%40 ijl.qi", i.e. "50@ ijl.qi"), so a
# numeric-only local part counts only on a common TLD
# ("12345@example.com" still matches). A local part with
# a letter matches on any TLD, as before.
_EMAIL_LOCAL_WITH_LETTER = (
    r"(?:" + _EMAIL_LOCAL_LABEL + _EMAIL_DOT_SEP + r")*"
    + r"[A-Za-z0-9_%+-]*[A-Za-z][A-Za-z0-9_%+-]*"
    + r"(?:" + _EMAIL_DOT_SEP + _EMAIL_LOCAL_LABEL + r")*")
_EMAIL_COMMON_TLD = (
    r"(?:com|org|net|edu|gov|mil|int|io|co|ai|me|us|uk|ca"
    r"|au|de|in|info|biz|health|care|clinic|app|dev|xyz"
    r"|online|pro|name|mobi|asia|tel|aero|museum|coop"
    r"|travel|jobs|cat|post|fr|es|it|nl|se|no|dk|fi|be"
    r"|ch|at|nz|ie|za|br|mx|jp|kr|cn|tw|hk|sg|my|ph|id"
    r"|th|vn|pk|bd|lk|np|ae|sa|qa|kw|eg|ng|ke|gh|ar|cl"
    r"|pe|ve|pl|cz|sk|hu|ro|bg|hr|rs|si|lt|lv|ee|gr|pt"
    r"|tr|il|ru|ua)")
_EMAIL_DOMAIN_COMMON_TLD = (
    _EMAIL_DOMAIN_LABEL + r"(?:" + _EMAIL_DOT_SEP
    + _EMAIL_DOMAIN_LABEL + r")*" + _EMAIL_DOT_SEP
    + _EMAIL_COMMON_TLD)
# A short domain label before an uncommon TLD is also
# weaker evidence: layout mapping plus base64 decoding
# manufactures "iukkus@br.rkv" and "x@lg.bo" from
# harmless encoded prose under Qwpr, so an uncommon TLD
# counts only when the label before it has 3+ characters
# ("jane@example.xyz" still matches; a common TLD
# matches at any label length, as before).
_EMAIL_DOMAIN_LABEL_3 = (
    r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9]){2,}")
_EMAIL_DOMAIN_UNCOMMON_TLD = (
    r"(?:" + _EMAIL_DOMAIN_LABEL + _EMAIL_DOT_SEP + r")*"
    + _EMAIL_DOMAIN_LABEL_3 + _EMAIL_DOT_SEP
    + r"[A-Za-z]{2,}")
_EMAIL_STRONG_RE = re.compile(
    r"\b(?:" + _EMAIL_LOCAL_WITH_LETTER + _EMAIL_AT
    + _EMAIL_DOMAIN_UNCOMMON_TLD
    + r"|" + _EMAIL_LOCAL + _EMAIL_AT
    + _EMAIL_DOMAIN_COMMON_TLD + r")\b", re.I)
_EMAIL_WORD_RE = re.compile(
    r"\b" + _EMAIL_LOCAL + r"\s+at\s+"
    + r"[A-Za-z][A-Za-z0-9-]*(?:" + _EMAIL_DOT_SEP
    + _EMAIL_DOMAIN_LABEL + r")*" + _EMAIL_DOT_SEP
    + r"(?:com|org|net|edu|gov|mil|int|io|co|ai|me|us|uk|ca|au|de|in"
    r"|info|biz|health|care|clinic)\b", re.I)


def _contains_email(value: str) -> bool:
    return bool(_EMAIL_STRONG_RE.search(value)
                or _EMAIL_WORD_RE.search(value))


# Identifier-shaped value patterns, in reporting order. These catch
# the Safe Harbor categories that have a recognisable shape wherever
# they appear in a string value: SSN (vi), email (v), phone/fax
# (iv), URLs (xiii), IP addresses (xiv), and device identifiers
# (xii) in MAC-address form. Deliberately conservative:
# an SSN needs its 3-2-4 grouping (a bare 9-digit run is too often a
# legitimate code), a phone needs separators or parentheses, and an
# IPv4 address needs four valid octets. IPv6 addresses (full,
# "::"-compressed, and loopback forms) are candidate-extracted and
# validated with ipaddress.IPv6Address, so colon-separated lookalikes
# that are not addresses — times ("10:30:00"), ratios ("1:2:3") — do
# not match as IPs. A MAC address needs its six hex pairs with one
# consistent separator (colon, hyphen, or Cisco dotted 4-4-4); a bare
# 12-hex run is too often a code or hash fragment, so it does not
# match, and an 8-pair EUI-64 form already fails closed as an
# IPv6-shaped value. A match means "identifier-shaped",
# not proof; no match is not proof of absence either.
_IDENTIFIER_VALUE_PATTERNS = (
    # The lookarounds keep an SSN match from being carved
    # out of a longer digit/separator run (a double-encoded
    # hex token an AZERTY restore mapping hyphenated at
    # every "6"), while still allowing sentence punctuation
    # after it.
    ("ssn", re.compile(
        r"(?<![0-9])(?<![0-9][-.])"
        r"\d{3}[-. –—]\d{2}[-. –—]\d{4}"
        r"(?![0-9])(?![-.][0-9])")),
    ("email", _EMAIL_STRONG_RE),
    ("phone", re.compile(
        r"(?:\+?1[-. ])?(?:\(\d{3}\) ?|\b\d{3}[-. ])"
        r"\d{3}[-. ]\d{4}\b")),
    ("url", re.compile(r"\b(?:https?://|www\.)[^\s]+", re.I)),
    # The lookarounds keep an IPv4 match from being carved
    # out of a longer dotted run (a version string, or
    # colon-separated hex an AZERTY inverse mapping turned
    # dotted), while still allowing sentence punctuation
    # after it.
    ("ip_address", re.compile(
        r"(?<![0-9])(?<![0-9]\.)"
        r"(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}"
        r"(?:25[0-5]|2[0-4]\d|1?\d?\d)"
        r"(?![0-9])(?!\.[0-9])")),
    # MAC (EUI-48) device identifier: six hex pairs, one consistent
    # separator. The lookarounds keep a match from being carved out
    # of a longer alphanumeric/separator run (5- or 7-pair forms,
    # EUI-64) — alphanumeric, not just hex, so a Caesar shift that
    # moves the seventh pair out of hex range cannot carve a
    # six-pair match out of a seven-pair lookalike — while still
    # allowing sentence punctuation after it.
    ("device_identifier", re.compile(
        r"(?<![0-9A-Za-z])(?<![0-9A-Za-z][:-])(?<![0-9A-Za-z]\.)"
        r"(?:(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}"
        r"|(?:[0-9A-Fa-f]{2}-){5}[0-9A-Fa-f]{2}"
        r"|[0-9A-Fa-f]{4}\.[0-9A-Fa-f]{4}\.[0-9A-Fa-f]{4})"
        r"(?![0-9A-Za-z])(?![:-][0-9A-Za-z])(?!\.[0-9A-Za-z])")),
)

IDENTIFIER_VALUE_CATEGORIES = tuple(
    name for name, _ in _IDENTIFIER_VALUE_PATTERNS)

# Candidate IPv6 substrings: hex groups joined by colons, allowing
# empty groups for "::" compression. Candidates are validated with
# ipaddress.IPv6Address before counting as a hit, so the regex only
# has to bound the candidate, not prove it is an address. The
# lookarounds keep a candidate from being carved out of a longer
# alphanumeric/colon/hyphen run (a layout mapping of decoded
# gibberish, "hTk-B::", must not manufacture a "B::" address),
# while still allowing sentence punctuation after it; the
# token check in _contains_ipv6 likewise rejects a
# candidate carved out of a longer token joined by
# punctuation a layout mapping can produce (a Hands
# up mapping of decoded gibberish, "tSz;F::", must not
# manufacture an "F::" address, and a non-ASCII letter
# a layout mapping produces, as in "üdE::", is still a
# letter joining the token), while a semicolon used as
# list punctuation ("host ::1; seen") still counts. A
# single-hex-digit "::" form other than loopback "::1"
# ("F::", "::F") never counts either: layout mappings of
# decoded gibberish manufacture those constantly, and a
# real address that compressed is not a plausible claims
# value. A bare
# "::" (no hex digits) never counts: it carries no identifier,
# and a layout mapping manufactures it from hex "bb" (MTGAP
# sends "b" to ":"), which would quarantine ordinary hashes.
_IPV6_CANDIDATE_RE = re.compile(
    r"(?<![0-9A-Za-z:-])(?:[0-9A-Fa-f]{0,4}:){2,7}[0-9A-Fa-f]{0,4}"
    r"(?![0-9A-Za-z:-])")


def _contains_ipv6(value: str) -> bool:
    for match in _IPV6_CANDIDATE_RE.finditer(value):
        candidate = match.group()
        # A letter (including non-ASCII letters layout
        # mappings produce) or joining punctuation next to
        # the candidate makes it part of a longer token,
        # not a standalone address (see above).
        start, end = match.span()
        if start >= 1 and value[start - 1].isalnum():
            continue
        if end < len(value) and value[end].isalnum():
            continue
        if (start >= 2 and value[start - 1] in ";,/'"
                and value[start - 2].isalnum()):
            continue
        if (end + 1 < len(value) and value[end] in ";,/'"
                and value[end + 1].isalnum()):
            continue
        hex_digits = [c for c in candidate
                      if c in "0123456789abcdefABCDEF"]
        if not hex_digits:
            continue
        if len(hex_digits) == 1 and candidate != "::1":
            continue
        try:
            ipaddress.IPv6Address(candidate)
        except ValueError:
            continue
        return True
    return False


def hash_member_id(member_id) -> str:
    """Hash a member ID: str with surrounding whitespace stripped,
    int via its decimal string form (so 123, "123", and " 123 " hash
    identically and dedupe together, as JSON feeds often carry
    numeric IDs and direct-API records bypass the CSV reader's
    value trimming — a padded " M-1 " previously hashed as a
    different member, so the same claim governed twice instead of
    deduping). A blank/whitespace-only string has no identity to
    hash and raises ValueError, as does anything else (bool, float,
    list, dict, bytes, None) — fail closed rather than crash with
    AttributeError or hash a repr."""
    if isinstance(member_id, bool) or not isinstance(
            member_id, (str, int)):
        raise ValueError("member_id must be a string or integer")
    canonical = str(member_id).strip()
    if not canonical:
        raise ValueError("member_id must not be blank")
    return hashlib.sha256(canonical.encode()).hexdigest()[:16]


def strip_identifiers(record: dict) -> dict:
    return {k: v for k, v in record.items() if k not in IDENTIFIER_COLUMNS}


def generalize_zip(zip_code) -> str:
    """Return the Safe Harbor form of a US ZIP code.

    Accepts "02125" or "02125-1234" (surrounding whitespace ignored)
    and returns the first three digits, or "000" for a restricted
    prefix. Anything else raises ValueError.
    """
    match = _ZIP_RE.match(str(zip_code).strip())
    if not match:
        raise ValueError(f"not a US ZIP code: {zip_code!r}")
    prefix = match.group(1)[:3]
    return "000" if prefix in RESTRICTED_ZIP3 else prefix


def date_to_year(date_str) -> int:
    """Return the year of an ISO date (YYYY-MM-DD), validated against
    the real calendar. Anything else raises ValueError."""
    try:
        return datetime.strptime(str(date_str).strip(), "%Y-%m-%d").year
    except ValueError:
        raise ValueError(f"not an ISO date: {date_str!r}") from None


def generalize_age(age) -> str:
    """Return age as a string, aggregating every age over 89 to
    "90+" as Safe Harbor requires. Negative or non-integer ages
    raise ValueError."""
    if isinstance(age, bool):
        raise ValueError(f"not an age: {age!r}")
    try:
        years = int(str(age).strip())
    except (TypeError, ValueError):
        raise ValueError(f"not an age: {age!r}") from None
    if years < 0:
        raise ValueError(f"not an age: {age!r}")
    return "90+" if years > 89 else str(years)


# Invisible/format characters that can split an identifier without
# changing how it renders: soft hyphen, zero-width space/joiners and
# bidi marks/controls, word joiner, byte-order mark.
_INVISIBLE_RE = re.compile(
    "[\u00ad\u200b-\u200f\u202a-\u202e\u2060\ufeff]")


def _unicode_fold(value: str) -> str:
    """NFKC-fold a value with invisible characters removed.

    Fullwidth text ("ｊａｎｅ＠ｅｘａｍｐｌｅ．ｃｏｍ",
    "１２３－４５－６７８９"), circled digits, and ligatures fold to
    their ASCII forms; zero-width characters splitting an
    identifier ("jane\\u200b@example.com") are dropped. Scan-only:
    the folded text is never reported or written back.
    """
    return unicodedata.normalize(
        "NFKC", _INVISIBLE_RE.sub("", value))


# Caesar translation tables for every non-zero shift. Letters
# shift within their own case; digits and punctuation do not
# move, so a shifted SSN/phone/IP already matches unshifted and
# the shifts matter for the letter-bearing shapes (URL, MAC,
# word-form/bracket email).
_CAESAR_TABLES = tuple(
    str.maketrans(
        "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ",
        "".join(chr((ord(ch) - base + shift) % 26 + base)
                for base, alphabet in ((97, "abcdefghijklmnopqrstuvwxyz"),
                                       (65, "ABCDEFGHIJKLMNOPQRSTUVWXYZ"))
                for ch in alphabet))
    for shift in range(1, 26))


def _caesar_shifts(value: str) -> list:
    """All 25 Caesar shifts of a value (shift 13 is ROT13).

    A shifted identifier ("kwwsv://hadpsoh.frp",
    "00:1d:2e:3f:4g:5h" for a MAC, "mdqh grw grh dw hadpsoh grw
    frp" for a word-form email) matches no plain pattern, but
    exactly one shift restores it, so the scan checks them all.
    Ordinary prose does not manufacture hits: shifting can only
    produce a word-form email if the prose already contains
    words whose letter differences match "at"/"dot"/a common
    TLD at one consistent shift, and a shifted text still has
    to match an identifier pattern to count. Scan-only: shifted
    text is never reported.
    """
    if not any(ch.isalpha() for ch in value):
        return []
    return [value.translate(table) for table in _CAESAR_TABLES]


# Atbash mirror table: a<->z, b<->y, ... within each case.
# Digits and punctuation do not move, so a mirrored SSN/phone/IP
# and a mirrored "@" email already match unmirrored and the
# mirror matters for the letter-bearing shapes (URL, word-form/
# bracket email).
_ATBASH_TABLE = str.maketrans(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "zyxwvutsrqponmlkjihgfedcbaZYXWVUTSRQPONMLKJIHGFEDCBA")


def _atbash(value: str) -> str:
    """The Atbash mirror of a value (its own inverse).

    A mirrored identifier ("sggkh://vcznkov.xln",
    "qzmv wlg wlv zg vcznkov wlg xln" for a word-form email)
    matches no plain pattern, but mirroring it again restores
    it, so the scan checks the mirror too. Ordinary prose does
    not manufacture hits: the mirror still has to match an
    identifier pattern to count. Scan-only: mirrored text is
    never reported.
    """
    return value.translate(_ATBASH_TABLE)


# QWERTY keyboard rows, for the one-key shift transform (typing
# with hands offset one key left or right, or deliberately
# shifting to dodge a scanner). Unlike Caesar/Atbash, digits and
# row punctuation move too, so a shifted SSN ("234=56=7890"),
# URL ("jyy[d://rcs,[;r/vp,"), MAC ("--:2s:3n:4v:5f:6r"), and
# word-form email ("ksmr fpy fpr sy rcs,[;r fpy vp,") all match
# no plain pattern. Characters at a row end have no neighbour
# on one side and stay put in that direction.
_KEYBOARD_ROWS = ("`1234567890-=", "qwertyuiop[]\\",
                  "asdfghjkl;'", "zxcvbnm,./")


def _keyboard_table(direction: int, keep_edge: bool = False) -> dict:
    table = {}
    for row in _KEYBOARD_ROWS:
        for index, ch in enumerate(row):
            # Decoding is ambiguous at a row edge: a "/" in a
            # right-shifted value is either a "." shifted right
            # or a "/" that had no right neighbour and stayed
            # put (likewise "=" padding, or a row-start "a" in a
            # left-shifted value). keep_edge leaves the edge
            # characters the encoder could not move untouched;
            # the strict table shifts them. Both are scanned.
            if keep_edge and ((direction < 0
                               and index == len(row) - 1)
                              or (direction > 0 and index == 0)):
                continue
            neighbour = index + direction
            if 0 <= neighbour < len(row):
                target = row[neighbour]
                table[ord(ch)] = target
                if ch.isalpha():
                    table[ord(ch.upper())] = (
                        target.upper() if target.isalpha() else target)
    return table


_KEYBOARD_TABLES = (_keyboard_table(-1), _keyboard_table(-1, True),
                    _keyboard_table(1), _keyboard_table(1, True))


def _keyboard_shifts(value: str) -> list:
    """The value shifted one QWERTY key left and one key right,
    each strictly and keeping row-edge characters in place.

    A keyboard-shifted identifier matches no plain pattern, but
    one of these shifts restores it, so the scan checks them
    all. Ordinary prose does not manufacture hits: the shifted
    text still has to match an identifier pattern to count.
    Scan-only: shifted text is never reported.
    """
    return [value.translate(table) for table in _KEYBOARD_TABLES]


# QWERTY and Dvorak rows at the same physical key positions,
# for the layout transform (text typed on one layout while the
# system was set to the other, or deliberately transformed to
# dodge a scanner). Unlike Caesar/Atbash, digits stay but row
# punctuation moves, so a transformed SSN ("123[45[6789"),
# URL ("dyylo:zz.qamln.vjrm"), MAC ("00:1a:2x:3j:4e:5."),
# and word-form email ("hab. ery er. ay .qamln. ery jrm")
# all match no plain pattern. The two layouts permute the
# same character set, so each direction is the other's exact
# inverse on lowercase text -- including on hex tokens.
# Uppercase letters whose target is punctuation stay put
# ("Z" while "z" moves to ";"), so a layout transform after
# base64 encoding is lossy and is not claimed.
_QWERTY_ROWS = ("`1234567890-=", "qwertyuiop[]\\",
                "asdfghjkl;'", "zxcvbnm,./")
_DVORAK_ROWS = ("`1234567890[]", "',.pyfgcrl/=\\",
                "aoeuidhtns-", ";qjkxbmwvz")


def _layout_table(source_rows, target_rows) -> dict:
    table = {}
    for source_row, target_row in zip(source_rows, target_rows):
        for source, target in zip(source_row, target_row):
            table[ord(source)] = target
            if source.isalpha() and target.isalpha():
                table[ord(source.upper())] = target.upper()
    return table


_DVORAK_TABLES = (_layout_table(_QWERTY_ROWS, _DVORAK_ROWS),
                  _layout_table(_DVORAK_ROWS, _QWERTY_ROWS))


def _dvorak_variants(value: str) -> list:
    """The value mapped QWERTY->Dvorak and Dvorak->QWERTY.

    A layout-transformed identifier matches no plain pattern,
    but one of these mappings restores it, so the scan checks
    both. Ordinary prose does not manufacture hits: the
    mapped text still has to match an identifier pattern to
    count. Scan-only: mapped text is never reported.
    """
    return [value.translate(table) for table in _DVORAK_TABLES]


# Colemak rows at the same physical key positions as QWERTY,
# for the same layout transform. Digits, "-", "=", and "'"
# stay, but ";" moves onto the "p" key, so a transformed
# URL ("hgg;r://fxam;if.cym"), "@" email
# ("nakf@fxam;if.cym" -- the ";" breaks the domain),
# word-form email ("nakf syg syf ag fxam;if syg cym"), and
# MAC ("00:1a:2b:3c:4s:5f") all match no plain pattern. The
# two layouts permute the same character set, so each
# direction is the other's exact inverse on lowercase text
# -- including on hex tokens. Uppercase letters whose
# target is punctuation stay put ("P" while "p" moves to
# ";"), so a Colemak transform after base64 encoding is
# lossy and is not claimed.
_COLEMAK_ROWS = ("`1234567890-=", "qwfpgjluy;[]\\",
                 "arstdhneio'", "zxcvbkm,./")

_COLEMAK_TABLES = (_layout_table(_QWERTY_ROWS, _COLEMAK_ROWS),
                   _layout_table(_COLEMAK_ROWS, _QWERTY_ROWS))


def _colemak_variants(value: str) -> list:
    """The value mapped QWERTY->Colemak and Colemak->QWERTY.

    A layout-transformed identifier matches no plain pattern,
    but one of these mappings restores it, so the scan checks
    both. Ordinary prose does not manufacture hits: the
    mapped text still has to match an identifier pattern to
    count. Scan-only: mapped text is never reported.
    """
    return [value.translate(table) for table in _COLEMAK_TABLES]


# Workman rows at the same physical key positions as QWERTY,
# for the same layout transform. Digits, "-", "=", and "'"
# stay, but ";" moves onto the "p" key, so a transformed
# URL ("ybb;s://rxal;or.mpl"), "@" email
# ("nakr@rxal;or.mpl" -- the ";" breaks the domain),
# word-form email ("nakr hpb hpr ab rxal;or hpb mpl"), and
# MAC ("00:1a:2v:3m:4h:5r") all match no plain pattern. The
# two layouts permute the same character set, so each
# direction is the other's exact inverse on lowercase text
# -- including on hex tokens. Uppercase letters whose
# target is punctuation stay put ("P" while "p" moves to
# ";"), so a Workman transform after base64 encoding is
# lossy and is not claimed.
_WORKMAN_ROWS = ("`1234567890-=", "qdrwbjfup;[]\\",
                 "ashtgyneoi'", "zxmcvkl,./")

_WORKMAN_TABLES = (_layout_table(_QWERTY_ROWS, _WORKMAN_ROWS),
                   _layout_table(_WORKMAN_ROWS, _QWERTY_ROWS))


def _workman_variants(value: str) -> list:
    """The value mapped QWERTY->Workman and Workman->QWERTY.

    A layout-transformed identifier matches no plain pattern,
    but one of these mappings restores it, so the scan checks
    both. Ordinary prose does not manufacture hits: the
    mapped text still has to match an identifier pattern to
    count. Scan-only: mapped text is never reported.
    """
    return [value.translate(table) for table in _WORKMAN_TABLES]


# QWERTZ (German) rows at the same physical key positions as
# QWERTY, for the same layout transform. Unlike the layouts
# above, QWERTZ does not permute the same character set:
# "y"/"z" swap, "-" moves onto the "/" key (so a hyphen
# typed on one layout while set to the other lands as "ß"
# or "/"), and the bracket/semicolon/quote keys carry
# "ü"/"+"/"#"/"ö"/"ä". A transformed SSN
# ("123ß45ß6789", "123/45/6789"), phone, hyphenated email
# ("janeßdoe@example.com"), URL
# ("https:--mzßclinic.example.org-visit"), and hyphen MAC
# all match no plain pattern. The two row sets are still
# exact inverses of each other on their own characters
# ("-"->"ß"->"-", "/"->"-"->"/", "="->"´"->"=", and so
# on), so each direction restores the other. The hex
# alphabet (digits, "a"-"f") is unchanged, so a QWERTZ
# transform after hex encoding is already plain hex and
# needs no claim; after base64 encoding it is lossy at
# "+" (it stays put going QWERTY->QWERTZ, while the
# inverse mapping sends "+" to "]"), so that form is not
# claimed. Uppercase "Ä"/"Ö"/"Ü" are not mapped.
_QWERTZ_ROWS = ("^1234567890ß´", "qwertzuiopü+#",
                "asdfghjklöä", "yxcvbnm,.-")

_QWERTZ_TABLES = (_layout_table(_QWERTY_ROWS, _QWERTZ_ROWS),
                  _layout_table(_QWERTZ_ROWS, _QWERTY_ROWS))


def _qwertz_variants(value: str) -> list:
    """The value mapped QWERTY->QWERTZ and QWERTZ->QWERTY.

    A layout-transformed identifier matches no plain pattern,
    but one of these mappings restores it, so the scan checks
    both. Ordinary prose does not manufacture hits: the
    mapped text still has to match an identifier pattern to
    count. Scan-only: mapped text is never reported.
    """
    return [value.translate(table) for table in _QWERTZ_TABLES]


# AZERTY (French) rows at the same physical key positions as
# QWERTY, for the same layout transform. Like QWERTZ, AZERTY
# does not permute the same character set: "a"/"q" and
# "z"/"w" swap, "m" sits on the ";" key, and the number row
# carries accented/symbol characters unshifted (digits need
# Shift), so a hyphen typed on one layout while set to the
# other lands as ")" or "6". A transformed SSN
# ("&é\")'()-è_ç", "12364567890"), phone, hyphenated email
# ("jqne)doe@exq,ple:co,"), URL
# ("https:!!,w)clinic:exq,ple:org!visit"), and hyphen MAC
# all match no plain pattern. The QWERTY->AZERTY direction
# is restored by the inverse row mapping. The reverse
# direction needs a third table: digits and "/" are not in
# the AZERTY base rows (they are shifted), so they stay put
# going AZERTY->QWERTY while "-" lands as "6" -- the restore
# table is the QWERTY->AZERTY mapping with digit keys
# (except "6"->"-") and the "/" key removed. That makes
# an original "6" indistinguishable from a hyphen, so
# AZERTY->QWERTY digit forms containing "6" (an SSN
# "12364566789") are ambiguous and are not claimed.
# A QWERTY->AZERTY transform
# after base64/hex encoding is exactly reversible on both
# alphabets (every base64/hex character maps to a distinct
# character the inverse mapping restores, "M" included: it
# stays put in both directions), so that form unfolds too;
# the reverse transform after encoding is lossy at digits
# and "/" (AZERTY carries them shifted, so they stay put
# going AZERTY->QWERTY while the inverse mapping sends
# them to symbols), so that form is not claimed. Uppercase
# "É"/"È"/"Ç"/"À"/"Ù" are not mapped.
_AZERTY_ROWS = ("²&é\"'(-è_çà)=", "azertyuiop^$*",
                "qsdfghjklmù", "wxcvbn,;:!")

_AZERTY_RESTORE_TABLE = _layout_table(_QWERTY_ROWS, _AZERTY_ROWS)
for _digit in "123457890":
    _AZERTY_RESTORE_TABLE.pop(ord(_digit), None)
_AZERTY_RESTORE_TABLE.pop(ord("/"), None)
# ":" is ambiguous in QWERTY->AZERTY text: an original "."
# lands as ":" (the AZERTY ":" key sits at the QWERTY "."
# position) while an original ":" stays put (it is not in
# the QWERTY base rows). The inverse row mapping restores
# the dotted forms (email, IP); a second inverse variant
# with the ":" key dropped restores URL schemes
# ("https:!!..." -> "https://..."). Both run.
_AZERTY_INVERSE_TABLE = _layout_table(_AZERTY_ROWS, _QWERTY_ROWS)
_AZERTY_INVERSE_COLON_TABLE = dict(_AZERTY_INVERSE_TABLE)
_AZERTY_INVERSE_COLON_TABLE.pop(ord(":"), None)
_AZERTY_TABLES = (_layout_table(_QWERTY_ROWS, _AZERTY_ROWS),
                  _AZERTY_INVERSE_TABLE,
                  _AZERTY_INVERSE_COLON_TABLE,
                  _AZERTY_RESTORE_TABLE)


def _azerty_variants(value: str) -> list:
    """The value mapped QWERTY->AZERTY, AZERTY->QWERTY, and
    through the AZERTY->QWERTY restore table.

    A layout-transformed identifier matches no plain pattern,
    but one of these mappings restores it, so the scan checks
    them all. Ordinary prose does not manufacture hits: the
    mapped text still has to match an identifier pattern to
    count. Scan-only: mapped text is never reported.
    """
    return [value.translate(table) for table in _AZERTY_TABLES]


# Norman rows at the same physical key positions as QWERTY,
# for the same layout transform. Digits, "-", "=", and "'"
# stay, but ";" moves onto the "p" key, so a transformed
# URL ("ykk;s://mj-corprc.dxam;od.lfg/vrsrk"), word-form
# email ("napd elk eld ak dxam;od elk clm"), and MAC
# ("aa:bb:cc:ee:dd:tt") all match no plain pattern. The
# two layouts permute the same character set, so each
# direction is the other's exact inverse on lowercase text
# -- including on hex tokens. Uppercase letters whose
# target is punctuation stay put ("P" while "p" moves to
# ";"), so a Norman transform after base64 encoding is
# lossy and is not claimed.
_NORMAN_ROWS = ("`1234567890-=", "qwdfkjurl;[]\\",
                "asetgynioh'", "zxcvbpm,./")

_NORMAN_TABLES = (_layout_table(_QWERTY_ROWS, _NORMAN_ROWS),
                  _layout_table(_NORMAN_ROWS, _QWERTY_ROWS))


def _norman_variants(value: str) -> list:
    """The value mapped QWERTY->Norman and Norman->QWERTY.

    A layout-transformed identifier matches no plain pattern,
    but one of these mappings restores it, so the scan checks
    both. Ordinary prose does not manufacture hits: the
    mapped text still has to match an identifier pattern to
    count. Scan-only: mapped text is never reported.
    """
    return [value.translate(table) for table in _NORMAN_TABLES]


# Halmak rows at the same physical key positions as QWERTY,
# for the same layout transform. Digits, "-", "=", "[", "]",
# "\\", and "'" stay, but "." moves onto the "h" key, "/"
# onto the "b" key, and ";" onto the "y" key, so a
# transformed URL (".zzjh:yypf-vouguvkrmspjorkdb,ycuhuz"),
# word-form email ("asgr ndz ndr sz rmspjor ndz vdp"), and
# MAC ("ss:vv:nn:rr:tt:11") all match no plain pattern. The
# two layouts permute the same character set, so each
# direction is the other's exact inverse on lowercase text
# -- including on hex tokens. Uppercase letters whose
# target is punctuation stay put ("Y" while "y" moves to
# ";"), so a Halmak transform after base64 encoding is
# lossy and is not claimed.
_HALMAK_ROWS = ("`1234567890-=", "wlrbz;qudj[]\\",
                "shnt,.aeoi'", "fmvc/gpxky")

_HALMAK_TABLES = (_layout_table(_QWERTY_ROWS, _HALMAK_ROWS),
                  _layout_table(_HALMAK_ROWS, _QWERTY_ROWS))


def _halmak_variants(value: str) -> list:
    """The value mapped QWERTY->Halmak and Halmak->QWERTY.

    A layout-transformed identifier matches no plain pattern,
    but one of these mappings restores it, so the scan checks
    both. Ordinary prose does not manufacture hits: the
    mapped text still has to match an identifier pattern to
    count. Scan-only: mapped text is never reported.
    """
    return [value.translate(table) for table in _HALMAK_TABLES]


# Engram rows (original Engram v2.0, 2021 -- not the 2025
# Engram-en rebuild, a different layout with the same name)
# at the same physical key positions as QWERTY, for the same
# layout transform. Punctuation sits in the centre columns,
# so "." moves onto the "f" key, "/" onto the "p" key, and
# "-" onto the "]"/"b" keys, and a transformed URL
# (".''vi:pprg]jsd?djfoxcrvsofwu,pkdid'"), word-form email
# ("hc?o ew' ewo c' oxcrvso ew' jwr"), MAC
# ("cc:--:jj:ee:oo:aa"), and SSN ("123]45]6789",
# "123b45b6789") all match no plain pattern. Unlike the
# layouts above, Engram does not permute the same character
# set: QWERTY-only base characters are "`", "=", "\\", ";"
# and Engram-only ones are '"', "#", "@", "?" ("@" is a base
# key on Engram, shifted on QWERTY). Those characters stay
# put in one transform direction but the full inverse table
# would move them (a QWERTY->Engram "@" email,
# "hc?ofewo@oxcrvsofjwr", would restore "@" to "\\"), so two
# extra tables drop the other layout's only-characters and
# leave them untouched; both the full and dropped variants
# are scanned, mirroring the AZERTY colon variant. The hex
# alphabet maps reversibly in both directions. Uppercase
# letters whose target is punctuation stay put ("B" while
# "b" moves to "-"), so an Engram transform after base64
# encoding is lossy and is not claimed.
_ENGRAM_ROWS = ("[1234567890]/", "byou'\"ldwvz#@",
                "ciea,.htsnq", "gxjk-?rmfp")

_ENGRAM_INVERSE_TABLE = _layout_table(_ENGRAM_ROWS, _QWERTY_ROWS)
_ENGRAM_INVERSE_KEEP_TABLE = dict(_ENGRAM_INVERSE_TABLE)
for _ch in '"#@?':
    _ENGRAM_INVERSE_KEEP_TABLE.pop(ord(_ch), None)
_ENGRAM_FORWARD_TABLE = _layout_table(_QWERTY_ROWS, _ENGRAM_ROWS)
_ENGRAM_FORWARD_KEEP_TABLE = dict(_ENGRAM_FORWARD_TABLE)
for _ch in "`=\\;":
    _ENGRAM_FORWARD_KEEP_TABLE.pop(ord(_ch), None)
_ENGRAM_TABLES = (_ENGRAM_FORWARD_TABLE,
                  _ENGRAM_INVERSE_TABLE,
                  _ENGRAM_INVERSE_KEEP_TABLE,
                  _ENGRAM_FORWARD_KEEP_TABLE)


def _engram_variants(value: str) -> list:
    """The value mapped QWERTY->Engram and Engram->QWERTY,
    each also with the other layout's only-characters kept.

    A layout-transformed identifier matches no plain pattern,
    but one of these mappings restores it, so the scan checks
    them all. Ordinary prose does not manufacture hits: the
    mapped text still has to match an identifier pattern to
    count. Scan-only: mapped text is never reported.
    """
    return [value.translate(table) for table in _ENGRAM_TABLES]


# Engram-en rows (the 2025 rebuild of Engram -- a different
# layout with the same name, not original Engram v2.0 above)
# at the same physical key positions as QWERTY, for the same
# layout transform. Punctuation again sits in the centre
# columns, so "." moves onto the "f" key, "/" onto the "p"
# key, and "-" onto the "]"/"b" keys, and a transformed URL
# (".''vi:ppmk]xsn?nxfojhmvsofgu,pwnin'"), word-form email
# ("th?o ag' ago h' ojhmvso ag' xgm"), MAC
# ("hh:--:xx:aa:oo:ee"), and SSN ("123]45]6789",
# "123b45b6789") all match no plain pattern. Like Engram
# v2.0, Engram-en does not permute the same character set:
# QWERTY-only base characters are "`", "=", "\\", ";" and
# Engram-en-only ones are '"', "#", "@", "?" ("@" is a base
# key on Engram-en, shifted on QWERTY). Those characters
# stay put in one transform direction but the full inverse
# table would move them (a QWERTY->Engram-en "@" email,
# "th?ofago@ojhmvsofxgm", would restore "@" to "\\"), so
# two extra tables drop the other layout's only-characters
# and leave them untouched; both the full and dropped
# variants are scanned, mirroring Engram v2.0. The hex
# alphabet maps reversibly in both directions. Uppercase
# letters whose target is punctuation stay put ("B" while
# "b" moves to "-"), so an Engram-en transform after base64
# encoding is lossy and is not claimed.
_ENGRAM_EN_ROWS = ("[1234567890]/", "byou'\"dngvq#@",
                   "hiae,.trscz", "kjxw-?mlfp")

_ENGRAM_EN_INVERSE_TABLE = _layout_table(_ENGRAM_EN_ROWS,
                                         _QWERTY_ROWS)
_ENGRAM_EN_INVERSE_KEEP_TABLE = dict(_ENGRAM_EN_INVERSE_TABLE)
for _ch in '"#@?':
    _ENGRAM_EN_INVERSE_KEEP_TABLE.pop(ord(_ch), None)
_ENGRAM_EN_FORWARD_TABLE = _layout_table(_QWERTY_ROWS,
                                         _ENGRAM_EN_ROWS)
_ENGRAM_EN_FORWARD_KEEP_TABLE = dict(_ENGRAM_EN_FORWARD_TABLE)
for _ch in "`=\\;":
    _ENGRAM_EN_FORWARD_KEEP_TABLE.pop(ord(_ch), None)
_ENGRAM_EN_TABLES = (_ENGRAM_EN_FORWARD_TABLE,
                     _ENGRAM_EN_INVERSE_TABLE,
                     _ENGRAM_EN_INVERSE_KEEP_TABLE,
                     _ENGRAM_EN_FORWARD_KEEP_TABLE)


def _engram_en_variants(value: str) -> list:
    """The value mapped QWERTY->Engram-en and
    Engram-en->QWERTY, each also with the other layout's
    only-characters kept.

    A layout-transformed identifier matches no plain pattern,
    but one of these mappings restores it, so the scan checks
    them all. Ordinary prose does not manufacture hits: the
    mapped text still has to match an identifier pattern to
    count. Scan-only: mapped text is never reported.
    """
    return [value.translate(table)
            for table in _ENGRAM_EN_TABLES]


# Graphite rows at the same physical key positions as QWERTY,
# for the same layout transform. Digits, "`", "\\", and "/"
# stay, but "." moves onto the "," key, "-" onto the "." key,
# and ";" onto the "[" key, so a transformed URL
# ("yzzjr://p'[meokom-dxnpjed-uwg/coroz"), word-form email
# ("hnkd tuz tud nz dxnpjed tuz mup"), MAC
# ("nn:vv:mm:tt:dd:11"), and IPv4 ("192-168-1-1") all match
# no plain pattern. The two layouts permute the same
# character set, so each direction is the other's exact
# inverse on lowercase text -- including on hex tokens.
# Uppercase letters whose target is punctuation stay put
# ("Y" while "y" moves to "'"), so a Graphite transform
# after base64 encoding is lossy and is not claimed.
_GRAPHITE_ROWS = ("`1234567890[]", "bldwz'fouj;=\\",
                  "nrtsgyhaei,", "qxmcvkp.-/")

_GRAPHITE_TABLES = (_layout_table(_QWERTY_ROWS, _GRAPHITE_ROWS),
                    _layout_table(_GRAPHITE_ROWS, _QWERTY_ROWS))


def _graphite_variants(value: str) -> list:
    """The value mapped QWERTY->Graphite and Graphite->QWERTY.

    A layout-transformed identifier matches no plain pattern,
    but one of these mappings restores it, so the scan checks
    both. Ordinary prose does not manufacture hits: the
    mapped text still has to match an identifier pattern to
    count. Scan-only: mapped text is never reported.
    """
    return [value.translate(table) for table in _GRAPHITE_TABLES]


# Canary rows (standard row-staggered Canary, angle-mod
# bottom row) at the same physical key positions as QWERTY,
# for the same layout transform. Digits, "-", "=", "[", "]",
# "\\", and "'" stay, but ";" moves onto the "p" key, "/"
# onto the "," key, "," onto the "." key, and "." onto the
# "/" key, so a transformed URL
# ("fkk;r:..hz-diomod,yvch;iy,upb.gorok"), word-form email
# ("ncmy suk suy ck yvch;iy suk duh"), MAC
# ("00:1c:2q:3d:4s:5y"), and IPv4 ("192/168/1/1" in the
# inverse direction) all match no plain pattern. The two
# layouts permute the same character set, so each direction
# is the other's exact inverse on lowercase text --
# including on hex tokens. Uppercase letters whose target
# is punctuation stay put ("P" while "p" moves to ";"), so
# a Canary transform after base64 encoding is lossy and is
# not claimed.
_CANARY_ROWS = ("`1234567890-=", "wlypkzxou;[]\\",
                "crstbfneia'", "jvdgqmh/,.")
_CANARY_TABLES = (_layout_table(_QWERTY_ROWS, _CANARY_ROWS),
                  _layout_table(_CANARY_ROWS, _QWERTY_ROWS))


def _canary_variants(value: str) -> list:
    """The value mapped QWERTY->Canary and Canary->QWERTY.

    A layout-transformed identifier matches no plain pattern,
    but one of these mappings restores it, so the scan checks
    both. Ordinary prose does not manufacture hits: the
    mapped text still has to match an identifier pattern to
    count. Scan-only: mapped text is never reported.
    """
    return [value.translate(table) for table in _CANARY_TABLES]


# APT rows (APT v3, official angle-mod form for standard
# staggered keyboards) at the same physical key positions as
# QWERTY, for the same layout transform. Digits, "-", "=",
# "[", "]", and "\\" stay, but ";" moves onto the "'" key,
# "'" onto the "." key, "," onto the "m" key, and "." onto
# the "/" key, so a transformed URL
# ("jbbys://,g-pauzup'dmr,yad'ofk/vusub"), word-form email
# ("nrzd tob tod rb dmr,yad tob po,"), MAC
# ("00:1r:2x:3p:4t:5d"), and IPv4 ("192'168'1'1") all match
# no plain pattern. The two layouts permute the same
# character set, so each direction is the other's exact
# inverse on lowercase text -- including on hex tokens.
# Uppercase letters whose target is punctuation stay put
# ("M" while "m" moves to ","), so an APT transform after
# base64 encoding is lossy and is not claimed.
_APT_ROWS = ("`1234567890-=", "wgdfbqluoy[]\\",
             "rsthkjneai;", "cmpvxz,.'/")


_APT_TABLES = (_layout_table(_QWERTY_ROWS, _APT_ROWS),
               _layout_table(_APT_ROWS, _QWERTY_ROWS))


def _apt_variants(value: str) -> list:
    """The value mapped QWERTY->APT and APT->QWERTY.

    A layout-transformed identifier matches no plain pattern,
    but one of these mappings restores it, so the scan checks
    both. Ordinary prose does not manufacture hits: the
    mapped text still has to match an identifier pattern to
    count. Scan-only: mapped text is never reported.
    """
    return [value.translate(table) for table in _APT_TABLES]


# Colemak-DH rows (unified Colemak-DH, ANSI angle-mod
# bottom row) at the same physical key positions as
# QWERTY, for the same layout transform. Digits, "-",
# "=", "[", "]", "\\", "'", ",", ".", and "/" stay, but
# ";" moves onto the "p" key, so a transformed URL
# ("mbb;r://hj-diukud.fcah;if.ypg/vurub"), word-form
# email ("nakf syb syf ab fcah;if syb dyh"), and MAC
# ("00:1a:2z:3d:4s:5f") all match no plain pattern. The
# two layouts permute the same character set, so each
# direction is the other's exact inverse on lowercase
# text -- including on hex tokens. Uppercase letters
# whose target is punctuation stay put ("P" while "p"
# moves to ";"), so a Colemak-DH transform after base64
# encoding is lossy and is not claimed.
_COLEMAK_DH_ROWS = ("`1234567890-=", "qwfpbjluy;[]\\",
                    "arstgmneio'", "xcdvzkh,./")


_COLEMAK_DH_TABLES = (_layout_table(_QWERTY_ROWS,
                                    _COLEMAK_DH_ROWS),
                      _layout_table(_COLEMAK_DH_ROWS,
                                    _QWERTY_ROWS))


def _colemak_dh_variants(value: str) -> list:
    """The value mapped QWERTY->Colemak-DH and
    Colemak-DH->QWERTY.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _COLEMAK_DH_TABLES]


# Neo rows (Neo 2 letter rows xvlcwkhgfqß / uiaeosnrtdy /
# üöäpzbm,.j, aligned to the ANSI QWERTY key positions;
# "]" and "\\" stay) at the same physical key positions as
# QWERTY, for the same layout transform. Digits, "-", "=",
# ",", and "." stay, but ";" and "'" take letters ("d",
# "y"), "/" takes "j", and "ü"/"ö"/"ä"/"ß" enter the
# alphabet, so a transformed URL
# ("swwqi:jjnubl-afl.löumqtl.äfmjpgigwi"), word-form
# email ("nubl afw afl uw löumqtl afw äfm"), and MAC
# ("00:1u:2z:3ä:4a:5l") all match no plain pattern. The
# QWERTY->Neo mapping is injective on ASCII, so that
# direction restores exactly -- including on hex tokens
# and on the base64 alphabet ("/" -> "j" collides with
# nothing there). The Neo->QWERTY direction is lossy
# where the plain text contains ";", "'", "[", or "/"
# (each stays put while "d", "y", "ß", "j" land on it),
# so a Neo->QWERTY URL or a Neo->QWERTY transform after
# base64 encoding is not claimed; word-form email and
# MAC forms in that direction still restore.
_NEO_ROWS = ("`1234567890-=", "xvlcwkhgfqß]\\",
             "uiaeosnrtdy", "üöäpzbm,.j")


_NEO_TABLES = (_layout_table(_QWERTY_ROWS, _NEO_ROWS),
               _layout_table(_NEO_ROWS, _QWERTY_ROWS))


def _neo_variants(value: str) -> list:
    """The value mapped QWERTY->Neo and Neo->QWERTY.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _NEO_TABLES]


# Sturdy rows (vmlcpxfouj / strdy.naei/ / kqgwzbh';, --
# angle-mod bottom row, "." on the home row) at the same
# physical key positions as QWERTY, for the same layout
# transform. Digits, "-", "=", "[", "]", and "\\" stay,
# but ";" and "'" take letters ("i", ","), "/" takes
# "'", and "." moves to the "h" key, so a transformed
# URL (".ppjt:,,hx-geobog;lqshjel;ucy,wotop"),
# word-form email ("nsbl rul sp lqshjel rup guh"), and
# MAC ("00:1s:2z:3g:4r:5l") all match no plain pattern.
# The two layouts permute the same character set, so
# each direction is the other's exact inverse on
# lowercase text -- including on hex tokens. Uppercase
# letters whose target is punctuation stay put ("H"
# while "h" moves to "."), so a Sturdy transform after
# base64 encoding is lossy and is not claimed.
_STURDY_ROWS = ("`1234567890-=", "vmlcpxfouj[]\\",
                "strdy.naei/", "kqgwzbh';,")


_STURDY_TABLES = (_layout_table(_QWERTY_ROWS, _STURDY_ROWS),
                  _layout_table(_STURDY_ROWS, _QWERTY_ROWS))


def _sturdy_variants(value: str) -> list:
    """The value mapped QWERTY->Sturdy and Sturdy->QWERTY.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _STURDY_TABLES]


# BÉPO (French ergonomic) rows at the same physical key
# positions as QWERTY, for the same layout transform.
# Like AZERTY, BÉPO does not permute the same character
# set: the number row carries symbols unshifted (digits
# need Shift), "é"/"è"/"ç"/"à" enter the alphabet, and
# ";" is not in the base rows, so a transformed URL
# ("cèèju:ffxrd'dx=pyaqjrphlo,f.dudè"), word-form email
# ("ta'p ilp aè pyaqjrp ilè xlq"), MAC
# ("**:\"a:«k:»x:(i:)p"), SSN ("\"«»=()=@+-/"), and
# phone ("+\"=(\")=)))=*\"»«") all match no plain
# pattern. The inverse row mapping restores the
# QWERTY->BÉPO direction, except that a plain "@" or
# "+" stays put going forward while the inverse sends
# it to "6"/"7" -- a second inverse variant with "@"
# and "+" dropped restores the phone form. The reverse
# direction is restored by the forward mapping, except
# that digits and "[ ] \\" stay put going
# BÉPO->QWERTY while "-" lands as "8" -- a restore
# table with the digit and bracket keys removed makes
# the MAC form restore, and an original digit is then
# indistinguishable from a hyphen, so BÉPO->QWERTY
# SSN/phone digit forms are ambiguous and are not
# claimed. A BÉPO transform applied to a hex token
# after encoding unfolds in either direction -- the
# hex alphabet maps reversibly -- unlike base64, where
# uppercase letters whose target is punctuation ("Y",
# "V") stay put going forward and "Z" stays put in
# reverse, so that form is not claimed. Uppercase
# "É"/"È"/"Ç"/"À" map back through the same tables.
_BEPO_ROWS = ('$"«»()@+-/*=%', "bépoè^vdljzwç",
              "auie,ctsrnm", "àyx.k'qghf")

_BEPO_INVERSE_TABLE = _layout_table(_BEPO_ROWS, _QWERTY_ROWS)
_BEPO_INVERSE_PLAIN_TABLE = dict(_BEPO_INVERSE_TABLE)
_BEPO_INVERSE_PLAIN_TABLE.pop(ord("@"), None)
_BEPO_INVERSE_PLAIN_TABLE.pop(ord("+"), None)
_BEPO_RESTORE_TABLE = _layout_table(_QWERTY_ROWS, _BEPO_ROWS)
for _digit in "1234567890":
    _BEPO_RESTORE_TABLE.pop(ord(_digit), None)
for _bracket in "[]\\`":
    _BEPO_RESTORE_TABLE.pop(ord(_bracket), None)
_BEPO_TABLES = (_layout_table(_QWERTY_ROWS, _BEPO_ROWS),
                _BEPO_INVERSE_TABLE,
                _BEPO_INVERSE_PLAIN_TABLE,
                _BEPO_RESTORE_TABLE)


def _bepo_variants(value: str) -> list:
    """The value mapped QWERTY->BÉPO, BÉPO->QWERTY, and
    through the BÉPO inverse-plain and restore tables.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks them all. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table) for table in _BEPO_TABLES]


# QGMLWY rows (Carpalx QGMLWY -- qgmlwyfub; / dstnriaeoh' /
# zxcvjkp,./, ZXCV shortcuts preserved) at the same physical
# key positions as QWERTY, for the same layout transform.
# Digits, "-", "=", "[", "]", "\\", "'", ",", ".", and "/"
# stay, but ";" moves onto the "p" key and "h" onto the ";"
# key, so a transformed URL
# ("iww;s://adkm-tbm.mxdp;om.cbp/;blwdo"), word-form email
# ("adkm tbm dw mxdp;om tbw cbp"), and MAC
# ("00:1d:2j:3c:4t:5m") all match no plain pattern. The two
# layouts permute the same character set, so each direction
# is the other's exact inverse on lowercase text -- including
# on hex tokens. Uppercase letters whose target is
# punctuation stay put ("P" while "p" moves to ";"), so a
# QGMLWY transform after base64 encoding is lossy and is not
# claimed.
_QGMLWY_ROWS = ("`1234567890-=", "qgmlwyfub;[]\\",
                "dstnriaeoh'", "zxcvjkp,./")


_QGMLWY_TABLES = (_layout_table(_QWERTY_ROWS, _QGMLWY_ROWS),
                  _layout_table(_QGMLWY_ROWS, _QWERTY_ROWS))


def _qgmlwy_variants(value: str) -> list:
    """The value mapped QWERTY->QGMLWY and QGMLWY->QWERTY.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _QGMLWY_TABLES]


# QFMLWY rows (Carpalx QFMLWY -- qfmlwyuobj /
# dstnriaeh;' / zvgcxpk,./) at the same physical key
# positions as QWERTY, for the same layout transform.
# Only letter keys move: digits and every punctuation
# key stay, so a transformed URL
# ("iwwjs://adpm-tbm.mvdkjhm.gbk/jblwdh"), word-form
# email ("adpm tbm dw mvdkjhm tbw gbk"), and MAC
# ("00:1d:2x:3g:4t:5m") match no plain pattern, while
# "@" email, SSN, and IPv4 forms stay plain-shaped and
# already match. The two layouts permute the same
# character set and letters map to letters in both
# cases, so each direction is the other's exact inverse
# on lowercase, hex, and base64 text -- a QFMLWY
# transform applied after base64 or hex encoding
# unfolds in either direction.
_QFMLWY_ROWS = ("`1234567890-=", "qfmlwyuobj[]\\",
                "dstnriaeh;'", "zvgcxpk,./")


_QFMLWY_TABLES = (_layout_table(_QWERTY_ROWS, _QFMLWY_ROWS),
                  _layout_table(_QFMLWY_ROWS, _QWERTY_ROWS))


def _qfmlwy_variants(value: str) -> list:
    """The value mapped QWERTY->QFMLWY and QFMLWY->QWERTY.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _QFMLWY_TABLES]


# QGMLWB rows (Carpalx QGMLWB -- qgmlwbyuv; /
# dstnriaeoh' / zxcfjkp,./, the Colemak-like full
# optimization: letter keys move and ";" moves onto
# the "p" key) at the same physical key positions as
# QWERTY, for the same layout transform. Digits, "-",
# "=", "[", "]", "\\", "'", ",", ".", and "/" stay, but
# ";" moves onto the "p" key and "h" onto the ";"
# key, so a transformed URL
# ("iww;s://adkm-tvm.mxdp;om.cvp/;vlwdo"), word-form
# email ("adkm tvm dw mxdp;om tvw cvp"), and MAC
# ("00:1d:2j:3c:4t:5m") all match no plain pattern. The
# two layouts permute the same character set, so each
# direction is the other's exact inverse on lowercase
# text -- including on hex tokens. Uppercase letters
# whose target is punctuation stay put ("P" while "p"
# moves to ";"), so a QGMLWB transform after base64
# encoding is lossy and is not claimed. QGMLWB shares
# its home row with QGMLWY, so a few QGMLWB forms
# already matched through that mapping; the rest did
# not.
_QGMLWB_ROWS = ("`1234567890-=", "qgmlwbyuv;[]\\",
                "dstnriaeoh'", "zxcfjkp,./")


_QGMLWB_TABLES = (_layout_table(_QWERTY_ROWS, _QGMLWB_ROWS),
                  _layout_table(_QGMLWB_ROWS, _QWERTY_ROWS))


def _qgmlwb_variants(value: str) -> list:
    """The value mapped QWERTY->QGMLWB and QGMLWB->QWERTY.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _QGMLWB_TABLES]


# MTGAP rows (Michael Dickens's MTGAP -- ypoujkdlcw /
# inea,mhtsr' / qz/.:bfgvx, punctuation optimized along
# with the letters: "," on the "g" key, "/" on "c", "."
# on "v", ":" on "b") at the same physical key positions
# as QWERTY, for the same layout transform. Digits, "-",
# "=", "[", "]", "\\", and "'" stay, but "." and "/"
# move, so a transformed URL
# ("mjjwn:xxhibo-ecovozifwsov/cfxhiboeco"), word-form
# email ("hibo eco ij ozifwso ecj /cf"), and reverse MAC
# ("00b1fb2nb3ob4ub5d") all match no plain pattern. The
# two layouts permute nearly the same character set
# (":" in, ";" out -- ";" is the shift of the MTGAP
# comma key), so each direction is the other's exact
# inverse on lowercase text -- including on hex tokens.
# Uppercase letters whose target is punctuation stay
# put ("G" while "g" moves to ","), so an MTGAP
# transform after base64 encoding is lossy and is not
# claimed. A plain ":" stays put going QWERTY->MTGAP
# while the inverse sends it to "b" -- a second
# inverse variant with ":" dropped restores the URL
# form. The QWERTY->MTGAP MAC form stays ambiguous
# even then (":" is both the unchanged separator and
# the image of "b"), so only the reverse MAC form is
# claimed; SSN digits and "-" stay put, so SSN forms
# are already plain.
_MTGAP_ROWS = ("`1234567890-=", "ypoujkdlcw[]\\",
               "inea,mhtsr'", "qz/.:bfgvx")

_MTGAP_INVERSE_TABLE = _layout_table(_MTGAP_ROWS, _QWERTY_ROWS)
_MTGAP_INVERSE_PLAIN_TABLE = dict(_MTGAP_INVERSE_TABLE)
_MTGAP_INVERSE_PLAIN_TABLE.pop(ord(":"), None)
_MTGAP_TABLES = (_layout_table(_QWERTY_ROWS, _MTGAP_ROWS),
                 _MTGAP_INVERSE_TABLE,
                 _MTGAP_INVERSE_PLAIN_TABLE)


def _mtgap_variants(value: str) -> list:
    """The value mapped QWERTY->MTGAP, MTGAP->QWERTY, and
    through the MTGAP inverse-plain table.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _MTGAP_TABLES]


# BEAKL rows (BEAKL 15, the best-known version of Xay
# Voong's Balanced Effortless Advanced Keyboard Layout --
# qhouxgcrfz / yiea.dstnb; / j/,k'wmlpv, vowels on the
# left, consonants on the right, punctuation on letter
# keys too: "." on "g", ";" on "'", "/" on "x", "," on
# "c", "'" on "b") at the same physical key positions as
# QWERTY, for the same layout transform. Digits, "-",
# "=", "[", "]", and "\\" stay, but "." and "/" move, so
# a transformed URL
# ("dxxzi:vvmh-,nrwr,po/ymznopfu.vkrirx"), word-form
# email ("sywo efx efo yx o/ymzno efx ,fm"), and MAC
# ("00:1y:2':3,:4e:5o") all match no plain pattern. The
# two layouts permute the same character set, so each
# direction is the other's exact inverse on lowercase
# text -- including on hex tokens. Uppercase letters
# whose target is punctuation stay put ("G" while "g"
# moves to "."), so a BEAKL transform after base64
# encoding is lossy and is not claimed. SSN digits and
# "-" stay put, so SSN forms are already plain.
_BEAKL_ROWS = ("`1234567890-=", "qhouxgcrfz[]\\",
               "yiea.dstnb;", "j/,k'wmlpv")

_BEAKL_TABLES = (_layout_table(_QWERTY_ROWS, _BEAKL_ROWS),
                 _layout_table(_BEAKL_ROWS, _QWERTY_ROWS))


def _beakl_variants(value: str) -> list:
    """The value mapped QWERTY->BEAKL and BEAKL->QWERTY.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _BEAKL_TABLES]


# Capewell rows (Michael Capewell's evolved Capewell
# layout, version 0.9.3 -- .ywdfjpluq / aersgbtnio /
# xzcv;kmh,' with "/" and "=" closing the top row, "-"
# closing the home row, and "[" / "]" on the number row;
# ZXCV kept near their QWERTY spots for shortcuts) at
# the same physical key positions as QWERTY, for the
# same layout transform. Digits and "\\" stay, but "."
# and "/" move, so a transformed URL
# ("bffqe:''takw[ruw,wzamqiw,udg'qaflwkf"), word-form
# email ("takw ruw af wzamqiw ruf udg"), and MAC
# ("00:1a:2;:3c:4r:5w") all match no plain pattern. The
# two layouts permute the same character set, so each
# direction is the other's exact inverse on lowercase
# text -- including on hex tokens. Uppercase letters
# whose target is punctuation stay put ("Q" while "q"
# moves to "."), so a Capewell transform after base64
# encoding is lossy and is not claimed. SSN digits stay
# put but "-" moves, so a transformed SSN lands with
# "[" or "'" separators and a mapping restores it.
_CAPEWELL_ROWS = ("`1234567890[]", ".ywdfjpluq/=\\",
                  "aersgbtnio-", "xzcv;kmh,'")

_CAPEWELL_TABLES = (_layout_table(_QWERTY_ROWS, _CAPEWELL_ROWS),
                    _layout_table(_CAPEWELL_ROWS, _QWERTY_ROWS))


def _capewell_variants(value: str) -> list:
    """The value mapped QWERTY->Capewell and Capewell->QWERTY.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _CAPEWELL_TABLES]


# Arensito rows (Håkon Hallingstad's Arensito, named for
# its home row -- ql,p;/fudk / arenbgsito' / zw.hjvcymx
# in the ANSI adaptation of the contoured-keyboard
# layout) at the same physical key positions as QWERTY,
# for the same layout transform. Digits, "-", "=", "[",
# "]", "\\", and "'" stay, but "." and "/" move, so a
# transformed URL
# ("g;;kr:xxsav,-ed,m,wackt,mdpbxsav,ed,"), word-form
# email ("sav, ed, a; ,wackt, ed; .dc"), and MAC
# ("00:1a:2j:3.:4e:5,") all match no plain pattern. The
# two layouts permute the same character set, so each
# direction is the other's exact inverse on lowercase
# text -- including on hex tokens. Uppercase letters
# whose target is punctuation stay put ("E" while "e"
# moves to ","), so an Arensito transform after base64
# encoding is lossy and is not claimed. SSN digits and
# "-" stay put, so SSN forms are already plain.
_ARENSITO_ROWS = ("`1234567890-=", "ql,p;/fudk[]\\",
                  "arenbgsito'", "zw.hjvcymx")

_ARENSITO_TABLES = (_layout_table(_QWERTY_ROWS, _ARENSITO_ROWS),
                    _layout_table(_ARENSITO_ROWS, _QWERTY_ROWS))


def _arensito_variants(value: str) -> list:
    """The value mapped QWERTY->Arensito and Arensito->QWERTY.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _ARENSITO_TABLES]


# Klausler rows (Peter M. Klausler's Evolved layout,
# also called K,UYP after its top row -- k,uypwlmfc /
# oaeidrnths / q.';zxvgbj, a 30-key evolved layout) at
# the same physical key positions as QWERTY, for the
# same layout transform. The 30 named keys leave "[",
# "]", and "\\" in their QWERTY spots and put "/" on
# the remaining home-row key, so the two layouts
# permute the same character set. Digits and "-"
# stay, but "." and "/" move, so a transformed URL
# ("rppca:jjnoxu-efubu.ovchub'fvj;mamp"), word-form
# email ("noxu efu op u.ovchu efp 'fv"), and MAC
# ("00:1o:2z:3':4e:5u") all match no plain pattern.
# Each direction is the other's exact inverse on
# lowercase text -- including on hex tokens. Uppercase
# letters whose target is punctuation stay put ("W"
# while "w" moves to ","), so a Klausler transform
# after base64 encoding is lossy and is not claimed.
# SSN digits and "-" stay put, so SSN forms are
# already plain.
_KLAUSLER_ROWS = ("`1234567890-=", "k,uypwlmfc[]\\",
                  "oaeidrnths/", "q.';zxvgbj")

_KLAUSLER_TABLES = (_layout_table(_QWERTY_ROWS, _KLAUSLER_ROWS),
                    _layout_table(_KLAUSLER_ROWS, _QWERTY_ROWS))


def _klausler_variants(value: str) -> list:
    """The value mapped QWERTY->Klausler and Klausler->QWERTY.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _KLAUSLER_TABLES]


# ISRT rows (named for its home row; ANSI no-angle-mod
# form yclmkzfu,' / isrtgpneao; / qvwdjbh/.x, with
# "[", "]", and "\\" left in their QWERTY spots) at the
# same physical key positions as QWERTY, for the same
# layout transform. Digits and "-" stay, but "." and
# "/" move, so a transformed URL
# ("pkk's:xxnibl-r,l.lvih'al.w,hxslwmlk"), word-form
# email ("nibl r,l ik lvih'al r,k w,h"), and MAC
# ("00:1i:2j:3w:4r:5l") all match no plain pattern.
# The two layouts permute the same character set, so
# each direction is the other's exact inverse on
# lowercase text -- including on hex tokens. Uppercase
# letters whose target is punctuation stay put ("O"
# while "o" moves to ","), so an ISRT transform after
# base64 encoding is lossy and is not claimed. SSN
# digits and "-" stay put, so SSN forms are already
# plain.
_ISRT_ROWS = ("`1234567890-=", "yclmkzfu,'[]\\",
              "isrtgpneao;", "qvwdjbh/.x")

_ISRT_TABLES = (_layout_table(_QWERTY_ROWS, _ISRT_ROWS),
                _layout_table(_ISRT_ROWS, _QWERTY_ROWS))


def _isrt_variants(value: str) -> list:
    """The value mapped QWERTY->ISRT and ISRT->QWERTY.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _ISRT_TABLES]


# Gallium rows (Gallium v2 / row-staggered form by
# GalileoBlues, rows bldcvjfou, / nrtsgyhaei/ /
# xqmwzkp';. with "[" / "]" / "\\" left in their
# QWERTY spots) at the same physical key positions as
# QWERTY, for the same layout transform. Digits and "-"
# stay, but "." and "/" move, so a transformed URL
# ("yvv,r:..hnkd-tud;dqnp,ed;mup.sueeulf,"), word-form
# email ("hnkd tud nv dqnp,ed tuv mup"), and MAC
# ("00:1n:2z:3m:4t:5d") all match no plain pattern.
# The two layouts permute the same character set, so
# each direction is the other's exact inverse on
# lowercase text -- including on hex tokens. Uppercase
# letters whose target is punctuation stay put ("P"
# while "p" moves to ","), so a Gallium transform after
# base64 encoding is lossy and is not claimed. SSN
# digits and "-" stay put, so SSN forms are already
# plain.
_GALLIUM_ROWS = ("`1234567890-=", "bldcvjfou,[]\\",
                 "nrtsgyhaei/", "xqmwzkp';.")

_GALLIUM_TABLES = (_layout_table(_QWERTY_ROWS, _GALLIUM_ROWS),
                   _layout_table(_GALLIUM_ROWS, _QWERTY_ROWS))


def _gallium_variants(value: str) -> list:
    """The value mapped QWERTY->Gallium and Gallium->QWERTY.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _GALLIUM_TABLES]


# Semimak JQ rows (Semimak by Semi, JQ variant rows
# flhvz'wuoy / srntkcdeai; / xjbmqpg,./ with "[" /
# "]" / "\\" left in their QWERTY spots) at the same
# physical key positions as QWERTY, for the same
# layout transform. Digits, "-", ".", and "/" stay,
# but the scheme and host letters move, so a
# transformed URL ("czzyr://docp-noh.hjsgyah.bog/"
# "yvotuah"), word-form email ("docp noh sz hjsgyah
# noz bog"), and MAC ("00:1s:2q:3b:4n:5h") all match
# no plain pattern. The two layouts permute the same
# character set ("'" and ";" swap rows), so each
# direction is the other's exact inverse on lowercase
# text -- including on hex tokens. Uppercase letters
# whose target is punctuation stay put ("Y" while
# "y" moves to "'"), so a Semimak JQ transform after
# base64 encoding is lossy and is not claimed. SSN
# digits and "-" stay put, so SSN forms are already
# plain.
_SEMIMAK_JQ_ROWS = ("`1234567890-=", "flhvz'wuoy[]\\",
                    "srntkcdeai;", "xjbmqpg,./")

_SEMIMAK_JQ_TABLES = (_layout_table(_QWERTY_ROWS,
                                    _SEMIMAK_JQ_ROWS),
                      _layout_table(_SEMIMAK_JQ_ROWS,
                                    _QWERTY_ROWS))


def _semimak_jq_variants(value: str) -> list:
    """The value mapped QWERTY->Semimak JQ and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _SEMIMAK_JQ_TABLES]


# Recurva rows (Recurva by GalileoBlues, 2023, the
# successor to Gallium; row-staggered form
# frdpvqjuoy / sntcb.heai/ / zxkgwml;', with the full
# stop on the home row and "[" / "]" / "\\" left in
# their QWERTY spots) at the same physical key
# positions as QWERTY, for the same layout transform.
# Digits and "-" stay, but "." and "/" move, so a
# transformed URL
# (".vvyn:,,ldlwdp-dxslyad'kol,ysvudmvn"), word-form
# email ("hsmd tov tod sv dxslyad tov kol"), and MAC
# ("00:1s:2w:3k:4t:5d") all match no plain pattern.
# The two layouts permute the same character set, so
# each direction is the other's exact inverse on
# lowercase text -- including on hex tokens. Uppercase
# letters whose target is punctuation stay put ("G"
# while "g" moves to "."), so a Recurva transform
# after base64 encoding is lossy and is not claimed.
# SSN digits and "-" stay put, so SSN forms are
# already plain.
_RECURVA_ROWS = ("`1234567890-=", "frdpvqjuoy[]\\",
                 "sntcb.heai/", "zxkgwml;',")

_RECURVA_TABLES = (_layout_table(_QWERTY_ROWS,
                                 _RECURVA_ROWS),
                   _layout_table(_RECURVA_ROWS,
                                 _QWERTY_ROWS))


def _recurva_variants(value: str) -> list:
    """The value mapped QWERTY->Recurva and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _RECURVA_TABLES]


# Soul rows (Soul, formerly Solemak, by kennetchaz of the
# Symmetric Typing Project; Colemak-like rows
# qwldpkmuy; / asrtgfneio' / zxcvjbh,./ with "[" / "]" /
# "\\" left in their QWERTY spots) at the same physical
# key positions as QWERTY, for the same layout transform.
# Digits and "-" stay, but ";" moves to the top row, so a
# transformed URL ("fpp;s://lxah;il.cyh/;apulbp"),
# word-form email ("nabl ryp ryl ap lxah;il ryp cyh"),
# and MAC ("00:1a:2j:3c:4r:5l") all match no plain
# pattern. The two layouts permute the same character
# set, so each direction is the other's exact inverse on
# lowercase text -- including on hex tokens. Uppercase
# letters whose target is punctuation stay put ("P"
# while "p" moves to ";"), so a Soul transform after
# base64 encoding is lossy and is not claimed. SSN
# digits and "-" stay put, so SSN forms are already
# plain.
_SOUL_ROWS = ("`1234567890-=", "qwldpkmuy;[]\\",
              "asrtgfneio'", "zxcvjbh,./")

_SOUL_TABLES = (_layout_table(_QWERTY_ROWS, _SOUL_ROWS),
                _layout_table(_SOUL_ROWS, _QWERTY_ROWS))


def _soul_variants(value: str) -> list:
    """The value mapped QWERTY->Soul and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _SOUL_TABLES]


# Semimak original rows (Semimak by Semi, released
# 2021-07-01; rows flhvzqwuoy / srntkcdeai; /
# x'bmjpg,./ with "[" / "]" / "\\" left in their
# QWERTY spots) at the same physical key positions as
# QWERTY, for the same layout transform. It differs
# from Semimak JQ only by the 3-key cycle the JQ mod
# later made (' / j / q), so most transformed forms
# were already caught through the JQ mapping, but the
# forward MAC ("00:1s:2j:3b:4n:5h") matched nothing.
# Digits, "-", ".", and "/" stay, but the scheme and
# host letters move, so a transformed URL
# ("czzyr://dsph-noh.h'sgyah.ovk/yszuhpz") and
# word-form email ("dsph noh sz h'sgyah noz ovk")
# match no plain pattern. The two layouts permute the
# same character set, so each direction is the other's
# exact inverse on lowercase text -- including on hex
# tokens. Uppercase letters whose target is
# punctuation stay put ("X" while "x" moves to "'"),
# so a Semimak transform after base64 encoding is
# lossy and is not claimed. SSN digits and "-" stay
# put, so SSN forms are already plain.
_SEMIMAK_ROWS = ("`1234567890-=", "flhvzqwuoy[]\\",
                 "srntkcdeai;", "x'bmjpg,./")

_SEMIMAK_TABLES = (_layout_table(_QWERTY_ROWS,
                                 _SEMIMAK_ROWS),
                   _layout_table(_SEMIMAK_ROWS,
                                 _QWERTY_ROWS))


def _semimak_variants(value: str) -> list:
    """The value mapped QWERTY->Semimak and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _SEMIMAK_TABLES]


# Minimak rows (Ted Lilley's Minimak, 2012; a staged
# family moving only 4, 8, or 12 keys from QWERTY --
# 4-key rows qwdrkyuiop / astfghjel;' / zxcvbnm,./,
# 8-key rows qwdrkyuilp / astfghneo;' / zxcvbjm,./,
# 12-key rows qwdfkyuil; / astrghneop' / zxcvbjm,./,
# with "[" / "]" / "\\" left in their QWERTY spots) at
# the same physical key positions as QWERTY, for the
# same layout transform. Digits and "-" stay, but the
# scheme and host letters move, so a transformed URL
# ("hkkps://my-coijic.dxampod.lrg/visik", 8-key) and
# word-form email ("najd tlk tld ak dxampod tlk clm")
# match no plain pattern. Each variant permutes the
# same character set, so each direction is the other's
# exact inverse on lowercase text -- including on hex
# tokens. The 4- and 8-key variants move only letters,
# so uppercase maps to uppercase and a transform after
# base64 encoding is reversible in either direction;
# the 12-key variant moves ";" onto the "p" key, so
# uppercase "P" stays put while "p" moves to ";" and a
# 12-key transform after base64 encoding is lossy and
# is not claimed. SSN digits and "-" stay put, so SSN
# forms are already plain.
_MINIMAK_ROWS = (("`1234567890-=", "qwdrkyuiop[]\\",
                  "astfghjel;'", "zxcvbnm,./"),
                 ("`1234567890-=", "qwdrkyuilp[]\\",
                  "astfghneo;'", "zxcvbjm,./"),
                 ("`1234567890-=", "qwdfkyuil;[]\\",
                  "astrghneop'", "zxcvbjm,./"))

_MINIMAK_TABLES = tuple(
    table for rows in _MINIMAK_ROWS
    for table in (_layout_table(_QWERTY_ROWS, rows),
                  _layout_table(rows, _QWERTY_ROWS)))


def _minimak_variants(value: str) -> list:
    """The value mapped QWERTY->Minimak and back, for
    each of the 4-, 8-, and 12-key variants.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks them all. Ordinary prose does not
    manufacture hits: the mapped text still has to
    match an identifier pattern to count. Scan-only:
    mapped text is never reported.
    """
    return [value.translate(table)
            for table in _MINIMAK_TABLES]


# Asset rows (David Piepgrass's Asset, 2006, named for
# its ASET left home row; rows qwjfgypul; /
# asetdhnior' / zxcvbkm,./ with "[" / "]" / "\\"
# left in their QWERTY spots) at the same physical key
# positions as QWERTY, for the same layout transform.
# Digits and "-" stay, but the scheme and host letters
# move, so a transformed URL
# ("hgg;s://my-coukuc.jxam;oj.lfd/vusug") and word-form
# email ("nakj elg elj ag jxam;oj elg clm") match no
# plain pattern. The two layouts permute the same
# character set, so each direction is the other's
# exact inverse on lowercase text -- including on hex
# tokens. Uppercase "P" stays put while "p" moves to
# ";", so an Asset transform after base64 encoding is
# lossy and is not claimed. SSN digits and "-" stay
# put, so SSN forms are already plain.
_ASSET_ROWS = ("`1234567890-=", "qwjfgypul;[]\\",
               "asetdhnior'", "zxcvbkm,./")

_ASSET_TABLES = (_layout_table(_QWERTY_ROWS,
                               _ASSET_ROWS),
                 _layout_table(_ASSET_ROWS,
                               _QWERTY_ROWS))


def _asset_variants(value: str) -> list:
    """The value mapped QWERTY->Asset and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _ASSET_TABLES]


# Niro rows (Niro, from kennetchaz's Symmetric Typing
# Project, inspired by Asset and Colemak; rows
# qwudpjfyl; / asetghniro' / zxcvbkm,./ with "[" / "]" /
# "\\" left in their QWERTY spots) at the same physical
# key positions as QWERTY, for the same layout transform.
# Digits and "-" stay, but the scheme and host letters
# move, so a transformed URL
# ("hpp;s://mj-crykyc.uxam;ru.ldg/vysyp") and word-form
# email ("naku elp elu ap uxam;ru elp clm") match no
# plain pattern. The two layouts permute the same
# character set, so each direction is the other's exact
# inverse on lowercase text -- including on hex tokens.
# Uppercase "P" stays put while "p" moves to ";", so a
# Niro transform after base64 encoding is lossy and is
# not claimed. SSN digits and "-" stay put, so SSN forms
# are already plain.
_NIRO_ROWS = ("`1234567890-=", "qwudpjfyl;[]\\",
              "asetghniro'", "zxcvbkm,./")

_NIRO_TABLES = (_layout_table(_QWERTY_ROWS,
                              _NIRO_ROWS),
                _layout_table(_NIRO_ROWS,
                              _QWERTY_ROWS))


def _niro_variants(value: str) -> list:
    """The value mapped QWERTY->Niro and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _NIRO_TABLES]


# RSTHD rows (Simon Zeng's RSTHD, 2016, computer-optimised
# for split keyboards with E on a thumb key; the author's
# ANSI version for standard keyboards returns E to the home
# row: rows jcyfkzlou;-=\ / rsthdmneia' / qvgpbxw,./ with
# "[" / "]" on the number row where QWERTY has "-" / "=")
# at the same physical key positions as QWERTY, for the
# same layout transform. Digits stay, but "-" moves to "["
# and the scheme and host letters move, so a transformed
# URL ("mkk;s://wz[gioxog.yvrw;iy.ufd/posok") and word-form
# email ("nrxy tuk tuy rk yvrw;iy tuk guw") match no plain
# pattern. The two layouts permute the same character set
# and letters map to letters, so each direction is the
# other's exact inverse -- including on hex tokens. SSN
# digits stay put but "-" moves to "[", so a transformed
# SSN ("123[45[6789") is not plain either.
_RSTHD_ROWS = ("`1234567890[]", "jcyfkzlou;-=\\",
               "rsthdmneia'", "qvgpbxw,./")

_RSTHD_TABLES = (_layout_table(_QWERTY_ROWS,
                               _RSTHD_ROWS),
                 _layout_table(_RSTHD_ROWS,
                               _QWERTY_ROWS))


def _rsthd_variants(value: str) -> list:
    """The value mapped QWERTY->RSTHD and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _RSTHD_TABLES]


# AdNW rows (AdNW, "Aus der Neo-Welt", the German/English
# optimised successor to NordTast; rows for normal
# keyboards kuq.jvgclf / hieaodtrns / xy-,/bpwmz, with
# "[" / "]" / "\\" / "'" and the number row left in their
# QWERTY spots) at the same physical key positions as
# QWERTY, for the same layout transform. Digits and "-"
# stay, but the scheme and host letters move, so a
# transformed URL ("djjfi:zzpv--ncbc-mqyhpfnqml.oz,cicj")
# and word-form email ("thbq elj elq hj qyhpfnq elj -lp")
# match no plain pattern. Each direction is the other's
# exact inverse on lowercase text -- including on hex
# tokens. Uppercase letters whose target is punctuation
# stay put ("R" while "r" moves to "."), so an AdNW
# transform after base64 encoding is lossy and is not
# claimed. SSN digits and "-" stay put, so SSN forms are
# already plain. (Malt/Maltron was checked first this
# run and skipped: its E sits on a thumb key with no
# standard-keyboard form, so mapping it onto QWERTY rows
# would mean inventing positions.)
_ADNW_ROWS = ("`1234567890-=", "kuq.jvgclf[]\\",
              "hieaodtrns'", "xy-,/bpwmz")

_ADNW_TABLES = (_layout_table(_QWERTY_ROWS,
                              _ADNW_ROWS),
                _layout_table(_ADNW_ROWS,
                              _QWERTY_ROWS))


def _adnw_variants(value: str) -> list:
    """The value mapped QWERTY->AdNW and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _ADNW_TABLES]


# Qwpr rows (Jameson Quinn's Qwpr, 2013, named for its
# first four keys; only 11 letter keys move from QWERTY
# and only p and e switch fingers; rows qwprfyukl;[]\ /
# asdtghnioe' / zxcvbjm,./ with the number row left in
# its QWERTY spots, read from the author's layout
# diagram) at the same physical key positions as QWERTY,
# for the same layout transform. Digits and "-" stay,
# but the scheme and host letters move, so a transformed
# URL ("hff;s://my-cokjkc.pxam;op.lrg/vkskf") and
# word-form email ("najp dlf dlp af pxam;op dlf clm")
# match no plain pattern. Each direction is the other's
# exact inverse on lowercase text -- including on hex
# tokens. Uppercase "P" stays put while "p" moves to
# ";", so a Qwpr transform after base64 encoding is
# lossy and is not claimed. SSN digits and "-" stay
# put, so SSN forms are already plain.
_QWPR_ROWS = ("`1234567890-=", "qwprfyukl;[]\\",
              "asdtghnioe'", "zxcvbjm,./")

_QWPR_TABLES = (_layout_table(_QWERTY_ROWS,
                              _QWPR_ROWS),
                _layout_table(_QWPR_ROWS,
                              _QWERTY_ROWS))


def _qwpr_variants(value: str) -> list:
    """The value mapped QWERTY->Qwpr and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _QWPR_TABLES]


# Whorf rows (Whorf, 2021, by whorf / NotGate; rows
# flhdmvwou,/ / srntkgyaei- / xjbzqpc';. read from the
# layout registries that carry it, with "]" and "\\" left
# in their QWERTY spots) at the same physical key
# positions as QWERTY, for the same layout transform.
# Digits stay, but the scheme and host letters move, so
# a transformed URL ("gmm,r:..cv-beopob;hjsc,eh;udk.zorom")
# and word-form email ("ysph num nuh sm hjsc,eh num buc")
# match no plain pattern. "-" sits both on the number
# row and at the home-row end, so it is ambiguous in
# the inverse mapping (which reads it as "'") and SSN
# forms are not claimed beyond the plain forward form,
# where digits and "-" stay put. Uppercase letters
# whose target is punctuation stay put ("P" while "p"
# moves to ","), so a Whorf transform after base64
# encoding is lossy and is not claimed.
_WHORF_ROWS = ("`1234567890-=", "flhdmvwou,/]\\",
               "srntkgyaei-", "xjbzqpc';.")

_WHORF_TABLES = (_layout_table(_QWERTY_ROWS,
                               _WHORF_ROWS),
                 _layout_table(_WHORF_ROWS,
                               _QWERTY_ROWS))


def _whorf_variants(value: str) -> list:
    """The value mapped QWERTY->Whorf and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _WHORF_TABLES]


# Boo rows (Boo, developed spring-summer 2021 by
# Discord user Boo; 30-key rows ,.ucvqfdly / aoesgbntri /
# ;x'wzphmkj read from the layout registries that carry
# it, with the author's punctuation: "?" on the "["
# key ("/" shifted), "=" on "]", "-" next to Enter on
# the "'" key, "[" / "]" on the number-row "-" / "="
# keys, and "\\" left in its QWERTY spot) at the same
# physical key positions as QWERTY, for the same layout
# transform. Digits stay, but the scheme and host
# letters move, so a transformed URL
# ("bvvyo:jjhq['rdpd'kuxahyruk'lhjwdodv") and word-form
# email ("napu elv elu av uxahyru elv 'lh") match no
# plain pattern. The two layouts permute nearly the
# same character set ("?" in, "/" out -- "/" is the
# shift of the Boo "?" key), so each direction is the
# other's exact inverse on lowercase text -- including
# on hex tokens. A plain "/" stays put going
# Boo->QWERTY while the forward mapping sends it to
# "j", so a second forward variant with "/" dropped
# restores the reverse URL form. Uppercase letters
# whose target is punctuation stay put ("Q" while "q"
# moves to ","), so a Boo transform after base64
# encoding is lossy and is not claimed. SSN separators
# move ("123[45[6789", "123'45'6789") but already match
# the plain separator pattern, so they are regression
# cases only.
_BOO_ROWS = ("`1234567890[]", ",.ucvqfdly?=\\",
             "aoesgbntri-", ";x'wzphmkj")

_BOO_FORWARD_TABLE = _layout_table(_QWERTY_ROWS, _BOO_ROWS)
_BOO_FORWARD_PLAIN_TABLE = dict(_BOO_FORWARD_TABLE)
_BOO_FORWARD_PLAIN_TABLE.pop(ord("/"), None)
_BOO_TABLES = (_BOO_FORWARD_TABLE,
               _layout_table(_BOO_ROWS, _QWERTY_ROWS),
               _BOO_FORWARD_PLAIN_TABLE)


def _boo_variants(value: str) -> list:
    """The value mapped QWERTY->Boo, Boo->QWERTY, and
    through the Boo forward-plain table.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks them all. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table) for table in _BOO_TABLES]


# Hands Down Neu rows (Alan Reiser's Hands Down family,
# Neu released early summer 2021, the version for
# standard keyboards; rows wfmpv/.q"'z() / rsntg,aeihj /
# xcldb-uoyk with "=" / "\" on the number-row "-" / "="
# keys, punctuation in the right hand's centre column
# and Z and J at the right edge) at the same physical
# key positions as QWERTY, for the same layout
# transform. Digits stay, but the scheme and host
# letters move, so a transformed URL
# (",vv\'s:kkar-m=n"mymcru\'imyl"uk\'p"tqim") and
# word-form email ("ar-m n"v n"m rv mcru\'im n"v l"u")
# match no plain pattern. Uppercase letters whose
# target is punctuation stay put ("Y" while "y" moves
# to "/"), so a Hands Down Neu transform after base64
# encoding is lossy and is not claimed.
_HANDS_DOWN_NEU_ROWS = ("`1234567890=\\", "wfmpv/.q\"'z()",
                        "rsntg,aeihj", "xcldb-uoyk")

_HANDS_DOWN_NEU_TABLES = (_layout_table(_QWERTY_ROWS,
                                        _HANDS_DOWN_NEU_ROWS),
                          _layout_table(_HANDS_DOWN_NEU_ROWS,
                                        _QWERTY_ROWS))


def _hands_down_neu_variants(value: str) -> list:
    """The value mapped QWERTY->Hands Down Neu and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _HANDS_DOWN_NEU_TABLES]


# Nerps rows (Nerps, in the AKL layout registries under
# Smudge; rows xldpvzkou; / nrtsgyheia/ / qjmcwbf',.
# with the number row and "[]\\" left in their QWERTY
# spots) at the same physical key positions as QWERTY,
# for the same layout transform. Digits stay, but the
# scheme and host letters move, so a transformed URL
# ("yvv;r:..fz-miobom,djnf;id,upg.corov") and word-form
# email ("hnbd tuv tud nv djnf;id tuv muf") match no
# plain pattern. The two layouts permute the same
# character set, so each direction is the other's exact
# inverse on lowercase text -- including on hex tokens.
# Uppercase letters whose target is punctuation stay
# put ("P" while "p" moves to ";"), so a Nerps
# transform after base64 encoding is lossy and is not
# claimed. SSN digits and "-" stay put, so SSN forms
# are already plain.
_NERPS_ROWS = ("`1234567890-=", "xldpvzkou;[]\\",
               "nrtsgyheia/", "qjmcwbf',.")

_NERPS_TABLES = (_layout_table(_QWERTY_ROWS,
                               _NERPS_ROWS),
                 _layout_table(_NERPS_ROWS,
                               _QWERTY_ROWS))


def _nerps_variants(value: str) -> list:
    """The value mapped QWERTY->Nerps and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _NERPS_TABLES]


# Nerts rows (Nerts, in the AKL layout registries under
# Smudge, Nerps' sibling; rows pldvxzkou; / nrtsgyheia/
# / qjmcwbf',. -- the same home and bottom rows as
# Nerps, with p/v/x rotated on the top row -- with the
# number row and "[]\\" left in their QWERTY spots) at
# the same physical key positions as QWERTY, for the
# same layout transform. Digits stay, but the scheme
# and host letters move, so a transformed URL
# ("yxx;r:..djnf;id,muf.;nxodbx") and word-form email
# ("hnbd tux tud nx djnf;id tux muf") match no plain
# pattern. The two layouts permute the same character
# set, so each direction is the other's exact inverse
# on lowercase text -- including on hex tokens.
# Uppercase letters whose target is punctuation stay
# put ("P" while "p" moves to ";"), so a Nerts
# transform after base64 encoding is lossy and is not
# claimed. SSN digits and "-" stay put, so SSN forms
# are already plain.
_NERTS_ROWS = ("`1234567890-=", "pldvxzkou;[]\\",
               "nrtsgyheia/", "qjmcwbf',.")

_NERTS_TABLES = (_layout_table(_QWERTY_ROWS,
                               _NERTS_ROWS),
                 _layout_table(_NERTS_ROWS,
                               _QWERTY_ROWS))


def _nerts_variants(value: str) -> list:
    """The value mapped QWERTY->Nerts and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _NERTS_TABLES]

# Megamak rows (Megamak, in the AKL layout registries
# under Smudge, after Nerps/Nerts; rows xlywkzfou; /
# crstgbneia' / jvdmqph/,. -- with the number row and
# "[]\\" left in their QWERTY spots) at the same
# physical key positions as QWERTY, for the same
# layout transform. Digits stay, but the scheme and
# host letters move, so a transformed URL
# ("bkk;r:..yvch;iy,duh.dupkcdk") and word-form email
# ("nubp suk suy ck yvch;iy suk duh") match no plain
# pattern. The two layouts permute the same character
# set, so each direction is the other's exact inverse
# on lowercase text -- including on hex tokens.
# Uppercase letters whose target is punctuation stay
# put ("P" while "p" moves to ";"), so a Megamak
# transform after base64 encoding is lossy and is not
# claimed. SSN digits and "-" stay put, so SSN forms
# are already plain.
_MEGAMAK_ROWS = ("`1234567890-=", "xlywkzfou;[]\\",
                 "crstgbneia'", "jvdmqph/,.")

_MEGAMAK_TABLES = (_layout_table(_QWERTY_ROWS,
                                 _MEGAMAK_ROWS),
                   _layout_table(_MEGAMAK_ROWS,
                                 _QWERTY_ROWS))


def _megamak_variants(value: str) -> list:
    """The value mapped QWERTY->Megamak and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _MEGAMAK_TABLES]

# Sertain rows (Sertain, in the AKL layout registries
# under Smudge, after Megamak; rows xldkvzwou; /
# srtnfgyeia/ / qjmhbpc',. -- with the number row and
# "[]\\" left in their QWERTY spots) at the same
# physical key positions as QWERTY, for the same
# layout transform. Digits stay, but the scheme and
# host letters move, so a transformed URL
# ("gvv;r:..djsc;id,muc.;ukvsi") and word-form email
# ("yugp tuv rcovg sv djsc;id tuv muc") match no plain
# pattern. The two layouts permute the same character
# set, so each direction is the other's exact inverse
# on lowercase text -- including on hex tokens.
# Uppercase letters whose target is punctuation stay
# put ("P" while "p" moves to ";"), so a Sertain
# transform after base64 encoding is lossy and is not
# claimed. SSN digits and "-" stay put, so SSN forms
# are already plain.
_SERTAIN_ROWS = ("`1234567890-=", "xldkvzwou;[]\\",
                 "srtnfgyeia/", "qjmhbpc',.")

_SERTAIN_TABLES = (_layout_table(_QWERTY_ROWS,
                                 _SERTAIN_ROWS),
                   _layout_table(_SERTAIN_ROWS,
                                 _QWERTY_ROWS))


def _sertain_variants(value: str) -> list:
    """The value mapped QWERTY->Sertain and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _SERTAIN_TABLES]

# Aest rows (Aest, in the AKL layout registries under
# Smudge, after Sertain; rows .,;irhwgpq /
# 'ayesntmvj/ / xoubldcfkz -- with the number row and
# "[]\\" left in their QWERTY spots) at the same
# physical key positions as QWERTY, for the same
# layout transform. Digits stay, but the scheme and
# host letters move, so a transformed URL
# ("nrrqa:zz;o'cqv;kupczq'rg;dr") and word-form email
# ("tpnd ypr acgrn 'r ;o'cqv; ypr upc") match no plain
# pattern. The two layouts permute the same character
# set, so each direction is the other's exact inverse
# on lowercase text -- including on hex tokens.
# Uppercase letters whose target is punctuation stay
# put ("Q" while "q" moves to "."), so an Aest
# transform after base64 encoding is lossy and is not
# claimed. SSN digits and "-" stay put, so SSN forms
# are already plain.
_AEST_ROWS = ("`1234567890-=", ".,;irhwgpq[]\\",
              "'ayesntmvj/", "xoubldcfkz")

_AEST_TABLES = (_layout_table(_QWERTY_ROWS,
                              _AEST_ROWS),
                _layout_table(_AEST_ROWS,
                              _QWERTY_ROWS))


def _aest_variants(value: str) -> list:
    """The value mapped QWERTY->Aest and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _AEST_TABLES]

# Calemog rows (Calemog, in the AKL layout registries
# under Smudge, after Aest; rows xlcwkzfuy; /
# orstmbneia/ / qjvdgph',. -- with the number row and
# "[]\\" left in their QWERTY spots) at the same
# physical key positions as QWERTY, for the same
# layout transform. Digits stay, but the scheme and
# host letters move, so a transformed URL
# ("bkk;r:..cjoh;ic,vyh.duruk") and word-form email
# ("nopc syk syc ok cjoh;ic syk vyh") match no plain
# pattern. The two layouts permute the same character
# set, so each direction is the other's exact inverse
# on lowercase text -- including on hex tokens.
# Uppercase letters whose target is punctuation stay
# put ("P" while "p" moves to ";"), so a Calemog
# transform after base64 encoding is lossy and is not
# claimed. SSN digits and "-" stay put, so SSN forms
# are already plain.
_CALEMOG_ROWS = ("`1234567890-=", "xlcwkzfuy;[]\\",
                 "orstmbneia/", "qjvdgph',.")

_CALEMOG_TABLES = (_layout_table(_QWERTY_ROWS,
                                 _CALEMOG_ROWS),
                   _layout_table(_CALEMOG_ROWS,
                                 _QWERTY_ROWS))


def _calemog_variants(value: str) -> list:
    """The value mapped QWERTY->Calemog and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _CALEMOG_TABLES]

# Crest rows (Crest, in the AKL layout registries
# under Oxey, after Sturdy; rows wlfdkzjuoy /
# crstgpneai / 'xvmqbh,.; -- with the number row,
# "[]\\\\", and "/" left in their QWERTY spots) at the
# same physical key positions as QWERTY, for the same
# layout transform. Digits stay, but the scheme and
# host letters move, so a transformed URL
# ("pkkyr:;;fxchyaf.voh;yodkca") and word-form email
# ("ncbf sok sof ck fxchyaf sok voh") match no plain
# pattern. The two layouts permute the same character
# set, so each direction is the other's exact inverse
# on lowercase text -- including on hex tokens.
# Uppercase letters whose target is punctuation stay
# put ("Z" while "z" moves to "'"), so a Crest
# transform after base64 encoding is lossy and is not
# claimed. SSN digits and "-" stay put, so SSN forms
# are already plain.
_CREST_ROWS = ("`1234567890-=", "wlfdkzjuoy[]\\",
               "crstgpneai/", "'xvmqbh,.;")

_CREST_TABLES = (_layout_table(_QWERTY_ROWS,
                               _CREST_ROWS),
                 _layout_table(_CREST_ROWS,
                               _QWERTY_ROWS))


def _crest_variants(value: str) -> list:
    """The value mapped QWERTY->Crest and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _CREST_TABLES]

# Dvarf rows (Dvarf, in the AKL layout registries
# under Oxey, after Crest; rows 'uowpqvdrf /
# aieyglhtns / ,.;cjkmbxz -- with the number row,
# "[]\\", and "/" left in their QWERTY spots) at the
# same physical key positions as QWERTY, for the same
# layout transform. Digits stay, but the scheme and
# host letters move, so a transformed URL
# ("lppfi:zzo.amfnox;rmzfrwpan") and word-form email
# ("hako erp ero ap o.amfno erp ;rm") match no plain
# pattern. The two layouts permute the same character
# set, so each direction is the other's exact inverse
# on lowercase text -- including on hex tokens.
# Uppercase letters whose target is punctuation stay
# put ("Q" while "q" moves to "'"), so a Dvarf
# transform after base64 encoding is lossy and is not
# claimed. SSN digits and "-" stay put, so SSN forms
# are already plain.
_DVARF_ROWS = ("`1234567890-=", "'uowpqvdrf[]\\",
               "aieyglhtns/", ",.;cjkmbxz")

_DVARF_TABLES = (_layout_table(_QWERTY_ROWS,
                               _DVARF_ROWS),
                 _layout_table(_DVARF_ROWS,
                               _QWERTY_ROWS))


def _dvarf_variants(value: str) -> list:
    """The value mapped QWERTY->Dvarf and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _DVARF_TABLES]

# Hands right rows (Hands right, in the AKL layout
# registries under Oxey, after Dvarf; rows vlcdkz'uoy /
# nrstgpheai / qxwmjbf,.; -- with the number row,
# "[]\\", and "/" left in their QWERTY spots) at the
# same physical key positions as QWERTY, for the same
# layout transform. Digits stay, but the scheme and
# host letters move, so a transformed URL
# ("pkkyr:;;cxnfyac.wof;wobknwk") and word-form email
# ("hnbc sok soc nk cxnfyac sok wof") match no plain
# pattern. The two layouts permute the same character
# set, so each direction is the other's exact inverse
# on lowercase text -- including on hex tokens.
# Uppercase letters whose target is punctuation stay
# put ("U" while "u" moves to "'"), so a Hands right
# transform after base64 encoding is lossy and is not
# claimed. SSN digits and "-" stay put, so SSN forms
# are already plain.
_HANDS_RIGHT_ROWS = ("`1234567890-=", "vlcdkz'uoy[]\\",
                     "nrstgpheai/", "qxwmjbf,.;")

_HANDS_RIGHT_TABLES = (_layout_table(_QWERTY_ROWS,
                                     _HANDS_RIGHT_ROWS),
                       _layout_table(_HANDS_RIGHT_ROWS,
                                     _QWERTY_ROWS))


def _hands_right_variants(value: str) -> list:
    """The value mapped QWERTY->Hands right and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _HANDS_RIGHT_TABLES]

# Hands up rows (Hands up, in the AKL layout
# registries under Oxey, after Hands right; rows
# fyou,kwclp / hiea.dtsrn / bj'z;vmgxq -- with the
# number row, "[]\\", and "/" left in their QWERTY
# spots) at the same physical key positions as
# QWERTY, for the same layout transform. Digits stay,
# but the scheme and host letters move, so a
# transformed URL ("d,,pi:qqojhmprox'lmqph,dyhk") and
# word-form email ("thvo el, elo h, ojhmpro el, 'lm")
# match no plain pattern. The two layouts permute the
# same character set, so each direction is the other's
# exact inverse on lowercase text -- including on hex
# tokens. Uppercase letters whose target is
# punctuation stay put ("T" while "t" moves to ","),
# so a Hands up transform after base64 encoding is
# lossy and is not claimed. SSN digits and "-" stay
# put, so SSN forms are already plain.
_HANDS_UP_ROWS = ("`1234567890-=", "fyou,kwclp[]\\",
                  "hiea.dtsrn/", "bj'z;vmgxq")

_HANDS_UP_TABLES = (_layout_table(_QWERTY_ROWS,
                                  _HANDS_UP_ROWS),
                    _layout_table(_HANDS_UP_ROWS,
                                  _QWERTY_ROWS))


def _hands_up_variants(value: str) -> list:
    """The value mapped QWERTY->Hands up and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _HANDS_UP_TABLES]

# Sunntig rows (Sunntig, in the AKL layout registries
# under Oxey, after Hands up, made for Swiss German;
# rows zmlbp',ouü / hsntg.reia / kfwdvjcäyö -- with
# the number row, "[]\\", and "/" left in their QWERTY
# spots) at the same physical key positions as QWERTY,
# for the same layout transform. Digits stay, but the
# scheme and host letters move and "ü"/"ä"/"ö" enter
# the alphabet while "q"/"x"/";" have no Sunntig key,
# so a transformed URL (".ppüs:öörhjl-nulylfhcüilywucöühp.")
# and word-form email ("rhjl nup nul hp lfhcüil nup wuc")
# match no plain pattern. The QWERTY->Sunntig mapping
# is injective on the QWERTY rows, so that direction
# restores exactly -- including on hex tokens. The
# reverse direction is lossy where the plain text
# contains "q", "x", or ";" (each stays put while
# "z", "f", or "a" lands on it), so a Sunntig->QWERTY
# form containing those is not claimed; URL, word-form
# email, and MAC forms without them still restore, as
# does a transform after hex encoding in either
# direction. Uppercase letters whose target is
# punctuation stay put ("Y" while "y" moves to "'"),
# so a Sunntig transform after base64 encoding is
# lossy and is not claimed. SSN digits and "-" stay
# put, so SSN forms are already plain.
_SUNNTIG_ROWS = ("`1234567890-=", "zmlbp',ouü[]\\",
                 "hsntg.reia/", "kfwdvjcäyö")

_SUNNTIG_TABLES = (_layout_table(_QWERTY_ROWS,
                                 _SUNNTIG_ROWS),
                   _layout_table(_SUNNTIG_ROWS,
                                 _QWERTY_ROWS))


def _sunntig_variants(value: str) -> list:
    """The value mapped QWERTY->Sunntig and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _SUNNTIG_TABLES]

# CTGAP rows (CTGAP, in the AKL layout registries
# under Colby, after Sunntig; rows qplcjxfou/ /
# rntsgyheia / zbmwvkd',. -- with the number row and
# "[]\\" left in their QWERTY spots and ";" on the
# apostrophe key, the one punctuation mark the 30-key
# rows displace) at the same physical key positions
# as QWERTY, for the same layout transform. Digits
# stay, but the scheme and host letters move, so a
# transformed URL ("yjj/n:..hrkl-tul,lbrd/il,mud./rjy")
# and word-form email ("hrkl tuj tul rj lbrd/il tuj
# mud") match no plain pattern. The two layouts
# permute the same character set, so each direction
# is the other's exact inverse on lowercase text --
# including on hex tokens. Uppercase letters whose
# target is punctuation stay put ("P" while "p" moves
# to "/"), so a CTGAP transform after base64 encoding
# is lossy and is not claimed. SSN digits and "-"
# stay put, so SSN forms are already plain.
_CTGAP_ROWS = ("`1234567890-=", "qplcjxfou/[]\\",
               "rntsgyheia;", "zbmwvkd',.")

_CTGAP_TABLES = (_layout_table(_QWERTY_ROWS,
                               _CTGAP_ROWS),
                 _layout_table(_CTGAP_ROWS,
                               _QWERTY_ROWS))


def _ctgap_variants(value: str) -> list:
    """The value mapped QWERTY->CTGAP and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to match
    an identifier pattern to count. Scan-only: mapped
    text is never reported.
    """
    return [value.translate(table)
            for table in _CTGAP_TABLES]

# Siuol rows (Siuol, in the AKL layout registries
# under Boo, after Boo itself; rows xclgkqjuoy /
# rsthdbneai / 'wvmzpf.,; -- with the number row and
# "[]\\" left in their QWERTY spots and "/" on the
# apostrophe key, the one punctuation mark the 30-key
# rows displace) at the same physical key positions
# as QWERTY, for the same layout transform. Digits
# stay, but the scheme and host letters move, so a
# transformed URL ("bkkys:;;nrpl-tol,lwrfyal,vof;musuk")
# and word-form email ("nrpl tol rk lwrfyal tok vof")
# match no plain pattern. The two layouts permute the
# same character set, so each direction is the other's
# exact inverse on lowercase text -- including on hex
# tokens. Uppercase letters whose target is punctuation
# stay put ("Z" while "z" moves to "'"), so a Siuol
# transform after base64 encoding is lossy and is not
# claimed. SSN digits and "-" stay put, so SSN forms
# are already plain.
_SIUOL_ROWS = ("`1234567890-=", "xclgkqjuoy[]\\",
               "rsthdbneai/", "'wvmzpf.,;")

_SIUOL_TABLES = (_layout_table(_QWERTY_ROWS,
                               _SIUOL_ROWS),
                 _layout_table(_SIUOL_ROWS,
                               _QWERTY_ROWS))


def _siuol_variants(value: str) -> list:
    """The value mapped QWERTY->Siuol and back.

    A layout-transformed identifier matches no plain
    pattern, but one of these mappings restores it, so
    the scan checks both. Ordinary prose does not
    manufacture hits: the mapped text still has to
    match an identifier pattern to count. Scan-only:
    mapped text is never reported.
    """
    return [value.translate(table)
            for table in _SIUOL_TABLES]

# Base64 candidate tokens inside a value: standard or URL-safe
# alphabet, padding optional. Bounded length and count so a huge
# free-text field cannot make the scan decode unbounded input; an
# identifier (email, SSN, phone, URL, IP, MAC) base64-encodes to
# well under the cap.
_BASE64_CANDIDATE_RE = re.compile(r"[A-Za-z0-9+/=_-]{8,512}")


def _base64_decoded_texts(value: str, _depth: int = 0) -> list:
    """Printable texts that base64 candidate tokens decode to.

    A token counts only if it strictly base64-decodes (standard or
    URL-safe alphabet, padding repaired) to printable UTF-8 text —
    ordinary long words and hex/hash fragments almost always
    decode to binary and are dropped here, and anything that does
    decode still has to match an identifier pattern before it
    counts as a hit. A reversed token is tried too, so a reversed
    base64 identifier scans as what it decodes to. Decoding
    recurses one level, so double-encoded identifiers
    ("YW1GdVpVQmxlR0Z0Y0d4bExtTnZiUT09") unfold as well.
    Scan-only: decoded text is never reported.
    """
    texts = []
    for token in _BASE64_CANDIDATE_RE.findall(value)[:32]:
        for form in (token, token.rstrip("=")[::-1]):
            stripped = form.rstrip("=")
            if len(stripped) % 4 == 1 or "=" in stripped:
                continue
            padded = stripped.replace("-", "+").replace("_", "/")
            padded += "=" * (-len(padded) % 4)
            try:
                raw = base64.b64decode(padded, validate=True)
                text = raw.decode("utf-8")
            except (binascii.Error, ValueError, UnicodeDecodeError):
                continue
            if len(text) < 6 or not all(
                    ch.isprintable() or ch in " \t\r\n"
                    for ch in text):
                continue
            if text not in texts:
                texts.append(text)
            if _depth == 0:
                for nested in _base64_decoded_texts(text, 1):
                    if nested not in texts:
                        texts.append(nested)
    return texts


# Hex candidate forms inside a value: a continuous hex run, byte
# pairs joined by one consistent separator (space, colon, or
# hyphen), or "\x" escapes. Bounded length and count so a huge
# free-text field cannot make the scan decode unbounded input; an
# identifier (email, SSN, phone, URL, IP, MAC) hex-encodes to well
# under the caps. At least six bytes, so short codes never decode.
_HEX_CANDIDATE_RES = (
    re.compile(r"(?<![0-9A-Fa-f])[0-9A-Fa-f]{12,1024}"
               r"(?![0-9A-Fa-f])"),
    re.compile(r"(?<![0-9A-Fa-f])"
               r"(?:(?:[0-9A-Fa-f]{2} ){5,127}[0-9A-Fa-f]{2}"
               r"|(?:[0-9A-Fa-f]{2}:){5,127}[0-9A-Fa-f]{2}"
               r"|(?:[0-9A-Fa-f]{2}-){5,127}[0-9A-Fa-f]{2})"
               r"(?![0-9A-Fa-f])"),
    re.compile(r"(?:\\x[0-9A-Fa-f]{2}){6,128}", re.I),
)


def _hex_decoded_texts(value: str, _depth: int = 0) -> list:
    """Printable texts that hex candidate tokens decode to.

    A token counts only if it strictly hex-decodes to printable
    UTF-8 text — hash fragments and ordinary long hex codes almost
    always decode to binary and are dropped here, and anything
    that does decode still has to match an identifier pattern
    before it counts as a hit. The reversed token is tried too,
    so a reversed hex identifier scans as what it decodes to.
    Decoding recurses one level, so double-encoded identifiers
    unfold as well. Scan-only: decoded text is never reported.
    """
    texts = []
    candidates = []
    for pattern in _HEX_CANDIDATE_RES:
        candidates.extend(pattern.findall(value))
    for token in candidates[:32]:
        hex_digits = re.sub(r"[^0-9A-Fa-f]", "", token)
        for form in (hex_digits, hex_digits[::-1]):
            if len(form) % 2:
                continue
            try:
                text = bytes.fromhex(form).decode("utf-8")
            except (ValueError, UnicodeDecodeError):
                continue
            if len(text) < 6 or not all(
                    ch.isprintable() or ch in " \t\r\n"
                    for ch in text):
                continue
            if text not in texts:
                texts.append(text)
            if _depth == 0:
                for nested in _hex_decoded_texts(text, 1):
                    if nested not in texts:
                        texts.append(nested)
    return texts


# Base32 candidate tokens inside a value: the RFC 4648 standard
# alphabet (A-Z2-7) and the base32hex alphabet (0-9A-V), padding
# optional, either case. Bounded length and count like the base64
# candidates. A token only counts when it is canonical (valid
# unpadded length, correct padding, re-encodes to itself) and
# carries a digit, padding, or 24+ characters, so ordinary words
# -- which are all letters, unpadded, and usually short -- are
# not decoded at all; anything that does decode still has to
# match an identifier pattern before it counts as a hit.
_BASE32_CANDIDATE_RES = (
    (re.compile(r"(?<![A-Za-z0-9])[A-Za-z2-7]{8,512}={0,6}"
                r"(?![A-Za-z0-9=])"),
     base64.b32decode, base64.b32encode, "234567"),
    (re.compile(r"(?<![A-Za-z0-9])[0-9A-Va-v]{8,512}={0,6}"
                r"(?![A-Za-z0-9=])"),
     base64.b32hexdecode, base64.b32hexencode, "0123456789"),
)


def _base32_decoded_texts(value: str, _depth: int = 0) -> list:
    """Printable texts that base32 candidate tokens decode to.

    A token counts only if it is canonical base32 (standard or
    base32hex alphabet, padding optional, either case) decoding
    to printable UTF-8 text -- ordinary long words are skipped
    by the digit/padding/length gate above and almost always
    decode to binary anyway, and anything that does decode
    still has to match an identifier pattern before it counts
    as a hit. A reversed token is tried too, so a reversed
    base32 identifier scans as what it decodes to. Decoding
    recurses one level, so double-encoded identifiers unfold
    as well. Scan-only: decoded text is never reported.
    """
    texts = []
    for pattern, decode, encode, digits in _BASE32_CANDIDATE_RES:
        for token in pattern.findall(value)[:32]:
            data = token.rstrip("=")
            for form in (data, data[::-1]):
                if len(form) % 8 not in (0, 2, 4, 5, 7):
                    continue
                if ("=" not in token and len(form) < 24
                        and not any(ch in digits for ch in form)):
                    continue
                if not any(ch.isalpha() for ch in form):
                    continue
                padded = form.upper()
                padded += "=" * (-len(padded) % 8)
                try:
                    raw = decode(padded)
                    text = raw.decode("utf-8")
                except (binascii.Error, ValueError,
                        UnicodeDecodeError):
                    continue
                if encode(raw).decode("ascii") != padded:
                    continue
                if len(text) < 6 or not all(
                        ch.isprintable() or ch in " \t\r\n"
                        for ch in text):
                    continue
                if text not in texts:
                    texts.append(text)
                if _depth == 0:
                    for nested in _base32_decoded_texts(text, 1):
                        if nested not in texts:
                            texts.append(nested)
    return texts


# Base58 candidate tokens inside a value: the Bitcoin alphabet
# (no "0", "O", "I", or "l", so visually ambiguous characters
# never appear). Bounded length and count like the other
# candidates; an identifier base58-encodes to well under the
# cap. A token only counts when it is canonical (re-encodes to
# itself, leading "1"s for leading zero bytes) and decodes to
# printable UTF-8 -- ordinary long words almost always decode
# to binary, and anything that does decode still has to match
# an identifier pattern before it counts as a hit.
_BASE58_ALPHABET = (
    "123456789ABCDEFGHJKLMNPQRSTUVWXYZ"
    "abcdefghijkmnopqrstuvwxyz")
_BASE58_INDEX = {ch: i for i, ch in enumerate(_BASE58_ALPHABET)}
_BASE58_CANDIDATE_RE = re.compile(
    r"(?<![A-Za-z0-9])[1-9A-HJ-NP-Za-km-z]{12,128}"
    r"(?![A-Za-z0-9])")


def _base58_decoded_texts(value: str, _depth: int = 0) -> list:
    """Printable texts that base58 candidate tokens decode to.

    A token counts only if it is canonical base58 (Bitcoin
    alphabet) decoding to printable UTF-8 text. A reversed
    token is tried too, so a reversed base58 identifier scans
    as what it decodes to. Decoding recurses one level, so
    double-encoded identifiers unfold as well. Scan-only:
    decoded text is never reported.
    """
    texts = []
    for token in _BASE58_CANDIDATE_RE.findall(value)[:32]:
        for form in (token, token[::-1]):
            number = 0
            for ch in form:
                number = number * 58 + _BASE58_INDEX[ch]
            leading = len(form) - len(form.lstrip("1"))
            if number == 0:
                raw = b"\x00" * leading
            else:
                raw = (b"\x00" * leading
                       + number.to_bytes(
                           (number.bit_length() + 7) // 8,
                           "big"))
            # Canonical check: re-encoding must reproduce the
            # token exactly (rejects e.g. a leading "1" that
            # does not stand for a zero byte).
            check = 0
            reencoded = ""
            body = raw.lstrip(b"\x00")
            if body:
                check = int.from_bytes(body, "big")
                while check:
                    check, rem = divmod(check, 58)
                    reencoded = _BASE58_ALPHABET[rem] + reencoded
            if "1" * (len(raw) - len(body)) + reencoded != form:
                continue
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                continue
            if len(text) < 6 or not all(
                    ch.isprintable() or ch in " \t\r\n"
                    for ch in text):
                continue
            if text not in texts:
                texts.append(text)
            if _depth == 0:
                for nested in _base58_decoded_texts(text, 1):
                    if nested not in texts:
                        texts.append(nested)
    return texts


# Base85 candidate tokens inside a value: two alphabets are in
# common use -- RFC 1924 (Python base64.b85encode: digits,
# letters, and !#$%&()*+-;<=>?@^_`{|}~) and Ascii85
# (base64.a85encode: "!" through "u", which includes quotes,
# commas, slashes, and backslash). Both alphabets are mostly
# punctuation, so candidates are whitespace-delimited tokens
# (surrounding quotes and trailing sentence punctuation are
# also tried stripped), bounded in length and count like the
# other candidates. A token only counts when it is canonical
# in one alphabet (re-encodes to itself), carries a digit or
# punctuation (so ordinary long words are not decoded at
# all), and decodes to printable UTF-8 -- and anything that
# does decode still has to match an identifier pattern
# before it counts as a hit.
_BASE85_TOKEN_RE = re.compile(r"\S{10,200}")
_BASE85_CODECS = ((base64.b85decode, base64.b85encode),
                  (base64.a85decode, base64.a85encode))


def _base85_decoded_texts(value: str, _depth: int = 0) -> list:
    """Printable texts that base85 candidate tokens decode to.

    A token counts only if it is canonical base85 (RFC 1924
    or Ascii85 alphabet) decoding to printable UTF-8 text.
    A reversed token is tried too, so a reversed base85
    identifier scans as what it decodes to. Decoding
    recurses one level, so double-encoded identifiers
    unfold as well. Scan-only: decoded text is never
    reported.
    """
    texts = []
    for token in _BASE85_TOKEN_RE.findall(value)[:32]:
        forms = {token, token.strip("\"'"),
                 token.rstrip(".,;"),
                 token.strip("\"'").rstrip(".,;")}
        for form in list(forms):
            forms.add(form[::-1])
        for form in forms:
            if len(form) < 10 or len(form) % 5 == 1:
                continue
            if form.isalpha():
                continue
            for decode, encode in _BASE85_CODECS:
                try:
                    raw = decode(form)
                    text = raw.decode("utf-8")
                except (ValueError, UnicodeDecodeError):
                    continue
                if encode(raw).decode("ascii") != form:
                    continue
                if len(text) < 6 or not all(
                        ch.isprintable() or ch in " \t\r\n"
                        for ch in text):
                    continue
                if text not in texts:
                    texts.append(text)
                if _depth == 0:
                    for nested in _base85_decoded_texts(text, 1):
                        if nested not in texts:
                            texts.append(nested)
    return texts


# Base45 candidate runs inside a value: the RFC 9285 alphabet
# (digits, uppercase letters, space, and $%*+-./:) includes a
# space, so candidates are maximal runs of alphabet characters
# rather than whitespace-delimited tokens, bounded in length
# and count like the other candidates; an identifier
# base45-encodes to well under the cap. A run only counts
# when it is canonical (every triplet decodes to at most
# 65535, a trailing pair to at most 255, and re-encoding
# reproduces the run) and decodes to printable UTF-8 -- and
# anything that does decode still has to match an identifier
# pattern before it counts as a hit.
_BASE45_ALPHABET = (
    "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:")
_BASE45_INDEX = {ch: i for i, ch in enumerate(_BASE45_ALPHABET)}
_BASE45_RUN_RE = re.compile(r"[0-9A-Z $%*+\-./:]{10,}")


def _base45_encode(raw: bytes) -> str:
    out = []
    for i in range(0, len(raw) - 1, 2):
        x = raw[i] * 256 + raw[i + 1]
        out.append(_BASE45_ALPHABET[x % 45])
        out.append(_BASE45_ALPHABET[(x // 45) % 45])
        out.append(_BASE45_ALPHABET[x // 2025])
    if len(raw) % 2:
        x = raw[-1]
        out.append(_BASE45_ALPHABET[x % 45])
        out.append(_BASE45_ALPHABET[x // 45])
    return "".join(out)


def _base45_decoded_texts(value: str, _depth: int = 0) -> list:
    """Printable texts that base45 candidate runs decode to.

    A run counts only if it is canonical base45 (RFC 9285
    alphabet) decoding to printable UTF-8 text. A reversed
    run is tried too, so a reversed base45 identifier scans
    as what it decodes to. Decoding recurses one level, so
    double-encoded identifiers unfold as well. Scan-only:
    decoded text is never reported.
    """
    texts = []
    for run in _BASE45_RUN_RE.findall(value)[:32]:
        run = run.strip(" ")
        forms = {run, run.rstrip(".,;")}
        for form in list(forms):
            forms.add(form[::-1])
        for form in forms:
            if not 10 <= len(form) <= 200 or len(form) % 3 == 1:
                continue
            raw = bytearray()
            valid = True
            for i in range(0, len(form) - 2, 3):
                x = (_BASE45_INDEX[form[i]]
                     + 45 * _BASE45_INDEX[form[i + 1]]
                     + 2025 * _BASE45_INDEX[form[i + 2]])
                if x > 65535:
                    valid = False
                    break
                raw += bytes((x // 256, x % 256))
            if not valid:
                continue
            if len(form) % 3 == 2:
                x = (_BASE45_INDEX[form[-2]]
                     + 45 * _BASE45_INDEX[form[-1]])
                if x > 255:
                    continue
                raw.append(x)
            if _base45_encode(bytes(raw)) != form:
                continue
            try:
                text = bytes(raw).decode("utf-8")
            except UnicodeDecodeError:
                continue
            if len(text) < 6 or not all(
                    ch.isprintable() or ch in " \t\r\n"
                    for ch in text):
                continue
            if text not in texts:
                texts.append(text)
            if _depth == 0:
                for nested in _base45_decoded_texts(text, 1):
                    if nested not in texts:
                        texts.append(nested)
    return texts


# Base62 candidate tokens inside a value: two alphabet
# orderings are in common use -- digits, uppercase, then
# lowercase ("0123...XYZabc...") and uppercase, lowercase,
# then digits ("ABC...abc...0123..."). Bounded length and
# count like the other candidates; an identifier
# base62-encodes to well under the cap. A token only counts
# when it is canonical in one ordering (re-encodes to
# itself, leading zero-character for leading zero bytes)
# and decodes to printable UTF-8 -- ordinary long words
# almost always decode to binary, and anything that does
# decode still has to match an identifier pattern before it
# counts as a hit.
_BASE62_ALPHABETS = (
    "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "abcdefghijklmnopqrstuvwxyz",
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    "0123456789")
_BASE62_INDEXES = tuple(
    {ch: i for i, ch in enumerate(alphabet)}
    for alphabet in _BASE62_ALPHABETS)
_BASE62_CANDIDATE_RE = re.compile(
    r"(?<![A-Za-z0-9])[A-Za-z0-9]{12,128}(?![A-Za-z0-9])")


def _base62_decoded_texts(value: str, _depth: int = 0) -> list:
    """Printable texts that base62 candidate tokens decode to.

    A token counts only if it is canonical base62 (either
    common alphabet ordering) decoding to printable UTF-8
    text. A reversed token is tried too, so a reversed
    base62 identifier scans as what it decodes to. Decoding
    recurses one level, so double-encoded identifiers
    unfold as well. Scan-only: decoded text is never
    reported.
    """
    texts = []
    for token in _BASE62_CANDIDATE_RE.findall(value)[:32]:
        for form in (token, token[::-1]):
            for alphabet, index in zip(
                    _BASE62_ALPHABETS, _BASE62_INDEXES):
                number = 0
                for ch in form:
                    number = number * 62 + index[ch]
                leading = len(form) - len(
                    form.lstrip(alphabet[0]))
                if number == 0:
                    raw = b"\x00" * leading
                else:
                    raw = (b"\x00" * leading
                           + number.to_bytes(
                               (number.bit_length() + 7) // 8,
                               "big"))
                # Canonical check: re-encoding must reproduce
                # the token exactly (rejects e.g. a leading
                # zero-character that does not stand for a
                # zero byte).
                reencoded = ""
                body = raw.lstrip(b"\x00")
                if body:
                    check = int.from_bytes(body, "big")
                    while check:
                        check, rem = divmod(check, 62)
                        reencoded = alphabet[rem] + reencoded
                if (alphabet[0] * (len(raw) - len(body))
                        + reencoded != form):
                    continue
                try:
                    text = raw.decode("utf-8")
                except UnicodeDecodeError:
                    continue
                if len(text) < 6 or not all(
                        ch.isprintable() or ch in " \t\r\n"
                        for ch in text):
                    continue
                if text not in texts:
                    texts.append(text)
                if _depth == 0:
                    for nested in _base62_decoded_texts(text, 1):
                        if nested not in texts:
                            texts.append(nested)
    return texts


# Base36 candidate tokens inside a value: the standard
# digits-then-lowercase alphabet, case-insensitive (an
# uppercase or mixed-case token decodes the same).
# Bounded length and count like the other candidates; an
# identifier base36-encodes to well under the cap. A
# token only counts when it is canonical (re-encodes to
# itself, ignoring case, leading "0" for leading zero
# bytes) and decodes to printable UTF-8 -- ordinary long
# words almost always decode to binary, and anything
# that does decode still has to match an identifier
# pattern before it counts as a hit.
_BASE36_ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyz"
_BASE36_INDEX = {ch: i for i, ch in enumerate(_BASE36_ALPHABET)}
_BASE36_CANDIDATE_RE = re.compile(
    r"(?<![A-Za-z0-9])[A-Za-z0-9]{12,160}(?![A-Za-z0-9])")


def _base36_decoded_texts(value: str, _depth: int = 0) -> list:
    """Printable texts that base36 candidate tokens decode to.

    A token counts only if it is canonical base36
    (case-insensitive) decoding to printable UTF-8 text.
    A reversed token is tried too, so a reversed base36
    identifier scans as what it decodes to. Decoding
    recurses one level, so double-encoded identifiers
    unfold as well. Scan-only: decoded text is never
    reported.
    """
    texts = []
    for token in _BASE36_CANDIDATE_RE.findall(value)[:32]:
        for form in (token, token[::-1]):
            lowered = form.lower()
            number = 0
            for ch in lowered:
                number = number * 36 + _BASE36_INDEX[ch]
            leading = len(lowered) - len(
                lowered.lstrip(_BASE36_ALPHABET[0]))
            if number == 0:
                raw = b"\x00" * leading
            else:
                raw = (b"\x00" * leading
                       + number.to_bytes(
                           (number.bit_length() + 7) // 8,
                           "big"))
            # Canonical check: re-encoding must reproduce
            # the token (ignoring case) exactly (rejects
            # e.g. a leading "0" that does not stand for a
            # zero byte).
            reencoded = ""
            body = raw.lstrip(b"\x00")
            if body:
                check = int.from_bytes(body, "big")
                while check:
                    check, rem = divmod(check, 36)
                    reencoded = (
                        _BASE36_ALPHABET[rem] + reencoded)
            if (_BASE36_ALPHABET[0] * (len(raw) - len(body))
                    + reencoded != lowered):
                continue
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                continue
            if len(text) < 6 or not all(
                    ch.isprintable() or ch in " \t\r\n"
                    for ch in text):
                continue
            if text not in texts:
                texts.append(text)
            if _depth == 0:
                for nested in _base36_decoded_texts(text, 1):
                    if nested not in texts:
                        texts.append(nested)
    return texts



# Base26 candidate tokens inside a value: the letters-only
# alphabet ("a" is the zero character), case-insensitive
# (an uppercase or mixed-case token decodes the same).
# Bounded length and count like the other candidates; an
# identifier base26-encodes to well under the cap. A
# token only counts when it is canonical (re-encodes to
# itself, ignoring case, leading "a" for leading zero
# bytes) and decodes to printable UTF-8 -- ordinary long
# words almost always decode to binary, and anything
# that does decode still has to match an identifier
# pattern before it counts as a hit.
_BASE26_ALPHABET = "abcdefghijklmnopqrstuvwxyz"
_BASE26_INDEX = {ch: i for i, ch in enumerate(_BASE26_ALPHABET)}
_BASE26_CANDIDATE_RE = re.compile(
    r"(?<![A-Za-z0-9])[A-Za-z]{12,200}(?![A-Za-z0-9])")


def _base26_decoded_texts(value: str, _depth: int = 0) -> list:
    """Printable texts that base26 candidate tokens decode to.

    A token counts only if it is canonical base26
    (case-insensitive) decoding to printable UTF-8 text.
    A reversed token is tried too, so a reversed base26
    identifier scans as what it decodes to. Decoding
    recurses one level, so double-encoded identifiers
    unfold as well. Scan-only: decoded text is never
    reported.
    """
    texts = []
    for token in _BASE26_CANDIDATE_RE.findall(value)[:32]:
        for form in (token, token[::-1]):
            lowered = form.lower()
            number = 0
            for ch in lowered:
                number = number * 26 + _BASE26_INDEX[ch]
            leading = len(lowered) - len(
                lowered.lstrip(_BASE26_ALPHABET[0]))
            if number == 0:
                raw = b"\x00" * leading
            else:
                raw = (b"\x00" * leading
                       + number.to_bytes(
                           (number.bit_length() + 7) // 8,
                           "big"))
            # Canonical check: re-encoding must reproduce
            # the token (ignoring case) exactly (rejects
            # e.g. a leading "a" that does not stand for a
            # zero byte).
            reencoded = ""
            body = raw.lstrip(b"\x00")
            if body:
                check = int.from_bytes(body, "big")
                while check:
                    check, rem = divmod(check, 26)
                    reencoded = (
                        _BASE26_ALPHABET[rem] + reencoded)
            if (_BASE26_ALPHABET[0] * (len(raw) - len(body))
                    + reencoded != lowered):
                continue
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                continue
            if len(text) < 6 or not all(
                    ch.isprintable() or ch in " \t\r\n"
                    for ch in text):
                continue
            if text not in texts:
                texts.append(text)
            if _depth == 0:
                for nested in _base26_decoded_texts(text, 1):
                    if nested not in texts:
                        texts.append(nested)
    return texts


def _decoded_variants(value: str) -> list:
    """The value plus its decoded/Unicode-folded/reversed forms.

    Identifiers exported through HTML/XML or URL tooling often
    arrive encoded ("jane&#64;example.com", "jane%40example.com",
    "123%2D45%2D6789"), sometimes double-encoded
    ("jane&amp;#64;...", "jane%2540...") or mixed
    ("jane%26%2364%3B..."), and identifiers typed or exported in
    fullwidth or split by zero-width characters render the same
    while matching nothing. Each pass Unicode-folds, then
    percent-decodes, then entity-decodes, so mixed forms
    ("ｊａｎｅ％４０example.com") unfold too; passes repeat until
    stable, capped at three so a pathological nest cannot loop.
    Percent-decoding uses unquote, not unquote_plus, so "+" stays
    a literal plus, and invalid "%" sequences pass through
    untouched. The same decode chain also runs on the reversed
    value, so a reversed identifier ("moc.elpmaxe@enaj",
    "9876-54-321") — including a reversed encoded or fullwidth
    one — scans as the identifier it reverses to; a value whose
    reversal is identifier-shaped quarantines for review, the
    same fail-closed rule as every other form. Caesar-shifted
    and base64 forms seed the chain too: a Caesar identifier at
    any shift ("kwwsv://hadpsoh.frp", "00:1d:2e:3f:4g:5h" for a
    MAC, ROT13 included — a shifted "@" email already matches as
    email-shaped, since "@" and "." do not shift) and a
    base64-encoded one ("amFuZUBleGFtcGxlLmNvbQ==", incl.
    URL-safe, unpadded, double-encoded, and reversed-token
    forms) scan as the identifier they decode to, as do
    Caesar/reversed combinations of a base64-decoded text, so
    base64-of-Caesar unfolds too. Hex-encoded forms seed the
    chain the same way ("6a616e65406578616d706c652e636f6d", byte
    pairs spaced/colon/hyphen-joined, "\\x" escapes,
    double-encoded, and reversed-token forms), and one cross
    level unfolds hex-of-base64 and base64-of-hex identifiers.
    Base32-encoded forms seed the chain the same way
    ("NJQW4ZKAMV4GC3LQNRSS4Y3PNU======", standard and
    base32hex alphabets, lowercase, unpadded, double-encoded,
    and reversed-token forms), and one cross level unfolds
    base32-of-base64, base64-of-base32, base32-of-hex, and
    hex-of-base32 identifiers; the decode also runs on every
    transform of the value below, so a Caesar shift applied to
    a base32 token after encoding ("QMTZ4CNDPY4JF3OTQUVV4B3S"
    "QX======", Caesar-3 of the base32 email) unfolds too.
    Base58-encoded forms seed the chain the same way
    ("E8ucQ83yR94s3GJMCyFyRE", Bitcoin alphabet,
    double-encoded and reversed-token forms), and one cross
    level unfolds base58-of-base64/hex/base32 and
    base64/hex/base32-of-base58 identifiers; the decode also
    runs on every transform of the value below, so a Caesar
    shift applied to a base58 token after encoding
    ("H8xfT83bU94v3JMPFbIbUH", Caesar-3 of the base58
    email) unfolds too. Base85-encoded forms seed the
    chain the same way ("YGH0=KxKGgZE$R5E@N+P" in the
    RFC 1924 alphabet and the Ascii85 form of the same
    email, double-encoded and reversed-token forms
    included), and one cross level unfolds
    base85-of-base64/hex/base32/base58 and
    base64/hex/base32/base58-of-base85 identifiers; the
    decode also runs on every transform of the value
    below, so a Caesar shift applied to a base85 token
    after encoding ("BJK0=NaNJjCH$U5H@Q+S", Caesar-3 of
    the RFC 1924 email) unfolds too. Base45-encoded forms
    seed the chain the same way
    ("8KD1/DF68$9FQ$DTVD+%5+3E", RFC 9285 alphabet,
    double-encoded and reversed-token forms included),
    and one cross level unfolds
    base45-of-base64/hex/base32/base58/base85 and
    base64/hex/base32/base58/base85-of-base45
    identifiers; the decode also runs on every transform
    of the value below, so a Caesar shift applied to a
    base45 token after encoding
    ("8NG1/GI68$9IT$GWYG+%5+3H", Caesar-3 of the base45
    email) unfolds too. Base62-encoded forms seed the
    chain the same way ("3EjiCE5PqBH2FWBbhjaGs9" in the
    digits-first alphabet and the letters-first form of
    the same email, double-encoded and reversed-token
    forms included), and one cross level unfolds
    base62-of-base64/hex/base32/base58/base85/base45 and
    base64/hex/base32/base58/base85/base45-of-base62
    identifiers; the decode also runs on every transform
    of the value below, so a Caesar shift applied to a
    base62 token after encoding
    ("3HmlFH5StEK2IZEekmdJv9", Caesar-3 of the base62
    email) unfolds too. Base36-encoded forms seed the
    chain the same way ("6aq6y5ayucfmuzlot6gl7idf1",
    digits/lowercase alphabet, case-insensitive,
    double-encoded and reversed-token forms included),
    and one cross level unfolds
    base36-of-base64/hex/base32/base58/base85/base45/base62
    and
    base64/hex/base32/base58/base85/base45/base62-of-base36
    identifiers; the decode also runs on every transform
    of the value below, so a Caesar shift applied to a
    base36 token after encoding
    ("6dt6b5dbxfipxcorw6jo7lgi1", Caesar-3 of the base36
    email) unfolds too. Base26-encoded forms seed the
    chain the same way ("wzfmzsotrpfhiwqetgfniigmtyr",
    letters-only alphabet, case-insensitive,
    double-encoded and reversed-token forms included),
    and one cross level unfolds
    base26-of-base64/hex/base32/base58/base85/base45/
    base62/base36 and
    base64/hex/base32/base58/base85/base45/base62/
    base36-of-base26 identifiers; the decode also runs on
    every transform of the value below, so a Caesar shift
    applied to a base26 token after encoding
    ("zcipcvrwusiklzthwjiqlljpwbu", Caesar-3 of the
    base26 email) unfolds too.
    The base64/hex decode also runs on every Caesar shift of
    the value, so a shift applied to a base64/hex token after
    encoding ("dpIxCXEohJIwfJaoOpQyeT==", Caesar-3 of the
    base64 email) unfolds too — exactly one shift restores the
    token. Atbash-mirrored forms seed the chain the same way
    ("sggkh://vcznkov.xln", reversed-mirror and mirror-of-
    decoded-text combinations included), and the base64/hex
    decode also runs on the mirror of the value, so a mirror
    applied to a base64/hex token after encoding
    ("znUfAFYovTUgxTcoOnMeyJ==", Atbash of the base64 email)
    unfolds too — mirroring is its own inverse. QWERTY
    keyboard-shifted forms seed the chain the same way
    ("jyy[d://rcs,[;r/vp,", reversed-shift and shift-of-
    decoded-text combinations included), and the base64/hex
    decode also runs on the keyboard shifts of the value, so
    a shift applied to a hex token after encoding
    ("7s727r765-7689727f8-7v763r747g7f", right-shift of the
    hex email) unfolds too — the hex alphabet shifts
    reversibly, unlike base64, where a shift is lossy at
    punctuation boundaries ("l" and "L" both shift to ";").
    Dvorak-layout forms seed the chain the same way
    ("dyylo:zz.qamln.vjrm", reversed-layout and layout-of-
    decoded-text combinations included), and the base64/hex
    decode also runs on both layout mappings of the value,
    so a layout transform applied to a hex token after
    encoding ("6a616.6520646u7420646u65206174206578616e"
    "706j6520646u7420636u6e", QWERTY->Dvorak of the hex
    word-form email) unfolds too — the hex alphabet maps
    reversibly, unlike base64, where an uppercase letter
    whose layout target is punctuation stays put.
    Colemak-layout forms seed the chain the same way
    ("hgg;r://fxam;if.cym", reversed-layout and layout-of-
    decoded-text combinations included), and the base64/hex
    decode also runs on both Colemak mappings of the value,
    so a Colemak transform applied to a hex token after
    encoding ("6a616f6520646t7420646t65206174206578616s"
    "706c6520646t7420636t6s", QWERTY->Colemak of the hex
    word-form email) unfolds too — the hex alphabet maps
    reversibly, unlike base64, where "P" stays put while
    "p" moves to ";". Workman-layout forms seed the chain
    the same way ("ybb;s://rxal;or.mpl", reversed-layout
    and layout-of-decoded-text combinations included), and
    the base64/hex decode also runs on both Workman
    mappings of the value, so a Workman transform applied
    to a hex token after encoding
    ("6a616r6520646t7420646t65206174206578616h"
    "706m6520646t7420636t6h", QWERTY->Workman of the hex
    word-form email) unfolds too — the hex alphabet maps
    reversibly, unlike base64, where "P" stays put while
    "p" moves to ";". QWERTZ-layout forms seed the chain
    the same way ("123ß45ß6789", "123/45/6789",
    reversed-layout and layout-of-decoded-text combinations
    included), and the base64/hex decode also runs on both
    QWERTZ mappings of the value, so base64/hex-of-QWERTZ
    unfolds; a QWERTZ transform after base64 encoding is
    lossy at "+" and is not claimed, and the hex alphabet
    is unchanged by QWERTZ, so a transform after hex
    encoding is already plain hex. AZERTY-layout forms
    seed the chain the same way ("&é\")'()-è_ç",
    "12364567890", reversed-layout and layout-of-decoded-
    text combinations included), and the base64/hex decode
    also runs on both AZERTY mappings of the value, so
    base64/hex-of-AZERTY unfolds and a QWERTY->AZERTY
    transform applied to a base64/hex token after encoding
    ("q,FuWS&kbéVQWXhhbXBsWS(jbéà=", AZERTY of the base64
    email) unfolds too — that direction is exactly
    reversible on both alphabets, unlike the reverse
    transform after encoding, which is lossy at digits
    and "/". Norman-layout forms seed the chain the same way
    ("ykk;s://mj-corprc.dxam;od.lfg/vrsrk", reversed-layout
    and layout-of-decoded-text combinations included), and
    the base64/hex decode also runs on both Norman mappings
    of the value, so a Norman transform applied to a hex
    token after encoding
    ("6a616d6520646t7420646t65206174206578616e706c6520646t"
    "7420636t6e", QWERTY->Norman of the hex word-form email)
    unfolds too -- the hex alphabet maps reversibly, unlike
    base64, where "P" stays put while "p" moves to ";".
    Halmak-layout forms seed the chain the same way
    (".zzjh:yypf-vouguvkrmspjorkdb,ycuhuz", reversed-layout
    and layout-of-decoded-text combinations included), and
    the base64/hex decode also runs on both Halmak mappings
    of the value, so a Halmak transform applied to a hex
    token after encoding
    ("6s616r6520646t7420646t65206174206578616n706v6520646t"
    "7420636t6n", QWERTY->Halmak of the hex word-form email)
    unfolds too -- the hex alphabet maps reversibly, unlike
    base64, where "Y" stays put while "y" moves to ";".
    Engram-layout forms (original v2.0) seed the chain the
    same way (".''vi:pprg]jsd?djfoxcrvsofwu,pkdid'",
    reversed-layout and layout-of-decoded-text combinations
    included), and the base64/hex decode also runs on the
    Engram mappings of the value, so an Engram transform
    applied to a hex token after encoding
    ("6c616o6520646a7420646a65206174206578616e706j6520646a"
    "7420636a6e", QWERTY->Engram of the hex word-form email)
    unfolds too -- the hex alphabet maps reversibly, unlike
    base64, where "B" stays put while "b" moves to "-".
    Engram-en-layout forms (the 2025 rebuild) seed the chain
    the same way (".''vi:ppmk]xsn?nxfojhmvsofgu,pwnin'",
    reversed-layout and layout-of-decoded-text combinations
    included), and the base64/hex decode also runs on the
    Engram-en mappings of the value, so an Engram-en
    transform applied to a hex token after encoding
    ("6h616o6520646e7420646e65206174206578616a706x6520646e"
    "7420636e6a", QWERTY->Engram-en of the hex word-form
    email) unfolds too -- the hex alphabet maps reversibly,
    unlike base64, where "B" stays put while "b" moves
    to "-".
    Graphite-layout forms seed the chain the same way
    ("yzzjr://p'[meokom-dxnpjed-uwg/coroz", reversed-layout
    and layout-of-decoded-text combinations included), and
    the base64/hex decode also runs on both Graphite
    mappings of the value, so a Graphite transform applied
    to a hex token after encoding
    ("6n616d6520646s7420646s65206174206578616t706m6520646s"
    "7420636s6t", QWERTY->Graphite of the hex word-form
    email) unfolds too -- the hex alphabet maps reversibly,
    unlike base64, where "Y" stays put while "y" moves
    to "'".
    Canary-layout forms seed the chain the same way
    ("fkk;r:..hz-diomod,yvch;iy,upb.gorok", reversed-layout
    and layout-of-decoded-text combinations included), and
    the base64/hex decode also runs on both Canary
    mappings of the value, so a Canary transform applied
    to a hex token after encoding
    ("6c616y6520646t7420646t65206174206578616s706d6520646t"
    "7420636t6s", QWERTY->Canary of the hex word-form email)
    unfolds too -- the hex alphabet maps reversibly, unlike
    base64, where "P" stays put while "p" moves to ";".
    APT-layout forms seed the chain the same way
    ("jbbys://,g-pauzup'dmr,yad'ofk/vusub", reversed-layout
    and layout-of-decoded-text combinations included), and
    the base64/hex decode also runs on both APT mappings of
    the value, so an APT transform applied to a hex token
    after encoding
    ("6r616d6520646h7420646h65206174206578616t706p6520646h"
    "7420636h6t", QWERTY->APT of the hex word-form email)
    unfolds too -- the hex alphabet maps reversibly, unlike
    base64, where "M" stays put while "m" moves to ",".
    Colemak-DH-layout forms seed the chain the same way
    ("mbb;r://hj-diukud.fcah;if.ypg/vurub", reversed-layout
    and layout-of-decoded-text combinations included), and
    the base64/hex decode also runs on both Colemak-DH
    mappings of the value, so a Colemak-DH transform
    applied to a hex token after encoding
    ("6a616k6520646e7420646e65206174206578616c706x6520646e"
    "7420636e6c", Colemak-DH->QWERTY of the hex word-form
    email) unfolds too -- the hex alphabet maps
    reversibly, unlike base64, where "P" stays put while
    "p" moves to ";".
    Neo-layout forms seed the chain the same way
    ("swwqi:jjnubl-afl.löumqtl.äfmjpgigwi", reversed-layout
    and layout-of-decoded-text combinations included), and
    the base64/hex decode also runs on both Neo mappings
    of the value, so a Neo transform applied to a hex
    token after encoding
    ("6u616l6520646e7420646e65206174206578616a706ä6520646e"
    "7420636e6a", QWERTY->Neo of the hex word-form email)
    and a QWERTY->Neo transform applied to a base64 token
    after encoding unfold too -- that direction is exactly
    reversible on both alphabets, unlike the Neo->QWERTY
    direction, which is lossy where the plain text
    contains ";", "'", "[", or "/".
    Sturdy-layout forms seed the chain the same way
    (".ppjt:,,hx-geobog;lqshjel;ucy,wotop", reversed-layout
    and layout-of-decoded-text combinations included), and
    the base64/hex decode also runs on both Sturdy
    mappings of the value, so a Sturdy transform applied
    to a hex token after encoding
    ("6s616l6520646d65206174206578616r706g6520646d"
    "7420636d6r", QWERTY->Sturdy of the hex word-form
    email) unfolds too -- the hex alphabet maps
    reversibly, unlike base64, where "H" stays put while
    "h" moves to ".".
    BÉPO-layout forms seed the chain the same way
    ("cèèju:ffxrd'dx=pyaqjrphlo,f.dudè", reversed-layout
    and layout-of-decoded-text combinations included), and
    the base64/hex decode also runs on all BÉPO mappings
    of the value, so a BÉPO transform applied to a hex
    token after encoding
    ("@a@\"@p@)«*@(@e@)«*@\"+(«*@)+-@\"@i+*@x@)«*@(@e+"
    "(«*@»@e@i", QWERTY->BÉPO of the hex word-form email)
    unfolds too -- the hex alphabet maps reversibly,
    unlike base64, where "Y" and "V" stay put going
    forward and "Z" stays put in reverse.
    QGMLWY-layout forms seed the chain the same way
    ("iww;s://adkm-tbm.mxdp;om.cbp/;blwdo", reversed-layout
    and layout-of-decoded-text combinations included), and
    the base64/hex decode also runs on both QGMLWY
    mappings of the value, so a QGMLWY transform applied
    to a hex token after encoding
    ("6d616m6520646n65206174206578616t706c6520646n742063"
    "6n6t", QWERTY->QGMLWY of the hex word-form email)
    unfolds too -- the hex alphabet maps reversibly,
    unlike base64, where "P" stays put while "p" moves
    to ";".
    QFMLWY-layout forms seed the chain the same way
    ("iwwjs://adpm-tbm.mvdkjhm.gbk/jblwdh",
    reversed-layout and layout-of-decoded-text
    combinations included), and the base64/hex decode
    also runs on both QFMLWY mappings of the value, so
    a QFMLWY transform applied to a base64 or hex token
    after encoding ("dkNuZSXex2UrYVQrZViixVXsZSXex3Qr"
    "Y29w", QWERTY->QFMLWY of the base64 word-form
    email) unfolds too -- only letters move, so the
    transform is reversible on encoded tokens.
    QGMLWB-layout forms seed the chain the same way
    ("iww;s://adkm-tvm.mxdp;om.cvp/;vlwdo", reversed-layout
    and layout-of-decoded-text combinations included), and
    the base64/hex decode also runs on both QGMLWB
    mappings of the value, so a QGMLWB transform applied
    to a hex token after encoding
    ("6d616m6520646n65206174206578616t706c6520646n742063"
    "6n6t", QWERTY->QGMLWB of the hex word-form email)
    unfolds too -- the hex alphabet maps reversibly,
    unlike base64, where "P" stays put while "p" moves
    to ";".
    MTGAP-layout forms seed the chain the same way
    ("mjjwn:xxhibo-ecovozifwsov/cfxhiboeco",
    reversed-layout and layout-of-decoded-text
    combinations included), and the base64/hex decode
    also runs on both MTGAP mappings of the value, so an
    MTGAP transform applied to a hex token after
    encoding
    ("6i616o6520646a65206174206578616e706/6520646a742063"
    "6a6e", QWERTY->MTGAP of the hex word-form email)
    unfolds too -- the hex alphabet maps reversibly,
    unlike base64, where "G" stays put while "g" moves
    to ",".
    BEAKL-layout forms seed the chain the same way
    ("dxxzi:vvmh-,nrwr,po/ymznopfu.vkrirx", reversed-layout
    and layout-of-decoded-text combinations included), and
    the base64/hex decode also runs on both BEAKL
    mappings of the value, so a BEAKL transform applied
    to a hex token after encoding
    ("6y616o6520646a7420646a65206174206578616e706,6520646a"
    "7420636a6e", QWERTY->BEAKL of the hex word-form
    email) unfolds too -- the hex alphabet maps
    reversibly, unlike base64, where "G" stays put while
    "g" moves to ".".
    Capewell-layout forms seed the chain the same way
    ("bffqe:''takw[ruw,wzamqiw,udg'qaflwkf",
    reversed-layout and layout-of-decoded-text
    combinations included), and the base64/hex decode
    also runs on both Capewell mappings of the value, so
    a Capewell transform applied to a hex token after
    encoding ("6a616w6520646s65206174206578616r706c652064"
    "6s74206s7267", QWERTY->Capewell of the hex word-form
    email) unfolds too -- the hex alphabet maps
    reversibly, unlike base64, where "Q" stays put while
    "q" moves to ".".
    Arensito-layout forms seed the chain the same way
    ("g;;kr:xxsav,-ed,m,wackt,mdpbxsav,ed,",
    reversed-layout and layout-of-decoded-text
    combinations included), and the base64/hex decode
    also runs on both Arensito mappings of the value, so
    an Arensito transform applied to a hex token after
    encoding ("6a616,6520646n65206174206578616e706.6520646n"
    "7420636n6e", QWERTY->Arensito of the hex word-form
    email) unfolds too -- the hex alphabet maps
    reversibly, unlike base64, where "E" stays put while
    "e" moves to ",".
    Klausler-layout forms seed the chain the same way
    ("rppca:jjnoxu-efubu.ovchub'fvj;mamp",
    reversed-layout and layout-of-decoded-text
    combinations included), and the base64/hex decode
    also runs on both Klausler mappings of the value, so
    a Klausler transform applied to a hex token after
    encoding ("6o616u6520646i65206174206578616e706'6520646i"
    "7420636i6e", QWERTY->Klausler of the hex word-form
    email) unfolds too -- the hex alphabet maps
    reversibly, unlike base64, where "W" stays put while
    "w" moves to ",".
    ISRT-layout forms seed the chain the same way
    ("pkk's:xxnibl-r,l.lvih'al.w,hxslwmlk",
    reversed-layout and layout-of-decoded-text
    combinations included), and the base64/hex decode
    also runs on both ISRT mappings of the value, so an
    ISRT transform applied to a hex token after encoding
    ("6i616l6520646t65206174206578616r706w6520646t742063"
    "6t6r", QWERTY->ISRT of the hex word-form email)
    unfolds too -- the hex alphabet maps reversibly,
    unlike base64, where "O" stays put while "o" moves
    to ",".
    Gallium-layout forms seed the chain the same way
    ("yvv,r:..hnkd-tud;dqnp,ed;mup.sueeulf,", reversed-
    layout and layout-of-decoded-text combinations
    included), and the base64/hex decode also runs on
    both Gallium mappings of the value, so a Gallium
    transform applied to a hex token after encoding
    ("6n616d6520646s65206174206578616t706m6520646s"
    "7420636s6t", QWERTY->Gallium of the hex word-form
    email) unfolds too -- the hex alphabet maps
    reversibly, unlike base64, where "P" stays put while
    "p" moves to ",".
    Semimak JQ-layout forms seed the chain the same way
    ("czzyr://docp-noh.hjsgyah.bog/yvotuah", reversed-
    layout and layout-of-decoded-text combinations
    included), and the base64/hex decode also runs on
    both Semimak JQ mappings of the value, so a Semimak
    JQ transform applied to a hex token after encoding
    ("6s6t686h20646t65206174206578616n706b6520646t"
    "7420636t6n", QWERTY->Semimak JQ of the hex
    word-form email) unfolds too -- the hex alphabet
    maps reversibly, unlike base64, where "Y" stays put
    while "y" moves to "'".
    Recurva-layout forms seed the chain the same way
    (".vvyn:,,ldlwdp-dxslyad'kol,ysvudmvn", reversed-
    layout and layout-of-decoded-text combinations
    included), and the base64/hex decode also runs on
    both Recurva mappings of the value, so a Recurva
    transform applied to a hex token after encoding
    ("6s616d6520646c7420646c65206174206578616t706k"
    "6520646c7420636c6t", QWERTY->Recurva of the hex
    word-form email) unfolds too -- the hex alphabet
    maps reversibly, unlike base64, where "G" stays put
    while "g" moves to ".".
    Soul-layout forms seed the chain the same way
    ("fpp;s://lxah;il.cyh/;apulbp", reversed-layout and
    layout-of-decoded-text combinations included), and
    the base64/hex decode also runs on both Soul
    mappings of the value, so a Soul transform applied
    to a hex token after encoding
    ("6a616l6520646t7420646t65206174206578616r706c65"
    "20646t7420636t6r", QWERTY->Soul of the hex word-form
    email) unfolds too -- the hex alphabet maps
    reversibly, unlike base64, where "P" stays put while
    "p" moves to ";".
    Semimak-original-layout forms seed the chain the
    same way ("czzyr://dsph-noh.h'sgyah.ovk/yszuhpz",
    reversed-layout and layout-of-decoded-text
    combinations included), and the base64/hex decode
    also runs on both Semimak mappings of the value, so
    a Semimak transform applied to a hex token after
    encoding ("6s616h6520646t65206174206578616n706b65"
    "20646t74206t7267", QWERTY->Semimak of the hex
    word-form email) unfolds too -- the hex alphabet
    maps reversibly, unlike base64, where "X" stays put
    while "x" moves to "'".
    Minimak-layout forms (4-, 8-, and 12-key variants)
    seed the chain the same way
    ("hkkps://my-coijic.dxampod.lrg/visik", reversed-
    layout and layout-of-decoded-text combinations
    included), and the base64/hex decode also runs on
    all Minimak mappings of the value, so a Minimak
    transform applied to a hex token after encoding
    ("6a616d6520646f7420646f65206174206578616t706c65"
    "20646f7420636f6t", QWERTY->Minimak of the hex
    word-form email) unfolds too, as does a 4- or
    8-key transform after base64 encoding (only
    letters move, so uppercase maps to uppercase; the
    12-key variant is lossy there, where "P" stays put
    while "p" moves to ";").
    Asset-layout forms seed the chain the same way
    ("hgg;s://my-coukuc.jxam;oj.lfd/vusug", reversed-
    layout and layout-of-decoded-text combinations
    included), and the base64/hex decode also runs on
    both Asset mappings of the value, so an Asset
    transform applied to a hex token after encoding
    ("6a616d6520646r7420646r65206174206578616g706c6520"
    "646r7420636r6g", Asset->QWERTY of the hex word-form
    email) unfolds too -- the hex alphabet maps
    reversibly, unlike base64, where "P" stays put
    while "p" moves to ";".
    Niro-layout forms seed the chain the same way
    ("hpp;s://mj-crykyc.uxam;ru.ldg/vysyp", reversed-
    layout and layout-of-decoded-text combinations
    included), and the base64/hex decode also runs on
    both Niro mappings of the value, so a Niro transform
    applied to a hex token after encoding
    ("6a616d6520646u7420646u65206174206578616r706c6520"
    "646u7420636u6r", Niro->QWERTY of the hex word-form
    email) unfolds too -- the hex alphabet maps
    reversibly, unlike base64, where "P" stays put
    while "p" moves to ";".
    The raw value is always first, so
    plain identifiers match exactly as before. Only the
    transformed text is scanned — never reported.
    """
    seeds = [value, value[::-1], _atbash(value),
             _atbash(value[::-1])]
    seeds.extend(_caesar_shifts(value))
    seeds.extend(_caesar_shifts(value[::-1]))
    seeds.extend(_keyboard_shifts(value))
    seeds.extend(_keyboard_shifts(value[::-1]))
    seeds.extend(_dvorak_variants(value))
    seeds.extend(_dvorak_variants(value[::-1]))
    seeds.extend(_colemak_variants(value))
    seeds.extend(_colemak_variants(value[::-1]))
    seeds.extend(_workman_variants(value))
    seeds.extend(_workman_variants(value[::-1]))
    seeds.extend(_qwertz_variants(value))
    seeds.extend(_qwertz_variants(value[::-1]))
    seeds.extend(_azerty_variants(value))
    seeds.extend(_azerty_variants(value[::-1]))
    seeds.extend(_norman_variants(value))
    seeds.extend(_norman_variants(value[::-1]))
    seeds.extend(_halmak_variants(value))
    seeds.extend(_halmak_variants(value[::-1]))
    seeds.extend(_engram_variants(value))
    seeds.extend(_engram_variants(value[::-1]))
    seeds.extend(_engram_en_variants(value))
    seeds.extend(_engram_en_variants(value[::-1]))
    seeds.extend(_graphite_variants(value))
    seeds.extend(_graphite_variants(value[::-1]))
    seeds.extend(_canary_variants(value))
    seeds.extend(_canary_variants(value[::-1]))
    seeds.extend(_apt_variants(value))
    seeds.extend(_apt_variants(value[::-1]))
    seeds.extend(_colemak_dh_variants(value))
    seeds.extend(_colemak_dh_variants(value[::-1]))
    seeds.extend(_neo_variants(value))
    seeds.extend(_neo_variants(value[::-1]))
    seeds.extend(_sturdy_variants(value))
    seeds.extend(_sturdy_variants(value[::-1]))
    seeds.extend(_bepo_variants(value))
    seeds.extend(_bepo_variants(value[::-1]))
    seeds.extend(_qgmlwy_variants(value))
    seeds.extend(_qgmlwy_variants(value[::-1]))
    seeds.extend(_qfmlwy_variants(value))
    seeds.extend(_qfmlwy_variants(value[::-1]))
    seeds.extend(_qgmlwb_variants(value))
    seeds.extend(_qgmlwb_variants(value[::-1]))
    seeds.extend(_mtgap_variants(value))
    seeds.extend(_mtgap_variants(value[::-1]))
    seeds.extend(_beakl_variants(value))
    seeds.extend(_beakl_variants(value[::-1]))
    seeds.extend(_capewell_variants(value))
    seeds.extend(_capewell_variants(value[::-1]))
    seeds.extend(_arensito_variants(value))
    seeds.extend(_arensito_variants(value[::-1]))
    seeds.extend(_klausler_variants(value))
    seeds.extend(_klausler_variants(value[::-1]))
    seeds.extend(_isrt_variants(value))
    seeds.extend(_isrt_variants(value[::-1]))
    seeds.extend(_gallium_variants(value))
    seeds.extend(_gallium_variants(value[::-1]))
    seeds.extend(_semimak_jq_variants(value))
    seeds.extend(_semimak_jq_variants(value[::-1]))
    seeds.extend(_recurva_variants(value))
    seeds.extend(_recurva_variants(value[::-1]))
    seeds.extend(_soul_variants(value))
    seeds.extend(_soul_variants(value[::-1]))
    seeds.extend(_semimak_variants(value))
    seeds.extend(_semimak_variants(value[::-1]))
    seeds.extend(_minimak_variants(value))
    seeds.extend(_minimak_variants(value[::-1]))
    seeds.extend(_asset_variants(value))
    seeds.extend(_asset_variants(value[::-1]))
    seeds.extend(_niro_variants(value))
    seeds.extend(_niro_variants(value[::-1]))
    seeds.extend(_rsthd_variants(value))
    seeds.extend(_rsthd_variants(value[::-1]))
    seeds.extend(_adnw_variants(value))
    seeds.extend(_adnw_variants(value[::-1]))
    seeds.extend(_qwpr_variants(value))
    seeds.extend(_qwpr_variants(value[::-1]))
    seeds.extend(_whorf_variants(value))
    seeds.extend(_whorf_variants(value[::-1]))
    seeds.extend(_boo_variants(value))
    seeds.extend(_boo_variants(value[::-1]))
    seeds.extend(_hands_down_neu_variants(value))
    seeds.extend(_hands_down_neu_variants(value[::-1]))
    seeds.extend(_nerps_variants(value))
    seeds.extend(_nerps_variants(value[::-1]))
    seeds.extend(_nerts_variants(value))
    seeds.extend(_nerts_variants(value[::-1]))
    seeds.extend(_megamak_variants(value))
    seeds.extend(_megamak_variants(value[::-1]))
    seeds.extend(_sertain_variants(value))
    seeds.extend(_sertain_variants(value[::-1]))
    seeds.extend(_aest_variants(value))
    seeds.extend(_aest_variants(value[::-1]))
    seeds.extend(_calemog_variants(value))
    seeds.extend(_calemog_variants(value[::-1]))
    seeds.extend(_crest_variants(value))
    seeds.extend(_crest_variants(value[::-1]))
    seeds.extend(_dvarf_variants(value))
    seeds.extend(_dvarf_variants(value[::-1]))
    seeds.extend(_hands_right_variants(value))
    seeds.extend(_hands_right_variants(value[::-1]))
    seeds.extend(_hands_up_variants(value))
    seeds.extend(_hands_up_variants(value[::-1]))
    seeds.extend(_sunntig_variants(value))
    seeds.extend(_sunntig_variants(value[::-1]))
    seeds.extend(_ctgap_variants(value))
    seeds.extend(_ctgap_variants(value[::-1]))
    seeds.extend(_siuol_variants(value))
    seeds.extend(_siuol_variants(value[::-1]))

    def add_decoded(text):
        seeds.append(text)
        seeds.append(text[::-1])
        seeds.append(_atbash(text))
        seeds.append(_atbash(text[::-1]))
        seeds.extend(_caesar_shifts(text))
        seeds.extend(_caesar_shifts(text[::-1]))
        seeds.extend(_keyboard_shifts(text))
        seeds.extend(_keyboard_shifts(text[::-1]))
        seeds.extend(_dvorak_variants(text))
        seeds.extend(_dvorak_variants(text[::-1]))
        seeds.extend(_colemak_variants(text))
        seeds.extend(_colemak_variants(text[::-1]))
        seeds.extend(_workman_variants(text))
        seeds.extend(_workman_variants(text[::-1]))
        seeds.extend(_qwertz_variants(text))
        seeds.extend(_qwertz_variants(text[::-1]))
        seeds.extend(_azerty_variants(text))
        seeds.extend(_azerty_variants(text[::-1]))
        seeds.extend(_norman_variants(text))
        seeds.extend(_norman_variants(text[::-1]))
        seeds.extend(_halmak_variants(text))
        seeds.extend(_halmak_variants(text[::-1]))
        seeds.extend(_engram_variants(text))
        seeds.extend(_engram_variants(text[::-1]))
        seeds.extend(_engram_en_variants(text))
        seeds.extend(_engram_en_variants(text[::-1]))
        seeds.extend(_graphite_variants(text))
        seeds.extend(_graphite_variants(text[::-1]))
        seeds.extend(_canary_variants(text))
        seeds.extend(_canary_variants(text[::-1]))
        seeds.extend(_apt_variants(text))
        seeds.extend(_apt_variants(text[::-1]))
        seeds.extend(_colemak_dh_variants(text))
        seeds.extend(_colemak_dh_variants(text[::-1]))
        seeds.extend(_neo_variants(text))
        seeds.extend(_neo_variants(text[::-1]))
        seeds.extend(_sturdy_variants(text))
        seeds.extend(_sturdy_variants(text[::-1]))
        seeds.extend(_bepo_variants(text))
        seeds.extend(_bepo_variants(text[::-1]))
        seeds.extend(_qgmlwy_variants(text))
        seeds.extend(_qgmlwy_variants(text[::-1]))
        seeds.extend(_qfmlwy_variants(text))
        seeds.extend(_qfmlwy_variants(text[::-1]))
        seeds.extend(_qgmlwb_variants(text))
        seeds.extend(_qgmlwb_variants(text[::-1]))
        seeds.extend(_mtgap_variants(text))
        seeds.extend(_mtgap_variants(text[::-1]))
        seeds.extend(_beakl_variants(text))
        seeds.extend(_beakl_variants(text[::-1]))
        seeds.extend(_capewell_variants(text))
        seeds.extend(_capewell_variants(text[::-1]))
        seeds.extend(_arensito_variants(text))
        seeds.extend(_arensito_variants(text[::-1]))
        seeds.extend(_klausler_variants(text))
        seeds.extend(_klausler_variants(text[::-1]))
        seeds.extend(_isrt_variants(text))
        seeds.extend(_isrt_variants(text[::-1]))
        seeds.extend(_gallium_variants(text))
        seeds.extend(_gallium_variants(text[::-1]))
        seeds.extend(_semimak_jq_variants(text))
        seeds.extend(_semimak_jq_variants(text[::-1]))
        seeds.extend(_recurva_variants(text))
        seeds.extend(_recurva_variants(text[::-1]))
        seeds.extend(_soul_variants(text))
        seeds.extend(_soul_variants(text[::-1]))
        seeds.extend(_semimak_variants(text))
        seeds.extend(_semimak_variants(text[::-1]))
        seeds.extend(_minimak_variants(text))
        seeds.extend(_minimak_variants(text[::-1]))
        seeds.extend(_asset_variants(text))
        seeds.extend(_asset_variants(text[::-1]))
        seeds.extend(_niro_variants(text))
        seeds.extend(_niro_variants(text[::-1]))
        seeds.extend(_rsthd_variants(text))
        seeds.extend(_rsthd_variants(text[::-1]))
        seeds.extend(_adnw_variants(text))
        seeds.extend(_adnw_variants(text[::-1]))
        seeds.extend(_qwpr_variants(text))
        seeds.extend(_qwpr_variants(text[::-1]))
        seeds.extend(_whorf_variants(text))
        seeds.extend(_whorf_variants(text[::-1]))
        seeds.extend(_boo_variants(text))
        seeds.extend(_boo_variants(text[::-1]))
        seeds.extend(_hands_down_neu_variants(text))
        seeds.extend(_hands_down_neu_variants(text[::-1]))
        seeds.extend(_nerps_variants(text))
        seeds.extend(_nerps_variants(text[::-1]))
        seeds.extend(_nerts_variants(text))
        seeds.extend(_nerts_variants(text[::-1]))
        seeds.extend(_megamak_variants(text))
        seeds.extend(_megamak_variants(text[::-1]))
        seeds.extend(_sertain_variants(text))
        seeds.extend(_sertain_variants(text[::-1]))
        seeds.extend(_aest_variants(text))
        seeds.extend(_aest_variants(text[::-1]))
        seeds.extend(_calemog_variants(text))
        seeds.extend(_calemog_variants(text[::-1]))
        seeds.extend(_crest_variants(text))
        seeds.extend(_crest_variants(text[::-1]))
        seeds.extend(_dvarf_variants(text))
        seeds.extend(_dvarf_variants(text[::-1]))
        seeds.extend(_hands_right_variants(text))
        seeds.extend(_hands_right_variants(text[::-1]))
        seeds.extend(_hands_up_variants(text))
        seeds.extend(_hands_up_variants(text[::-1]))
        seeds.extend(_sunntig_variants(text))
        seeds.extend(_sunntig_variants(text[::-1]))
        seeds.extend(_ctgap_variants(text))
        seeds.extend(_ctgap_variants(text[::-1]))
        seeds.extend(_siuol_variants(text))
        seeds.extend(_siuol_variants(text[::-1]))

    for source in (value, _atbash(value),
                   *_caesar_shifts(value),
                   *_keyboard_shifts(value),
                   *_dvorak_variants(value),
                   *_colemak_variants(value),
                   *_workman_variants(value),
                   *_qwertz_variants(value),
                   *_azerty_variants(value),
                   *_norman_variants(value),
                   *_halmak_variants(value),
                   *_engram_variants(value),
                   *_engram_en_variants(value),
                   *_graphite_variants(value),
                   *_canary_variants(value),
                   *_apt_variants(value),
                   *_colemak_dh_variants(value),
                   *_neo_variants(value),
                   *_sturdy_variants(value),
                   *_bepo_variants(value),
                   *_qgmlwy_variants(value),
                   *_qfmlwy_variants(value),
                   *_qgmlwb_variants(value),
                   *_mtgap_variants(value),
                   *_beakl_variants(value),
                   *_capewell_variants(value),
                   *_arensito_variants(value),
                   *_klausler_variants(value),
                   *_isrt_variants(value),
                   *_gallium_variants(value),
                   *_semimak_jq_variants(value),
                   *_recurva_variants(value),
                   *_soul_variants(value),
                   *_semimak_variants(value),
                   *_minimak_variants(value),
                   *_asset_variants(value),
                   *_niro_variants(value),
                   *_rsthd_variants(value),
                   *_adnw_variants(value),
                   *_qwpr_variants(value),
                   *_whorf_variants(value),
                   *_boo_variants(value),
                   *_hands_down_neu_variants(value),
                   *_nerps_variants(value),
                   *_nerts_variants(value),
                   *_megamak_variants(value),
                   *_sertain_variants(value),
                   *_aest_variants(value),
                   *_calemog_variants(value),
                   *_crest_variants(value),
                   *_dvarf_variants(value),
                   *_hands_right_variants(value),
                   *_hands_up_variants(value),
                   *_sunntig_variants(value),
                   *_ctgap_variants(value),
                   *_siuol_variants(value)):
        for text in _base64_decoded_texts(source):
            add_decoded(text)
            for nested in _hex_decoded_texts(text):
                add_decoded(nested)
            for nested in _base62_decoded_texts(text):
                add_decoded(nested)
            for nested in _base32_decoded_texts(text):
                add_decoded(nested)
            for nested in _base58_decoded_texts(text):
                add_decoded(nested)
            for nested in _base85_decoded_texts(text):
                add_decoded(nested)
            for nested in _base45_decoded_texts(text):
                add_decoded(nested)
            for nested in _base36_decoded_texts(text):
                add_decoded(nested)
            for nested in _base26_decoded_texts(text):
                add_decoded(nested)
        for text in _hex_decoded_texts(source):
            add_decoded(text)
            for nested in _base64_decoded_texts(text):
                add_decoded(nested)
            for nested in _base62_decoded_texts(text):
                add_decoded(nested)
            for nested in _base32_decoded_texts(text):
                add_decoded(nested)
            for nested in _base58_decoded_texts(text):
                add_decoded(nested)
            for nested in _base85_decoded_texts(text):
                add_decoded(nested)
            for nested in _base45_decoded_texts(text):
                add_decoded(nested)
            for nested in _base36_decoded_texts(text):
                add_decoded(nested)
            for nested in _base26_decoded_texts(text):
                add_decoded(nested)
        for text in _base32_decoded_texts(source):
            add_decoded(text)
            for nested in _base64_decoded_texts(text):
                add_decoded(nested)
            for nested in _base62_decoded_texts(text):
                add_decoded(nested)
            for nested in _hex_decoded_texts(text):
                add_decoded(nested)
            for nested in _base58_decoded_texts(text):
                add_decoded(nested)
            for nested in _base85_decoded_texts(text):
                add_decoded(nested)
            for nested in _base45_decoded_texts(text):
                add_decoded(nested)
            for nested in _base36_decoded_texts(text):
                add_decoded(nested)
            for nested in _base26_decoded_texts(text):
                add_decoded(nested)
        for text in _base58_decoded_texts(source):
            add_decoded(text)
            for nested in _base64_decoded_texts(text):
                add_decoded(nested)
            for nested in _base62_decoded_texts(text):
                add_decoded(nested)
            for nested in _hex_decoded_texts(text):
                add_decoded(nested)
            for nested in _base32_decoded_texts(text):
                add_decoded(nested)
            for nested in _base85_decoded_texts(text):
                add_decoded(nested)
            for nested in _base45_decoded_texts(text):
                add_decoded(nested)
            for nested in _base36_decoded_texts(text):
                add_decoded(nested)
            for nested in _base26_decoded_texts(text):
                add_decoded(nested)
        for text in _base85_decoded_texts(source):
            add_decoded(text)
            for nested in _base64_decoded_texts(text):
                add_decoded(nested)
            for nested in _base62_decoded_texts(text):
                add_decoded(nested)
            for nested in _hex_decoded_texts(text):
                add_decoded(nested)
            for nested in _base32_decoded_texts(text):
                add_decoded(nested)
            for nested in _base58_decoded_texts(text):
                add_decoded(nested)
            for nested in _base45_decoded_texts(text):
                add_decoded(nested)
            for nested in _base36_decoded_texts(text):
                add_decoded(nested)
            for nested in _base26_decoded_texts(text):
                add_decoded(nested)
        for text in _base45_decoded_texts(source):
            add_decoded(text)
            for nested in _base64_decoded_texts(text):
                add_decoded(nested)
            for nested in _base62_decoded_texts(text):
                add_decoded(nested)
            for nested in _hex_decoded_texts(text):
                add_decoded(nested)
            for nested in _base32_decoded_texts(text):
                add_decoded(nested)
            for nested in _base58_decoded_texts(text):
                add_decoded(nested)
            for nested in _base85_decoded_texts(text):
                add_decoded(nested)
            for nested in _base36_decoded_texts(text):
                add_decoded(nested)
            for nested in _base26_decoded_texts(text):
                add_decoded(nested)
        for text in _base62_decoded_texts(source):
            add_decoded(text)
            for nested in _base64_decoded_texts(text):
                add_decoded(nested)
            for nested in _hex_decoded_texts(text):
                add_decoded(nested)
            for nested in _base32_decoded_texts(text):
                add_decoded(nested)
            for nested in _base58_decoded_texts(text):
                add_decoded(nested)
            for nested in _base85_decoded_texts(text):
                add_decoded(nested)
            for nested in _base45_decoded_texts(text):
                add_decoded(nested)
            for nested in _base36_decoded_texts(text):
                add_decoded(nested)
            for nested in _base26_decoded_texts(text):
                add_decoded(nested)
        for text in _base36_decoded_texts(source):
            add_decoded(text)
            for nested in _base64_decoded_texts(text):
                add_decoded(nested)
            for nested in _hex_decoded_texts(text):
                add_decoded(nested)
            for nested in _base32_decoded_texts(text):
                add_decoded(nested)
            for nested in _base58_decoded_texts(text):
                add_decoded(nested)
            for nested in _base85_decoded_texts(text):
                add_decoded(nested)
            for nested in _base45_decoded_texts(text):
                add_decoded(nested)
            for nested in _base62_decoded_texts(text):
                add_decoded(nested)
            for nested in _base26_decoded_texts(text):
                add_decoded(nested)
        for text in _base26_decoded_texts(source):
            add_decoded(text)
            for nested in _base64_decoded_texts(text):
                add_decoded(nested)
            for nested in _hex_decoded_texts(text):
                add_decoded(nested)
            for nested in _base32_decoded_texts(text):
                add_decoded(nested)
            for nested in _base58_decoded_texts(text):
                add_decoded(nested)
            for nested in _base85_decoded_texts(text):
                add_decoded(nested)
            for nested in _base45_decoded_texts(text):
                add_decoded(nested)
            for nested in _base62_decoded_texts(text):
                add_decoded(nested)
            for nested in _base36_decoded_texts(text):
                add_decoded(nested)
    variants = []
    seen = set()
    for seed in seeds:
        current = seed
        chain = [seed]
        for _ in range(3):
            decoded = html.unescape(unquote(_unicode_fold(current)))
            if decoded == current:
                break
            chain.append(decoded)
            current = decoded
        for variant in chain:
            if variant not in seen:
                seen.add(variant)
                variants.append(variant)
    return variants


def find_identifier_values(record: dict) -> dict:
    """Scan a record's string values for identifier-shaped patterns.

    Returns {field: [category, ...]} for every field whose value
    contains an SSN-, email-, phone-, URL-, IP-, or MAC-shaped substring
    (categories in IDENTIFIER_VALUE_CATEGORIES order); fields with
    no hit, and non-string values, are omitted. Only field names
    and categories are reported, never the matched text, so the
    result is safe to log. This complements column-name stripping:
    it catches identifiers hiding in free-text fields under names
    nobody listed. Common email obfuscations (spaced, bracketed,
    word-form), HTML-entity-encoded, percent-encoded (incl.
    double-encoded and mixed), Unicode-folded (fullwidth,
    circled-digit, zero-width-split), reversed,
    Caesar-shifted at any shift (incl. ROT13),
    base64-encoded (incl. URL-safe, unpadded, and double-encoded),
    and hex-encoded (incl. byte-pair, "\\x"-escape, and
    double-encoded) forms match, including a Caesar shift
    applied to a base64/hex token after encoding,
    Atbash-mirrored forms, including a mirror applied to a
    base64/hex token after encoding, and QWERTY
    keyboard-shifted forms one key left or right, including a
    shift applied to a hex token after encoding, and
    Dvorak-layout forms in either direction, including a
    layout transform applied to a hex token after encoding,
    and Colemak-layout forms in either direction, including
    a Colemak transform applied to a hex token after
    encoding, and Workman-layout forms in either direction,
    including a Workman transform applied to a hex token
    after encoding, and QWERTZ-layout forms in either
    direction, including base64/hex-encoded QWERTZ forms,
    and AZERTY-layout forms in either direction, including
    base64/hex-encoded AZERTY forms and a QWERTY->AZERTY
    transform applied to a base64/hex token after encoding
    (AZERTY->QWERTY digit forms containing "6" are
    ambiguous with the hyphen and are not claimed), and
    Norman-layout forms in either direction, including a
    Norman transform applied to a hex token after encoding,
    and Halmak-, Engram- (original v2.0), Engram-en- (2025
    rebuild), Graphite-, Canary-, APT-, and
    Colemak-DH-, Neo-, Sturdy-, BÉPO-, QGMLWY-,
    QFMLWY-, QGMLWB-, MTGAP-, BEAKL-, Capewell-,
    Arensito-, Klausler-, ISRT-, Gallium-, Semimak JQ-,
    Recurva-, Soul-, Semimak-original-, Minimak-
    (4-, 8-, and 12-key variants), Asset-, Niro-,
    RSTHD-, AdNW-, Qwpr-, Whorf-, Boo-, Hands Down
    Neu-, Nerps-, and Nerts-layout forms in
    either
    direction,
    including a
    layout transform applied to a hex token after
    encoding (and, for Neo, a QWERTY->Neo transform after
    base64 encoding, and for QFMLWY and the 4- and
    8-key Minimak variants a transform after base64
    encoding in either direction; BÉPO->QWERTY
    digit forms are ambiguous where a hyphen lands as
    "8" and are not claimed);
    it is still a safety net, not a proof —
    other split or encoded identifiers (e.g. a transform on
    another keyboard layout, such as Malt/Maltron, whose
    thumb-key E has no standard-keyboard form)
    will not match.
    """
    hits = {}
    for field, value in record.items():
        if not isinstance(value, str):
            continue
        variants = _decoded_variants(value)
        found = [name for name, pattern in _IDENTIFIER_VALUE_PATTERNS
                 if any(pattern.search(variant)
                        or (name == "email"
                            and _contains_email(variant))
                        or (name == "ip_address"
                            and _contains_ipv6(variant))
                        for variant in variants)]
        if found:
            hits[field] = found
    return hits


def safe_diagnosis_code(value):
    """Return a diagnosis code safe to carry into governed output.

    diagnosis_code is the one free-text-ish field the governed
    record keeps, so it is also where an identifier can hide: a
    value like "SSN 123-45-6789" or an email address must never
    govern or export just because its column name was allowed.
    Returns "" for a missing/empty code, the code itself (an int
    code as its decimal string form) when it carries no
    identifier-shaped pattern, and None when the value is unusable
    (bool/list/dict/bytes/float) or identifier-shaped — callers
    quarantine or blank it, never pass it through.
    """
    if value is None or value == "":
        return ""
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        return None
    code = value if isinstance(value, str) else str(value)
    # Trim like every other field (the CSV reader trims values;
    # member_id hashes trimmed): a padded code governed verbatim
    # (" E11.9\n", tabs and all) and a spaces-only code governed
    # as "   " instead of the empty code a missing one yields.
    # Interior whitespace stays part of the code.
    code = code.strip()
    if not code:
        return ""
    if find_identifier_values({"diagnosis_code": code}):
        return None
    return code


def safe_harbor_record(record: dict, scan_values: bool = False) -> dict:
    """Return a Safe Harbor-generalized copy of a record.

    Columns named in SAFE_HARBOR_STRIP_COLUMNS are stripped
    (case-insensitive), zip_code/postal_code are reduced to three
    digits, every date field (any ``*_date`` column, plus dob /
    date_of_birth) is replaced by its year (``service_date`` ->
    ``service_year``, ``dob`` -> ``birth_year``), and age is
    aggregated above 89. State is kept, as Safe Harbor allows it.
    The input dict is not mutated. Invalid ZIP/date/age values
    raise ValueError (fail closed) rather than passing through.

    With scan_values=True, the generalized record's remaining
    string values are also scanned with find_identifier_values and
    any identifier-shaped hit raises ValueError naming the field
    and category (never the matched text) — so an SSN or phone
    number hiding in a free-text notes field fails closed instead
    of governing.
    """
    out = {k: v for k, v in record.items()
           if str(k).lower() not in SAFE_HARBOR_STRIP_COLUMNS}

    def _blank(value):
        # Optional-field blank means absent, None, "", or
        # whitespace-only: the CSV reader trims every value, so a
        # spaces-only optional field arrives as "" (omitted) from
        # CSV but quarantined the whole claim as
        # deidentification_failed from a padding direct-API feed,
        # while a padded/spaces-only state governed verbatim.
        return value is None or (
            isinstance(value, str) and not value.strip())

    if "state" in out:
        if _blank(out["state"]):
            del out["state"]
        elif isinstance(out["state"], str):
            out["state"] = out["state"].strip()
    for field in ("zip_code", "postal_code", "zip"):
        if field in out:
            if _blank(out[field]):
                del out[field]
            else:
                # No truthiness gate: a falsy non-blank ZIP (0,
                # False from a JSON feed) previously passed
                # through ungeneralized instead of failing closed
                # in generalize_zip like any other bad ZIP.
                out[field] = generalize_zip(out[field])
    for field in list(out):
        lower = str(field).lower()
        if lower in _EXTRA_DATE_COLUMNS:
            year_field = _EXTRA_DATE_COLUMNS[lower]
        elif lower.endswith("_date"):
            year_field = lower[:-len("_date")] + "_year"
        else:
            continue
        value = out.pop(field)
        if _blank(value):
            continue
        if year_field in out:
            raise ValueError(
                f"both {field!r} and {year_field!r} present; "
                "refusing to guess which year to keep")
        out[year_field] = date_to_year(value)
    if "age" in out:
        if _blank(out["age"]):
            del out["age"]
        else:
            out["age"] = generalize_age(out["age"])
    if scan_values:
        hits = find_identifier_values(out)
        if hits:
            detail = "; ".join(
                f"{field}: {', '.join(categories)}"
                for field, categories in sorted(hits.items()))
            raise ValueError(
                "identifier-shaped value(s) in generalized record "
                f"({detail}); refusing to pass through")
    return out
