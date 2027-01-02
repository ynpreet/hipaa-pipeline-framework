# hipaa-pipeline-framework

Reusable, HIPAA-oriented building blocks for healthcare data pipelines,
distilled from the generic patterns in "Data Engineering for Healthcare:
Building HIPAA-Ready Data Pipelines" (book manuscript by Preet Mehta).

No employer data, no client details, no real patient data anywhere
in this repo. Demos use synthetic data only.

## Modules

- `hipaa_pipeline_framework/deidentification.py` — Safe Harbor style
  identifier handling: one-way member-ID hashing, identifier stripping,
  plus generalization helpers — `generalize_zip` (three digits, "000"
  for HHS-restricted prefixes), `date_to_year` (year only),
  `generalize_age` (over 89 aggregated to "90+"), and
  `safe_harbor_record` applying all of them to a record copy — it
  also strips the other Safe Harbor identifier categories under
  their usual column names (`SAFE_HARBOR_STRIP_COLUMNS`: names,
  geography below state, phone/fax, email, SSN, record/account/
  license numbers, vehicle/device IDs, URLs, IPs, biometrics,
  photos; matched case-insensitively, state kept) and reduces
  every date field (`admission_date`, `dob`, ...) to its year.
  `find_identifier_values` additionally scans string *values* for
  identifier-shaped patterns (SSN incl. dot/en-dash separators,
  email incl. spaced/bracketed/word-form obfuscations
  ("jane [at] example [dot] com") and HTML-entity-encoded forms
  ("jane&#64;example.com", incl. double-encoded) and
  percent-encoded forms ("jane%40example.com", incl.
  double-encoded and mixed entity/percent), Unicode-folded
  forms (fullwidth, circled digits, zero-width-split), and
  reversed forms ("moc.elpmaxe@enaj", "9876-54-321"),
  Caesar-shifted forms at any shift ("kwwsv://hadpsoh.frp",
  incl. ROT13), base64-encoded forms
  ("amFuZUBleGFtcGxlLmNvbQ==", incl. URL-safe, unpadded, and
  double-encoded), hex-encoded forms
  ("6a616e65406578616d706c652e636f6d", incl. spaced/colon/hyphen
  byte pairs, "\x" escapes, and double-encoded), and
  base32-encoded forms ("NJQW4ZKAMV4GC3LQNRSS4Y3PNU======",
  incl. base32hex alphabet, lowercase, unpadded, and
  double-encoded), base58-encoded forms
  ("E8ucQ83yR94s3GJMCyFyRE", Bitcoin alphabet, incl.
  double-encoded and reversed-token forms), and
  base85-encoded forms ("YGH0=KxKGgZE$R5E@N+P" in the
  RFC 1924 alphabet, the Ascii85 form of the same email,
  incl. double-encoded and reversed-token forms), and
  base45-encoded forms ("8KD1/DF68$9FQ$DTVD+%5+3E",
  RFC 9285 alphabet, incl. double-encoded and
  reversed-token forms), and base62-encoded forms
  ("3EjiCE5PqBH2FWBbhjaGs9", both common alphabet
  orderings, incl. double-encoded and reversed-token
  forms), and base36-encoded forms
  ("6aq6y5ayucfmuzlot6gl7idf1", digits/lowercase
  alphabet, case-insensitive, incl. double-encoded and
  reversed-token forms), and base26-encoded forms
  ("wzfmzsotrpfhiwqetgfniigmtyr", letters-only alphabet,
  case-insensitive, incl. double-encoded and
  reversed-token forms), incl. a Caesar shift applied to a
  base64/hex/base32/base58/base85/base45/base62/base36/base26 token
  after encoding,
  and Atbash-mirrored forms ("sggkh://vcznkov.xln",
  "qzmv wlg wlv zg vcznkov wlg xln"), incl. a mirror applied
  to a base64/hex token after encoding, and QWERTY
  keyboard-shifted forms one key left or right
  ("jyy[d://rcs,[;r/vp,", "ksmr fpy fpr sy rcs,[;r fpy vp,"),
  incl. a shift applied to a hex token after encoding, and
  Dvorak-layout forms in either direction
  ("dyylo:zz.qamln.vjrm", "hab. ery er. ay .qamln. ery jrm"),
  incl. a layout transform applied to a hex token after
  encoding, and Colemak-layout forms in either direction
  ("hgg;r://fxam;if.cym", "nakf syg syf ag fxam;if syg cym"),
  incl. a Colemak transform applied to a hex token after
  encoding, and Workman-layout forms in either direction
  ("ybb;s://rxal;or.mpl", "nakr hpb hpr ab rxal;or hpb mpl"),
  incl. a Workman transform applied to a hex token after
  encoding, and QWERTZ-layout forms in either direction
  ("123ß45ß6789", "123/45/6789"), incl. base64/hex-encoded
  QWERTZ forms, and AZERTY-layout forms in either direction
  ("&é\")'()-è_ç", "12364567890"), incl. base64/hex-encoded
  AZERTY forms and a QWERTY->AZERTY transform applied to a
  base64/hex token after encoding (AZERTY->QWERTY digit
  forms containing "6" are ambiguous with the hyphen and
  are not claimed), and Norman-layout forms in either
  direction ("ykk;s://mj-corprc.dxam;od.lfg/vrsrk",
  "napd elk eld ak dxam;od elk clm"), incl. a Norman
  transform applied to a hex token after encoding, and
  Halmak-layout forms in either direction
  (".zzjh:yypf-vouguvkrmspjorkdb,ycuhuz",
  "asgr ndz ndr sz rmspjor ndz vdp"), incl. a Halmak
  transform applied to a hex token after encoding, and
  Engram-layout forms in either direction (original Engram
  v2.0, 2021; ".''vi:pprg]jsd?djfoxcrvsofwu,pkdid'",
  "hc?o ew' ewo c' oxcrvso ew' jwr",
  "hc?ofewo@oxcrvsofjwr"), incl. an Engram transform
  applied to a hex token after encoding, and
  Engram-en-layout forms in either direction (the 2025
  rebuild, a different layout with the same name;
  ".''vi:ppmk]xsn?nxfojhmvsofgu,pwnin'",
  "th?o ag' ago h' ojhmvso ag' xgm",
  "th?ofago@ojhmvsofxgm"), incl. an Engram-en transform
  applied to a hex token after encoding, and
  Graphite-layout forms in either direction
  ("yzzjr://p'[meokom-dxnpjed-uwg/coroz",
  "hnkd tuz tud nz dxnpjed tuz mup"), incl. a Graphite
  transform applied to a hex token after encoding, and
  Canary-layout forms in either direction (standard
  row-staggered, angle-mod bottom row;
  "fkk;r:..hz-diomod,yvch;iy,upb.gorok",
  "ncmy suk suy ck yvch;iy suk duh"), incl. a Canary
  transform applied to a hex token after encoding, and
  APT-layout forms in either direction (APT v3, official
  angle-mod form; "jbbys://,g-pauzup'dmr,yad'ofk/vusub",
  "nrzd tob tod rb dmr,yad tob po,"), incl. an APT
  transform applied to a hex token after encoding, and
  Colemak-DH-layout forms in either direction (unified
  Colemak-DH, ANSI angle-mod bottom row;
  "mbb;r://hj-diukud.fcah;if.ypg/vurub",
  "nakf syb syf ab fcah;if syb dyh"), incl. a Colemak-DH
  transform applied to a hex token after encoding, and
  Neo-layout forms (Neo 2 letter rows aligned to ANSI
  QWERTY positions; "swwqi:jjnubl-afl.löumqtl.äfmjpgigwi",
  "nubl afw afl uw löumqtl afw äfm"), incl. a Neo transform
  applied to a hex token after encoding in either
  direction and a QWERTY->Neo transform applied to a
  base64 token after encoding, and Sturdy-layout forms
  in either direction (angle-mod bottom row;
  ".ppjt:,,hx-geobog;lqshjel;ucy,wotop",
  "nsbl rul sp lqshjel rup guh"), incl. a Sturdy
  transform applied to a hex token after encoding, and
  BÉPO-layout forms in either direction (French
  ergonomic rows aligned to ANSI QWERTY positions;
  "cèèju:ffxrd'dx=pyaqjrphlo,f.dudè",
  "ta'p ilp aè pyaqjrp ilè xlq"), incl. a BÉPO transform
  applied to a hex token after encoding, and
  QGMLWY-layout forms in either direction (Carpalx
  QGMLWY, ZXCV shortcuts preserved;
  "iww;s://adkm-tbm.mxdp;om.cbp/;blwdo",
  "adkm tbm dw mxdp;om tbw cbp"), incl. a QGMLWY
  transform applied to a hex token after encoding,
  and QFMLWY-layout forms in either direction (Carpalx
  QFMLWY, only letter keys move;
  "iwwjs://adpm-tbm.mvdkjhm.gbk/jblwdh",
  "adpm tbm dw mvdkjhm tbw gbk"), incl. a QFMLWY
  transform applied to a base64 or hex token after
  encoding in either direction, and QGMLWB-layout
  forms in either direction (Carpalx QGMLWB, the
  Colemak-like full optimization;
  "iww;s://adkm-tvm.mxdp;om.cvp/;vlwdo",
  "adkm tvm dw mxdp;om tvw cvp"), incl. a QGMLWB
  transform applied to a hex token after encoding,
  and MTGAP-layout forms in either direction (Michael
  Dickens's MTGAP, punctuation optimized too;
  "mjjwn:xxhibo-ecovozifwsov/cfxhiboeco",
  "hibo eco ij ozifwso ecj /cf"), incl. an MTGAP
  transform applied to a hex token after encoding, and
  BEAKL-layout forms in either direction (BEAKL 15,
  vowels left / consonants right;
  "dxxzi:vvmh-,nrwr,po/ymznopfu.vkrirx",
  "sywo efx efo yx o/ymzno efx ,fm"), incl. a BEAKL
  transform applied to a hex token after encoding, and
  Capewell-layout forms in either direction (Michael
  Capewell's evolved Capewell 0.9.3, ZXCV shortcuts kept
  near their QWERTY spots;
  "bffqe:''takw[ruw,wzamqiw,udg'qaflwkf",
  "takw ruw af wzamqiw ruf udg"), incl. a Capewell
  transform applied to a hex token after encoding, and
  Arensito-layout forms in either direction (Håkon
  Hallingstad's Arensito, named for its home row, ANSI
  adaptation;
  "g;;kr:xxsav,-ed,m,wackt,mdpbxsav,ed,",
  "sav, ed, a; ,wackt, ed; .dc"), incl. an Arensito
  transform applied to a hex token after encoding, and
  Klausler-layout forms in either direction (Peter M.
  Klausler's Evolved layout, a.k.a. K,UYP;
  "rppca:jjnoxu-efubu.ovchub'fvj;mamp",
  "noxu efu op u.ovchu efp 'fv"), incl. a Klausler
  transform applied to a hex token after encoding, and
  ISRT-layout forms in either direction (ISRT, named for
  its home row, ANSI no-angle-mod form;
  "pkk's:xxnibl-r,l.lvih'al.w,hxslwmlk",
  "nibl r,l ik lvih'al r,k w,h"), incl. an ISRT
  transform applied to a hex token after encoding, and
  Gallium-layout forms in either direction (Gallium v2 /
  row-staggered form by GalileoBlues;
  "yvv,r:..hnkd-tud;dqnp,ed;mup.sueeulf,",
  "hnkd tud nv dqnp,ed tuv mup"), incl. a Gallium
  transform applied to a hex token after encoding, and
  Semimak JQ-layout forms in either direction (Semimak
  by Semi, JQ variant; "czzyr://docp-noh.hjsgyah.bog/
  yvotuah", "docp noh sz hjsgyah noz bog"), incl. a
  Semimak JQ transform applied to a hex token after
  encoding, and Recurva-layout forms in either direction
  (Recurva by GalileoBlues, 2023, full stop on the home
  row; ".vvyn:,,ldlwdp-dxslyad'kol,ysvudmvn",
  "hsmd tov tod sv dxslyad tov kol"), incl. a Recurva
  transform applied to a hex token after encoding, and
  Soul-layout forms in either direction (Soul, formerly
  Solemak, from the Symmetric Typing Project;
  "fpp;s://lxah;il.cyh/;apulbp",
  "nabl ryp ryl ap lxah;il ryp cyh"), incl. a Soul
  transform applied to a hex token after encoding, and
  Semimak-original-layout forms in either direction
  (Semimak by Semi, 2021 original, before the JQ cycle;
  "czzyr://dsph-noh.h'sgyah.ovk/yszuhpz",
  "dsph noh sz h'sgyah noz ovk"), incl. a Semimak
  transform applied to a hex token after encoding, and
  Minimak-layout forms in either direction (Ted
  Lilley's Minimak, 2012, 4-, 8-, and 12-key variants;
  "hkkps://my-coijic.dxampod.lrg/visik",
  "najd tlk tld ak dxampod tlk clm"), incl. a Minimak
  transform applied to a hex token after encoding and,
  for the 4- and 8-key variants, to a base64 token
  after encoding, and Asset-layout forms in either
  direction (David Piepgrass's Asset, 2006, named for
  its ASET home row;
  "hgg;s://my-coukuc.jxam;oj.lfd/vusug",
  "nakj elg elj ag jxam;oj elg clm"), incl. an Asset
  transform applied to a hex token after encoding,
  and Niro-layout forms in either direction (Niro, from
  the Symmetric Typing Project, Asset- and
  Colemak-inspired;
  "hpp;s://mj-crykyc.uxam;ru.ldg/vysyp",
  "naku elp elu ap uxam;ru elp clm"), incl. a Niro
  transform applied to a hex token after encoding,
  and RSTHD-layout forms in either direction (Simon
  Zeng's RSTHD, 2016, author's ANSI version;
  "mkk;s://wz[gioxog.yvrw;iy.ufd/posok",
  "nrxy tuk tuy rk yvrw;iy tuk guw"), incl. an RSTHD
  transform applied to a hex or base64 token after
  encoding, and AdNW-layout forms in either direction
  (AdNW, "Aus der Neo-Welt", German/English optimised;
  "djjfi:zzpv--ncbc-mqyhpfnqml.oz,cicj",
  "thbq elj elq hj qyhpfnq elj -lp"), incl. an AdNW
  transform applied to a hex token after encoding, and
  Qwpr-layout forms in either direction (Jameson
  Quinn's Qwpr, 2013, only 11 letter keys move from
  QWERTY; "hff;s://my-cokjkc.pxam;op.lrg/vkskf",
  "najp dlf dlp af pxam;op dlf clm"), incl. a Qwpr
  transform applied to a hex token after encoding, and
  Whorf-layout forms in either direction (Whorf, 2021;
  "gmm,r:..cv-beopob;hjsc,eh;udk.zorom",
  "ysph num nuh sm hjsc,eh num buc"), incl. a Whorf
  transform applied to a hex token after encoding,
  and Boo-layout forms in either direction (Boo, 2021;
  "bvvyo:jjhq['rdpd'kuxahyruk'lhjwdodv",
  "napu elv elu av uxahyru elv 'lh"), incl. a Boo
  transform applied to a hex token after encoding,
  and Hands Down Neu-layout forms in either direction
  (Alan Reiser's Hands Down family, Neu 2021;
  ",vv\'s:kkar-m=n"mymcru\'imyl"uk\'p"tqim",
  "ar-m n"v n"m rv mcru\'im n"v l"u"), incl. a Hands
  Down Neu transform applied to a hex token after
  encoding, and Nerps-layout forms in either direction
  (Nerps, AKL registries;
  "yvv;r:..fz-miobom,djnf;id,upg.corov",
  "hnbd tuv tud nv djnf;id tuv muf"), incl. a Nerps
  transform applied to a hex token after encoding,
  and Nerts-layout forms in either direction
  (Nerts, AKL registries, Nerps' sibling;
  "yxx;r:..djnf;id,muf.;nxodbx",
  "hnbd tux tud nx djnf;id tux muf"), incl. a Nerts
  transform applied to a hex token after encoding,
  and Megamak-layout forms in either direction
  (Megamak, AKL registries under Smudge;
  "bkk;r:..yvch;iy,duh.dupkcdk",
  "nubp suk suy ck yvch;iy suk duh"), incl. a Megamak
  transform applied to a hex token after encoding,
  and Sertain-layout forms in either direction
  (Sertain, AKL registries under Smudge;
  "gvv;r:..djsc;id,muc.;ukvsi",
  "yugp tuv rcovg sv djsc;id tuv muc"), incl. a Sertain
  transform applied to a hex token after encoding,
  and Aest-layout forms in either direction
  (Aest, AKL registries under Smudge;
  "nrrqa:zz;o'cqv;kupczq'rg;dr",
  "tpnd ypr acgrn 'r ;o'cqv; ypr upc"), incl. an Aest
  transform applied to a hex token after encoding,
  and Calemog-layout forms in either direction
  (Calemog, AKL registries under Smudge;
  "bkk;r:..cjoh;ic,vyh.duruk",
  "nopc syk syc ok cjoh;ic syk vyh"), incl. a Calemog
  transform applied to a hex token after encoding,
  and Crest-layout forms in either direction
  (Crest, AKL registries under Oxey;
  "pkkyr:;;fxchyaf.voh;yodkca",
  "ncbf sok sof ck fxchyaf sok voh"), incl. a Crest
  transform applied to a hex token after encoding,
  and Dvarf-layout forms in either direction
  (Dvarf, AKL registries under Oxey;
  "lppfi:zzo.amfnox;rmzfrwpan",
  "hako erp ero ap o.amfno erp ;rm"), incl. a Dvarf
  transform applied to a hex token after encoding,
  and Hands right-layout forms in either direction
  (Hands right, AKL registries under Oxey;
  "pkkyr:;;cxnfyac.wof;wobknwk",
  "hnbc sok soc nk cxnfyac sok wof"), incl. a Hands
  right transform applied to a hex token after
  encoding,
  and Hands up-layout forms in either direction
  (Hands up, AKL registries under Oxey;
  "d,,pi:qqojhmprox'lmqph,dyhk",
  "thvo el, elo h, ojhmpro el, 'lm"), incl. a Hands
  up transform applied to a hex token after
  encoding,
  and Sunntig-layout forms in either direction
  (Sunntig, AKL registries under Oxey, made for
  Swiss German; ".ppüs:öörhjl-nulylfhcüilywucöühp.",
  "rhjl nup nul hp lfhcüil nup wuc"), incl. a Sunntig
  transform applied to a hex token after encoding,
  and CTGAP-layout forms in either direction
  (CTGAP, AKL registries under Colby;
  "yjj/n:..hrkl-tul,lbrd/il,mud./rjy",
  "hrkl tuj tul rj lbrd/il tuj mud"), incl. a CTGAP
  transform applied to a hex token after encoding,
  and Siuol-layout forms in either direction
  (Siuol, AKL registries under Boo;
  "bkkys:;;nrpl-tol,lwrfyal,vof;musuk",
  "nrpl tol rk lwrfyal tok vof"), incl. a Siuol
  transform applied to a hex token after encoding,
  phone, URL,
  IPv4 and IPv6 addresses — IPv6 candidates are
  validated with `ipaddress`, so times/ratios do not match — and
  MAC device identifiers in colon/hyphen/Cisco-dotted form; a bare
  12-hex run does not match)
  wherever they hide — e.g. inside a free-text notes field that
  column-name stripping cannot see into — reporting field +
  category only, never the matched text;
  `safe_harbor_record(..., scan_values=True)` fails closed on any
  hit. Invalid inputs raise ValueError instead of passing through
  ungeneralized.
  These implement individual Safe Harbor rules; they do not by
  themselves certify a dataset as de-identified.
- `hipaa_pipeline_framework/quality.py` — data-quality gates for
  claims-like records: required fields, real-calendar date validation
  (a non-string date quarantines instead of crashing the run; an
  unpadded date such as "2026-3-15" governs in canonical
  "2026-03-15" form and dedupes against it, even for direct-API
  records that bypass the CSV reader),
  positive finite amounts (NaN/inf/bool amounts quarantine, never
  govern; a huge int/Fraction amount too large for float quarantines
  as invalid_amount instead of crashing the run), member IDs as
  string or int (an int ID hashes as its
  decimal string form and dedupes with it, and a padded ID such as
  " M-100001 " hashes as its trimmed form and dedupes with it,
  even for direct-API records that bypass the CSV reader's value
  trimming; a blank or
  list/dict/bytes/bool/float ID, or a non-dict row, quarantines
  instead of governing under a hash of spaces or crashing;
  member_id 0 governs and dedupes with "0" — present-but-falsy
  required values reach their own gate, so a zero/False amount
  quarantines as invalid_amount and a zero/False date as
  unparseable_date, never mislabelled missing; a padded
  service_date such as " 2026-03-15 " trims and dedupes with
  its unpadded form, like the CSV reader's value trimming),
  dedupe,
  and a diagnosis-code gate (`safe_diagnosis_code`): the one
  free-text-ish field governed output keeps is scanned, so an
  identifier hiding in it ("SSN 123-45-6789", an email, a phone) or
  an unusable non-string/non-int code quarantines as
  deidentification_failed instead of governing verbatim (an int
  code governs as its decimal string form; a padded code
  trims, and a spaces-only code governs as the empty code);
  both CSV writers blank
  an unsafe code even in hand-built records that bypassed the gates.
  Failures are quarantined with a reason, never silently dropped.
- `hipaa_pipeline_framework/audit.py` — append-only JSON-lines audit
  trail for governed and quarantined records; every entry carries a
  UTC timestamp, `AuditLog.entries()` reads the trail back in
  order for review, and `AuditLog.summary()` tallies the trail by
  action and by quarantine reason. Entries are hash-chained
  (`prev_hash`/`entry_hash`, SHA-256 over canonical JSON) and
  `AuditLog.verify_chain()` reports the first edited, deleted, or
  reordered entry instead of reading a tampered trail back clean;
  pre-chain legacy entries chain forward from their digest, and
  appending to a corrupt trail is refused. Tamper-evidence, not
  tamper-proofing — production still needs retention, access
  control, and external anchoring.
- `hipaa_pipeline_framework/config.py` — pipeline config template
  with secure defaults (encryption at rest, audit on, quarantine on
  failure, no PHI in logs) plus validation that refuses insecure
  overrides. `governed_date_mode` picks governed-output date
  granularity: `"full"` (default) or `"year_only"` (Safe Harbor
  year-only `service_year`); `quarantine_date_mode` does the same
  for the exported quarantine CSV (full date for reviewer
  follow-up by default, year-only for external sharing);
  `governed_export_mode` picks the governed shape: `"standard"`
  (default) or `"safe_harbor"` (optional state/ZIP/age/admission/
  discharge/birth fields carried through `safe_harbor_record`
  generalized); `safe_harbor_value_scan` (default `False`) turns on
  the identifier-shaped value scan in safe_harbor mode;
  `quarantine_export_mode` picks the quarantine-export shape the
  same way (`"standard"` default, or `"safe_harbor"` with the
  optional fields generalized per-field on export); any other
  value is refused, as are unknown/typo'd keys and a non-dict
  config (fail closed — a typo must not silently run a default mode).
- `hipaa_pipeline_framework/pipeline.py` — `run_pipeline`: ties the
  blocks together — refuses insecure configs (fail closed), runs
  every record through the quality gates, quarantines failures with
  a reason, and writes one audit entry per record when given an
  AuditLog. Returns governed records, quarantined pairs, and
  per-reason counts. In `year_only` mode governed records carry
  `service_year` instead of the full `service_date` (validation and
  dedupe still use the full date, so same-year different-day claims
  both govern). `summarize_run` turns that result into a
  plain, record-free summary dict (counts, quarantine rate, and
  per-reason tallies) safe to log or paste into a report. In
  `safe_harbor` export mode governed records carry the optional
  fields generalized (ZIP-3, `"90+"`, every date year-only), and a
  record whose optional fields cannot be generalized quarantines
  as `deidentification_failed` instead of governing raw; a
  blank/whitespace-only optional field is omitted (as the CSV
  reader's trimming would leave it) rather than quarantining the
  claim, a padded state is trimmed, and a falsy non-blank ZIP
  (`0`/`False`) fails closed like any other bad ZIP. With
  `safe_harbor_value_scan` on, an identifier-shaped value hiding in
  a passthrough field quarantines the same way.
- `hipaa_pipeline_framework/io.py` — CSV in/out: `read_claims_csv`
  reads raw claims rows for `run_pipeline`, and fails closed on a
  malformed file — a header missing any of REQUIRED_COLUMNS
  (`member_id`, `service_date`, `claim_amount`) raises ValueError
  naming the missing columns instead of quarantining every row;
  year-only governed records write a `service_year` header instead
  (a list mixing both shapes raises ValueError rather than guessing);
  it also tolerates real export mess — a UTF-8 byte-order mark
  and whitespace around headers and values are stripped, so a
  spreadsheet export reads cleanly instead of failing a gate;
  `write_governed_csv`
  writes only the fixed de-identified columns, dropping any raw
  identifier that slipped into a record dict; `write_quarantine_csv`
  writes quarantined (record, reason) pairs the same way — member
  hash plus reason, never a raw member ID or patient name; with
  `date_mode="year_only"` it writes a `service_year` header instead
  and an unparseable/missing date exports as blank, never as the
  raw value; with `export_mode="safe_harbor"` it carries the
  optional state/ZIP/age/admission/discharge/birth fields
  generalized per-field (ZIP-3, `"90+"`, year-only dates, blank
  when a field cannot be generalized — never raw) and always
  writes `service_year`, matching the governed safe_harbor shape;
  `read_claims_csv` also normalizes datetime-stamped service
  dates ("2026-03-15 10:30:00" or "2026-03-15T09:00:00" read as
  2026-03-15 and govern; an impossible datetime still
  quarantines as unparseable_date), including timezone-suffixed
  forms ("2026-03-15T09:00:00Z", "2026-03-15 10:30:00+05:30")
  and tab-separated dates/datetimes (a spreadsheet copy-paste
  tab inside the field reads as a space, so "2026\t03\t15" and
  "2026-03-15\t10:30:00" govern like their space forms, while
  an impossible tabbed date is restored untouched and
  quarantines as it arrived);
  `write_audit_csv` exports an AuditLog's trail to CSV (one row per
  entry, fixed audit columns) for reviewers who work in
  spreadsheets — the trail stores only hashes and "redacted"
  markers, so the export carries no raw identifiers;
  `write_summary_json` writes a `summarize_run` summary dict
  (counts, quarantine rate, per-reason tallies, no record data)
  to sorted, diff-friendly JSON for filing or reporting.
- `examples/run_demo.py` — end-to-end demo on synthetic data, via the
  `run_pipeline` orchestrator (secure defaults, gates, quarantine,
  audit trail).

## Quickstart

```bash
python3 examples/run_demo.py
```

Or run any claims CSV through the pipeline from the command line
(secure defaults, fail closed; prints only the run summary):

```bash
python3 -m hipaa_pipeline_framework input.csv \
  --governed governed.csv --quarantine quarantine.csv \
  --audit audit.jsonl --audit-csv audit.csv \
  --summary-json summary.json
```

Add `--governed-date-mode year_only` for Safe Harbor year-only
governed output (`service_year` column, no full dates in the file),
`--governed-export-mode safe_harbor` to also carry optional
state/ZIP-3/age/year-only-date fields generalized,
`--safe-harbor-value-scan` to quarantine any governed record whose
remaining values still contain an identifier-shaped pattern
(SSN/email/phone/URL/IP/MAC), and
`--quarantine-date-mode year_only` for a year-only quarantine
export safe to share outside the pipeline boundary, and
`--quarantine-export-mode safe_harbor` for a quarantine export in
the governed safe_harbor shape (optional fields generalized
per-field, ungeneralizable fields blank).

Verify an existing audit trail's hash chain without running the
pipeline (prints only the verdict, entry count, and first broken
index; exit 0 valid, 1 broken, 2 missing/unreadable — a missing
trail never reads as a valid empty one):

```bash
python3 -m hipaa_pipeline_framework --verify-audit audit.jsonl
```

Tally an existing audit trail by action and quarantine reason
without running the pipeline (prints only counts; action/reason
values outside the known allowlists fold into `other`, so entry
contents never reach the output; exit 0 on success, 2
missing/unreadable):

```bash
python3 -m hipaa_pipeline_framework --audit-summary audit.jsonl
```

Preview the effective pipeline config — secure defaults plus any
mode flags — without running the pipeline, so the
encryption/audit/quarantine defaults and export modes can be
confirmed before a run (exit 0 when the config validates, 1 when
it does not; the preview and a run share one effective-config
builder, so they cannot drift):

```bash
python3 -m hipaa_pipeline_framework --show-config \
    --governed-export-mode safe_harbor --safe-harbor-value-scan
```

Print the package version without running the pipeline, so a
reviewer can record exactly which build produced an output or
audit trail (exit 0; combining it with a pipeline run or another
standalone mode is a usage error):

```bash
python3 -m hipaa_pipeline_framework --version
```

Preflight an input CSV without running the pipeline or writing
any output — row count, extra-column count, and rows missing a
required field, never any record value (exit 0 when the file
reads cleanly, 2 when it is missing or its header lacks a
required column):

```bash
python3 -m hipaa_pipeline_framework --check-input claims.csv
```

A pipeline run refuses (exit 2, nothing read or written) when an
output path names the input file or two output paths name the
same file — aliases (`./claims.csv`), symlinks, and hard links
included — so a mistyped flag cannot destroy the raw claims file
or silently clobber one output with another.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

A CI workflow (`.github/workflows/tests.yml`, prepared locally;
pending upload — see PLAN.md) runs the same suite plus the
synthetic demo on Python 3.9 and 3.12 for every push to `main` and
every pull request.

627 stdlib-only tests (Jan 2, 2027, all passing): hash determinism and
uniqueness, identifier stripping, Safe Harbor generalization
(ZIP-3 incl. restricted prefixes, year-only dates, 90+ age
aggregation, whole-record generalization without mutating the input,
other-category stripping incl. case-insensitive column names, all
date fields to year, invalid other-date and date/year-conflict
refused),
year-only governed-output mode (year replaces date, dedupe still on
the full date, invalid mode refused, year-only CSV header with no
full-date leak, mixed shapes refused, CLI flag), year-only
quarantine export (year replaces date, unparseable/missing dates
export blank with no raw-value leak, invalid writer/config modes
refused, CLI flag), Safe Harbor governed export (optional fields
generalized, standard mode unchanged, invalid mode refused,
ungeneralizable record quarantines as deidentification_failed,
generalized CSV header with no leaks, CLI flag), identifier value
scan (all six categories found in free text, no false positives on
governed values, scan fails closed without echoing the matched
text, pipeline quarantine + dedupe-key release, non-bool config
refused, CLI flag), every quality gate (missing field,
impossible/non-ISO date, invalid amount, duplicate), audit-log
JSON-lines output, read-back, and summary tallies, secure-default config validation
(defaults secure, each insecure override flagged, defaults are fresh
copies, unknown/typo'd keys and non-dict configs refused), pipeline orchestration (govern/quarantine, counts,
fail-closed config, one audit entry per record, run-summary counts
and quarantine rate), and CSV I/O (rows
feed the pipeline, governed CSV drops identifiers, quarantine CSV
writes hashes not raw IDs, audit CSV exports the trail rows,
empty writes still write the header), and the CLI (de-identified
outputs + summary on a real CSV, missing input exits 2, optional
--summary-json writes the summary file and is absent when the flag
is omitted, bad-header input exits 2 and writes no outputs,
output paths naming the input or each other exit 2 and write
nothing), and
summary JSON export (round-trip of a real run summary and of
an empty run, no raw identifiers in the file), and CSV header
validation (missing required column and empty file both raise
ValueError naming the missing columns), and CLI output
directories (missing parent directories are created before the
run; an unwritable output path exits 2 with an error line, no
traceback), and CSV input tolerance (a BOM-marked, whitespace-padded
export reads cleanly and governs; a padded header missing a
required column still raises naming that column), and blank-row
skipping (a commas-only or whitespace-only line is skipped, not
counted as a missing-field quarantine; a partially filled row
still quarantines normally), and currency formatting
("$1,200.50" reads as 1200.50 and governs; "$abc" still
quarantines as invalid_amount), and slash-date normalization
("03/15/2026" reads as 2026-03-15 and governs; "02/30/2026"
still quarantines as unparseable_date), and case-insensitive headers
("Member_ID" reads as member_id and governs; a mixed-case header
still missing a required column raises naming that column), and
datetime-stamped dates ("2026-03-15 10:30:00" or
"2026-03-15T09:00:00" read as 2026-03-15 and govern; an
impossible datetime still quarantines as unparseable_date), and
timezone-suffixed datetimes ("2026-03-15T09:00:00Z" or
"2026-03-15 10:30:00+05:30" read as their date part and govern;
an impossible date with a valid suffix, or a malformed offset,
still quarantines as unparseable_date), and
dot-separated dates ("2026.03.15" reads as 2026-03-15 and
governs; "2026.02.30" still quarantines as unparseable_date),
and dot-separated datetimes ("2026.03.15 10:30:00" or
"2026.03.15T09:00:00" read as their date part and govern;
"2026.02.30 10:00:00" still quarantines as unparseable_date),
and month-name dates ("Mar 15, 2026" or "15 Mar 2026" read as
2026-03-15 and govern; "Feb 30, 2026" still quarantines as
unparseable_date), and lowercase month names ("mar 15, 2026" or
"15 march 2026" read as 2026-03-15 and govern; "feb 30, 2026"
still quarantines as unparseable_date), and no-comma month-name dates
("March 15 2026" or "Mar 15 2026" read as 2026-03-15 and
govern; "Feb 30 2026" still quarantines as
unparseable_date), and day-first slash dates ("15/03/2026"
reads as 2026-03-15 and governs; "03/04/2026" still reads as
the US form; "32/03/2026" still quarantines as
unparseable_date), and compact dates ("20260315" reads as
2026-03-15 and governs; "20260230" still quarantines as
unparseable_date), and hyphenated month-name dates
("15-Mar-2026" or "Mar-15-2026" read as 2026-03-15 and
govern; "30-Feb-2026" still quarantines as
unparseable_date), and numeric hyphen dates
("03-15-2026" reads as 2026-03-15 and governs;
"15-03-2026" also governs as 2026-03-15, while
"03-04-2026" still reads as the US form; "02-30-2026"
still quarantines as unparseable_date), and slash
datetimes ("03/15/2026 10:30:00" or "03/15/2026T09:00:00"
read as their date part and govern; "02/30/2026 10:00:00"
still quarantines as unparseable_date).
No dependencies, no real patient data.

Oct 28, 2026 build block (4:05 AM run): weekday-prefixed
compact dates (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
with a weekday label in front of a compact date ("Sunday,
20260315" or "Mon, 20260316", the way email-style timestamps
write dates) now has the weekday label stripped on read and
normalizes to ISO form (YYYY-MM-DD) and governs instead of
quarantining as unparseable_date, while an impossible
weekday-prefixed compact date ("Monday, 20260230") or a bogus
weekday label ("Funday, 20260315") is left untouched so the
gates quarantine it normally; the quality gates stay strict and
see only the normalized value; 2 new tests (suite now 81,
all passing). Demo re-verified same run (10,000 in → 1,589
governed, 8,411 quarantined, reasons unchanged; runtime
0.675s; governed, quarantine, and summary.json outputs
byte-identical to pre-run outputs; audit.csv 10,001 lines;
zero raw member IDs, zero patient names in all outputs; CLI
smoke-tested on a weekday-prefixed-compact-date 2-row CSV:
2 in, 1 governed, 1 quarantined).

Oct 28, 2026 build block (10:05 AM run): weekday-prefixed
numeric hyphen dates (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
with a weekday label in front of a numeric hyphen date
("Sunday, 03-15-2026" or "Mon, 15-03-2026", the way
email-style timestamps write dates) now has the weekday
label stripped on read and normalizes to ISO form
(YYYY-MM-DD) and governs instead of quarantining as
unparseable_date, with the same US-first order ("Tues,
03-04-2026" still reads as 2026-03-04), while an impossible
weekday-prefixed numeric hyphen date ("Monday, 02-30-2026")
or a bogus weekday label ("Funday, 03-15-2026") is left
untouched so the gates quarantine it normally; the quality
gates stay strict and see only the normalized value; 2 new
tests (suite now 83, all passing). Demo re-verified same run
(10,000 in → 1,589 governed, 8,411 quarantined, reasons
unchanged; runtime 1.080s; governed, quarantine, and
summary.json outputs byte-identical to pre-run outputs;
audit.csv 10,001 lines; zero raw member IDs, zero patient
names in all outputs; CLI smoke-tested on a
weekday-prefixed-numeric-hyphen-date 2-row CSV: 2 in,
1 governed, 1 quarantined).

Oct 28, 2026 build block (4:05 PM run): weekday-prefixed
underscore-separated dates (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
with a weekday label in front of an underscore-separated date
("Sunday, 2026_03_15" or "Mon, 2026_03_16", the way
email-style timestamps write dates) now has the weekday
label stripped on read and normalizes to ISO form
(YYYY-MM-DD) and governs instead of quarantining as
unparseable_date, while an impossible weekday-prefixed
underscore date ("Monday, 2026_02_30") or a bogus weekday
label ("Funday, 2026_03_15") is left untouched so the
gates quarantine it normally; the quality gates stay strict
and see only the normalized value; 2 new tests (suite now
85, all passing). Demo re-verified same run (10,000 in →
1,589 governed, 8,411 quarantined, reasons unchanged;
runtime 1.016s; governed, quarantine, and summary.json
outputs byte-identical to pre-run outputs; audit.csv
10,001 lines; zero raw member IDs, zero patient names in
all outputs; CLI smoke-tested on a
weekday-prefixed-underscore-date 2-row CSV: 2 in,
1 governed, 1 quarantined).

Oct 28, 2026 build block (10:05 PM run): dot-separated
datetimes (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
as a dot-separated date carrying a time stamp
("2026.03.15 10:30:00" or "2026.03.15T09:00:00", the way
some exports write dot dates with a time stamp) now
normalizes to its date part (YYYY-MM-DD) on read and
governs instead of quarantining as unparseable_date,
while an impossible dot datetime ("2026.02.30 10:00:00")
or a garbage time part is left untouched so the gates
quarantine it normally; the quality gates stay strict and
see only the normalized value; 2 new tests (suite now 87,
all passing). Demo re-verified same run (10,000 in → 1,589
governed, 8,411 quarantined, reasons unchanged; runtime
0.775s; governed, quarantine, and summary.json outputs
byte-identical to pre-run outputs; audit.csv 10,001 lines;
zero raw member IDs, zero patient names in all outputs; CLI
smoke-tested on a dot-separated-datetime 2-row CSV: 2 in,
1 governed, 1 quarantined).

Oct 29, 2026 build block (10:05 AM run): timezone-suffixed
month-name datetimes (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
as a month-name datetime carrying a timezone suffix
("Mar 15, 2026 10:30:00Z", "15 Mar 2026T09:00:00-04:00", or
a weekday-prefixed "Sunday, Mar 15, 2026 10:30:00+05:00",
the way exports write month-name datetimes with a zone)
now has the suffix stripped on read and normalizes to its
date part (YYYY-MM-DD) and governs instead of quarantining
as unparseable_date, while an impossible timezone-suffixed
month-name datetime ("Feb 30, 2026 10:00:00Z") or a
malformed suffix ("Mar 15, 2026 10:30:00+99:99") is left
untouched so the gates quarantine it normally; the quality
gates stay strict and see only the normalized value; 2 new
tests (suite now 91, all passing). Demo re-verified same run
(10,000 in → 1,589 governed, 8,411 quarantined, reasons
unchanged; runtime 0.965s; governed, quarantine, and
summary.json outputs byte-identical to pre-run outputs;
audit.csv 10,001 lines; zero raw member IDs, zero patient
names in all outputs; CLI smoke-tested on a
timezone-suffixed month-name-datetime 2-row CSV: 2 in,
1 governed, 1 quarantined).

Oct 29, 2026 build block (4:05 AM run): month-name
datetimes (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
as a month-name date carrying a time stamp
("Mar 15, 2026 10:30:00", "15 Mar 2026T09:00:00", or a
hyphenated month-name datetime "17-Mar-2026 10:30:00",
the way some exports write month-name dates with a time
stamp) now normalizes to its date part (YYYY-MM-DD) on
read and governs instead of quarantining as
unparseable_date, including weekday-prefixed forms
("Sunday, Mar 15, 2026 10:30:00"), while an impossible
month-name datetime ("Feb 30, 2026 10:00:00") or a
garbage time part is left untouched so the gates
quarantine it normally; the quality gates stay strict and
see only the normalized value; 2 new tests (suite now 89,
all passing). Demo re-verified same run (10,000 in → 1,589
governed, 8,411 quarantined, reasons unchanged; runtime
0.742s; governed, quarantine, and summary.json outputs
stable across a repeat run; audit.csv 10,001 lines;
zero raw member IDs, zero patient names in all outputs; CLI
smoke-tested on a month-name-datetime 2-row CSV: 2 in,
1 governed, 1 quarantined).

Oct 27, 2026 build block (10:05 PM run): weekday-prefixed
dot-separated dates (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
with a weekday label in front of a dot-separated date
("Sunday, 2026.03.15" or "Mon, 2026.03.16", the way
email-style timestamps write dates) now has the weekday
label stripped on read and normalizes to ISO form
(YYYY-MM-DD) and governs instead of quarantining as
unparseable_date, while an impossible weekday-prefixed dot
date ("Monday, 2026.02.30") or a bogus weekday label
("Funday, 2026.03.15") is left untouched so the gates
quarantine it normally; the quality gates stay strict and
see only the normalized value; 2 new tests (suite now 79,
all passing). Demo re-verified same run (10,000 in → 1,589
governed, 8,411 quarantined, reasons unchanged; runtime
0.546s; governed, quarantine, and summary.json outputs
byte-identical to pre-run outputs; audit.csv 10,001 lines;
zero raw member IDs, zero patient names in all outputs; CLI
smoke-tested on a weekday-prefixed-dot-date 2-row CSV: 2 in,
1 governed, 1 quarantined).

Oct 27, 2026 build block (4:05 PM run): weekday-prefixed
slash dates (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
with a weekday label in front of a slash date or slash
datetime ("Sunday, 03/15/2026", "Mon, 15/03/2026", or a
weekday-prefixed slash datetime "Tues, 03/16/2026 10:30:00",
the way email-style timestamps write dates) now has the
weekday label stripped on read and normalizes to ISO form
(YYYY-MM-DD) and governs instead of quarantining as
unparseable_date, with the same US-first order ("Sun,
03/04/2026" still reads as 2026-03-04), while an impossible
weekday-prefixed slash date ("Monday, 02/30/2026") or a bogus
weekday label ("Funday, 03/15/2026") is left untouched so
the gates quarantine it normally; the quality gates stay
strict and see only the normalized value; 2 new tests (suite
now 77, all passing). Demo re-verified same run (10,000 in →
1,589 governed, 8,411 quarantined, reasons unchanged;
runtime 0.567s; governed, quarantine, and summary.json
outputs byte-identical to pre-run outputs; audit.csv 10,001
lines; zero raw member IDs, zero patient names in all outputs; CLI
smoke-tested on a weekday-prefixed-slash-date 2-row CSV: 2 in,
1 governed, 1 quarantined).

Oct 27, 2026 build block (10:05 AM run): weekday-prefixed
ISO dates (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
with a weekday label in front of an ISO date or datetime
("Sunday, 2026-03-15", "Mon, 2026-03-16", or
"Tues, 2026-03-17 10:30:00", the way email-style timestamps
write dates) now has the weekday label stripped on read and
normalizes to ISO form (YYYY-MM-DD) and governs instead of
quarantining as unparseable_date, while an impossible
weekday-prefixed ISO date ("Monday, 2026-02-30") or a bogus
weekday label ("Funday, 2026-03-15") is left untouched so
the gates quarantine it normally; the quality gates stay
strict and see only the normalized value; 2 new tests (suite
now 75, all passing). Demo re-verified same run (10,000 in →
1,589 governed, 8,411 quarantined, reasons unchanged;
runtime 0.449s; governed, quarantine, and summary.json
outputs byte-identical to pre-run outputs; audit.csv 10,001
lines (audit.jsonl differs only by its timestamps); zero raw
member IDs, zero patient names in all outputs; CLI
smoke-tested on a weekday-prefixed-ISO-date 2-row CSV: 2 in,
1 governed, 1 quarantined).

Oct 27, 2026 build block (4:05 AM run): weekday-prefixed
month-name dates (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
with a weekday label in front of a month-name date
("Sunday, March 15, 2026", "Mon, 16 Mar 2026", or a
weekday-prefixed ordinal date "Sunday, March 15th, 2026",
the way human-readable exports and email-style timestamps
write dates) now has the weekday label stripped on read and
normalizes to ISO form (YYYY-MM-DD) and governs instead of
quarantining as unparseable_date, while an impossible
weekday-prefixed date ("Monday, Feb 30, 2026") or a bogus
weekday label ("Funday, March 15, 2026") is left untouched
so the gates quarantine it normally; the quality gates stay
strict and see only the normalized value; 2 new tests (suite
now 73, all passing). Demo re-verified same run (10,000 in →
1,589 governed, 8,411 quarantined, reasons unchanged;
runtime 0.586s; governed, quarantine, and summary.json
outputs byte-identical to pre-run outputs; audit.csv 10,001
lines; zero raw member IDs, zero patient names in all
outputs; CLI smoke-tested on a weekday-prefixed-date 2-row
CSV: 2 in, 1 governed, 1 quarantined).

Oct 26, 2026 build block (10:05 PM run): ordinal month-name
dates (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
with an ordinal day suffix ("March 15th, 2026" or "15th Mar
2026", the way human-written exports spell the day) now
normalizes to ISO form (YYYY-MM-DD) on read and governs
instead of quarantining as unparseable_date, while an
impossible ordinal date ("Feb 30th, 2026") is left
untouched so the gates quarantine it normally; the quality
gates stay strict and see only the normalized value; 2 new
tests (suite now 71, all passing). Demo re-verified same
run (10,000 in → 1,589 governed, 8,411 quarantined, reasons
unchanged; runtime 0.676s; governed, quarantine, and
summary.json outputs byte-identical to pre-run outputs;
audit.csv 10,001 lines; zero raw member IDs, zero patient
names in all outputs; CLI smoke-tested on an ordinal-
date 2-row CSV: 2 in, 1 governed, 1 quarantined).

Oct 26, 2026 build block (4:05 PM run): slash datetimes
(`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
in slash form carrying a time stamp ("03/15/2026 10:30:00"
or "03/15/2026T09:00:00", the way spreadsheet exports
write slash datetimes) now normalizes to its date part
(YYYY-MM-DD) on read and governs instead of quarantining
as unparseable_date, with the same US-first order
("15/03/2026T09:00:00" governs as 2026-03-15), while an
impossible slash datetime ("02/30/2026 10:00:00") is left
untouched so the gates quarantine it normally; the quality
gates stay strict and see only the normalized value; 2 new
tests (suite now 69, all passing). Demo re-verified same
run (10,000 in → 1,589 governed, 8,411 quarantined, reasons
unchanged; runtime 0.434s; governed, quarantine, and
summary.json outputs byte-identical to pre-run outputs;
audit.csv 10,001 lines; zero raw member IDs, zero patient
names in all outputs; CLI smoke-tested on a slash-
datetime 2-row CSV: 2 in, 1 governed, 1 quarantined).

Oct 26, 2026 build block (10:05 AM run): underscore-separated
dates (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written in
underscore-separated form (YYYY_MM_DD, the way some exports
and file-naming conventions write dates) now normalizes to
ISO form (YYYY-MM-DD) on read and governs instead of
quarantining as unparseable_date, while an impossible
underscore-separated date ("2026_02_30") is left untouched
so the gates quarantine it normally; the quality gates stay
strict and see only the normalized value; 2 new tests
(suite now 67, all passing). Demo re-verified same run
(10,000 in → 1,589 governed, 8,411 quarantined, reasons
unchanged; runtime 0.391s; governed, quarantine, and
summary.json outputs byte-identical to pre-run outputs;
audit.csv 10,001 lines; zero raw member IDs, zero patient
names in all outputs; CLI smoke-tested on an underscore-
separated-date 2-row CSV: 2 in, 1 governed, 1 quarantined).

Oct 26, 2026 build block (4:05 AM run): numeric hyphen
dates (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
in numeric hyphen form ("03-15-2026", the way some exports
write the US date with hyphens instead of slashes) now
normalizes to ISO form (YYYY-MM-DD) on read and governs
instead of quarantining as unparseable_date, with the US
form keeping priority ("03-04-2026" still reads as
2026-03-04, while an unambiguous day-first form
"15-03-2026" governs as 2026-03-15), while an impossible
numeric hyphen date ("02-30-2026") is left untouched so
the gates quarantine it normally; an already-ISO date is
not touched by this form, and the quality gates stay strict
and see only the normalized value; 2 new tests (suite now
65, all passing). Demo re-verified same run (10,000 in →
1,589 governed, 8,411 quarantined, reasons unchanged;
runtime 0.639s; governed, quarantine, and summary.json
outputs byte-identical to pre-run outputs; audit.csv
10,001 lines; zero raw member IDs, zero patient names in
all outputs; CLI smoke-tested on a numeric-hyphen 2-row
CSV: 2 in, 1 governed, 1 quarantined).

Oct 25, 2026 build block (10:05 PM run): hyphenated
month-name dates (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
in hyphenated month-name form ("15-Mar-2026" or
"Mar-15-2026", abbreviated or full month name, the way some
exports write dates without spaces) now normalizes to ISO
form (YYYY-MM-DD) on read and governs instead of
quarantining as unparseable_date, while an impossible
hyphenated month-name date ("30-Feb-2026") is left
untouched so the gates quarantine it normally; the quality
gates stay strict and see only the normalized value; 2 new
tests (suite now 63, all passing). Demo re-verified same
run (10,000 in → 1,589 governed, 8,411 quarantined,
reasons unchanged; runtime 0.789s; governed, quarantine,
and summary.json outputs byte-identical to pre-run outputs;
audit.csv 10,001 lines; zero raw member IDs, zero patient
names in all outputs; CLI smoke-tested on a hyphenated
month-name 2-row CSV: 2 in, 1 governed, 1 quarantined).

Oct 25, 2026 build block (4:05 PM run): compact dates
(`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written in
compact form (YYYYMMDD, the basic ISO 8601 form, another
export convention) now normalizes to ISO form (YYYY-MM-DD)
on read and governs instead of quarantining as
unparseable_date, while an impossible compact date
("20260230") is left untouched so the gates quarantine it
normally; the quality gates stay strict and see only the
normalized value; 2 new tests (suite now 61, all passing).
Demo re-verified same run (10,000 in → 1,589 governed,
8,411 quarantined, reasons unchanged; runtime 0.634s;
governed, quarantine, and summary.json outputs
byte-identical to pre-run outputs; audit.csv 10,001 lines;
zero raw member IDs, zero patient names in all outputs; CLI
smoke-tested on a compact-date 2-row CSV: 2 in, 1 governed,
1 quarantined).

Oct 25, 2026 build block (10:05 AM run): day-first slash
dates (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written as
DD/MM/YYYY (the non-US healthcare-export convention) now
normalizes to ISO form (YYYY-MM-DD) on read and governs
instead of quarantining as unparseable_date, but only when it
is unambiguous: the US MM/DD/YYYY form is tried first, so
"03/04/2026" still reads as 2026-03-04, while "15/03/2026"
governs as 2026-03-15; an impossible day-first date
("32/03/2026" or "15/13/2026") is left untouched so the gates
quarantine it normally; the quality gates stay strict and see
only the normalized value; 2 new tests (suite now 59, all
passing). Demo re-verified same run (10,000 in → 1,589
governed, 8,411 quarantined, reasons unchanged; runtime
0.684s; governed, quarantine, and summary.json outputs
byte-identical to pre-run outputs; audit.csv 10,001 lines;
zero raw member IDs, zero patient names in all outputs; CLI
smoke-tested on a day-first slash-date 2-row CSV: 2 in, 1
governed, 1 quarantined).

Oct 25, 2026 build block (4:05 AM run): month-name dates
(`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written with
a month name ("Mar 15, 2026" or "15 Mar 2026", abbreviated or
full month name, another export convention) now normalizes to
ISO form (YYYY-MM-DD) on read and governs instead of
quarantining as unparseable_date, while an impossible
month-name date ("Feb 30, 2026") or an unknown month name is
left untouched so the gates quarantine it normally; the quality
gates stay strict and see only the normalized value; 2 new
tests (suite now 57, all passing). Demo re-verified same run
(10,000 in → 1,589 governed, 8,411 quarantined, reasons
unchanged; runtime 0.629s; governed, quarantine, and
summary.json outputs byte-identical to pre-run outputs;
audit.csv 10,001 lines; zero raw member IDs, zero patient
names in all outputs; CLI smoke-tested on a month-name-date
2-row CSV: 2 in, 1 governed, 1 quarantined).

Oct 24, 2026 build block (10:05 PM run): dot-separated
dates (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written as
YYYY.MM.DD (another export convention) now normalizes to ISO
form (YYYY-MM-DD) on read and governs instead of quarantining
as unparseable_date, while an impossible dot-separated date
("2026.02.30") is left untouched so the gates quarantine it
normally; the quality gates stay strict and see only the
normalized value; 2 new tests (suite now 55, all passing).
Demo re-verified same run (10,000 in → 1,589 governed, 8,411
quarantined, reasons unchanged; runtime 0.533s; governed,
quarantine, and summary.json outputs byte-identical to pre-run
outputs; audit.csv 10,001 lines; zero raw member IDs, zero
patient names in all outputs; CLI smoke-tested on a
dot-separated-date 2-row CSV: 2 in, 1 governed,
1 quarantined).

Oct 24, 2026 build block (4:05 PM run): timezone-suffixed
datetimes (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date carrying a
timezone suffix (a trailing "Z" for UTC, or a numeric offset
such as "+05:30" or "-0500", the way API and EHR exports write
timestamps) now has that suffix stripped before parsing and
normalizes to its date part (YYYY-MM-DD) on read and governs
instead of quarantining as unparseable_date, while an impossible
date with a valid suffix ("2026-02-30T09:00:00Z") or a malformed
offset ("+99:99") is left untouched so the gates quarantine it
normally; the offset is not converted, and the quality gates stay
strict and see only the normalized value; 2 new tests (suite now
53, all passing). Demo re-verified same run (10,000 in →
1,589 governed, 8,411 quarantined, reasons unchanged;
runtime 0.517s; governed, quarantine, and summary.json
outputs byte-identical to pre-run outputs; audit.csv 10,001
lines; zero raw member IDs, zero patient names in all
outputs; CLI smoke-tested on a timezone-suffixed 2-row CSV:
2 in, 1 governed, 1 quarantined).

Oct 24, 2026 build block (4:05 AM run): datetime-stamped
service dates (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date carrying a
time stamp (space- or "T"-separated, e.g. "2026-03-15 10:30:00"
or "2026-03-15T09:00:00", the way spreadsheet exports write
datetimes) now normalizes to its date part (YYYY-MM-DD) on
read and governs instead of quarantining as
unparseable_date, while an impossible datetime ("2026-02-30
10:00:00") or a garbage time part is left untouched so the
gates quarantine it normally; the quality gates stay strict
and see only the normalized value; 2 new tests (suite now
49, all passing). Demo re-verified same run (10,000 in →
1,589 governed, 8,411 quarantined, reasons unchanged;
runtime 0.524s; governed, quarantine, and summary.json
outputs byte-identical to pre-run outputs; audit.csv 10,001
lines; zero raw member IDs, zero patient names in all
outputs; CLI smoke-tested on a datetime-stamped 2-row CSV:
2 in, 1 governed, 1 quarantined).

Oct 23, 2026 build block (10:05 PM run): case-insensitive CSV
headers (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — headers are now matched
without regard to letter case, so an export headed
"Member_ID,SERVICE_DATE,Claim_Amount" reads as member_id,
service_date, claim_amount and governs instead of failing
closed as missing columns, while a mixed-case header still
missing a required column raises ValueError naming that
column; 2 new tests (suite now 47, all passing). Demo
re-verified same run (10,000 in → 1,589 governed, 8,411
quarantined, reasons unchanged; runtime 1.546s; governed,
quarantine, and summary.json outputs byte-identical to
pre-run outputs; audit.csv 10,001 lines; zero raw member
IDs, zero patient names in all outputs; CLI smoke-tested
on a mixed-case-header 2-row CSV: 2 in, 1 governed,
1 quarantined).

Oct 23, 2026 build block (4:05 PM run): US slash-date
normalization (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written as
MM/DD/YYYY (the US healthcare-export convention) now normalizes
to ISO form (YYYY-MM-DD) on read and governs instead of
quarantining as unparseable_date, while a slash date that is
not a real calendar date ("02/30/2026") is left untouched so
the gates quarantine it normally; the quality gates stay
strict and see only the normalized value; 2 new tests (suite
now 45, all passing). Demo re-verified same run (10,000 in →
1,589 governed, 8,411 quarantined, reasons unchanged; runtime
0.735s; governed, quarantine, and summary.json outputs
byte-identical to pre-run outputs; audit.csv 10,001 lines;
zero raw member IDs, zero patient names in all outputs; CLI
smoke-tested on a slash-date 2-row CSV: 2 in, 1 governed,
1 quarantined).

Oct 23, 2026 build block (10:05 AM run): currency-formatted
amounts (`read_claims_csv` in `hipaa_pipeline_framework/io.py`) —
a claim_amount written as "$1,200.50" (leading "$" plus
thousands commas, the way spreadsheet exports write money) now
reads as 1200.50 and governs instead of quarantining as
invalid_amount, while a value that is still not a number after
stripping ("$abc") still quarantines normally; the quality
gates stay strict and see only the stripped value; 2 new tests
(suite now 43, all passing). Demo re-verified same run
(10,000 in → 1,589 governed, 8,411 quarantined, reasons unchanged;
runtime 0.387s; governed, quarantine, and summary.json outputs
byte-identical to pre-run outputs; zero raw member IDs, zero
patient names in all outputs; CLI smoke-tested on a
currency-formatted 2-row CSV: 2 in, 1 governed, 1 quarantined).

Oct 23, 2026 build block (4:05 AM run): blank-row skipping
(`read_claims_csv` in `hipaa_pipeline_framework/io.py`) — a
claims CSV with a commas-only line or a whitespace-only line
(the trailing junk spreadsheet exports leave behind) now skips
those rows outright instead of counting each as a
missing_required_field quarantine, while a row with some fields
filled and others empty still quarantines normally; 2 new tests
(suite now 41, all passing). Demo re-verified same run
(10,000 in → 1,589 governed, 8,411 quarantined, reasons unchanged;
runtime 0.488s; governed 1,590 lines, quarantine 8,412 lines,
audit.csv 10,001 lines; zero raw member IDs, zero patient names
in all outputs; CLI smoke-tested on a blank-row 2-row CSV: 2 in,
2 governed, 0 quarantined).

Oct 22, 2026 build block (4:05 AM run): CLI `--summary-json` flag
(`hipaa_pipeline_framework/__main__.py`) — the command line can now
write the run summary to JSON via `write_summary_json`, so the
summary export is reachable without writing Python; 2 new tests
(suite now 32, all passing); demo re-verified same run
(10,000 in → 1,589 governed, 8,411 quarantined, reasons unchanged;
runtime 0.576s; governed and quarantine CSVs byte-identical to
pre-run outputs; audit.csv 10,001 lines; zero raw member IDs,
zero patient names in all outputs).

Oct 22, 2026 build block (10:05 AM run): CSV header validation
(`read_claims_csv` in `hipaa_pipeline_framework/io.py`) — a claims
CSV missing any REQUIRED_COLUMNS (`member_id`, `service_date`,
`claim_amount`) now raises ValueError naming the missing columns
instead of silently quarantining every row as missing-field, and
the CLI turns that into exit 2 with no outputs written; 3 new
tests (suite now 35, all passing). Demo re-verified same run
(10,000 in → 1,589 governed, 8,411 quarantined, reasons unchanged;
runtime 0.754s; audit.csv 10,001 lines; zero raw member IDs,
zero patient names in all outputs).

Oct 22, 2026 build block (4:05 PM run): CLI output parent
directories (`hipaa_pipeline_framework/__main__.py`) — the CLI now
creates missing parent directories for all its outputs (governed,
quarantine, audit, --audit-csv, --summary-json) before the run
starts, so a nested output path works without a prior mkdir, and
an unwritable output path exits 2 with an error line instead of a
traceback; 2 new tests (suite now 37, all passing). Demo
re-verified same run (10,000 in → 1,589 governed, 8,411
quarantined, reasons unchanged; runtime 0.775s; audit.csv 10,001
lines; governed and quarantine CSVs byte-identical to pre-run
outputs; zero raw member IDs, zero patient names in all outputs;
CLI smoke-tested on a 10,000-row synthetic CSV into fresh nested
output directories with the same numbers).

Oct 22, 2026 build block (10:05 PM run): CSV input tolerance
(`read_claims_csv` in `hipaa_pipeline_framework/io.py`) — a claims
CSV with a UTF-8 byte-order mark and whitespace around headers
and values now reads cleanly (BOM stripped, headers and values
trimmed) instead of failing a quality gate, while a padded header
still missing a required column raises naming that column; 2 new
tests (suite now 39, all passing). Demo re-verified same run
(10,000 in → 1,589 governed, 8,411 quarantined, reasons unchanged;
runtime 1.029s; governed, quarantine, and summary.json outputs
byte-identical to pre-run outputs; audit.csv 10,001 lines; zero raw
member IDs, zero patient names in all outputs; CLI smoke-tested on
a BOM-marked, padded 2-row CSV: 1 governed, 1 quarantined).

Oct 21, 2026 build block (11:00 AM run): pipeline orchestrator
(`hipaa_pipeline_framework/pipeline.py`, `run_pipeline`) tying config
+ quality gates + audit together, fail-closed on insecure configs;
3 new tests (suite now 15, all passing); demo re-verified same run
(10,000 in → 1,589 governed, 8,411 quarantined, reasons unchanged).

Oct 21, 2026 build block (11:30 AM run): timestamped audit trail
(`AuditLog.entries()` read-back, UTC timestamp on every entry);
1 new test (suite now 16, all passing); demo re-verified same run
(10,000 in → 1,589 governed, 8,411 quarantined, reasons unchanged).

Oct 21, 2026 build block (12:00 PM run): `run_pipeline` result now
also reports `governed_count` and `quarantined_count`; 1 new test
(suite now 17, all passing); demo re-verified same run
(10,000 in → 1,589 governed, 8,411 quarantined, reasons unchanged).

Oct 21, 2026 build block (12:30 PM run): demo refactored onto the
`run_pipeline` orchestrator (no more hand-rolled loop in
`examples/run_demo.py`); outputs byte-identical to the pre-refactor
run (governed and quarantine CSV SHA-256s unchanged; audit 1,589
governed + 8,411 quarantined entries); demo re-verified same run
(10,000 in → 1,589 governed, 8,411 quarantined, reasons unchanged).

Oct 21, 2026 build block (1:30 PM run): `AuditLog.summary()` —
tallies the audit trail (total, by action, by quarantine reason),
returning all zeros for an empty or missing trail; 1 new test
(suite now 18, all passing); demo re-verified same run
(10,000 in → 1,589 governed, 8,411 quarantined, reasons unchanged;
audit summary matches: governed 1,589, quarantined 8,411).

Oct 21, 2026 build block (2:00 PM run): CSV I/O module
(`hipaa_pipeline_framework/io.py`) — `read_claims_csv` feeds raw
claims rows straight into `run_pipeline`, and `write_governed_csv`
writes only the fixed de-identified columns, dropping any raw
identifier that slipped into a governed record dict; 3 new tests
(suite now 21, all passing); demo re-verified same run
(10,000 in → 1,589 governed, 8,411 quarantined, reasons unchanged;
runtime 0.755s; audit 1,589 governed + 8,411 quarantined entries).

Oct 21, 2026 build block (2:30 PM run): `write_quarantine_csv`
(`hipaa_pipeline_framework/io.py`) — quarantine reports now write
the member hash plus reason per row (previously the demo wrote raw
member IDs into quarantine.csv), dropping patient names and raw
IDs; demo dogfoods both io writers; 2 new tests (suite now 23, all
passing); demo re-verified same run (10,000 in → 1,589 governed,
8,411 quarantined, reasons unchanged; runtime 0.558s; audit 1,589
governed + 8,411 quarantined entries; quarantine.csv verified to
contain zero raw member IDs and zero patient names).

Oct 21, 2026 build block (3:00 PM run): `summarize_run`
(`hipaa_pipeline_framework/pipeline.py`) — turns a `run_pipeline`
result into a plain summary dict (records_in, governed_count,
quarantined_count, quarantine rate, per-reason tallies) with no
record data, safe to log or paste into a report; rate is 0.0 for
an empty run; 1 new test (suite now 24, all passing); demo
re-verified same run (10,000 in → 1,589 governed, 8,411
quarantined, reasons unchanged; runtime 0.607s; governed and
quarantine CSVs byte-identical to the pre-run outputs; audit
summary matches the pipeline counts).

Oct 21, 2026 build block (3:30 PM run): `write_audit_csv`
(`hipaa_pipeline_framework/io.py`) — exports an AuditLog's trail
to CSV (fixed audit columns, one row per entry; the trail stores
only hashes and "redacted" markers, so the export carries no raw
identifiers), and the demo now dogfoods it as audit.csv; 2 new
tests (suite now 26, all passing); demo re-verified same run
(10,000 in → 1,589 governed, 8,411 quarantined, reasons unchanged;
runtime 0.699s; governed and quarantine CSVs byte-identical to the
pre-run outputs; audit.csv has 10,001 lines — header + 10,000
entries — with zero raw member IDs and zero patient names).

Oct 21, 2026 build block (10:05 PM run): `write_summary_json`
(`hipaa_pipeline_framework/io.py`) — writes a `summarize_run`
summary dict to sorted, diff-friendly JSON (counts, quarantine
rate, per-reason tallies, no record data), exported from the
package, and the demo now dogfoods it as summary.json; 2 new
tests (suite now 30, all passing); demo re-verified same run
(10,000 in → 1,589 governed, 8,411 quarantined, reasons unchanged;
runtime 0.575s; governed and quarantine CSVs byte-identical to the
pre-run outputs; audit.csv 10,001 lines with governed 1,589 +
quarantined 8,411; summary.json matches the pipeline counts,
quarantine rate 0.8411, zero raw member IDs).

Oct 29, 2026 build block (10:05 PM run): timezone-suffixed
dot datetimes (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
as a dot-separated date carrying a time stamp and a timezone
suffix ("2026.03.15 10:30:00Z",
"2026.03.15T09:00:00-04:00", or a weekday-prefixed
"Sunday, 2026.03.17 10:30:00+05:30", the way API and EHR
exports write dot datetimes with a zone) now has the suffix
stripped on read and normalizes to its date part
(YYYY-MM-DD) and governs instead of quarantining as
unparseable_date, while an impossible timezone-suffixed dot
datetime ("2026.02.30 10:00:00Z") or a malformed suffix
("2026.03.15 10:30:00+99:99") is left untouched so the gates
quarantine it normally; the quality gates stay strict and
see only the normalized value; 2 new tests (suite now 95,
all passing). Demo re-verified same run (10,000 in → 1,589
governed, 8,411 quarantined, reasons unchanged; runtime
0.683s; governed, quarantine, and summary.json outputs
byte-identical to pre-run outputs; audit.csv 10,001 lines;
zero raw member IDs, zero patient names in all outputs; CLI
smoke-tested on a timezone-suffixed dot-datetime 2-row
CSV: 2 in, 1 governed, 1 quarantined).

Oct 29, 2026 build block (4:05 PM run): timezone-suffixed
slash datetimes (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
as a slash date carrying a time stamp and a timezone suffix
("03/15/2026 10:30:00Z", "03/15/2026T09:00:00-04:00", or a
weekday-prefixed "Sunday, 03/16/2026 10:30:00+05:30", the way
API and EHR exports write slash datetimes with a zone) now
has the suffix stripped on read and normalizes to its date
part (YYYY-MM-DD) and governs instead of quarantining as
unparseable_date, with the same US-first order
("15/03/2026 10:30:00Z" governs as 2026-03-15), while an
impossible timezone-suffixed slash datetime
("02/30/2026 10:00:00Z") or a malformed suffix
("03/15/2026 10:30:00+99:99") is left untouched so the gates
quarantine it normally; the quality gates stay strict and
see only the normalized value; 2 new tests (suite now 93,
all passing). Demo re-verified same run (10,000 in → 1,589
governed, 8,411 quarantined, reasons unchanged; runtime
0.583s; governed, quarantine, and summary.json outputs
byte-identical to pre-run outputs; audit.csv 10,001 lines;
zero raw member IDs, zero patient names in all outputs; CLI
smoke-tested on a timezone-suffixed slash-datetime 2-row
CSV: 2 in, 1 governed, 1 quarantined).

Oct 30, 2026 build block (4:05 AM run):
timezone-suffixed compact datetimes (read_claims_csv in
hipaa_pipeline_framework/io.py) — a service_date written
as a compact date carrying a time stamp and a timezone
suffix ("20260315 10:30:00Z",
"20260315T09:00:00-04:00", or a weekday-prefixed
"Sunday, 20260316 10:30:00+05:30", the way API and EHR
exports write compact datetimes with a zone) now has the
suffix stripped on read and normalizes to its date part
(YYYY-MM-DD) and governs instead of quarantining as
unparseable_date, while an impossible timezone-suffixed
compact datetime ("20260230 10:00:00Z") or a malformed
suffix ("20260315 10:30:00+99:99") is left untouched so
the gates quarantine it normally; the quality gates stay
strict and see only the normalized value; 2 new tests
(suite now 97, all passing). Demo re-verified same run
(10,000 in → 1,589 governed, 8,411 quarantined, reasons
unchanged; runtime 0.635s; governed, quarantine, and
summary.json outputs byte-identical to pre-run outputs;
audit.csv 10,001 lines; zero raw member IDs, zero patient
names in all outputs; CLI smoke-tested on a
timezone-suffixed compact-datetime 2-row CSV: 2 in,
1 governed, 1 quarantined).

Oct 31, 2026 build block (4:05 AM run): fractional-second
compact datetimes (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
as a compact datetime carrying fractional seconds
("20260315 10:30:00.123Z", "20260315T09:00:00.5-04:00", or
a weekday-prefixed "Sunday, 20260316 10:30:00.123456+05:30",
the way high-resolution API and EHR exports write compact
datetimes) now normalizes to its date part (YYYY-MM-DD)
and governs instead of quarantining as unparseable_date,
as does a plain fractional-second compact datetime without
a suffix ("20260315 10:30:00.999"), while an impossible
fractional-second compact datetime ("20260230
10:00:00.123Z") or a malformed suffix ("20260315
10:30:00.123+99:99") is left untouched so the gates
quarantine it normally; the quality gates stay strict and
see only the normalized value; 2 new tests (suite now 105,
all passing). Demo re-verified same run (10,000 in → 1,589
governed, 8,411 quarantined, reasons unchanged; runtime
0.457s; governed, quarantine, and summary.json outputs
byte-identical to pre-run outputs; audit.csv 10,001 lines;
zero raw member IDs, zero patient names in all outputs; CLI
smoke-tested on a fractional-second compact-datetime 2-row
CSV: 2 in, 1 governed, 1 quarantined).

Nov 1, 2026 build block (3:05 AM run): T-separated
hyphenated month-name datetimes (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
as a hyphenated month-name datetime with a T separator
("15-Mar-2026T09:00:00" or "Mar-15-2026T09:00:00.123Z")
now normalizes to its date part (YYYY-MM-DD) and governs
instead of quarantining as unparseable_date, with the same
timezone-suffix and fractional-second handling, including
weekday-prefixed and full-month forms; while an impossible
T-separated hyphenated month-name datetime
("30-Feb-2026T10:00:00.123Z") or a malformed suffix
("Mar-15-2026T10:30:00.123+99:99") is left untouched so the
gates quarantine it normally; the quality gates stay strict
and see only the normalized value; 2 new tests (suite now
113, all passing). Demo re-verified same run (10,000 in →
1,589 governed, 8,411 quarantined, reasons unchanged;
runtime 0.450s; governed, quarantine, and summary.json
outputs byte-identical to pre-run outputs; audit.csv
10,001 lines; zero raw member IDs, zero patient names in
all outputs; CLI smoke-tested on a T-separated
hyphenated month-name-datetime 2-row CSV: 2 in, 1
governed, 1 quarantined).

Nov 1, 2026 build block (9:05 AM run): AM/PM
month-name datetimes (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
as a month-name datetime on a 12-hour clock
("Mar 15, 2026 10:30:00 AM", "15 Mar 2026 02:30 PM", or a
fractional-second "March 15, 2026 10:30:00.123 AM", the way
exports write month-name datetimes with an AM/PM marker)
now has the marker dropped on read and normalizes to its
date part (YYYY-MM-DD) and governs instead of quarantining
as unparseable_date, with the same marker handling for
weekday-prefixed ("Sunday, Mar 16, 2026 09:00:00 pm"),
hyphenated ("15-Mar-2026 10:30:00 AM"), and ordinal
("Mar 15th, 2026 2:30pm", spaced or attached marker)
forms; while an impossible AM/PM datetime
("Feb 30, 2026 10:00:00 AM") or a malformed marker
("Mar 15, 2026 10:30:00 XM") is left untouched so the gates
quarantine it normally; the quality gates stay strict and
see only the normalized value; 2 new tests (suite now 115,
all passing). Demo re-verified same run (10,000 in → 1,589
governed, 8,411 quarantined, reasons unchanged; runtime
0.405s; governed, quarantine, and summary.json outputs
byte-identical to pre-run outputs; audit.csv 10,001 lines;
zero raw member IDs, zero patient names in all outputs; CLI
smoke-tested on an AM/PM month-name-datetime 2-row CSV: 2 in,
1 governed, 1 quarantined).

Nov 1, 2026 build block (3:05 PM run): AM/PM slash
datetimes (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
as a slash datetime on a 12-hour clock
("03/15/2026 10:30:00 AM", "15/03/2026 02:30 PM", or a
fractional-second "03/15/2026 10:30:00.123 AM", the way
exports write slash datetimes with an AM/PM marker)
now has the marker dropped on read and normalizes to its
date part (YYYY-MM-DD) and governs instead of quarantining
as unparseable_date, with the same marker handling for
year-first ("2026/03/15 10:30:00 AM"), weekday-prefixed
("Sunday, 03/16/2026 09:00:00 pm"), and attached-marker
("03/15/2026 2:30pm") forms, since the marker is stripped
as a candidate before the slash datetime formats run; while
an impossible AM/PM slash datetime ("02/30/2026 10:00:00
AM") or a malformed marker ("03/15/2026 10:30:00 XM") is
left untouched so the gates quarantine it normally; the
quality gates stay strict and see only the normalized
value; 2 new tests (suite now 117, all passing). Demo
re-verified same run (10,000 in → 1,589 governed, 8,411
quarantined, reasons unchanged; runtime 0.457s; governed,
quarantine, and summary.json outputs byte-identical to
pre-run outputs; audit.csv 10,001 lines; zero raw member
IDs, zero patient names in all outputs; CLI smoke-tested
on an AM/PM slash-datetime 2-row CSV: 2 in, 1 governed,
1 quarantined).

Nov 2, 2026 build block (9:05 AM run): AM/PM
underscore datetimes (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
as an underscore datetime on a 12-hour clock
("2026_03_15 10:30:00 AM", "2026_03_15T09:00:00 PM", or a
fractional-second "2026_03_15 10:30:00.123 AM", the way
exports write underscore datetimes with an AM/PM marker)
now has the marker dropped on read and normalizes to its
date part (YYYY-MM-DD) and governs instead of quarantining
as unparseable_date, with the same marker handling for
weekday-prefixed ("Sunday, 2026_03_16 09:00:00 pm") and
attached-marker ("2026_03_15 2:30pm") forms, since the
marker is stripped as a candidate before the underscore
datetime formats run; while an impossible AM/PM underscore
datetime ("2026_02_30 10:00:00 AM") or a malformed marker
("2026_03_15 10:30:00 XM") is left untouched so the gates
quarantine it normally; the quality gates stay strict and
see only the normalized value; 2 new tests (suite now 123,
all passing). Demo re-verified same run (10,000 in → 1,589
governed, 8,411 quarantined, reasons unchanged; runtime
0.459s; governed, quarantine, and summary.json outputs
byte-identical to pre-run outputs; audit.csv 10,001 lines;
zero raw member IDs, zero patient names in all outputs; CLI
smoke-tested on an AM/PM underscore-datetime 2-row CSV: 2 in,
1 governed, 1 quarantined).

Nov 2, 2026 build block (3:05 PM run): AM/PM numeric hyphen
datetimes (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written as
a numeric hyphen datetime on a 12-hour clock
("03-15-2026 10:30:00 AM", "15-03-2026T09:00:00 PM", or a
fractional-second "03-15-2026 10:30:00.123 AM", the way
exports write hyphen datetimes with an AM/PM marker)
now has the marker dropped on read and normalizes to its
date part (YYYY-MM-DD) and governs instead of quarantining
as unparseable_date, with the same US-first order
("03-04-2026 10:30:00 AM" governs as 2026-03-04), and the
same marker handling for weekday-prefixed
("Sunday, 03-16-2026 09:00:00 pm") and attached-marker
("03-15-2026 2:30pm") forms, since the marker is stripped
before the hyphen datetime formats run; while an
impossible AM/PM hyphen datetime ("02-30-2026 10:00:00
AM") or a malformed marker ("03-15-2026 10:30:00 XM") is
left untouched so the gates quarantine it normally; the
quality gates stay strict and see only the normalized
value; 2 new tests (suite now 125, all passing). Demo
re-verified same run (10,000 in → 1,589 governed, 8,411
quarantined, reasons unchanged; runtime 0.438s; governed,
quarantine, and summary.json outputs byte-identical to
pre-run outputs; audit.csv 10,001 lines; zero raw member
IDs, zero patient names in all outputs; CLI smoke-tested
on an AM/PM numeric-hyphen-datetime 2-row CSV: 2 in,
1 governed, 1 quarantined).

Nov 3, 2026 build block (3:05 AM run): AM/PM ISO datetimes
(`read_claims_csv` in `hipaa_pipeline_framework/io.py`) — a
service_date written as an ISO datetime on a 12-hour clock
("2026-03-15 10:30:00 AM", "2026-03-15T09:00:00 PM", or a
fractional-second "2026-03-15 10:30:00.123 AM", the way
exports write ISO datetimes with an AM/PM marker)
now has the marker dropped on read and normalizes to its
date part (YYYY-MM-DD) and governs instead of quarantining
as unparseable_date, with the same marker handling for
weekday-prefixed ("Sunday, 2026-03-16 09:00:00 pm") and
attached-marker ("2026-03-15 2:30pm") forms, since the
marker is stripped in the generic ISO-datetime branch
before the ISO datetime formats run; while an
impossible AM/PM ISO datetime ("2026-02-30 10:00:00 AM")
or a malformed marker ("2026-03-15 10:30:00 XM") is
left untouched so the gates quarantine it normally; the
quality gates stay strict and see only the normalized
value; 2 new tests (suite now 127, all passing). Demo
re-verified same run (10,000 in → 1,589 governed, 8,411
quarantined, reasons unchanged; runtime 0.443s; governed,
quarantine, and summary.json outputs byte-identical to
pre-run outputs; audit.csv 10,001 lines; zero raw member
IDs, zero patient names in all outputs; CLI smoke-tested
on an AM/PM ISO-datetime 2-row CSV: 2 in,
1 governed, 1 quarantined).

- Nov 4, 2026 build block (3:05 AM run):
  AM/PM timezone-suffixed dot datetimes (read_claims_csv
  in hipaa_pipeline_framework/io.py) — a service_date written
  as a dot-separated datetime on a 12-hour clock carrying a
  timezone suffix AFTER the AM/PM marker ("2026.03.15
  10:30:00 AM Z", "2026.03.15T09:00:00 PM -04:00", or a
  fractional-second "2026.03.15 10:30:00.123 AM +05:30",
  the way exports write zoned 12-hour dot timestamps) now
  has the suffix dropped first so the marker strips
  normally, then normalizes to its date part (YYYY-MM-DD)
  and governs instead of quarantining as
  unparseable_date, with the same handling for
  weekday-prefixed ("Sunday, 2026.03.17 10:30:00 am
  +05:30") forms; the suffix-before-marker order
  ("2026.03.15 10:30:00Z AM") already governed and still
  does; while an impossible AM/PM timezone-suffixed dot
  datetime ("2026.02.30 10:00:00 AM Z") or a malformed
  suffix ("2026.03.15 10:30:00 AM +99:99") is left
  untouched so the gates quarantine it normally; the
  quality gates stay strict and see only the normalized
  value; 2 new tests (suite now 133, all passing). Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.517s;
  governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001
  lines; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on an AM/PM
  timezone-suffixed dot-datetime 2-row CSV: 2 in,
  1 governed, 1 quarantined).

Nov 4, 2026 build block (9:05 AM run): AM/PM
timezone-suffixed compact datetimes (`read_claims_csv` in
`hipaa_pipeline_framework/io.py`) — a service_date written
as a compact datetime on a 12-hour clock carrying a
timezone suffix after the AM/PM marker ("20260315
10:30:00 AM Z", "20260315T09:00:00 PM -04:00", or a
fractional-second "20260315 10:30:00.123 AM +05:30", the
way exports write zoned 12-hour compact timestamps) now
has the suffix dropped first so the marker strips
normally, then normalizes to its date part (YYYY-MM-DD)
and governs instead of quarantining as
unparseable_date, with the same handling for
weekday-prefixed ("Sunday, 20260316 10:30:00 am +05:30")
forms; the suffix-before-marker order ("20260315
10:30:00Z AM") governs too; while an impossible AM/PM
timezone-suffixed compact datetime ("20260230 10:00:00
AM Z") or a malformed suffix ("20260315 10:30:00 AM
+99:99") is left untouched so the gates quarantine it
normally; the quality gates stay strict and see only the
normalized value; 2 new tests (suite now 135, all
passing). Demo re-verified same run (10,000 in → 1,589
governed, 8,411 quarantined, reasons unchanged; runtime
0.410s; governed, quarantine, and summary.json outputs
byte-identical to pre-run outputs; audit.csv 10,001
lines; zero raw member IDs, zero patient names in all
outputs; CLI smoke-tested on an AM/PM
timezone-suffixed compact-datetime 2-row CSV: 2 in,
1 governed, 1 quarantined).

- Nov 4, 2026 build block (3:05 PM run):
  AM/PM timezone-suffixed underscore datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as an underscore datetime on a
  12-hour clock carrying a timezone suffix AFTER the AM/PM
  marker ("2026_03_15 10:30:00 AM Z",
  "2026_03_15T09:00:00 PM -04:00", or a fractional-second
  "2026_03_15 10:30:00.123 AM +05:30", the way exports write
  zoned 12-hour underscore timestamps) now has the suffix
  dropped first so the marker strips normally, then
  normalizes to its date part (YYYY-MM-DD) and governs
  instead of quarantining as unparseable_date, with the same
  handling for weekday-prefixed ("Sunday, 2026_03_16
  10:30:00 am +05:30") forms; the suffix-before-marker order
  ("2026_03_15 10:30:00Z AM") governs too, via the suffix
  strip after the marker strip; while an impossible AM/PM
  timezone-suffixed underscore datetime ("2026_02_30
  10:00:00 AM Z") or a malformed suffix ("2026_03_15
  10:30:00 AM +99:99") is left untouched so the gates
  quarantine it normally; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 137,
  all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.444s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv
  10,001 lines; zero raw member IDs, zero patient names in
  all outputs; CLI smoke-tested on an AM/PM
  timezone-suffixed underscore-datetime 2-row CSV: 2 in,
  1 governed, 1 quarantined).

Nov 4, 2026 build block (9:05 PM run): AM/PM
timezone-suffixed numeric hyphen datetimes
(`read_claims_csv` in `hipaa_pipeline_framework/io.py`) — a
service_date written as a numeric hyphen datetime on a 12-hour
clock carrying a timezone suffix ("03-15-2026 10:30:00 AM Z",
"15-03-2026T09:00:00 PM -04:00", or a weekday-prefixed
"Sunday, 03-16-2026 10:30:00 am +05:30", the way exports write
zoned 12-hour hyphen timestamps) now has the suffix trailing
the marker dropped first so the marker strips normally, and
normalizes to its date part (YYYY-MM-DD) and governs instead
of quarantining as unparseable_date, with the same US-first
order and the same suffix-before-marker handling
("03-15-2026 10:30:00Z AM" governs too); while an impossible
AM/PM timezone-suffixed hyphen datetime ("02-30-2026 10:00:00
AM Z") or a malformed suffix ("03-15-2026 10:30:00 AM +99:99")
is left untouched so the gates quarantine it normally; the
quality gates stay strict and see only the normalized value;
2 new tests (suite now 139, all passing). Demo re-verified
same run (10,000 in → 1,589 governed, 8,411 quarantined,
reasons unchanged; runtime 0.538s; governed, quarantine, and
summary.json outputs byte-identical to pre-run outputs;
audit.csv 10,001 lines; zero raw member IDs, zero patient
names in all outputs; CLI smoke-tested on an AM/PM
timezone-suffixed numeric-hyphen-datetime 2-row CSV: 2 in,
1 governed, 1 quarantined).

Nov 5, 2026 build block (3:05 AM run): AM/PM
timezone-suffixed month-name datetimes
(`read_claims_csv` in `hipaa_pipeline_framework/io.py`) — a
service_date written as a month-name datetime on a 12-hour
clock carrying a timezone suffix ("Mar 15, 2026 10:30:00 AM Z",
"15 Mar 2026T09:00:00 PM -04:00", or a weekday-prefixed
"Sunday, Mar 16, 2026 10:30:00 am +05:30", the way exports write
zoned 12-hour month-name timestamps) now has the suffix trailing
the marker dropped first so the marker strips normally, and
normalizes to its date part (YYYY-MM-DD) and governs instead
of quarantining as unparseable_date, with the same
suffix-before-marker handling ("Mar 15, 2026 10:30:00Z AM"
governs too); while an impossible AM/PM timezone-suffixed
month-name datetime ("Feb 30, 2026 10:00:00 AM Z") or a
malformed suffix ("Mar 15, 2026 10:30:00 AM +99:99") is left
untouched so the gates quarantine it normally; the quality
gates stay strict and see only the normalized value; 2 new
tests (suite now 141, all passing). Demo re-verified same run
(10,000 in → 1,589 governed, 8,411 quarantined, reasons
unchanged; runtime 0.497s; governed, quarantine, and
summary.json outputs byte-identical to pre-run outputs;
audit.csv 10,001 lines; zero raw member IDs, zero patient
names in all outputs; CLI smoke-tested on an AM/PM
timezone-suffixed month-name-datetime 2-row CSV: 2 in,
1 governed, 1 quarantined).

- Nov 5, 2026 build block (9:05 AM run):
  two-digit-year slash dates and datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written in
  legacy two-digit-year slash form ("03/15/26" or "15/03/26",
  the way legacy exports write dates) now normalizes to ISO
  form (YYYY-MM-DD) on read and governs instead of quarantining
  as unparseable_date; the two-digit year follows Python's
  strptime %y pivot (00-68 read as 2000-2068, 69-99 as
  1969-1999), so "03/15/99" governs as 1999-03-15; the same
  US-first order holds ("03/04/26" reads as 2026-03-04), and
  a leading component above 12 reads day-first ("26/03/15"
  governs as 2015-03-26), so there is no separate year-first
  two-digit form; two-digit-year slash datetimes ("03/15/26
  10:30:00", fractional and timezone-suffixed forms, and
  weekday-prefixed AM/PM forms such as "Sunday, 03/16/26
  10:30:00 am +05:30") normalize to their date part the same
  way; while an impossible two-digit-year date ("02/30/26")
  or a malformed suffix ("03/15/26 10:30:00+99:99") is left
  untouched so the gates quarantine it normally; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 143, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.459s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a two-digit-year
  slash-date 2-row CSV: 2 in, 1 governed, 1 quarantined).

- Nov 5, 2026 build block (3:05 PM run):
  two-digit-year dot-separated dates and datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written in legacy two-digit-year dot form
  ("03.15.26" or "15.03.26", the way legacy exports write
  dates) now normalizes to ISO form (YYYY-MM-DD) on read and
  governs instead of quarantining as unparseable_date; the
  two-digit year follows Python's strptime %y pivot (00-68
  read as 2000-2068, 69-99 as 1969-1999), so "03.15.99"
  governs as 1999-03-15; the same US-first order holds
  ("03.04.26" reads as 2026-03-04), and a leading component
  above 12 reads day-first ("26.03.15" governs as
  2015-03-26), so there is no separate year-first two-digit
  form; two-digit-year dot datetimes ("03.15.26 10:30:00",
  fractional and timezone-suffixed forms, and weekday-prefixed
  AM/PM forms such as "Sunday, 03.16.26 10:30:00 am +05:30")
  normalize to their date part the same way; while an
  impossible two-digit-year date ("02.30.26") or a malformed
  suffix ("03.15.26 10:30:00+99:99") is left untouched so the
  gates quarantine it normally; the quality gates stay strict
  and see only the normalized value; 2 new tests (suite now
  145, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.556s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv 10,001
  lines; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a two-digit-year dot-date
  2-row CSV: 2 in, 1 governed, 1 quarantined).

- Nov 5, 2026 build block (9:05 PM run):
  two-digit-year numeric hyphen dates and datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written in legacy two-digit-year hyphen form
  ("03-15-26" or "15-03-26", the way legacy exports write
  dates) now normalizes to ISO form (YYYY-MM-DD) on read and
  governs instead of quarantining as unparseable_date; the
  two-digit year follows Python's strptime %y pivot (00-68
  read as 2000-2068, 69-99 as 1969-1999), so "03-15-99"
  governs as 1999-03-15; the same US-first order holds
  ("03-04-26" reads as 2026-03-04), and a leading component
  above 12 reads day-first ("26-03-15" governs as
  2015-03-26), so there is no separate year-first two-digit
  form; two-digit-year hyphen datetimes ("03-15-26 10:30:00",
  fractional and timezone-suffixed forms, and weekday-prefixed
  AM/PM forms such as "Sunday, 03-16-26 10:30:00 am +05:30")
  normalize to their date part the same way; while an
  impossible two-digit-year date ("02-30-26") or a malformed
  suffix ("03-15-26 10:30:00+99:99") is left untouched so the
  gates quarantine it normally; the quality gates stay strict
  and see only the normalized value; 2 new tests (suite now
  147, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.499s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv 10,001
  lines; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a two-digit-year hyphen-date
  2-row CSV: 2 in, 1 governed, 1 quarantined).

- Nov 6, 2026 build block (3:05 AM run):
  two-digit-year underscore dates and datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written in legacy two-digit-year underscore
  form ("03_15_26" or "15_03_26", the way legacy exports
  write dates) now normalizes to ISO form (YYYY-MM-DD) on
  read and governs instead of quarantining as
  unparseable_date; the two-digit year follows Python's
  strptime %y pivot (00-68 read as 2000-2068, 69-99 as
  1969-1999), so "03_15_99" governs as 1999-03-15; the same
  US-first order holds ("03_04_26" reads as 2026-03-04),
  and a leading component above 12 reads day-first
  ("26_03_15" governs as 2015-03-26), so there is no
  separate year-first two-digit form; two-digit-year
  underscore datetimes ("03_15_26 10:30:00", fractional and
  timezone-suffixed forms, and weekday-prefixed AM/PM forms
  such as "Sunday, 03_16_26 10:30:00 am +05:30") normalize
  to their date part the same way; while an impossible
  two-digit-year date ("02_30_26") or a malformed suffix
  ("03_15_26 10:30:00+99:99") is left untouched so the
  gates quarantine it normally; the quality gates stay strict
  and see only the normalized value; 2 new tests (suite now
  149, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.522s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv 10,001
  lines, differing only in its timestamp column; zero raw
  member IDs, zero patient names in all outputs; CLI
  smoke-tested on a two-digit-year underscore-date 2-row CSV:
  2 in, 1 governed, 1 quarantined).

- Nov 6, 2026 build block (9:05 PM run):
  two-digit-year month-name dates and datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written in legacy two-digit-year month-name
  form ("Mar 15, 26" or "15 Mar 26", "15-Mar-26" or
  "Mar-15-26", the way legacy exports write dates) now
  normalizes to ISO form (YYYY-MM-DD) on read and governs
  instead of quarantining as unparseable_date; the
  two-digit year follows Python's strptime %y pivot (00-68
  read as 2000-2068, 69-99 as 1969-1999), so "Mar 15, 99"
  governs as 1999-03-15; the four-digit-year formats are
  tried first, so a four-digit year never reaches a %y
  format; two-digit-year month-name datetimes ("Mar 15, 26
  10:30:00", fractional and timezone-suffixed forms
  included) and weekday-prefixed and ordinal forms
  ("Sunday, March 16, 26 10:30:00 am +05:30",
  "March 15th, 26") normalize to their date part the same
  way, through the same candidate stripping; while an
  impossible two-digit-year month-name date ("Feb 30, 26")
  or a malformed suffix ("Mar 15, 26 10:30:00+99:99") is
  left untouched so the gates quarantine it normally; the
  quality gates stay strict and see only the normalized
  value; 2 new tests (suite now 151, all passing). Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.522s;
  governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001
  lines, differing only in its timestamp column; zero raw
  member IDs, zero patient names in all outputs; CLI
  smoke-tested on a two-digit-year month-name-date 2-row
  CSV: 2 in, 1 governed, 1 quarantined).

- Nov 7, 2026 build block (3:05 AM run):
  two-digit-year compact dates and datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written in legacy two-digit-year compact
  form ("031526" or "150326", the way legacy mainframe
  exports write dates) now normalizes to ISO form
  (YYYY-MM-DD) on read and governs instead of quarantining
  as unparseable_date; the two-digit year follows Python's
  strptime %y pivot (00-68 read as 2000-2068, 69-99 as
  1969-1999), so "031599" governs as 1999-03-15; the same
  US-first order holds ("030426" reads as 2026-03-04),
  and a leading component above 12 reads day-first
  ("260315" governs as 2015-03-26), so there is no
  separate year-first two-digit form; two-digit-year
  compact datetimes ("031526 10:30:00Z", fractional and
  timezone-suffixed forms, and weekday-prefixed AM/PM
  forms such as "Sunday, 031626 10:30:00 am +05:30")
  normalize to their date part the same way; while an
  impossible two-digit-year compact date ("023026") or a
  malformed suffix ("031526 10:30:00+99:99") is left
  untouched so the gates quarantine it normally; the
  quality gates stay strict and see only the normalized
  value; 2 new tests (suite now 153, all passing). Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.601s;
  governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001
  lines, differing only in its timestamp column; zero raw
  member IDs, zero patient names in all outputs; CLI
  smoke-tested on a two-digit-year compact-date 2-row
  CSV: 2 in, 1 governed, 1 quarantined).

Nov 7, 2026 build block (9:05 AM run):
Unix epoch timestamps (read_claims_csv in
hipaa_pipeline_framework/io.py) — a service_date written as a
bare Unix epoch — a nine- or ten-digit count of seconds since
1970-01-01 UTC ("1710460800") or a twelve- or thirteen-digit
count of milliseconds ("1710460800000"), the way API and
database exports write timestamps — now converts to its UTC
date (YYYY-MM-DD) and governs instead of quarantining as
unparseable_date; only epochs whose UTC date falls in
2000-01-01..2100-01-01 are accepted, so an epoch outside that
window ("9999999999" reads as 2286, "0000000000" as 1970) is
left untouched so the gates quarantine it normally, as is an
eleven-digit bare number, which is ambiguous between seconds
and milliseconds, and a bare number of any other length
("12345"); a non-midnight epoch still governs as its UTC date
part; the quality gates stay strict and see only the
normalized value; 2 new tests (suite now 155, all passing).
Demo re-verified same run (10,000 in → 1,589 governed, 8,411
quarantined, reasons unchanged; runtime 0.473s; governed,
quarantine, and summary.json outputs byte-identical to
pre-run outputs; audit.csv 10,001 lines; zero raw member
IDs, zero patient names in all outputs; CLI smoke-tested on
an epoch-timestamp 2-row CSV: 2 in, 1 governed,
1 quarantined).

Nov 7, 2026 build block (3:05 PM run):
Unix microsecond epoch timestamps (read_claims_csv in
hipaa_pipeline_framework/io.py) — a service_date written as a
bare Unix epoch in microseconds — a fifteen- or sixteen-digit
count since 1970-01-01 UTC ("1710460800000000"), the way API and
database exports write timestamps — now converts to its UTC
date (YYYY-MM-DD) and governs instead of quarantining as
unparseable_date; only epochs whose UTC date falls in
2000-01-01..2100-01-01 are accepted, so a microsecond epoch
outside that window ("9999999999999999" reads as 2286,
"171046080000000" reads as 1975) is left untouched so the gates
quarantine it normally, as is a fourteen-digit bare number, which
can only be microseconds before 2000, and a seventeen-digit bare
number, which no branch claims; a non-midnight microsecond epoch
still governs as its UTC date part; the quality gates stay strict
and see only the normalized value; 2 new tests (suite now 157,
all passing). Demo re-verified same run (10,000 in → 1,589
governed, 8,411 quarantined, reasons unchanged; runtime 0.389s;
governed, quarantine, and summary.json outputs byte-identical to
pre-run outputs; audit.csv 10,001 lines; zero raw member IDs,
zero patient names in all outputs; CLI smoke-tested on a
microsecond-epoch 2-row CSV: 2 in, 1 governed, 1 quarantined).

Nov 7, 2026 build block (9:05 PM run):
Unix nanosecond epoch timestamps (read_claims_csv in
hipaa_pipeline_framework/io.py) — a service_date written as a
bare Unix epoch in nanoseconds — an eighteen- or nineteen-digit
count since 1970-01-01 UTC ("1710460800000000000"), the way API and
database exports write timestamps — now converts to its UTC
date (YYYY-MM-DD) and governs instead of quarantining as
unparseable_date; only epochs whose UTC date falls in
2000-01-01..2100-01-01 are accepted, so a nanosecond epoch
outside that window ("9999999999999999999" reads as 2286,
"171046080000000000" reads as 1975) is left untouched so the gates
quarantine it normally, as is a seventeen-digit bare number, which
can only be nanoseconds before 2000, and a twenty-digit bare
number, which no branch claims; a non-midnight nanosecond epoch
still governs as its UTC date part; the quality gates stay strict
and see only the normalized value; 2 new tests (suite now 159,
all passing). Demo re-verified same run (10,000 in → 1,589
governed, 8,411 quarantined, reasons unchanged; runtime 0.390s;
governed, quarantine, and summary.json outputs byte-identical to
pre-run outputs; audit.csv 10,001 lines, differing only in its
timestamp column; zero raw member IDs, zero patient names in all
outputs; CLI smoke-tested on a nanosecond-epoch 2-row CSV: 2 in,
1 governed, 1 quarantined).

Nov 8, 2026 build block (9:05 AM run):
Ordinal (Julian) dates (read_claims_csv in
hipaa_pipeline_framework/io.py) — a service_date written as a
seven-digit YYYYDDD day-of-year form ("2026074", the way
mainframe exports write dates) or the ISO 8601 ordinal form
("2026-074") — now converts to its calendar date (YYYY-MM-DD)
and governs instead of quarantining as unparseable_date; a
day-of-year that is not a real day of that year ("2026366" in
2026, which has 365 days, or "2026000") is left untouched so
the gates quarantine it normally, as is a weekday-prefixed
ordinal date with a bogus label ("Funday, 2026074"); weekday-
prefixed ("Sunday, 2026075"), timezone-suffixed ("2026074
10:30:00Z"), fractional-second, and AM/PM ordinal datetimes
normalize to their date part the same way; the parsed year is
checked against the written year because strptime's %j rolls a
too-large day into the next year instead of failing; the
quality gates stay strict and see only the normalized value; 2
new tests (suite now 161, all passing). Demo re-verified same
run (10,000 in → 1,589 governed, 8,411 quarantined, reasons
unchanged; runtime 0.489s; governed, quarantine, and
summary.json outputs byte-identical to pre-run outputs;
audit.csv 10,001 lines, differing only in its timestamp
column; zero raw member IDs, zero patient names in all
outputs; CLI smoke-tested on an ordinal-date 2-row CSV: 2 in,
1 governed, 1 quarantined).

Nov 8, 2026 build block (9:05 PM run):
ISO week dates (read_claims_csv in
hipaa_pipeline_framework/io.py) — a service_date written as an
ISO 8601 week date ("2026-W11-1", the way scheduling exports write
dates) or the compact form ("2026W111") or the week alone
("2026-W11", its Monday) — now converts to its calendar date
(YYYY-MM-DD) and governs instead of quarantining as
unparseable_date; a week that does not exist in that year
("2025-W53-1", a 52-week year) or a weekday outside 1-7
("2026-W11-8") is left untouched so the gates quarantine it
normally, as is a weekday-prefixed week date with a bogus label
("Funday, 2026-W11-1") or a malformed suffix ("2026-W11-1
10:30:00+99:99"); weekday-prefixed ("Sunday, 2026-W11-2"),
timezone-suffixed ("2026-W11-1 10:30:00Z"), and fractional-second
week-date datetimes normalize to their date part the same way; the
week-only form parses via fromisocalendar because strptime's %G
needs a weekday directive, and the parsed ISO year and week are
checked against the written ones; the quality gates stay strict
and see only the normalized value; 2 new tests (suite now 163,
all passing). Demo re-verified same run (10,000 in → 1,589
governed, 8,411 quarantined, reasons unchanged; runtime 0.504s;
governed, quarantine, and summary.json outputs byte-identical to
pre-run outputs; audit.csv 10,001 lines, differing only in its
timestamp column; zero raw member IDs, zero patient names in all
outputs; CLI smoke-tested on an ISO-week-date 2-row CSV: 2 in,
1 governed, 1 quarantined).

- Nov 9, 2026 build block (9:05 AM run):
  space-separated timezone suffixes on month-name datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as a month-name datetime carrying its
  zone after a space ("Mar 15, 2026 10:30:00 +05:00", "15 Mar
  2026 10:30:00 -0400", or "Mar 15, 2026 10:30:00 Z", the way
  API and EHR exports write zoned month-name timestamps) now
  has the suffix and its separating space stripped on read and
  normalizes to its date part (YYYY-MM-DD) and governs instead
  of quarantining as unparseable_date; a named RFC 2822 zone
  ("Sun, 15 Mar 2026 10:30:00 GMT", "15 Mar 2026 10:30:00
  EST", "Mar 15, 2026 10:30:00 UTC", the way email headers
  write zoned month-name timestamps) strips the same way, but
  only from the RFC 2822 obsolete-zone list plus UTC (UT, GMT,
  UTC, EST, EDT, CST, CDT, MST, MDT, PST, PDT), and the
  AM/PM marker step drops a named zone trailing a marker
  ("Mar 15, 2026 10:30:00 AM GMT"); weekday-prefixed,
  fractional-second, hyphenated, and AM/PM forms normalize
  the same way. This also fixes a latent gap: stripping an
  attached suffix left no trailing space, but stripping a
  space-separated one left "10:30:00 " behind, which strptime
  rejects — the space-separated form quarantined until now
  while the attached form governed (verified by probe before
  the fix; the same latent trailing-space issue was probed in
  the slash, dot, compact, underscore, and numeric-hyphen
  families and still stands there for a later run). An unknown
  zone ("15 Mar 2026 10:30:00 XYZ"), an attached named zone
  with no space ("15 Mar 2026 10:30:00GMT"), a malformed
  numeric suffix ("Mar 15, 2026 10:30:00 +99:99"), an
  impossible date carrying a valid suffix ("Feb 30, 2026
  10:00:00 GMT"), or a bogus weekday label ("Funday, 15 Mar
  2026 10:30:00 GMT") is left untouched so the gates
  quarantine it normally; only the date part governs, so no
  zone is ever converted; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 165,
  all passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.400s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines;
  zero raw member IDs, zero patient names in all outputs;
  CLI smoke-tested on a space-separated-tz 2-row CSV: 2 in,
  1 governed, 1 quarantined).
- Nov 9, 2026 build block (3:05 PM run):
  space-separated timezone suffixes on slash datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as a slash datetime carrying its zone
  after a space ("03/15/2026 10:30:00 +05:00", "03/15/2026
  10:30:00 -0400", or "03/15/2026 10:30:00 Z", the way API and
  EHR exports write zoned slash timestamps) now has the suffix
  and its separating space stripped on read and normalizes to
  its date part (YYYY-MM-DD) and governs instead of
  quarantining as unparseable_date; weekday-prefixed,
  fractional-second, day-first, year-first, two-digit-year,
  T-separated, and AM/PM forms (suffix before the marker,
  "03/15/2026 10:30:00 +05:00 AM") normalize the same way.
  This closes the latent trailing-space gap the 9:05 AM run
  probed in this family: stripping a space-separated suffix
  left "10:30:00 " behind, which strptime rejects — the
  space-separated form quarantined until now while the
  attached form governed (verified by probe before the fix;
  the same latent issue still stands in the dot, compact,
  underscore, and numeric-hyphen families for a later run).
  A malformed numeric suffix ("03/15/2026 10:30:00 +99:99"),
  an out-of-range offset ("+25:00", "+05:60"), a malformed
  marker ("03/15/2026 10:30:00 +05:00 XM"), an impossible
  date carrying a valid suffix ("02/30/2026 10:30:00
  +05:00"), or a bogus weekday label ("Funday, 03/15/2026
  10:30:00 +05:00") is left untouched so the gates
  quarantine it normally; only the date part governs, so no
  zone is ever converted; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 167,
  all passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.479s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  differing only in its timestamp column; audit.jsonl
  identical ignoring timestamps; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a
  space-separated-tz 2-row CSV: 2 in, 1 governed,
  1 quarantined).
- Nov 10, 2026 build block (3:05 AM run):
  space-separated timezone suffixes on dot datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as a dot datetime carrying its zone
  after a space ("2026.03.15 10:30:00 +05:00", "2026.03.15
  10:30:00 -0400", or "2026.03.15 10:30:00 Z", the way API and
  EHR exports write zoned dot timestamps) now has the suffix
  and its separating space stripped on read and normalizes to
  its date part (YYYY-MM-DD) and governs instead of
  quarantining as unparseable_date; weekday-prefixed,
  fractional-second, two-digit-year (US and day-first),
  T-separated, and AM/PM forms (suffix before the marker,
  "2026.03.15 10:30:00 +05:00 AM") normalize the same way.
  This closes the latent trailing-space gap the Nov 9 3:05 PM
  run probed in this family: stripping a space-separated suffix
  left "10:30:00 " behind, which strptime rejects — the
  space-separated form quarantined until now while the
  attached form governed (verified by probe before the fix;
  the same latent issue still stands in the compact,
  underscore, and numeric-hyphen families for a later run).
  A malformed numeric suffix ("2026.03.15 10:30:00 +99:99"),
  an out-of-range offset ("+25:00", "+05:60"), a malformed
  marker ("2026.03.15 10:30:00 +05:00 XM"), an impossible
  date carrying a valid suffix ("2026.02.30 10:00:00
  +05:00"), or a bogus weekday label ("Funday, 2026.03.15
  10:30:00 +05:00") is left untouched so the gates
  quarantine it normally; only the date part governs, so no
  zone is ever converted; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 169,
  all passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.454s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  identical ignoring its timestamp column; audit.jsonl
  identical ignoring timestamps; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a
  space-separated-tz 2-row CSV: 2 in, 1 governed,
  1 quarantined).
- Nov 10, 2026 build block (9:05 AM run):
  space-separated timezone suffixes on compact datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as a compact datetime carrying its zone
  after a space ("20260315 10:30:00 +05:00", "20260315
  10:30:00 -0400", or "20260315 10:30:00 Z", the way API and
  EHR exports write zoned compact timestamps) now has the suffix
  and its separating space stripped on read and normalizes to
  its date part (YYYY-MM-DD) and governs instead of
  quarantining as unparseable_date; weekday-prefixed,
  fractional-second, no-seconds, no-colon-offset, T-separated,
  and AM/PM forms (suffix before the marker,
  "20260315 10:30:00 +05:00 AM") normalize the same way.
  Unlike the slash and dot families, the compact guards are
  strict fullmatches, so the fix also widens the guard arms to
  accept an optional space before the trailing zone — the
  trailing-space strip alone would never have been reached.
  This closes the latent gap the Nov 10 3:05 AM run probed in
  this family: the space-separated form quarantined until now
  while the attached form governed (verified by probe before
  the fix; the same latent issue still stands in the
  two-digit-year compact, underscore, and numeric-hyphen
  families for a later run). A malformed numeric suffix
  ("20260315 10:30:00 +99:99"), an out-of-range offset
  ("+25:00", "+05:60"), a malformed marker ("20260315
  10:30:00 +05:00 XM"), an impossible date carrying a valid
  suffix ("20260230 10:00:00 +05:00"), or a bogus weekday
  label ("Funday, 20260315 10:30:00 +05:00") is left untouched
  so the gates quarantine it normally; only the date part
  governs, so no zone is ever converted; the quality gates stay
  strict and see only the normalized value; 2 new tests (suite
  now 171, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged; runtime
  0.496s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  identical ignoring its timestamp column; audit.jsonl
  identical ignoring timestamps; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a
  space-separated-tz 2-row CSV: 2 in, 1 governed,
  1 quarantined).
- Nov 10, 2026 build block (9:05 PM run):
  space-separated timezone suffixes on underscore datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as an underscore datetime carrying its zone
  after a space ("2026_03_15 10:30:00 +05:00", "2026_03_15
  10:30:00 -0400", or "2026_03_15 10:30:00 Z", the way API and
  EHR exports write zoned underscore timestamps) now has the suffix
  and its separating space stripped on read and normalizes to
  its date part (YYYY-MM-DD) and governs instead of
  quarantining as unparseable_date; weekday-prefixed,
  fractional-second, two-digit-year, no-seconds, no-colon-offset,
  T-separated, and AM/PM forms (suffix before the marker,
  "2026_03_15 10:30:00 +05:00 AM") normalize the same way.
  Like the compact family, the underscore guards are strict
  fullmatches, so the fix also widens the guard arms to accept an
  optional space before the trailing zone — the trailing-space
  strip alone would never have been reached. This closes the
  latent gap the Nov 10 3:05 AM run probed in this family: the
  space-separated form quarantined until now while the attached
  form governed (verified by probe before the fix; the same latent
  issue still stands in the two-digit-year compact and
  numeric-hyphen families for a later run). A malformed numeric
  suffix ("2026_03_15 10:30:00 +99:99"), an out-of-range offset
  ("+25:00", "+05:60"), a malformed marker ("2026_03_15
  10:30:00 +05:00 XM"), an impossible date carrying a valid
  suffix ("2026_02_30 10:00:00 +05:00"), or a bogus weekday
  label ("Funday, 2026_03_15 10:30:00 +05:00") is left untouched
  so the gates quarantine it normally; only the date part
  governs, so no zone is ever converted; the quality gates stay
  strict and see only the normalized value; 2 new tests (suite
  now 173, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged; runtime
  0.447s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  differing only in its timestamp column; audit.jsonl
  differing only in its timestamp column; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a
  space-separated-tz 2-row CSV: 2 in, 1 governed,
  1 quarantined).
- Nov 11, 2026 build block (3:05 AM run):
  space-separated timezone suffixes on numeric hyphen datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as a numeric hyphen datetime carrying its
  zone after a space ("03-15-2026 10:30:00 +05:00", "03-15-2026
  10:30:00 -0400", or "03-15-2026 10:30:00 Z", the way API and EHR
  exports write zoned hyphen timestamps) now has the suffix and
  its separating space stripped on read and normalizes to its date
  part (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; weekday-prefixed, fractional-second,
  two-digit-year, day-first, no-seconds, no-colon-offset,
  T-separated, and AM/PM forms (suffix before the marker,
  "03-15-2026 10:30:00 +05:00 AM") normalize the same way.
  Like the compact and underscore families, the hyphen guards are
  strict fullmatches, so the fix also widens the guard arms to
  accept an optional space before the trailing zone — the
  trailing-space strip alone would never have been reached.
  This closes the latent gap the Nov 10 3:05 AM run probed in this
  family: the space-separated form quarantined until now while the
  attached form governed (verified by probe before the fix; the
  same latent issue now stands only in the two-digit-year compact
  family for a later run). A malformed numeric suffix
  ("03-15-2026 10:30:00 +99:99"), an out-of-range offset
  ("+25:00", "+05:60"), a malformed marker ("03-15-2026
  10:30:00 +05:00 XM"), an impossible date carrying a valid
  suffix ("02-30-2026 10:00:00 +05:00"), or a bogus weekday
  label ("Funday, 03-15-2026 10:30:00 +05:00") is left untouched
  so the gates quarantine it normally; only the date part
  governs, so no zone is ever converted; the quality gates stay
  strict and see only the normalized value; 2 new tests (suite
  now 175, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged; runtime
  0.424s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines and
  audit.jsonl identical ignoring their timestamp columns; zero
  raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a space-separated-tz numeric-hyphen 2-row CSV:
  2 in, 1 governed, 1 quarantined).
- Nov 11, 2026 build block (9:05 AM run):
  space-separated timezone suffixes on two-digit-year compact
  datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a two-digit-year compact datetime carrying its zone after a
  space ("031526 10:30:00 +05:00", "031526 10:30:00 -0400",
  or "031526 10:30:00 Z", the way API and EHR exports write
  zoned compact timestamps) now has the suffix and its
  separating space stripped on read and normalizes to its date
  part (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; weekday-prefixed, fractional-second,
  day-first, no-seconds, T-separated, and AM/PM forms (suffix
  before the marker, "031526 10:30:00 +05:00 AM") normalize
  the same way. Like the compact, underscore, and
  numeric-hyphen families, the guards are strict fullmatches,
  so the fix widens the guard arms to accept an optional space
  before the trailing zone, and adds the trailing-space strip
  after the suffix strip that the short-compact branch was
  missing — the strip alone would never have been reached.
  This closes the last latent trailing-space gap: the
  month-name, slash, dot, compact, underscore, and
  numeric-hyphen families were all closed by earlier runs. A
  malformed numeric suffix ("031526 10:30:00 +99:99"), an
  out-of-range offset ("+25:00"), an impossible date carrying
  a valid suffix ("023026 10:30:00 +05:00"), or a bogus
  weekday label ("Funday, 031526 10:30:00 +05:00") is left
  untouched so the gates quarantine it normally; only the date
  part governs, so no zone is ever converted; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 177, all passing). Demo re-verified same
  run (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.415s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, identical ignoring its timestamp
  column; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a space-separated-tz
  two-digit-year-compact 2-row CSV: 2 in, 1 governed,
  1 quarantined).
- Nov 11, 2026 build block (3:05 PM run):
  space-separated timezone suffixes on ISO week-date
  datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  an ISO week-date datetime carrying its zone after a space
  ("2026-W11-1 10:30:00 +05:00", "2026-W11-1 10:30:00 -0400",
  or "2026-W11-1 10:30:00 Z", the way API and EHR exports write
  zoned week-date timestamps) now has the suffix and its
  separating space stripped on read and normalizes to its date
  part (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; weekday-prefixed, fractional-second,
  T-separated, compact-form, and no-seconds forms normalize
  the same way. Like the compact, underscore, and
  numeric-hyphen families, the week-date guards are strict
  fullmatches, so the fix widens the guard arm to accept an
  optional space before the trailing zone, and adds the
  trailing-space strip after the suffix strip that the
  week-date branch was missing — the strip alone would never
  have been reached. This closes a gap the Nov 11 3:05 PM
  probe found: the space-separated form quarantined until now
  while the attached form governed (verified by probe before
  the fix; the same latent issue now stands only in the
  ordinal-date family, and named zones such as GMT/EST are
  still unhandled outside the month-name family, for later
  runs). A malformed numeric suffix ("2026-W11-1 10:30:00
  +99:99"), an out-of-range offset ("+25:00", "+05:60"), an
  impossible week carrying a valid suffix ("2025-W53-1
  10:30:00 +05:00"), or a bogus weekday label ("Funday,
  2026-W11-1 10:30:00 +05:00") is left untouched so the
  gates quarantine it normally; only the date part governs,
  so no zone is ever converted; the quality gates stay
  strict and see only the normalized value; 2 new tests
  (suite now 179, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.660s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, audit counts match the pipeline
  counts; zero raw member IDs in all outputs; CLI
  smoke-tested on a space-separated-tz week-date 2-row CSV:
  2 in, 1 governed, 1 quarantined).
- Nov 11, 2026 build block (9:05 PM run):
  space-separated timezone suffixes on ordinal-date
  datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  an ordinal-date datetime carrying its zone after a space
  ("2026074 10:30:00 +05:00", "2026-074 10:30:00 -0400",
  or "2026074 10:30:00 Z", the way API and EHR exports write
  zoned ordinal timestamps) now has the suffix and its
  separating space stripped on read and normalizes to its date
  part (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; weekday-prefixed, fractional-second,
  T-separated, no-seconds, and AM/PM forms (suffix before the
  marker, "2026074 10:30:00 +05:00 AM") normalize the same
  way. Like the compact, underscore, numeric-hyphen, and
  week-date families, the ordinal guards are strict
  fullmatches, so the fix widens the guard arms to accept an
  optional space before the trailing zone (the attached-tz,
  fractional, and suffix-before-marker AM/PM arms), and adds
  the trailing-space strip after the suffix strip that the
  ordinal branch was missing — the strip alone would never
  have been reached. This closes a gap the Nov 11 9:05 PM
  probe found: the space-separated form quarantined until now
  while the attached form governed (verified by probe before
  the fix; the ordinal family was the last one standing with
  this latent issue — month-name, slash, dot, compact,
  underscore, numeric-hyphen, two-digit-year compact, and
  week-date are all closed; named zones such as GMT/EST are
  still unhandled outside the month-name family, for later
  runs). A malformed numeric suffix ("2026074 10:30:00
  +99:99"), an out-of-range offset ("+25:00", "+05:60"), an
  impossible day carrying a valid suffix ("2026366 10:30:00
  +05:00"), or a bogus weekday label ("Funday, 2026074
  10:30:00 +05:00") is left untouched so the gates quarantine
  it normally; only the date part governs, so no zone is ever
  converted; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 181, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed,
  8,411 quarantined, reasons unchanged; runtime 0.457s;
  governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  audit counts match the pipeline counts; zero raw member IDs
  in all outputs; CLI smoke-tested on a space-separated-tz
  ordinal 2-row CSV: 2 in, 1 governed, 1 quarantined).
- Nov 12, 2026 build block (3:05 AM run):
  named RFC 2822 timezone zones on ISO datetimes
  (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  an ISO datetime carrying a named zone ("2026-03-15 10:30:00
  GMT", "2026-03-15T09:00:00 EST", or a weekday-prefixed
  "Sunday, 2026-03-15 10:30:00 GMT", the way email headers
  write zoned ISO timestamps) now has the zone stripped on
  read and normalizes to its date part (YYYY-MM-DD) and governs
  instead of quarantining as unparseable_date; fractional-second,
  no-seconds, lowercase ("utc"), and AM/PM forms normalize the
  same way, in both orders — suffix trailing the marker
  ("2026-03-15 10:30:00 AM GMT") and suffix before the marker
  ("2026-03-15 10:30:00 GMT AM"). The ISO branch strips zones
  in two places (before the marker strip, and again after it),
  so the fix adds the named-zone alternative to both: only the
  RFC 2822 obsolete-zone list plus UTC is accepted — UT, GMT,
  UTC, EST, EDT, CST, CDT, MST, MDT, PST, PDT — mirroring the
  month-name family, which was the only family handling named
  zones until now. This closes a gap the Nov 12 3:05 AM probe
  found: the named-zone form quarantined until now while the
  attached "Z" and numeric-offset forms governed (verified by
  probe before the fix; named zones still stand in the slash,
  dot, compact, underscore, numeric-hyphen, two-digit-year,
  ordinal, and week-date families, for later runs). An unknown
  zone ("2026-03-15 10:30:00 XYZ"), a zone-like tail that is
  not a zone ("2026-03-15 10:30:00 WEST"), an impossible date
  carrying a valid zone ("2026-02-30 10:00:00 GMT"), an unknown
  zone trailing a marker ("2026-03-15 10:30:00 AM XYZ"), or a
  bogus weekday label ("Funday, 2026-03-15 10:30:00 GMT") is
  left untouched so the gates quarantine it normally; only the
  date part governs, so no zone is ever converted; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 183, all passing). Demo re-verified same
  run (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.438s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a named-zone ISO
  2-row CSV: 2 in, 1 governed, 1 quarantined).
- Nov 12, 2026 build block (9:05 AM run):
  named RFC 2822 timezone zones on slash datetimes
  (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a slash datetime carrying a named zone ("03/15/2026 10:30:00
  GMT", "03/15/2026T09:00:00 EST", or a weekday-prefixed
  "Sunday, 03/15/2026 10:30:00 GMT", the way email headers
  write zoned slash timestamps) now has the zone stripped on
  read and normalizes to its date part (YYYY-MM-DD) and governs
  instead of quarantining as unparseable_date; fractional-second,
  no-seconds, lowercase ("utc"), day-first, year-first,
  two-digit-year, and AM/PM forms normalize the same way, in
  both orders — suffix trailing the marker ("03/15/2026
  10:30:00 AM GMT") and suffix before the marker ("03/15/2026
  10:30:00 GMT AM"). The slash branch strips zones in two
  places (the AM/PM suffix step, and the timezone branch after
  the marker strip), so the fix adds the named-zone alternative
  to both: only the RFC 2822 obsolete-zone list plus UTC is
  accepted — UT, GMT, UTC, EST, EDT, CST, CDT, MST, MDT, PST,
  PDT — mirroring the ISO and month-name families. This closes
  a gap the Nov 12 9:05 AM probe found: the named-zone form
  quarantined until now while the attached "Z" and numeric-offset
  forms governed (verified by probe before the fix; named zones
  still stand in the dot, compact, underscore, numeric-hyphen,
  two-digit-year compact, ordinal, and week-date families, for
  later runs). An unknown zone ("03/15/2026 10:30:00 XYZ"), a
  zone-like tail that is not a zone ("03/15/2026 10:30:00
  WEST"), an impossible date carrying a valid zone
  ("02/30/2026 10:00:00 GMT"), an unknown zone trailing a
  marker ("03/15/2026 10:30:00 AM XYZ"), or a bogus weekday
  label ("Funday, 03/15/2026 10:30:00 GMT") is left untouched
  so the gates quarantine it normally; only the date part
  governs, so no zone is ever converted; the quality gates stay
  strict and see only the normalized value; 2 new tests (suite
  now 185, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged; runtime
  0.623s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  audit counts match the pipeline counts; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on a
  named-zone slash 2-row CSV: 2 in, 1 governed, 1 quarantined).

- Nov 12, 2026 build block (3:05 PM run):
  named RFC 2822 timezone zones on dot datetimes
  (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a dot datetime carrying a named zone ("2026.03.15 10:30:00
  GMT", "2026.03.15T09:00:00 EST", or a weekday-prefixed
  "Sunday, 2026.03.15 10:30:00 GMT", the way email headers
  write zoned dot timestamps) now has the zone stripped on
  read and normalizes to its date part (YYYY-MM-DD) and governs
  instead of quarantining as unparseable_date; fractional-second,
  no-seconds, lowercase ("utc"), two-digit-year, day-first
  two-digit-year, and AM/PM forms normalize the same way, in
  both orders — suffix trailing the marker ("2026.03.15
  10:30:00 AM GMT") and suffix before the marker ("2026.03.15
  10:30:00 GMT AM"). The dot branch strips zones in two
  places (the AM/PM suffix step, and the timezone branch after
  the marker strip), so the fix adds the named-zone alternative
  to both: only the RFC 2822 obsolete-zone list plus UTC is
  accepted — UT, GMT, UTC, EST, EDT, CST, CDT, MST, MDT, PST,
  PDT — mirroring the ISO, month-name, and slash families. This
  closes a gap the Nov 12 3:05 PM probe found: the named-zone
  form quarantined until now while the attached "Z" and
  numeric-offset forms governed (verified by probe before the
  fix; named zones still stand in the compact, underscore,
  numeric-hyphen, two-digit-year compact, ordinal, and
  week-date families, for later runs). An unknown zone
  ("2026.03.15 10:30:00 XYZ"), a zone-like tail that is not a
  zone ("2026.03.15 10:30:00 WEST"), an impossible date
  carrying a valid zone ("2026.02.30 10:00:00 GMT"), an unknown
  zone trailing a marker ("2026.03.15 10:30:00 AM XYZ"), or a
  bogus weekday label ("Funday, 2026.03.15 10:30:00 GMT") is
  left untouched so the gates quarantine it normally; only the
  date part governs, so no zone is ever converted; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 187, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.496s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, audit counts match the pipeline
  counts; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a named-zone dot 11-row CSV:
  11 in, 10 governed, 1 quarantined).

- Nov 12, 2026 build block (9:05 PM run):
  named RFC 2822 timezone zones on compact datetimes
  (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a compact datetime carrying a named zone ("20260315 10:30:00
  GMT", "20260315T09:00:00 EST", or a weekday-prefixed
  "Sunday, 20260315 10:30:00 GMT", the way email headers
  write zoned compact timestamps) now has the zone stripped on
  read and normalizes to its date part (YYYY-MM-DD) and governs
  instead of quarantining as unparseable_date; fractional-second,
  no-seconds, lowercase ("utc"), and AM/PM forms normalize the
  same way, in both orders — suffix trailing the marker
  ("20260315 10:30:00 AM GMT") and suffix before the marker
  ("20260315 10:30:00 GMT AM"). The compact branch strips zones
  in two places (the AM/PM suffix step, and the suffix strip
  after the marker strip), so the fix adds the named-zone
  alternative to both, and to the four timezone-carrying guard
  arms: only the RFC 2822 obsolete-zone list plus UTC is
  accepted — UT, GMT, UTC, EST, EDT, CST, CDT, MST, MDT, PST,
  PDT — mirroring the ISO, month-name, slash, and dot families.
  This closes a gap the Nov 12 9:05 PM probe found: the
  named-zone form quarantined until now while the attached "Z"
  and numeric-offset forms governed (verified by probe before
  the fix; named zones still stand in the underscore,
  numeric-hyphen, two-digit-year compact, ordinal, and
  week-date families, for later runs). An unknown zone
  ("20260315 10:30:00 XYZ"), a zone-like tail that is not a
  zone ("20260315 10:30:00 WEST"), an impossible date carrying
  a valid zone ("20260230 10:00:00 GMT"), an unknown zone
  trailing a marker ("20260315 10:30:00 AM XYZ"), or a bogus
  weekday label ("Funday, 20260315 10:30:00 GMT") is left
  untouched so the gates quarantine it normally; only the date
  part governs, so no zone is ever converted; the quality gates
  stay strict and see only the normalized value; 2 new tests
  (suite now 189, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.599s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, audit counts match the pipeline
  counts; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a named-zone compact 11-row CSV:
  11 in, 10 governed, 1 quarantined).

- Nov 13, 2026 build block (3:05 AM run):
  named RFC 2822 timezone zones on underscore datetimes
  (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  an underscore datetime carrying a named zone ("2026_03_15
  10:30:00 GMT", "2026_03_15T09:00:00 EST", or a
  weekday-prefixed "Sunday, 2026_03_15 10:30:00 GMT", the way
  email headers write zoned underscore timestamps) now has the
  zone stripped on read and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; fractional-second, no-seconds, lowercase
  ("utc"), two-digit-year, day-first two-digit-year, and AM/PM
  forms normalize the same way, in both orders — suffix
  trailing the marker ("2026_03_15 10:30:00 AM GMT") and suffix
  before the marker ("2026_03_15 10:30:00 GMT AM"). The
  underscore branch strips zones in two places (the AM/PM
  suffix step, and the suffix strip after the marker strip), so
  the fix adds the named-zone alternative to both, and to the
  six timezone-carrying guard arms (four-digit and
  two-digit-year forms each): only the RFC 2822 obsolete-zone
  list plus UTC is accepted — UT, GMT, UTC, EST, EDT, CST, CDT,
  MST, MDT, PST, PDT — mirroring the ISO, month-name, slash,
  dot, and compact families. This closes a gap the Nov 13 3:05
  AM probe found: the named-zone form quarantined until now
  while the attached "Z" and numeric-offset forms governed
  (verified by probe before the fix; named zones still stand in
  the numeric-hyphen, two-digit-year compact, ordinal, and
  week-date families, for later runs). An unknown zone
  ("2026_03_15 10:30:00 XYZ"), a zone-like tail that is not a
  zone ("2026_03_15 10:30:00 WEST"), an impossible date carrying
  a valid zone ("2026_02_30 10:00:00 GMT"), an unknown zone
  trailing a marker ("2026_03_15 10:30:00 AM XYZ"), or a bogus
  weekday label ("Funday, 2026_03_15 10:30:00 GMT") is left
  untouched so the gates quarantine it normally; only the date
  part governs, so no zone is ever converted; the quality gates
  stay strict and see only the normalized value; 2 new tests
  (suite now 191, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.445s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, audit counts match the pipeline
  counts; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a named-zone underscore 11-row
  CSV: 11 in, 10 governed, 1 quarantined).

- Nov 13, 2026 build block (9:05 AM run):
  named RFC 2822 timezone zones on numeric hyphen datetimes
  (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a numeric hyphen datetime carrying a named zone ("03-15-2026
  10:30:00 GMT", "15-03-2026T09:00:00 EST", or a
  weekday-prefixed "Sunday, 03-15-2026 10:30:00 GMT", the way
  email headers write zoned hyphen timestamps) now has the
  zone stripped on read and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; fractional-second, no-seconds, lowercase
  ("utc"), two-digit-year, day-first two-digit-year, and AM/PM
  forms normalize the same way, in both orders — suffix
  trailing the marker ("03-15-2026 10:30:00 AM GMT") and suffix
  before the marker ("03-15-2026 10:30:00 GMT AM"). The
  hyphen branch strips zones in two places (the AM/PM
  suffix step, and the suffix strip after the marker strip), so
  the fix adds the named-zone alternative to both, and to the
  three timezone-carrying guard arms: only the RFC 2822
  obsolete-zone list plus UTC is accepted — UT, GMT, UTC, EST,
  EDT, CST, CDT, MST, MDT, PST, PDT — mirroring the ISO,
  month-name, slash, dot, compact, and underscore families.
  This closes a gap the Nov 13 9:05 AM probe found: the
  named-zone form quarantined until now while the attached "Z"
  and numeric-offset forms governed (verified by probe before
  the fix; named zones still stand in the two-digit-year
  compact, ordinal, and week-date families, for later runs).
  An unknown zone ("03-15-2026 10:30:00 XYZ"), a zone-like tail
  that is not a zone ("03-15-2026 10:30:00 WEST"), an impossible
  date carrying a valid zone ("02-30-2026 10:00:00 GMT"), an
  unknown zone trailing a marker ("03-15-2026 10:30:00 AM XYZ"),
  or a bogus weekday label ("Funday, 03-15-2026 10:30:00 GMT")
  is left untouched so the gates quarantine it normally; only
  the date part governs, so no zone is ever converted; the
  quality gates stay strict and see only the normalized value;
  2 new tests (suite now 193, all passing). Demo re-verified
  same run (10,000 in → 1,589 governed, 8,411 quarantined,
  reasons unchanged; runtime 0.435s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, audit counts match the pipeline
  counts; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a named-zone hyphen 11-row CSV:
  11 in, 10 governed, 1 quarantined).

- Nov 13, 2026 build block (3:05 PM run):
  named RFC 2822 timezone zones on two-digit-year compact
  datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a two-digit-year compact datetime carrying a named zone
  ("031526 10:30:00 GMT", "031526T09:00:00 EST", or a
  weekday-prefixed "Sunday, 031526 10:30:00 GMT", the way
  email headers write zoned compact timestamps) now has the
  zone stripped on read and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; fractional-second, no-seconds, lowercase
  ("utc"), two-digit-year ("031599" governs as 1999-03-15),
  day-first, and AM/PM forms normalize the same way, in both
  orders — suffix trailing the marker ("031526 10:30:00 AM
  GMT") and suffix before the marker ("031526 10:30:00 GMT
  AM"). The two-digit-year compact branch strips zones in two
  places (the AM/PM suffix step, and the suffix strip after
  the marker strip), so the fix adds the named-zone
  alternative to both, and to the four timezone-carrying guard
  arms (plain, fractional-second, AM/PM-trailing, and
  suffix-before-marker): only the RFC 2822 obsolete-zone list
  plus UTC is accepted — UT, GMT, UTC, EST, EDT, CST, CDT,
  MST, MDT, PST, PDT — mirroring the ISO, month-name, slash,
  dot, compact, underscore, and numeric-hyphen families.
  This closes a gap the Nov 13 3:05 PM probe found: the
  named-zone form quarantined until now while the attached "Z"
  and numeric-offset forms governed (verified by probe before
  the fix; named zones still stand in the ordinal and
  week-date families, for later runs).
  An unknown zone ("031526 10:30:00 XYZ"), a zone-like tail
  that is not a zone ("031526 10:30:00 WEST"), an impossible
  date carrying a valid zone ("023026 10:00:00 GMT"), an
  unknown zone trailing a marker ("031526 10:30:00 AM XYZ"),
  or a bogus weekday label ("Funday, 031526 10:30:00 GMT")
  is left untouched so the gates quarantine it normally; only
  the date part governs, so no zone is ever converted; the
  quality gates stay strict and see only the normalized value;
  2 new tests (suite now 195, all passing). Demo re-verified
  same run (10,000 in → 1,589 governed, 8,411 quarantined,
  reasons unchanged; runtime 0.600s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, audit counts match the pipeline
  counts; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a named-zone two-digit-year
  compact 11-row CSV: 11 in, 10 governed, 1 quarantined).

- Nov 13, 2026 build block (9:05 PM run):
  named RFC 2822 timezone zones on ordinal (Julian) datetimes
  (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  an ordinal datetime carrying a named zone ("2026074
  10:30:00 GMT", "2026-074T09:00:00 EST", or a
  weekday-prefixed "Sunday, 2026075 10:30:00 GMT", the way
  email headers write zoned ordinal timestamps) now has the
  zone stripped on read and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; fractional-second, no-seconds, lowercase
  ("utc"), ISO-ordinal ("2026-074"), day 075, and AM/PM forms
  normalize the same way, in both orders — suffix trailing
  the marker ("2026074 10:30:00 AM GMT") and suffix before
  the marker ("2026074 10:30:00 GMT AM"). The ordinal branch
  strips zones in two places (the AM/PM suffix step, and the
  suffix strip after the marker strip), so the fix adds the
  named-zone alternative to both, and to the four
  timezone-carrying guard arms (plain, fractional-second,
  AM/PM-trailing, and suffix-before-marker): only the RFC
  2822 obsolete-zone list plus UTC is accepted — UT, GMT,
  UTC, EST, EDT, CST, CDT, MST, MDT, PST, PDT — mirroring
  the ISO, month-name, slash, dot, compact, underscore,
  numeric-hyphen, and two-digit-year compact families. This
  closes a gap the Nov 13 9:05 PM probe found: the named-zone
  form quarantined until now while the attached "Z" and
  numeric-offset forms governed (verified by probe before
  the fix; named zones still stand in the week-date family,
  for a later run). An unknown zone ("2026074 10:30:00 XYZ"),
  a zone-like tail that is not a zone ("2026074 10:30:00
  WEST"), an impossible date carrying a valid zone ("2026366
  10:00:00 GMT"), an unknown zone trailing a marker
  ("2026074 10:30:00 AM XYZ"), or a bogus weekday label
  ("Funday, 2026074 10:30:00 GMT") is left untouched so the
  gates quarantine it normally; only the date part governs,
  so no zone is ever converted; the quality gates stay strict
  and see only the normalized value; 2 new tests (suite now
  197, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.518s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv
  10,001 lines, audit counts match the pipeline counts;
  zero raw member IDs, zero patient names in all outputs;
  CLI smoke-tested on a named-zone ordinal 11-row CSV: 11
  in, 11 governed, 0 quarantined).

- Nov 14, 2026 build block (3:05 AM run):
  named RFC 2822 timezone zones on ISO week-date datetimes
  (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  an ISO week-date datetime carrying a named zone ("2026-W11-1
  10:30:00 GMT", "2026-W11-1T09:00:00 EST", or a
  weekday-prefixed "Sunday, 2026-W11-2 10:30:00 GMT", the way
  email headers write zoned week-date timestamps) now has the
  zone stripped on read and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; fractional-second, no-seconds, lowercase
  ("utc"), and compact ("2026W111") forms normalize the same
  way. Only the RFC 2822 obsolete-zone list plus UTC is
  accepted — UT, GMT, UTC, EST, EDT, CST, CDT, MST, MDT, PST,
  PDT — mirroring the ordinal family. This closes the gap the
  Nov 13 9:05 PM run left open: the named-zone form quarantined
  until now while the attached "Z" and numeric-offset forms
  governed (verified by probe before the fix). An unknown zone
  ("2026-W11-1 10:30:00 XYZ"), a zone-like tail that is not a
  zone ("2026-W11-1 10:30:00 WEST"), an impossible week
  carrying a valid zone ("2025-W53-1 10:00:00 GMT"), a weekday
  outside 1-7 carrying a valid zone ("2026-W11-8 10:30:00
  GMT"), or a bogus weekday label ("Funday, 2026-W11-1
  10:30:00 GMT") is left untouched so the gates quarantine it
  normally; only the date part governs, so no zone is ever
  converted; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 199, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed,
  8,411 quarantined, reasons unchanged; runtime 0.534s;
  governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  audit counts match the pipeline counts; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on a
  named-zone week-date 2-row CSV: 2 in, 1 governed,
  1 quarantined). Remaining gap noted: AM/PM week-date
  datetimes ("2026-W11-1 10:30:00 AM", with or without a
  trailing named zone) still quarantine — the week-date branch
  has no AM/PM handling yet — for a later run.
- Nov 14, 2026 build block (9:05 AM run):
  AM/PM ISO week-date datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  an ISO week-date datetime on a 12-hour clock ("2026-W11-1
  10:30:00 AM", "2026-W11-1T09:00:00 PM", or a
  weekday-prefixed "Sunday, 2026-W11-2 09:00:00 pm", the way
  exports write week-date datetimes with a 12-hour clock) now
  has its marker dropped on read and normalizes to its date
  part (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; fractional-second, no-seconds, lowercase
  ("am"), and compact ("2026W111") forms normalize the same
  way, as does an AM/PM form carrying a zone after the marker
  ("2026-W11-1 10:30:00 PM GMT") or before it ("2026-W11-1
  10:30:00Z AM", "2026-W11-1 10:30:00+05:30 PM"). This closes
  the gap the Nov 14 3:05 AM run left open: the AM/PM form
  quarantined until now while the 24-hour forms governed
  (verified by probe before the fix). A malformed marker
  ("2026-W11-1 10:30:00 XM"), an unknown zone after the
  marker ("2026-W11-1 10:30:00 AM XYZ"), a malformed offset
  after the marker ("2026-W11-1 10:30:00 AM +99:99"), an
  impossible week carrying a valid marker and zone
  ("2025-W53-1 10:00:00 AM Z"), a weekday outside 1-7
  carrying a valid marker ("2026-W11-8 10:30:00 AM"), or a
  bogus weekday label ("Funday, 2026-W11-1 10:30:00 AM") is
  left untouched so the gates quarantine it normally; only the
  date part governs, so the hour needs no conversion; the
  quality gates stay strict and see only the normalized value;
  2 new tests (suite now 201, all passing). Demo re-verified
  same run (10,000 in → 1,589 governed, 8,411 quarantined,
  reasons unchanged; runtime 0.671s; governed, quarantine,
  and summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, audit counts match the pipeline
  counts; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on an AM/PM week-date 2-row CSV:
  2 in, 1 governed, 1 quarantined).

- Nov 14, 2026 build block (3:05 PM run):
  plain 24-hour compact datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a compact datetime with no zone or marker ("20260315
  10:30:00", "20260315T09:00:00", or a weekday-prefixed
  "Sunday, 20260316 10:30:00", the way exports write compact
  datetimes) now normalizes to its date part (YYYY-MM-DD)
  and governs instead of quarantining as unparseable_date;
  no-seconds forms ("20260315 10:30", "20260315T09:00")
  normalize the same way. This closes the gap the probe
  found: every suffixed and marked compact variant governed
  while the plain form quarantined (verified by probe before
  the fix). An impossible plain compact datetime ("20260230
  10:00:00"), an unknown zone ("20260315 10:30:00 XYZ"), or
  a bogus weekday label ("Funday, 20260315 10:30:00") is left
  untouched so the gates quarantine it normally; only the
  date part governs, so the hour needs no conversion; the
  quality gates stay strict and see only the normalized value;
  2 new tests (suite now 203, all passing). Demo re-verified
  same run (10,000 in → 1,589 governed, 8,411 quarantined,
  reasons unchanged; runtime 0.609s; governed, quarantine,
  and summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, audit counts match the pipeline
  counts; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a plain compact-datetime
  2-row CSV: 2 in, 1 governed, 1 quarantined). Remaining
  gaps noted: the plain 24-hour form in the two-digit-year
  compact family ("260315 10:30:00" still quarantines) and
  colon-less basic ISO times ("20260315T103000", with or
  without a trailing "Z") — for later runs.

- Nov 14, 2026 build block (9:05 PM run):
  plain 24-hour two-digit-year compact datetimes
  (read_claims_csv in hipaa_pipeline_framework/io.py) — a
  service_date written as a two-digit-year compact datetime
  with no zone or marker ("031526 10:30:00", "031526T09:00:00",
  or a weekday-prefixed "Sunday, 031626 10:30:00", the way
  exports write compact datetimes) now normalizes to its date
  part (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; no-seconds forms ("031526 10:30",
  "031526T09:00") normalize the same way, and a leading
  component above 12 reads day-first ("260315 10:30:00"
  governs as 2015-03-26). This closes the gap the probe
  found: every suffixed and marked two-digit-year compact
  variant governed while the plain form quarantined (verified
  by probe before the fix) — the guard had no plain
  alternative, so the plain form never reached the parsers.
  An impossible plain two-digit-year compact datetime
  ("023026 10:00:00"), an unknown zone ("031526 10:30:00
  XYZ"), or a bogus weekday label ("Funday, 031526 10:30:00")
  is left untouched so the gates quarantine it normally; only
  the date part governs, so the hour needs no conversion; the
  quality gates stay strict and see only the normalized value;
  2 new tests (suite now 205, all passing). Demo re-verified
  same run (10,000 in → 1,589 governed, 8,411 quarantined,
  reasons unchanged; runtime 0.421s; governed, quarantine,
  and summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, audit counts match the pipeline
  counts; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a plain two-digit-year
  compact-datetime 2-row CSV: 2 in, 1 governed,
  1 quarantined). Remaining gap noted: colon-less basic ISO
  times ("20260315T103000", with or without a trailing "Z") —
  for a later run.

- Nov 15, 2026 build block (3:05 AM run):
  colon-less basic ISO times (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  compact datetime with a colon-less basic ISO time
  ("20260315T103000", with or without a trailing "Z", the way
  some API exports write compact datetimes with no colons in the
  time) now normalizes to its date part (YYYY-MM-DD) and governs
  instead of quarantining as unparseable_date; a no-seconds form
  ("20260315T1030"), a fractional-second form
  ("20260315T103000.123"), a timezone-suffixed form
  ("20260315T103000+05:30", a colon-less offset
  "20260315T103000+0530", or a named RFC 2822 zone
  "20260315T103000 GMT"), and a weekday-prefixed form ("Sunday,
  20260315T103000") normalize the same way. This closes the gap
  the Nov 14 9:05 PM run noted: every colon form governed while
  the colon-less form quarantined (verified by probe before the
  fix) — the guard had no colon-less alternative, so the value
  never reached the parsers. An impossible basic ISO datetime
  ("20260230T103000"), an out-of-range time ("20260315T256000"),
  or a malformed suffix ("20260315T103000+99:99") is left
  untouched so the gates quarantine it normally; only the date
  part governs, so the hour needs no conversion; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 207, all passing). This push also carries the
  Nov 14 9:05 PM run's plain 24-hour two-digit-year compact
  datetime block (suite 205), which had not been pushed before
  — remote head before this push was still the 203-test commit
  72a1f963. Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.436s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  identical ignoring its timestamp column; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on a
  colon-less basic ISO-time 2-row CSV: 2 in, 1 governed,
  1 quarantined). Remaining gaps noted: a space-separated
  basic ISO time ("20260315 103000"), an AM/PM basic ISO time
  ("20260315T103000 AM"), and a two-digit-year compact basic
  ISO time ("031526T103000") — for later runs.

- Nov 15, 2026 build block (9:05 AM run):
  space-separated basic ISO times (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  compact datetime with a space-separated colon-less basic ISO
  time ("20260315 103000", the way some exports write a compact
  datetime with a space instead of the "T" separator) now
  normalizes to its date part (YYYY-MM-DD) and governs instead
  of quarantining as unparseable_date; a no-seconds form
  ("20260315 1030"), a fractional-second form
  ("20260315 103000.123"), a timezone-suffixed form
  ("20260315 103000Z", "20260315 103000+05:30", a colon-less
  offset "20260315 103000+0530", or a named RFC 2822 zone
  "20260315 103000 GMT"), and a weekday-prefixed form ("Sunday,
  20260316 103000") normalize the same way. This closes the gap
  the Nov 15 3:05 AM run noted: every T-separated form governed
  while the space-separated form quarantined (verified by probe
  before the fix) — the guard had no space-separated
  alternative, so the value never reached the parsers. An
  impossible space-separated basic ISO datetime
  ("20260230 103000"), an out-of-range time ("20260315 256000"),
  or a malformed suffix ("20260315 103000+99:99") is left
  untouched so the gates quarantine it normally; only the date
  part governs, so the hour needs no conversion; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 209, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.389s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines, audit counts match the pipeline
  counts; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a space-separated basic ISO-time
  2-row CSV: 2 in, 1 governed, 1 quarantined). Remaining gaps
  noted: an AM/PM basic ISO time ("20260315T103000 AM") and a
  two-digit-year compact basic ISO time ("031526T103000") — for
  later runs.

- Nov 15, 2026 build block (3:05 PM run):
  AM/PM basic ISO times (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  compact datetime with a colon-less basic ISO time on a 12-hour
  clock ("20260315T103000 AM", the way some exports write basic
  ISO datetimes with an AM/PM marker) now has the marker dropped
  on read and normalizes to its date part (YYYY-MM-DD) and
  governs instead of quarantining as unparseable_date; a
  no-seconds form ("20260315T1030 AM"), a fractional-second form
  ("20260315T103000.123 AM"), a timezone-suffixed form
  ("20260315T103000 AM Z", "20260315T103000 AM +05:30", or a
  named RFC 2822 zone "20260315T103000 AM GMT"), a
  suffix-before-marker form ("20260315T103000Z AM"), a
  space-separated form ("20260315 103000 AM", "20260315 1030
  PM"), an attached-marker form ("20260315T103000am"), and a
  weekday-prefixed form ("Sunday, 20260315T103000 AM") normalize
  the same way; only the date part governs, so the hour needs no
  conversion. This closes the gap the Nov 15 9:05 AM run noted:
  every 24-hour basic ISO form governed while the AM/PM form
  quarantined (verified by probe before the fix) — the guard had
  no AM/PM alternative for a colon-less time, so the value never
  reached the parsers; the existing marker/suffix strips and
  strptime formats already handled the form once the guard let
  it in. An impossible AM/PM basic ISO datetime
  ("20260230T103000 AM"), an out-of-range time
  ("20260315T256000 AM"), a malformed suffix
  ("20260315T103000 AM +99:99"), an unknown zone
  ("20260315T103000 AM XYZ"), or a malformed marker
  ("20260315T103000 XM") is left untouched so the gates
  quarantine it normally; the quality gates stay strict and see
  only the normalized value; 2 new tests (suite now 211, all
  passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.738s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  identical ignoring its timestamp column; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on an
  AM/PM basic ISO-time 2-row CSV: 2 in, 1 governed,
  1 quarantined). Remaining gap noted: a two-digit-year compact
  basic ISO time ("031526T103000") — for a later run.

- Nov 15, 2026 build block (9:05 PM run):
  two-digit-year compact basic ISO datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  two-digit-year compact datetime with a colon-less basic ISO time
  ("031526T103000", the basic ISO 8601 form on a two-digit-year
  date, the way some API exports write legacy compact datetimes
  with no colons in the time) now normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; a no-seconds form ("031526T1030"), a
  fractional-second form ("031526T103000.123"), a
  timezone-suffixed form ("031526T103000Z",
  "031526T103000+05:30", a colon-less offset "031526T103000+0530",
  or a named RFC 2822 zone "031526T103000 GMT"), a
  space-separated form ("031526 103000"), an AM/PM form
  ("031526T103000 AM", including suffix-before-marker
  "031526T103000Z AM" and marker-before-suffix "031526T103000 AM
  Z"), a day-first form ("150326T103000" governs as 2026-03-15),
  and a weekday-prefixed form ("Sunday, 031626T103000") normalize
  the same way; the two-digit year follows Python's %y pivot, so
  "031599T103000" governs as 1999-03-15; only the date part
  governs, so the hour needs no conversion. This closes the gap
  the Nov 15 3:05 PM run noted: every colon form governed while
  the colon-less form quarantined (verified by probe before the
  fix — 23 valid forms quarantined) — the guard had no colon-less
  alternative, so the value never reached the parsers; the
  existing marker/suffix strips and strptime formats already
  handled the form once the guard let it in, with 12 new basic
  ISO formats added to the parse list. An impossible basic ISO
  datetime ("023026T103000"), an out-of-range time
  ("031526T256000"), a malformed suffix ("031526T103000+99:99"),
  an unknown zone ("031526T103000 XYZ"), or a malformed marker
  ("031526T103000 XM") is left untouched so the gates quarantine
  it normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 213, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.594s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines, differing only in its
  timestamp column; zero raw member IDs, zero patient names in
  all outputs; CLI smoke-tested on a two-digit-year compact
  basic ISO-time 2-row CSV: 2 in, 1 governed, 1 quarantined).
  Remaining gap noted: ordinal basic ISO times ("2026074T103000")
  are unprobed — for a later run.

- Nov 16, 2026 build block (3:05 AM run):
  ordinal basic ISO datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as an
  ordinal datetime with a colon-less basic ISO time
  ("2026074T103000", the basic ISO 8601 form on an ordinal date,
  the way some API exports write ordinal datetimes with no colons
  in the time) now normalizes to its date part (YYYY-MM-DD) and
  governs instead of quarantining as unparseable_date; a
  no-seconds form ("2026074T1030"), a fractional-second form
  ("2026074T103000.123"), a timezone-suffixed form
  ("2026074T103000Z", "2026074T103000+05:30", a colon-less offset
  "2026074T103000+0530", or a named RFC 2822 zone
  "2026074T103000 GMT"), a space-separated form ("2026074
  103000"), an AM/PM form ("2026074T103000 AM", including
  suffix-before-marker "2026074T103000Z AM" and
  marker-before-suffix "2026074T103000 AM Z"), an attached-marker
  form ("2026074T103000am"), and a weekday-prefixed form
  ("Sunday, 2026074T103000") normalize the same way, as does the
  ISO ordinal spelling ("2026-074T103000"); only the date part
  governs, so the hour needs no conversion. This closes the gap
  the Nov 15 9:05 PM run noted: every colon form governed while
  the colon-less form quarantined (verified by probe before the
  fix — 20 valid forms quarantined) — the guard had no colon-less
  alternative, so the value never reached the parsers; the
  existing marker/suffix strips and strptime formats already
  handled the form once the guard let it in, with 12 new basic
  ISO formats added to the parse list. An impossible basic ISO
  ordinal datetime ("2026366T103000"), an out-of-range time
  ("2026074T256000"), a malformed suffix
  ("2026074T103000+99:99"), an unknown zone
  ("2026074T103000 XYZ"), or a malformed marker
  ("2026074T103000 XM") is left untouched so the gates quarantine
  it normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 215, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.455s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines, differing only in its
  timestamp column; zero raw member IDs, zero patient names in
  all outputs; CLI smoke-tested on an ordinal basic ISO-time
  2-row CSV: 2 in, 1 governed, 1 quarantined).
  Remaining gap noted: week-date basic ISO times
  ("2026-W11-1T103000") are unprobed — for a later run.

- Nov 16, 2026 build block (9:05 AM run):
  week-date basic ISO datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  week-date datetime with a colon-less basic ISO time
  ("2026-W11-1T103000", the basic ISO 8601 form on a week date,
  the way some API exports write week-date datetimes with no
  colons in the time) now normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date; a no-seconds form ("2026-W11-1T1030"), a
  fractional-second form ("2026-W11-1T103000.123"), a
  timezone-suffixed form ("2026-W11-1T103000Z",
  "2026-W11-1T103000+05:30", a colon-less offset
  "2026-W11-1T103000+0530", or a named RFC 2822 zone
  "2026-W11-1T103000 GMT"), a space-separated form
  ("2026-W11-1 103000"), an AM/PM form
  ("2026-W11-1T103000 AM", including suffix-before-marker
  "2026-W11-1T103000Z AM" and marker-before-suffix
  "2026-W11-1T103000 AM Z"), an attached-marker form
  ("2026-W11-1T103000am"), and a weekday-prefixed form
  ("Sunday, 2026-W11-1T103000") normalize the same way, as does
  the compact week-date spelling ("2026W111T103000"); only the
  date part governs, so the hour needs no conversion. This
  closes the gap the Nov 16 3:05 AM run noted: every colon form
  governed while the colon-less form quarantined (verified by
  probe before the fix — 19 valid forms quarantined) — the guard
  had no colon-less alternative, so the value never reached the
  parsers; the existing marker/suffix strips and strptime formats
  already handled the form once the guard let it in, with 12 new
  basic ISO formats added to the parse list. An impossible basic
  ISO week-date datetime ("2025-W53-1T103000"), an out-of-range
  time ("2026-W11-1T256000"), a malformed suffix
  ("2026-W11-1T103000+99:99"), an unknown zone
  ("2026-W11-1T103000 XYZ"), or a malformed marker
  ("2026-W11-1T103000 XM") is left untouched so the gates
  quarantine it normally, as is a week-only form carrying a
  basic ISO time ("2026-W11T103000", no weekday — the same as
  the colon form); the quality gates stay strict and see only
  the normalized value; 2 new tests (suite now 217, all
  passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.501s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines,
  differing only in its timestamp column; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on a
  week-date basic ISO-time 2-row CSV: 2 in, 1 governed,
  1 quarantined).

- Nov 16, 2026 build block (9:05 PM run):
  week-only datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  week alone carrying a time ("2026-W11 10:30:00", the way
  scheduling exports write a week with a timestamp) now
  normalizes to the Monday of that week (YYYY-MM-DD) and governs
  instead of quarantining as unparseable_date; a no-seconds form
  ("2026-W11 10:30"), a fractional-second form
  ("2026-W11 10:30:00.123"), a timezone-suffixed form
  ("2026-W11 10:30:00Z", "2026-W11 10:30:00 +05:30", or a named
  RFC 2822 zone "2026-W11 10:30:00 GMT"), an AM/PM form
  ("2026-W11 10:30:00 AM", including suffix-before-marker
  "2026-W11 10:30:00Z AM" and marker-before-suffix
  "2026-W11 10:30:00 PM GMT"), a weekday-prefixed form
  ("Sunday, 2026-W11 10:30:00"), and the compact week-only
  spelling ("2026W11 10:30:00", "2026W11T10:30:00") normalize
  the same way, as does the colon-less basic ISO form
  ("2026-W11T103000", including no-seconds, fractional-second,
  timezone-suffixed, space-separated, AM/PM in both orders, and
  attached-marker "2026-W11T103000am" variants); only the date
  part governs, so the hour needs no conversion. This closes the
  gap the Nov 16 9:05 AM run noted: the bare week-only date
  governed while a week carrying a time quarantined (verified by
  probe before the fix — 32 valid forms quarantined) — the guard
  had no week-only datetime alternative, so the value never
  reached the parsers; the time part is now parsed only to
  validate it, and the Monday comes from fromisocalendar. An
  impossible week-only datetime ("2025-W53 10:30:00"), an
  out-of-range time ("2026-W11 25:60:00"), a malformed suffix
  ("2026-W11 10:30:00+99:99"), an unknown zone
  ("2026-W11 10:30:00 XYZ"), or a malformed marker
  ("2026-W11 10:30:00 XM") is left untouched so the gates
  quarantine it normally; the quality gates stay strict and see
  only the normalized value; 3 new tests (suite now 220, all
  passing), and the earlier negative test no longer lists
  "2026-W11T103000" as quarantining — it now governs. Demo
  re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.580s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  each differing only in its timestamp column; zero raw member
  IDs, zero patient names in all outputs; CLI smoke-tested on a
  week-only datetime 2-row CSV: 2 in, 1 governed, 1 quarantined).
  Remaining gap noted: the bare compact week-only date
  ("2026W11", no hyphen, no time) still quarantines while the
  hyphenated form ("2026-W11") governs — for a later run.

- Nov 17, 2026 build block (3:05 AM run):
  compact week-only dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  bare compact week alone ("2026W11", the way some scheduling
  exports write a week with no hyphen and no time) now normalizes
  to the Monday of that week (YYYY-MM-DD) and governs instead of
  quarantining as unparseable_date, as does a weekday-prefixed
  compact week-only date ("Sunday, 2026W11"); a 53-week year
  ("2020W53") governs as 2020-12-28 and a week 1 that starts in
  the prior year ("2026W01") governs as 2025-12-29. This closes
  the gap the Nov 16 9:05 PM run noted: the bare compact week-only
  date quarantined while the hyphenated form ("2026-W11") governed
  (verified by probe before the fix — 5 valid forms quarantined)
  — the guard had no compact week-only alternative and the parser
  only took the hyphenated form, so the value never reached
  fromisocalendar. An impossible compact week-only date
  ("2025W53", a 52-week year), a week outside 1-53 ("2026W00",
  "2026W54"), a weekday-prefixed compact week-only date with a
  bogus label ("Funday, 2026W11"), or a short week ("2026W1") is
  left untouched so the gates quarantine it normally; the quality
  gates stay strict and see only the normalized value; 2 new tests
  (suite now 222, all passing). Demo re-verified same run (10,000
  in → 1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.484s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines and
  audit.jsonl 10,000 lines, each identical ignoring the timestamp
  column across repeat runs; zero raw member IDs, zero patient
  names in all outputs; CLI smoke-tested on a compact week-only
  2-row CSV: 2 in, 1 governed, 1 quarantined).

- Nov 17, 2026 build block (9:05 AM run):
  two-digit-year week dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  week date with a two-digit year ("26W111", "26-W11-1", the week
  alone "26W11" or "26-W11", the way legacy exports write week
  dates) now normalizes to its calendar date (YYYY-MM-DD) and
  governs instead of quarantining as unparseable_date, as does a
  weekday-prefixed form ("Sunday, 26-W11-1"); a week alone is its
  Monday, like "2026-W11". The two-digit year follows Python's %y
  pivot (00-68 read as 2000-2068, 69-99 as 1969-1999), so
  "99-W01-1" governs as 1999-01-04 and "69W111" as 1969-03-10;
  the pivot is taken from strptime itself so it cannot drift from
  the other two-digit-year forms. This closes the gap the Nov 17
  3:05 AM run noted: two-digit-year week dates quarantined while
  the four-digit forms governed (verified by probe before the fix
  — 0 of 6 forms governed) — no branch claimed the two-digit
  spellings, so the values never reached fromisocalendar. An
  impossible two-digit-year week date ("25-W53-1", a 52-week
  year), a weekday outside 1-7 ("26-W11-8"), a week outside 1-53
  ("26-W00", "26-W54"), a short week ("26-W1"), or a
  weekday-prefixed week date with a bogus label ("Funday,
  26-W11-1") is left untouched so the gates quarantine it
  normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 224, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.596s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  each identical ignoring the timestamp column across repeat runs;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a two-digit-year week-date 2-row CSV: 2 in, 1
  governed, 1 quarantined).
  Remaining gap noted: two-digit-year week-date datetimes
  ("26-W11-1 10:30:00", "26W111T103000", "26-W11 10:30:00") still
  quarantine — probed this run, 0 of 6 forms govern — for a later
  run.

- Nov 17, 2026 build block (3:05 PM run):
  two-digit-year week-date datetimes (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  week-date datetime with a two-digit year ("26-W11-1 10:30:00",
  the colon form, or the colon-less basic form "26W111T103000",
  the way legacy exports write week-date datetimes) now
  normalizes to its date part (YYYY-MM-DD) and governs instead of
  quarantining as unparseable_date, as do fractional-second,
  timezone-suffixed, space-separated, and AM/PM forms (including
  suffix-before-marker "26-W11-1 10:30:00Z AM" and
  marker-before-suffix "26-W11-1 10:30:00 PM GMT"), attached-marker
  forms ("26W111T103000am"), and weekday-prefixed forms
  ("Sunday, 26-W11-1 10:30:00"), in both week-date spellings; a
  week-only datetime ("26-W11 10:30:00" or "26W11 10:30:00")
  governs as its Monday the same way. The two-digit year follows
  Python's %y pivot (00-68 read as 2000-2068, 69-99 as
  1969-1999), taken from strptime itself so it cannot drift from
  the other two-digit-year forms, and the date part parses via
  fromisocalendar, so no %y/%G strptime mix is needed. This closes
  the gap the Nov 17 9:05 AM run noted: two-digit-year week-date
  datetimes quarantined while the four-digit forms governed
  (verified by probe before the fix — 0 of 6 forms governed) —
  the guard had no two-digit-year datetime alternatives, so the
  values never reached the parser. An impossible two-digit-year
  week-date datetime ("25-W53-1 10:00:00", a 52-week year), an
  out-of-range time ("26-W11-1 25:60:00", "26W111T256000"), a
  malformed suffix ("26-W11-1 10:30:00+99:99"), an unknown zone
  ("26-W11-1 10:30:00 XYZ"), a malformed marker ("26-W11-1
  10:30:00 XM"), or a weekday-prefixed week-date datetime with a
  bogus label ("Funday, 26-W11-1 10:30:00") is left untouched so
  the gates quarantine it normally; the date-only fallback is
  gated on the value still being a bare date after stripping, so
  a datetime whose time failed validation cannot fall through
  and govern as a bare date; the quality gates stay strict and see
  only the normalized value; 2 new tests (suite now 226, all
  passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.488s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  each identical ignoring the timestamp column across repeat runs;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a two-digit-year week-date datetime 2-row CSV:
  2 in, 1 governed, 1 quarantined).
  Remaining gap noted: two-digit-year ordinal dates ("26-074",
  "26074") and their datetimes ("26-074 10:30:00") still
  quarantine — probed this run, 0 of 3 forms govern — for a later
  run.

- Nov 17, 2026 build block (9:05 PM run):
  two-digit-year ordinal (Julian) dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  YYDDD ordinal date ("26074") or the ISO 8601 ordinal form with
  a two-digit year ("26-074"), the way legacy mainframe exports
  write dates, now normalizes to its calendar date (YYYY-MM-DD)
  and governs instead of quarantining as unparseable_date, as do
  weekday-prefixed forms ("Sunday, 26074", "Mon, 26-074") and
  pivot examples ("99074" governs as 1999-03-15, "69074" as
  1969-03-15, "68074" as 2068-03-14). Two-digit-year ordinal
  datetimes ("26-074 10:30:00", the colon form, or the colon-less
  basic form "26074T103000", the way legacy exports write ordinal
  datetimes with a two-digit year) normalize the same way — the
  time part is dropped and only the date part governs — as do
  fractional-second, timezone-suffixed (attached and
  space-separated), named RFC 2822 zone, and AM/PM forms (in both
  orders, attached markers included), and weekday-prefixed forms,
  in both ordinal spellings. The two-digit year follows Python's
  %y pivot (00-68 read as 2000-2068, 69-99 as 1969-1999), taken
  from strptime itself so it cannot drift from the other
  two-digit-year forms. This closes the gap the Nov 17 3:05 PM run
  noted: two-digit-year ordinal dates quarantined while the
  four-digit forms governed (verified by probe before the fix — 0
  of 18 forms governed) — the guard had no two-digit-year ordinal
  alternatives, so the values never reached the parsers. Collision
  resolved and documented: a bare five-digit number now reads as a
  YYDDD ordinal date, so "12345" governs as 2012-12-10 rather than
  quarantining as a bad epoch timestamp — the bad-epoch test now
  uses an eleven-digit ambiguous number ("12345678901") instead,
  and the epoch docstrings note the five-digit exception. An
  impossible two-digit-year ordinal date ("26366" in 2026, which
  has 365 days, or "26000"), an impossible datetime ("26366
  10:00:00 AM"), an out-of-range time ("26-074 25:60:00",
  "26074T256000"), a malformed suffix ("26074 10:30:00+99:99",
  "26-074 10:30:00 AM +99:99"), an unknown zone ("26074 10:30:00
  XYZ"), a malformed marker ("26074 10:30:00 XM"), or a
  weekday-prefixed date with a bogus label ("Funday, 26074") is
  left untouched so the gates quarantine it normally; the quality
  gates stay strict and see only the normalized value; 2 new tests
  (suite now 228, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.531s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  each identical ignoring the timestamp column across repeat runs;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a two-digit-year ordinal-date 2-row CSV:
  2 in, 1 governed, 1 quarantined).
  Adjacent forms probed same run (12 forms — attached
  single-digit-hour marker, fractional-plus-offset colon-less,
  short weekday prefix, suffix-before-marker, marker-before-suffix,
  named zone on colon-less, space-separated colon-less — all govern
  as 2026-03-15); no new gap noted in the ordinal family — both
  year widths now complete.

- Nov 18, 2026 build block (3:05 AM run):
  no-comma month-name dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as a
  month-first month-name date with no comma ("March 15 2026" or
  "Mar 15 2026", the way some exports write month-first dates
  with no comma after the day) now normalizes to its calendar
  date (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date, as do ordinal-suffix forms ("March 15th
  2026", "Mar 15th 2026") and weekday-prefixed forms
  ("Sunday, March 15 2026"). No-comma month-name datetimes
  ("March 15 2026 10:30:00", the space- or T-separated form,
  or a no-seconds form "March 15 2026 10:30") normalize the
  same way — the time part is dropped and only the date part
  governs — as do fractional-second, timezone-suffixed
  (attached and space-separated), named RFC 2822 zone, and
  AM/PM forms (in both orders, attached markers included),
  and weekday-prefixed forms. Two-digit-year no-comma
  month-name dates ("March 15 26", "Mar 15 26") normalize the
  same way; the two-digit year follows Python's %y pivot
  (00-68 read as 2000-2068, 69-99 as 1969-1999), so
  "Mar 15 99" governs as 1999-03-15. This closes the gap the
  Nov 17 9:05 PM run left open: day-first month-name dates
  ("15 March 2026") governed while the no-comma month-first
  form quarantined (verified by probe before the fix — 0 of 18
  valid forms governed) — the format list had no no-comma
  month-first alternative, so the value never reached the
  parsers. An impossible no-comma month-name date
  ("Feb 30 2026", "March 32 2026"), an unknown month name
  ("Foo 15 2026"), an out-of-range time ("March 15 2026
  25:00:00"), a malformed suffix ("March 15 2026
  10:30:00+99:99", "March 15 2026 10:30:00 AM +99:99"), an
  unknown zone ("March 15 2026 10:30:00 XYZ"), a malformed
  marker ("March 15 2026 10:30:00 XM"), or a weekday-prefixed
  date with a bogus label ("Funday, March 15 2026") is left
  untouched so the gates quarantine it normally; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 230, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.642s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  each identical ignoring the timestamp column across repeat runs;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a no-comma month-name-date 2-row CSV:
  2 in, 1 governed, 1 quarantined).
  Adjacent forms probed same run (10 forms — "15th of March
  2026" still quarantines, as do space-separated ISO dates
  ("2026 03 15"), lowercase-"t" ISO datetimes
  ("2026-03-15t10:30:00"), lowercase-"w" week dates
  ("2026-w11-1"), US dot dates ("3.15.2026"), fractional
  epochs ("1710460800.0"), 9-digit fractional seconds
  ("2026-03-15 10:30:00.123456789"), dot-separated times
  ("03/15/2026 10.30.00"), weekday labels with a trailing
  period ("Sun., 2026-03-15"), and month-name colon-less
  basic datetimes ("Mar 15, 26T103000")); the "15th of March
  2026" form is the nearest next gap for a later run.

- Nov 18, 2026 build block (9:05 AM run):
  day-of-month-name dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a day-of-month-name date ("15th of March 2026" or "15 of
  Mar 2026", the way human-written exports spell the day,
  with or without the ordinal suffix and with an optional
  leading "the") now normalizes to its calendar date
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date, as do weekday-prefixed forms ("Sunday,
  15th of March 2026") and two-digit-year forms ("15th of
  March 26", "15th of Mar 99" → 1999-03-15). Day-of
  month-name datetimes ("15th of March 2026 10:30:00", the
  space- or T-separated form, or a no-seconds form "15th of
  March 2026 10:30") normalize the same way — the time part
  is dropped and only the date part governs — as do
  fractional-second, timezone-suffixed (attached and
  space-separated), named RFC 2822 zone, and AM/PM forms (in
  both orders), and weekday-prefixed forms. This closes the
  gap the Nov 18 3:05 AM run left open: no-comma month-first
  dates ("March 15 2026") governed while the day-of form
  quarantined (verified by probe before the fix — 0 of 18
  valid forms governed). An impossible day-of date ("30th of
  February 2026", "32nd of March 2026"), an unknown month
  name ("15th of Foo 2026"), an out-of-range time ("15th of
  March 2026 25:60:00"), an unknown zone ("15th of March
  2026 10:30:00 XYZ"), or a weekday-prefixed date with a
  bogus label ("Funday, 15th of March 2026") is left
  untouched so the gates quarantine it normally; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 232, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.459s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  each identical ignoring the timestamp column across repeat runs;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a day-of-month-name-date 2-row CSV:
  2 in, 1 governed, 1 quarantined).
  Remaining gap noted: space-separated ISO dates ("2026 03 15")
  still quarantine — for a later run.

- Nov 18, 2026 build block (3:05 PM run):
  space-separated ISO dates (read_claims_csv in
  hipaa_pipeline_framework/io.py) — a service_date written as
  a year-first date with spaces instead of hyphens ("2026 03
  15", the way some exports write dates) now normalizes to its
  calendar date (YYYY-MM-DD) and governs instead of
  quarantining as unparseable_date, as do single-digit month
  and day forms ("2026 3 15", "2026 03 5" → 2026-03-05) and
  weekday-prefixed forms ("Sunday, 2026 03 15"). Space-separated
  ISO datetimes ("2026 03 15 10:30:00", the space- or
  T-separated form, or a no-seconds form "2026 03 15 10:30")
  normalize the same way — the time part is dropped and only
  the date part governs — as do fractional-second,
  timezone-suffixed (attached and space-separated), named RFC
  2822 zone, and AM/PM forms (in both orders), and
  weekday-prefixed forms. This closes the gap the Nov 18 9:05
  AM run left open: day-of month-name dates ("15th of March
  2026") governed while the space-separated ISO form
  quarantined (verified by probe before the fix — 0 of 18
  valid forms governed). An impossible space-separated ISO
  date ("2026 02 30", "2026 13 15", "2026 03 32"), an
  out-of-range time ("2026 03 15 25:60:00"), an unknown zone
  ("2026 03 15 10:30:00 XYZ"), a malformed marker ("2026 03
  15 10:30:00 XM"), a malformed suffix ("2026 03 15
  10:30:00+99:99"), or a weekday-prefixed date with a bogus
  label ("Funday, 2026 03 15") is left untouched so the gates
  quarantine it normally; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 234,
  all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.537s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  each identical ignoring the timestamp column across repeat runs;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a space-separated-ISO-date 2-row CSV:
  2 in, 1 governed, 1 quarantined).
  Remaining gap noted: two-digit-year and non-year-first
  space-separated forms ("26 03 15", "03 15 26", "15 03 26",
  "03 15 2026", "15 03 2026") still quarantine — probed this
  run, 0 of 5 forms govern — for a later run.

- Nov 18, 2026 build block (9:05 PM run):
  two-digit-year and non-year-first space-separated dates
  (read_claims_csv in io.py) — "03 15 26", "15 03 26",
  "03 15 2026", and "15 03 2026" now normalize on read and
  govern as their calendar date, as do single-digit month and
  day forms ("3 5 26" → 2026-03-05) and weekday-prefixed forms
  ("Sunday, 03 15 26"). Two-digit-year and non-year-first
  space-separated datetimes ("03 15 26 10:30:00", the space- or
  T-separated form, or a no-seconds form "03 15 26 10:30")
  normalize the same way — the time part is dropped and only
  the date part governs — as do fractional-second,
  timezone-suffixed (attached and space-separated), named RFC
  2822 zone, and AM/PM forms (in both orders), and
  weekday-prefixed forms. The US form is tried first, so only
  an unambiguous day-first date reads day-first ("26 03 15"
  governs as 2015-03-26, "15 03 26" as 2026-03-15) and there
  is no separate year-first two-digit form — the same
  convention as the two-digit-year dot and underscore forms.
  The two-digit year follows Python's strptime %y pivot
  (00-68 read as 2000-2068, 69-99 as 1969-1999), so
  "03 15 99" governs as 1999-03-15 and "03 15 68" as
  2068-03-15. This closes the gap the Nov 18 3:05 PM run left
  open: space-separated ISO dates ("2026 03 15") governed
  while the two-digit-year and non-year-first forms
  quarantined (verified by probe before the fix — 0 of 14
  valid forms governed, 3 of 3 invalid quarantined). An
  impossible two-digit date ("02 30 26", "03 32 26"), a
  day-first read giving an impossible month ("13 15 26"), an
  out-of-range time ("03 15 26 25:60:00"), an unknown zone
  ("03 15 26 10:30:00 XYZ"), a malformed marker ("03 15 26
  10:30:00 XM"), a malformed suffix ("03 15 26 10:30:00+99:99"),
  or a weekday-prefixed date with a bogus label ("Funday,
  03 15 26") is left untouched so the gates quarantine it
  normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 236, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.127s; CLI governed,
  quarantine, and summary.json outputs byte-identical to a
  pre-change run this run; audit.csv 10,001 lines and audit.jsonl
  10,000 lines, each identical ignoring the timestamp column
  across repeat runs; zero raw member IDs, zero patient names in
  all outputs; CLI smoke-tested on a two-digit-year
  space-separated-date 2-row CSV: 2 in, 1 governed,
  1 quarantined).
  Remaining gap noted: year-month-only ("2026 03") and
  four-digit-year non-year-first dot dates ("03.15.2026")
  still quarantine — probed this run, 0 of 2 forms govern —
  for a later run.

- Nov 19, 2026 build block (3:05 AM run):
  four-digit-year non-year-first dot dates (read_claims_csv in
  io.py) — "03.15.2026" and "15.03.2026" now normalize on read
  and govern as their calendar date, as do single-digit month
  and day forms and weekday-prefixed forms ("Sunday,
  03.16.2026"). Four-digit-year non-year-first dot datetimes
  ("03.15.2026 10:30:00", the space- or T-separated form, or a
  no-seconds form) normalize the same way — the time part is
  dropped and only the date part governs — as do
  fractional-second, timezone-suffixed (attached and
  space-separated), named RFC 2822 zone, and AM/PM forms (in
  both orders), and weekday-prefixed forms. The US form is
  tried first, so only an unambiguous day-first date reads
  day-first ("03.04.2026" governs as 2026-03-04, "15.03.2026"
  as 2026-03-15) and a leading component above 12 reads
  day-first ("26.03.2015" governs as 2015-03-26) — the same
  convention as the two-digit-year dot forms. This closes one
  half of the gap the Nov 18 9:05 PM run left open (verified by
  probe before the fix — 0 of 8 valid forms governed, 5 of 5
  invalid quarantined). The other half is closed by decision,
  not by code: a year-month-only value ("2026 03") carries no
  day, so there is no calendar date to govern — mapping it to
  the 1st of the month would fabricate a service date, which a
  fail-closed governance framework must not do — so it stays
  quarantined as unparseable_date (verified this run: 0
  governed, 1 quarantined). An impossible four-digit-year dot
  date ("02.30.2026"), a malformed suffix ("03.15.2026
  10:30:00+99:99"), an unknown zone ("03.15.2026 10:30:00
  XYZ"), or a weekday-prefixed date with a bogus label
  ("Funday, 03.15.2026") is left untouched so the gates
  quarantine it normally; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 238,
  all passing). The fractional-second trap was re-checked:
  "03-15-2026 10:30:00.123Z" and "2026-03-15T09:00:00.123Z"
  still govern through their own branches, not the dot branch.
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.572s; governed,
  quarantine, and summary.json outputs byte-identical to
  pre-run outputs; audit.csv 10,001 lines and audit.jsonl
  10,000 lines; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a four-digit-year dot-date 2-row
  CSV: 2 in, 1 governed, 1 quarantined).

- Nov 19, 2026 build block (9:05 AM run):
  four-digit-year non-year-first underscore dates
  (read_claims_csv in io.py) — "03_15_2026" and "15_03_2026"
  now normalize on read and govern as their calendar date, as
  do single-digit month and day forms ("3_5_2026" →
  2026-03-05) and weekday-prefixed forms ("Sunday,
  03_16_2026"). Four-digit-year non-year-first underscore
  datetimes ("03_15_2026 10:30:00", the space- or T-separated
  form, or a no-seconds form) normalize the same way — the
  time part is dropped and only the date part governs — as do
  fractional-second, timezone-suffixed (attached and
  space-separated), named RFC 2822 zone, and AM/PM forms (in
  both orders), and weekday-prefixed forms. The US form is
  tried first, so only an unambiguous day-first date reads
  day-first ("03_04_2026" governs as 2026-03-04, "15_03_2026"
  as 2026-03-15) and a leading component above 12 reads
  day-first ("26_03_2015" governs as 2015-03-26) — the same
  convention as the four-digit-year dot forms. This closes
  the gap the Nov 19 3:05 AM run left open: four-digit-year
  non-year-first dot dates ("03.15.2026") governed while the
  underscore forms quarantined (verified by probe before the
  fix — 0 of 6 valid forms governed). An impossible four-digit-year underscore
  date ("02_30_2026"), a day-first read giving an impossible
  month ("13_15_2026"), an out-of-range time ("03_15_2026
  25:60:00"), an unknown zone ("03_15_2026 10:30:00 XYZ"),
  a malformed suffix ("03_15_2026 10:30:00+99:99"), or a
  weekday-prefixed date with a bogus label ("Funday,
  03_15_2026") is left untouched so the gates quarantine it
  normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 240, all
  passing). The year-month-only form ("2026_03") carries no
  day, so there is no calendar date to govern — mapping it to
  the 1st of the month would fabricate a service date, which
  a fail-closed governance framework must not do — so it
  stays quarantined as unparseable_date (verified this run:
  0 governed, 1 quarantined), the same decision as the
  "2026 03" form. Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.450s; governed, quarantine, and summary.json
  outputs byte-identical to a pre-run run this run; audit.csv
  10,001 lines and audit.jsonl 10,000 lines; zero raw member
  IDs, zero patient names in all outputs; CLI smoke-tested
  on a four-digit-year underscore-date 2-row CSV: 2 in, 1
  governed, 1 quarantined).

- Nov 19, 2026 build block (3:05 PM run):
  four-digit-year non-year-first compact dates
  (read_claims_csv in io.py) — "03152026" and "15032026"
  now normalize on read and govern as their calendar date, as
  do weekday-prefixed forms ("Sunday, 03152026").
  Four-digit-year non-year-first compact datetimes
  ("03152026 10:30:00", the space- or T-separated form, or a
  no-seconds form) normalize the same way — the time part is
  dropped and only the date part governs — as do
  fractional-second, timezone-suffixed (attached and
  space-separated), named RFC 2822 zone, and AM/PM forms (in
  both orders, attached-marker included), colon-less basic ISO
  forms ("03152026T103000", "03152026 103000"), and
  weekday-prefixed forms. The US form is tried first, so only
  an unambiguous day-first date reads day-first ("03042026"
  governs as 2026-03-04, "15032026" as 2026-03-15) and a
  leading component above 12 reads day-first ("26032015"
  governs as 2015-03-26) — the same convention as the
  four-digit-year underscore forms; the year-first compact
  form keeps priority, so a value valid both ways ("01120315")
  still takes its year-first reading. This closes the gap the
  Nov 19 9:05 AM run left open (verified by probe before the
  fix — 0 of 8 valid forms governed). An impossible
  four-digit-year compact date ("02302026"), a day-first read
  giving an impossible month ("13152026"), an out-of-range
  time ("03152026 25:60:00"), an unknown zone ("03152026
  10:30:00 XYZ"), a malformed suffix ("03152026
  10:30:00+99:99"), a malformed marker ("03152026 10:30:00
  XM"), or a weekday-prefixed date with a bogus label
  ("Funday, 03152026") is left untouched so the gates
  quarantine it normally; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 242,
  all passing). The full probe matrix this run: 22 of 23 valid
  forms govern end-to-end; the 23rd ("01120315") normalizes to
  "112-03-15" on read but the gates then quarantine it, since
  strftime does not zero-pad years below 1000 and the gate's
  %Y expects exactly four digits — pre-existing year-first
  behavior, not a regression from this block. Demo re-verified
  same run (10,000 in → 1,589 governed, 8,411 quarantined,
  reasons unchanged; runtime 0.447s; governed, quarantine,
  and summary.json outputs stable across two runs this run;
  audit.csv 10,001 lines and audit.jsonl 10,000 lines; zero
  raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a four-digit-year compact-date 2-row CSV: 2
  in, 1 governed, 1 quarantined).
  Remaining gap noted: a year-first compact date whose year
  is below 1000 ("01120315") normalizes on read as
  "112-03-15" but the gates quarantine it, since the gate's
  %Y expects exactly four digits — a later run must decide
  whether to zero-pad the normalized year or leave the
  fail-closed quarantine in place.

- Nov 19, 2026 build block (9:05 PM run):
  sub-1000-year dates (read_claims_csv in io.py) — a
  normalized date in a year below 1000 now governs instead of
  quarantining: strftime("%Y") does not zero-pad such years,
  so "01120315" came out as "112-03-15" and the gates (which
  need exactly four year digits) quarantined it. The short year
  is now padded back to four digits on read, once, at the point
  rows are collected, so the fix covers every date form at once
  — compact ("01120315" governs as 0112-03-15), slash
  ("0112/03/15", "03/15/0112"), dot ("0112.03.15",
  "03.15.0112"), underscore ("0112_03_15", "03_15_0112"), and
  ISO datetimes ("0112-03-15 10:30:00"); an already-ISO
  "0112-03-15" governed before and still does. This closes the
  gap the Nov 19 3:05 PM run left open (verified by probe
  before the fix — 1 of 11 valid forms governed, the other 10
  quarantined on the short year; after the fix all 11 govern
  end-to-end). An ambiguous compact value ("03150112") keeps
  its year-first reading and governs as 0315-01-12, and a
  compact value whose year-first reading is impossible
  ("01120230") takes the non-year-first fallback and governs
  as 0230-01-12; an impossible date in a sub-1000 year
  ("0112-02-30", "02/30/0112") is left untouched so the gates
  quarantine it normally; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 244,
  all passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.639s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines
  and audit.jsonl 10,000 lines; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a
  sub-1000-year 2-row CSV: 2 in, 1 governed, 1 quarantined).

- Nov 20, 2026 build block (3:05 AM run):
  fractional-second epoch timestamps (read_claims_csv in
  io.py) — a service_date written as a Unix epoch carrying a
  fractional part ("1710460800.5", "1710460800.123"), the way
  high-resolution API and database exports write timestamps
  as a float, now converts to its UTC date (YYYY-MM-DD) and
  governs instead of quarantining as unparseable_date; the
  sub-second part is dropped and only the whole count is
  scaled, so seconds ("1710460800.5"), milliseconds
  ("1710460800000.25"), microseconds
  ("1710460800000000.5"), and nanoseconds
  ("1710460800000000000.5") all govern as 2024-03-15, as does
  a non-midnight fractional epoch ("1710500000.999"), and the
  window bounds are inclusive ("946684800.0" governs as
  2000-01-01, "4102444800000.999" as 2100-01-01). This closes
  a gap found by probe before the fix — 0 of 4 fractional
  epoch forms governed. A fractional epoch outside the
  2000-01-01..2100-01-01 window ("710460800.5" reads as 1992,
  "9999999999999999999.5" as 2286), a fractional number whose
  whole part has an ambiguous length ("17104608000.5",
  eleven digits; "17104608000000.5", fourteen digits;
  "17104608000000000.5", seventeen digits), or a value that
  is not plain digits-dot-digits ("1710460800.",
  "1710460800.5x", ".5") is left untouched so the gates
  quarantine it normally; the quality gates stay strict and
  see only the normalized value; 2 new tests (suite now 246,
  all passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.544s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines
  and audit.jsonl 10,000 lines, differing only in their
  timestamp columns; zero raw member IDs, zero patient names
  in all outputs; CLI smoke-tested on a fractional-epoch
  3-row CSV: 3 in, 2 governed, 1 quarantined).

- Nov 20, 2026 build block (9:05 AM run):
  lowercase ISO datetimes (read_claims_csv in io.py) — a
  service_date written as an ISO 8601 datetime in lowercase
  ("2026-03-15t10:30:00z", the way some exports write ISO
  timestamps) now normalizes to its date part (YYYY-MM-DD) and
  governs instead of quarantining as unparseable_date: the ISO
  branch guard now also accepts a lowercase "t", and a trailing
  lowercase "z" is stripped as "Z" before parsing (the "T"
  formats already matched case-insensitively, which is why only
  the spaced AM/PM form governed before). This closes the gap
  the 3:05 AM run left open (verified by probe before the fix —
  1 of 9 lowercase forms governed, the spaced AM/PM form only;
  after the fix all 10 forms in the new test govern end-to-end):
  "2026-03-15t10:30:00z", "2026-03-15t10:30:00",
  "2026-03-15T09:00:00z", "2026-03-15 10:30:00z",
  "2026-03-15t10:30:00.123z", "2026-03-15t10:30:00+05:30",
  "2026-03-15t10:30", "2026-03-15t10:30:00am",
  "Sunday, 2026-03-16t10:30:00z", and "2026 03 15t10:30:00".
  An impossible lowercase date ("2026-02-30t10:30:00z"), a
  malformed offset ("2026-03-15t10:30:00+99:99"), an unknown
  zone ("2026-03-15t10:30:00 xyz"), or a malformed marker
  ("2026-03-15t10:30:00 xm") is left untouched so the gates
  quarantine it normally, as is a colon-less time
  ("2026-03-15T103000"); the quality gates stay strict and see
  only the normalized value; 2 new tests (suite now 248, all
  passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime
  0.530s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines
  and audit.jsonl 10,000 lines, differing only in their
  timestamp columns; zero raw member IDs, zero patient names
  in all outputs; CLI smoke-tested on a lowercase-ISO 3-row
  CSV: 3 in, 2 governed, 1 quarantined).

- Nov 20, 2026 build block (3:05 PM run):
  lowercase-z slash datetimes (read_claims_csv in io.py) — a
  service_date written as a slash datetime carrying a lowercase
  "z" designator ("03/15/2026 10:30:00z", the way some exports
  write slash timestamps) now has the "z" stripped as "Z" in
  the slash timezone branch and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date: the slash branch guard already accepted a
  lowercase "t" separator (strptime literals match
  case-insensitively, which is why "03/15/2026t10:30:00"
  governed before), so only the trailing "z" needed the fix.
  This closes the gap the 9:05 AM run left open (verified by
  probe before the fix — 0 of 6 lowercase-z slash forms
  governed; after the fix all 10 forms in the new test govern
  end-to-end): "03/15/2026 10:30:00z",
  "03/15/2026t10:30:00z", "15/03/2026 10:30:00z",
  "03/15/2026 10:30:00.123z", "03/15/2026 10:30:00 z",
  "03/15/2026T09:00:00z", "2026/03/15 10:30:00z",
  "03/15/26 10:30:00z", "Sunday, 03/16/2026 10:30:00z", and
  "03/15/2026 10:30:00 am z". An impossible lowercase-z date
  ("02/30/2026 10:00:00z"), a malformed offset ("03/15/2026
  10:30:00.123+99:99"), an unknown zone ("03/15/2026 10:30:00
  xyz"), or a bogus weekday label ("Funday, 03/15/2026
  10:30:00z") is left untouched so the gates quarantine it
  normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 250, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed,
  8,411 quarantined, reasons unchanged; runtime 0.516s;
  governed, quarantine, and summary.json outputs byte-identical
  to pre-run outputs; audit.csv 10,001 lines and audit.jsonl
  10,000 lines, differing only in their timestamp columns;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a lowercase-z slash 3-row CSV: 3 in,
  2 governed, 1 quarantined).

- Nov 20, 2026 build block (9:05 PM run):
  lowercase-z dot datetimes (read_claims_csv in io.py) — a
  service_date written as a dot datetime carrying a lowercase
  "z" designator ("2026.03.15 10:30:00z", the way some exports
  write dot timestamps) now has the "z" stripped as "Z" in
  the dot timezone branch and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date: the dot branch guard already accepted a
  lowercase "t" separator (strptime literals match
  case-insensitively, which is why "2026.03.15t10:30:00"
  governed before), so only the trailing "z" needed the fix.
  This closes the gap the 3:05 PM run left open (verified by
  probe before the fix — 0 of 6 lowercase-z dot forms
  governed; after the fix all 10 forms in the new test govern
  end-to-end): "2026.03.15 10:30:00z",
  "2026.03.15t10:30:00z", "03.15.2026 10:30:00z",
  "2026.03.15 10:30:00.123z", "2026.03.15 10:30:00 z",
  "2026.03.15T09:00:00z", "15.03.2026 10:30:00z",
  "03.15.26 10:30:00z", "Sunday, 2026.03.16 10:30:00z", and
  "2026.03.15 10:30:00 am z". An impossible lowercase-z date
  ("2026.02.30 10:00:00z"), a malformed offset ("2026.03.15
  10:30:00.123+99:99"), an unknown zone ("2026.03.15 10:30:00
  xyz"), or a bogus weekday label ("Funday, 2026.03.15
  10:30:00z") is left untouched so the gates quarantine it
  normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 252, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed,
  8,411 quarantined, reasons unchanged; runtime 0.459s;
  governed, quarantine, and summary.json outputs byte-identical
  to pre-run outputs; audit.csv 10,001 lines and audit.jsonl
  10,000 lines, differing only in their timestamp columns;
  zero raw member IDs, zero patient names in all outputs; CLI
  smoke-tested on a lowercase-z dot 3-row CSV: 3 in,
  2 governed, 1 quarantined).

- Nov 21, 2026 build block (3:05 AM run):
  lowercase-z underscore datetimes (read_claims_csv in io.py) — a
  service_date written as an underscore datetime carrying a lowercase
  "z" designator ("2026_03_15 10:30:00z", the way some exports
  write underscore timestamps) now has the "z" stripped as "Z" in
  the underscore timezone branch and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date: the underscore branch guard already accepted a
  lowercase "t" separator (strptime literals match
  case-insensitively, which is why "2026_03_15t10:30:00"
  governed before), so only the trailing "z" needed the fix.
  This closes the gap the 9:05 PM run left open (verified by
  probe before the fix — 1 of 10 lowercase-z underscore forms
  governed, the "am z" form only; after the fix all 10 forms in
  the new test govern end-to-end): "2026_03_15 10:30:00z",
  "2026_03_15t10:30:00z", "03_15_2026 10:30:00z",
  "2026_03_15 10:30:00.123z", "2026_03_15 10:30:00 z",
  "2026_03_15T09:00:00z", "15_03_2026 10:30:00z",
  "03_15_26 10:30:00z", "Sunday, 2026_03_16 10:30:00z", and
  "2026_03_15 10:30:00 am z". An impossible lowercase-z date
  ("2026_02_30 10:00:00z"), a malformed offset ("2026_03_15
  10:30:00.123+99:99"), an unknown zone ("2026_03_15 10:30:00
  xyz"), or a bogus weekday label ("Funday, 2026_03_15 10:30:00z")
  is left untouched so the gates quarantine it normally; the
  quality gates stay strict and see only the normalized value;
  2 new tests (suite now 254, all passing). Demo re-verified same
  run (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.813s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines and audit.jsonl 10,000 lines, differing
  only in their timestamp columns; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a
- Nov 21, 2026 build block (9:05 AM run):
  lowercase-z compact datetimes (read_claims_csv in io.py) — a
  service_date written as a compact datetime carrying a lowercase
  "z" designator ("20260315T103000z", the way some API exports
  write compact datetimes) now has the "z" stripped as "Z" in
  the compact timezone branch and normalizes to its date part
  (YYYY-MM-DD) and governs instead of quarantining as
  unparseable_date: the compact branch guard already accepted a
  lowercase "t" separator (strptime literals match
  case-insensitively, which is why "20260315t103000"
  governed before), so only the trailing "z" needed the fix.
  This closes the gap the 3:05 AM run left open (verified by
  probe before the fix — 0 of 10 lowercase-z compact forms
  governed; after the fix all 10 forms in the new test govern
  end-to-end): "20260315T103000z", "20260315t103000z",
  "20260315 10:30:00z", "20260315T103000.123z",
  "20260315 10:30:00 z", "20260315T09:00:00z",
  "20260315T1030z", "20260315 10:30z",
  "Sunday, 20260316T103000z", and "20260315 10:30:00z AM". An
  impossible lowercase-z date ("20260230T103000z"), a malformed
  offset ("20260315T103000+99:99"), an unknown zone
  ("20260315T103000 xyz"), a bogus weekday label ("Funday,
  20260315T103000z"), or an out-of-range time
  ("20260315T256000z") is left untouched so the gates quarantine
  it normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 256, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.970s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  differing only in their timestamp columns; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on a
  lowercase-z compact 3-row CSV: 3 in, 2 governed,
  1 quarantined).

- Nov 21, 2026 build block (3:05 PM run):
  lowercase month names (read_claims_csv in io.py) — a
  service_date written with a month name in lowercase ("mar 15,
  2026" or "15 march 2026", the way some exports write month
  names without capitals) now normalizes to ISO form (YYYY-MM-DD)
  on read and governs instead of quarantining as
  unparseable_date: the month-name dispatch guard matched month
  names case-sensitively, so a lowercase month never reached the
  branch, while strptime %b/%B already matches
  case-insensitively — only the guard needed the fix. Probe
  before the fix: 0 of 11 lowercase month-name forms governed;
  after the fix all 10 forms in the new test govern end-to-end:
  "mar 15, 2026", "15 mar 2026", "march 15, 2026",
  "15 march 2026", "mar-15-2026", "15-mar-2026",
  "march 15 2026", "mar 15, 2026 10:30:00",
  "15th of march 2026", and "sunday, mar 16, 2026". An
  impossible lowercase month-name date ("feb 30, 2026"), an
  unknown zone ("mar 15, 2026 10:30:00 xyz"), a bogus weekday
  label ("funday, mar 15, 2026"), an impossible day
  ("mar 32, 2026"), or a lowercase-z month-name datetime
  ("mar 15, 2026 10:30:00z" — the timezone strip in this branch
  still takes only an uppercase "Z", the next gap) is left
  untouched so the gates quarantine it normally; the quality
  gates stay strict and see only the normalized value; 2 new
  tests (suite now 258, all passing). Demo re-verified same run
  (10,000 in → 1,589 governed, 8,411 quarantined, reasons
  unchanged; runtime 0.662s; governed, quarantine, and
  summary.json outputs byte-identical to pre-run outputs;
  audit.csv 10,001 lines and audit.jsonl 10,000 lines; zero raw
  member IDs, zero patient names in all outputs; CLI
  smoke-tested on a lowercase month-name 2-row CSV: 2 in,
  1 governed, 1 quarantined).

- Nov 21, 2026 build block (9:05 PM run):
  lowercase-z month-name datetimes (read_claims_csv in io.py)
  — a service_date written with a month name and a lowercase
  "z" suffix ("mar 15, 2026 10:30:00z" or "15 mar 2026
  10:30:00z", the way some exports write zoned month-name
  timestamps without capitals) now normalizes to ISO form
  (YYYY-MM-DD) on read and governs instead of quarantining as
  unparseable_date: the timezone strip in the month-name branch
  took only an uppercase "Z", so a lowercase "z" was never
  stripped. Probe before the fix: 1 of 12 lowercase-z
  month-name datetime forms governed (only "mar 15, 2026
  10:30:00 am z", via the AM/PM marker-suffix step, which
  already matches case-insensitively); after the fix all 12
  forms in the new test govern end-to-end: "mar 15, 2026
  10:30:00z", "Mar 15, 2026 10:30:00z", "mar 15, 2026
  10:30:00 z", "15 mar 2026 10:30:00z", "mar 15, 2026T10:30:00z",
  "mar 15, 2026 10:30:00.123z", "Mar 15, 2026 10:30:00z AM",
  "mar 15, 2026 10:30:00 am z", "sunday, mar 16, 2026
  10:30:00z", "15th of march 2026 10:30:00z",
  "mar-15-2026 10:30:00z", and "mar 15, 26 10:30:00z". An
  impossible lowercase-z month-name datetime ("feb 30, 2026
  10:00:00z"), a malformed suffix ("mar 15, 2026 10:30:00+99:99"),
  an out-of-range time ("mar 15, 2026 25:30:00z"), a doubled
  suffix ("mar 15, 2026 10:30:00zz"), or a bogus weekday label
  ("funday, mar 15, 2026 10:30:00z") is left untouched so the
  gates quarantine it normally; the quality gates stay strict
  and see only the normalized value; 2 new tests (suite now
  260, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.701s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv 10,001
  lines and audit.jsonl 10,000 lines, differing only in their
  timestamp columns; zero raw member IDs, zero patient names
  in all outputs; CLI smoke-tested on a lowercase-z
  month-name 2-row CSV: 2 in, 1 governed, 1 quarantined).

- Nov 22, 2026 build block (3:05 AM run):
  lowercase-w ISO week dates (read_claims_csv in io.py) — a
  service_date written with a lowercase "w" week designator
  ("2026-w11-1", "2026w111", "2026-w11", "2026w11", or the
  two-digit-year "26-w11-1", "26w111", "26-w11", "26w11", the way
  some exports write ISO week dates without capitals) now
  normalizes to its calendar date and governs instead of
  quarantining as unparseable_date: the bare-date guard
  alternatives matched the designator case-sensitively, so a
  lowercase "w" never reached the parsers, while the datetime
  alternatives already matched either case — which is why
  week-date datetimes such as "2026-w11-1 10:30:00" governed
  while every bare lowercase-w form quarantined. Probe before
  the fix: 0 of 7 bare lowercase-w forms governed; after the
  fix all 17 forms in the new test govern end-to-end:
  "2026-w11-1", "2026w111", "2026-w11", "2026w11",
  "2026-w11 10:30:00", "2026-w11T103000", "2026-w11 10:30:00
  AM", "Sunday, 2026-w11-1", "26-w11-1", "26w111", "26-w11",
  "26w11", "26-w11 10:30:00", "26-w11-1 10:30:00",
  "26w111T103000", "99-w01-1" (1999-01-04), and "69w111"
  (1969-03-10). The week-only datetimes needed the same
  case-insensitive match in the body (their fullmatch checks
  took only an uppercase "W"), and the two-digit-year body
  needed it on its datetime, week-only datetime, and bare-date
  checks too, since it parses via fromisocalendar with
  position-based slicing rather than strptime. An impossible
  lowercase-w week date ("2025-w53-1", "25-w53-1"), a weekday
  outside 1-7 ("2026-w11-8", "26-w11-8"), a week outside 1-53
  ("2026-w00", "26-w00"), a bogus weekday label ("Funday,
  2026-w11-1"), an out-of-range time ("2026-w11-1 25:60:00"),
  a malformed marker ("2026-w11-1 10:30:00 XM"), or a malformed
  suffix ("2026-w11-1 10:30:00+99:99") is left untouched so the
  gates quarantine it normally; the quality gates stay strict
  and see only the normalized value; 2 new tests (suite now
  262, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged;
  runtime 0.455s; governed, quarantine, and summary.json
  outputs byte-identical to pre-run outputs; audit.csv 10,001
  lines and audit.jsonl 10,000 lines, differing only in their
  timestamp columns; zero raw member IDs, zero patient names
  in all outputs; CLI smoke-tested on a lowercase-w week-date
  3-row CSV: 3 in, 2 governed, 1 quarantined). Next gap noted:
  lowercase-z week-date datetimes ("2026-W11-1 10:30:00z")
  still quarantine — the trailing-"Z" strip in the week-date
  bodies takes only an uppercase "Z".

- Nov 22, 2026 build block (9:05 AM run):
  lowercase-z ISO week-date datetimes (read_claims_csv in io.py) — a
  week-date datetime carrying a lowercase "z" zone designator
  ("2026-W11-1 10:30:00z", "2026-W11-1T103000z", "2026-W11 10:30:00z",
  "2026-W11-1 10:30:00 z", "2026-W11-1 10:30:00z AM", "Sunday,
  2026-W11-1 10:30:00z", or the two-digit-year "26-W11-1 10:30:00z",
  "26W111T103000z", "26-W11 10:30:00z", "26-W11-1 10:30:00z AM", the
  way some exports write the UTC designator without capitals) now
  normalizes to its calendar date and governs instead of quarantining
  as unparseable_date: the trailing-"Z" strip in both week-date bodies
  (four-digit and two-digit year) took only an uppercase "Z", while
  the guards and the AM/PM-suffix strip already matched either case —
  which is why "2026-W11-1 10:30:00 AM z" already governed while every
  other lowercase-z week-date datetime quarantined. Probe before the
  fix: 1 of 12 forms governed; after the fix all 12 forms in the new
  test govern end-to-end, all to 2026-03-09, including the combined
  lowercase-w + lowercase-z form "2026-w11-1 10:30:00z". An impossible
  lowercase-z week date ("2025-W53-1 10:30:00z", "25-W53-1 10:30:00z"),
  a weekday outside 1-7 ("2026-W11-8 10:30:00z", "26-W11-8 10:30:00z"),
  a week outside 1-53 ("2026-W00 10:30:00z", "26-W00 10:30:00z"), a
  bogus weekday label ("Funday, 2026-W11-1 10:30:00z"), an out-of-range
  time ("2026-W11-1 25:60:00z"), a malformed marker ("2026-W11-1
  10:30:00z XM"), or a doubled suffix ("2026-W11-1 10:30:00zz") is left
  untouched so the gates quarantine it normally; the quality gates stay
  strict and see only the normalized value; 2 new tests (suite now
  264, all passing). Demo re-verified same run (10,000 in → 1,589
  governed, 8,411 quarantined, reasons unchanged; runtime 0.557s;
  governed, quarantine, and summary.json outputs byte-identical to
  pre-run outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  differing only in their timestamp columns; zero raw member IDs, zero
  patient names in all outputs; CLI smoke-tested on a lowercase-z
  week-date 3-row CSV: 3 in, 2 governed, 1 quarantined). Next gap noted:
  lowercase-z ordinal datetimes ("2026-074 10:30:00z",
  "2026074T103000z", "2026-074T103000z") and lowercase-z day-first /
  month-first hyphen datetimes ("15-03-2026 10:30:00z",
  "03-15-2026 10:30:00z") still quarantine — the trailing-"Z" strips
  in the ordinal and hyphen bodies take only an uppercase "Z"
  (verified by probe: the uppercase forms govern to 2026-03-15).

- Nov 22, 2026 build block (9:05 PM run):
  lowercase-z ordinal, hyphen, and two-digit compact datetimes
  (read_claims_csv in io.py) — an ordinal datetime carrying a
  lowercase "z" zone designator ("2026-074 10:30:00z",
  "2026074T103000z", "2026-074T103000z", "2026-074 10:30:00 z",
  "2026-074 10:30:00z AM", "Sunday, 2026-074 10:30:00z", or the
  two-digit-year "26-074 10:30:00z", "26074T103000z",
  "26-074T103000z", "26074 10:30:00z AM"), a day-first /
  month-first hyphen datetime ("15-03-2026 10:30:00z",
  "03-15-2026 10:30:00z", "03-15-2026 10:30:00 z",
  "03-15-2026 10:30:00z AM", "Sunday, 03-15-2026 10:30:00z", or
  the two-digit-year "15-03-26 10:30:00z", "03-15-26 10:30:00z"),
  and a two-digit compact datetime ("031526 10:30:00z",
  "031526T103000z", "031526 10:30:00 z", "031526 10:30:00z AM",
  "Sunday, 031526 10:30:00z", "150326 10:30:00z", the way some
  exports write the UTC designator without capitals) now
  normalizes to its calendar date and governs instead of
  quarantining as unparseable_date: the trailing-"Z" strips in
  the ordinal bodies (four-digit and two-digit year), the hyphen
  body, and the two-digit compact body took only an uppercase
  "Z", while the guards and the AM/PM-suffix strips already
  matched either case. Probe before the fix: 0 of 10 ordinal,
  0 of 9 hyphen, and 0 of 6 compact lowercase-z forms governed;
  after the fix all 23 forms in the new test govern end-to-end,
  all to 2026-03-15. An impossible lowercase-z ordinal date
  ("2026-366 10:30:00z", "26-366 10:30:00z"), a doubled suffix
  ("2026074 10:30:00zz", "26074 10:30:00zz", "031526 10:30:00zz"),
  a malformed suffix ("2026-074 10:30:00+99:99", "031526
  10:30:00+99:99"), a bogus weekday label ("Funday, 2026-074
  10:30:00z"), an impossible hyphen date ("02-30-2026 10:30:00z",
  "15-13-2026 10:30:00z"), a malformed marker ("03-15-2026
  10:30:00 XM"), or an impossible compact date ("023026
  10:30:00z") is left untouched so the gates quarantine it
  normally; the quality gates stay strict and see only the
  normalized value; 2 new tests (suite now 266, all passing).
  Demo re-verified same run (10,000 in → 1,589 governed, 8,411
  quarantined, reasons unchanged; runtime 0.589s; governed,
  quarantine, and summary.json outputs byte-identical to pre-run
  outputs; audit.csv 10,001 lines and audit.jsonl 10,000 lines,
  differing only in their timestamp columns; zero raw member IDs,
  zero patient names in all outputs; CLI smoke-tested on a
  lowercase-z ordinal/hyphen 3-row CSV: 3 in, 2 governed, 1
  quarantined). Next gap noted: colon-less hyphen times without
  seconds ("03-15-2026T1030z") and space-separated colon-less
  times ("03-15-2026 103000z") still quarantine — the guard
  admits six-digit T-separated times only (verified by probe:
  0 of 4 such forms govern).
- Nov 23, 2026 build block (3:05 AM run):
  colon-less T-separated numeric hyphen datetimes
  (read_claims_csv in io.py) — a hyphen datetime whose time has
  no colons ("03-15-2026T103000Z", "15-03-2026T103000z", or the
  two-digit-year "03-15-26T103000z", the way compact-timestamp
  exports write hyphen datetimes) now normalizes to its calendar
  date and governs instead of quarantining as unparseable_date:
  the hyphen guard and format list had no colon-less time
  alternative, so every such form quarantined in either case.
  Four new guard arms admit a T followed by six digits
  (fractional seconds and a zone suffix optional, AM/PM forms
  included), and the %H%M%S formats parse the colon-less time.
  Probe before the fix: 0 of 20 forms governed; after the fix
  20 of the 21 forms in the new test govern to 2026-03-15 and
  the year-first two-digit form "26-03-15T103000z" governs as
  2015-03-26, following the existing no-separate-year-first-form
  rule. An impossible colon-less hyphen date
  ("02-30-2026T103000z", "15-13-2026T103000z"), a doubled suffix
  ("03-15-2026T103000zz", "03-15-2026T103000.123zz"), a
  malformed suffix ("03-15-2026T103000+99:99",
  "03-15-2026T103000 AM +99:99"), a bogus weekday label
  ("Funday, 03-15-2026T103000z"), a malformed marker
  ("03-15-2026T103000 XM"), an unknown zone
  ("03-15-2026T103000 XYZ"), or a wrong-length time
  ("03-15-2026T10300z", "03-15-2026T1030000z") is left untouched
  so the gates quarantine it normally; the quality gates stay
  strict and see only the normalized value; 2 new tests (suite
  now 268, all passing). Demo re-verified same run (10,000 in →
  1,589 governed, 8,411 quarantined, reasons unchanged; runtime
  0.488s; governed, quarantine, and summary.json outputs
  byte-identical to pre-run outputs; audit.csv 10,001 lines and
  audit.jsonl 10,000 lines, differing only in their timestamp
  columns; zero raw member IDs, zero patient names in all
  outputs; CLI smoke-tested on a colon-less T-separated hyphen
  3-row CSV: 3 in, 2 governed, 1 quarantined). Next gap noted:
  colon-less hyphen times without seconds ("03-15-2026T1030z")
  and space-separated colon-less times ("03-15-2026 103000z")
  still quarantine — the guard admits six-digit T-separated
  times only (verified by probe: 0 of 4 such forms govern).

## Measured demo run (Oct 21, 2026, seed 42, synthetic data only)

- Records in: 10,000
- Records governed: 1,589
- Records quarantined: 8,411 — missing field 3,557; unparseable date
  3,198 (including Feb 30 and non-ISO formats); invalid amount 1,646;
  duplicate 10
- Runtime: ~0.4 seconds on this run (audit writes included)
- Output has no raw member IDs (SHA-256 hashed) and no patient-name
  column. The quarantine rate is a property of the seeded demo defects,
  not of any real dataset.

## Status

v0.1, Oct 21, 2026. See PLAN.md for the roadmap and the adoption
evidence plan (PyPI/GitHub stats tracked with dates, named adopters
logged with links — no invented metrics, ever).
