"""CSV input/output for the governed pipeline.

read_claims_csv reads raw claims-like rows (all values strings) so a
caller can feed a file straight into run_pipeline; it tolerates the
mess real exports carry — a UTF-8 byte-order mark and whitespace
around headers and values, headers in any letter case (so
"Member_ID" means member_id), currency-formatted amounts such as
"$1,200.50", US slash dates such as "03/15/2026",
year-first slash dates such as "2026/03/15",
day-first slash dates such as "15/03/2026" (unambiguous only:
slash dates carrying a month name such as "15/Mar/2026"
(the slash branch claims only numeric slash dates, so a
month-name slash date falls through to the month-name
forms below),
the US form keeps priority, so a date whose first component
could be a month still reads as MM/DD/YYYY),
slash datetimes such as "03/15/2026 10:30:00" (the date part
governs, the time part is dropped), and
fractional-second slash datetimes such as
"03/15/2026 10:30:00.123Z" (the fractional seconds are dropped
with the time part, only the date part governs), and
AM/PM slash datetimes such as "03/15/2026 10:30:00 AM" (the
marker is dropped, only the date part governs), and hour-only
AM/PM slash datetimes such as "03/15/2026 10 AM" (the hour is
rewritten to a minutes-bearing time first, "10:00 AM", so the
marker strip and the %H:%M formats govern it the same way; a
suffix before the marker, "10Z AM", is kept with the hour,
while the marker-before-suffix order, "10 AM Z", reaches the
rewrite already stripped by the marker-suffix step), and
AM/PM timezone-suffixed slash datetimes such as
"03/15/2026 10:30:00 AM Z" or a named RFC 2822 zone such as
"03/15/2026 10:30:00 AM GMT" (the suffix trailing the marker is
dropped first, then the marker, only the date part governs), and
a trailing period after the year (or after the time) on a slash,
ISO, dot-separated, underscore-separated, or numeric hyphen date
such as "03/15/2026." or "2026-03-15 10:30:00." or "2026.03.15."
or "2026_03_15." or "03-15-2026." (the way a date copied out of a
sentence carries its sentence-final period) has
the period dropped, so it governs, while a double period
("03/15/2026..", "2026-03-15..") or a period followed by anything
else ("03/15/2026.10:30:00") still quarantines, and
two-digit-year slash dates such as "03/15/26" (a legacy export
convention; the two-digit year follows Python's %y pivot,
00-68 read as 2000-2068 and 69-99 as 1969-1999, with the same
US-first order), and
datetime-stamped dates such as "2026-03-15 10:30:00",
AM/PM ISO datetimes such as "2026-03-15 10:30:00 AM" (the
marker is dropped, only the date part governs), and hour-only
AM/PM ISO datetimes such as "2026-03-15 10 AM" (the hour is
rewritten to a minutes-bearing time first, "10:00 AM", so the
marker strip and the %H:%M formats govern it the same way; a
suffix before the marker, "10Z AM", is kept with the hour,
while the marker-before-suffix order, "10 AM Z", reaches the
rewrite already stripped by the marker-suffix step), and
bare ISO dates with a single-digit month or day such as
"2026-3-15" or "2026-03-5" (the way exports write an ISO date
without zero-padding) normalize to zero-padded form and govern
instead of governing with the unpadded string; an impossible
single-digit date ("2026-2-30") is left untouched so the gates
quarantine it normally, and
timezone-suffixed datetimes such as "2026-03-15T09:00:00Z" or
"2026-03-15 10:30:00+05:30" (a lowercase "t" separator and "z"
designator, as in "2026-03-15t10:30:00z", read the same way),
dot-separated dates such as
"2026.03.15", two-digit-year dot-separated dates such as
"03.15.26" (a legacy export convention; the two-digit year
follows Python's %y pivot, 00-68 read as 2000-2068 and 69-99
as 1969-1999, with the same US-first order), compact dates such as "20260315", weekday-prefixed
compact dates such as "Sunday, 20260315" (the weekday label is
dropped, only the compact date governs), four-digit-year non-year-first compact dates such as
"03152026" or "15032026" (the year last, with the same US-first order, so only an
unambiguous day-first date reads day-first), and
hyphenated month-name dates such as "15-Mar-2026", and
year-first hyphenated month-name dates such as "2026-Mar-15"
(the ISO-order form, abbreviated or full month name; datetime,
fractional, timezone-suffixed, AM/PM, hour-only, colon-less,
and weekday-prefixed forms included, only the date part
governs; an impossible year-first date ("2026-Feb-30") is left
untouched so the gates quarantine it normally), and
slash-separated month-name dates such as "15/Mar/2026",
"Mar/15/2026", and year-first "2026/Mar/15" (abbreviated or
full month name; two-digit-year, datetime, fractional,
timezone-suffixed, AM/PM, hour-only, colon-less, and
weekday-prefixed forms included, only the date part governs;
an impossible slash month-name date ("30/Feb/2026") is left
untouched so the gates quarantine it normally), and
dot-separated month-name dates such as "15.Mar.2026",
"Mar.15.2026", and year-first "2026.Mar.15" (abbreviated or
full month name; two-digit-year, datetime, fractional,
timezone-suffixed, AM/PM, hour-only, colon-less, and
weekday-prefixed forms included, only the date part governs;
an impossible dot month-name date ("30.Feb.2026") is left
untouched so the gates quarantine it normally; a two-digit-year
year-first form ("26.Mar.15") reads day-first, the same reading
the hyphenated and slash families already give it), and
mixed-separator month-name dates such as "15_Mar-2026",
"Mar_15-2026", and year-first "2026_Mar-15" (each separator
position may be a hyphen, slash, underscore, or space, and
the two separators need not match — a dot is not a mixed
separator here, so a dot-mixed form such as "15.Mar-2026"
is handled by the dot-mixed joins below; abbreviated or full
month name; two-digit-year, datetime, fractional,
timezone-suffixed, AM/PM, hour-only, colon-less, and
weekday-prefixed forms included, only the date part governs;
an impossible mixed-separator month-name date ("30_Feb-2026")
is left untouched so the gates quarantine it normally; a
two-digit-year year-first form ("26_Mar-15") reads day-first,
the same reading the hyphenated, slash, dot, and underscore
families already give it), and dot-mixed month-name dates
such as "15.Mar-2026", "Mar.15_2026", and year-first
"2026.Mar-15" (each separator position may be a hyphen,
slash, underscore, space, or dot, and the two separators need
not match — the joins run before the period-drop rewrites, so
a doubled period such as "15.Mar..2026" still carries both
periods and never matches; abbreviated or full month name;
two-digit-year, datetime, fractional, timezone-suffixed, AM/PM,
hour-only, colon-less, and weekday-prefixed forms included, only
the date part governs; a single trailing period is dropped by
the trailing-period rewrite after the join, while a double
trailing period still quarantines; an impossible dot-mixed
month-name date ("30.Feb-2026") is left untouched so the gates
quarantine it normally; a two-digit-year year-first form
("26.Mar-15") reads day-first, the same reading the hyphenated,
slash, dot, and underscore families already give it), and
comma month-name dates such as "15.Mar, 2026", "15_Mar, 2026",
and "15-Mar, 2026" (a comma after the month, US-style, with any
separator between the day and the month; abbreviated or full
month name; two-digit-year, datetime, fractional, AM/PM, and
weekday-prefixed forms included, only the date part governs; a
doubled comma ("15.Mar,, 2026"), a comma in the wrong place
("15., Mar 2026"), or a trailing comma after the year
("15.Mar, 2026,") still quarantines; an impossible comma
month-name date ("30.Feb, 2026") is left untouched so the gates
quarantine it normally; a two-digit-year form ("15.Mar, 26")
reads through the %y formats the same way), and year-first
comma month-name dates such as "2026.Mar, 15", "2026-Mar, 15",
and "2026, Mar 15" (the comma after the month or after the
year, with any separator between the year and the month;
abbreviated or full month name; datetime, fractional, AM/PM,
and weekday-prefixed forms included, only the date part
governs; a doubled comma ("2026.Mar,, 15"), a comma after both
the year and the month ("2026, Mar, 15"), or a trailing comma
after the day ("2026.Mar, 15,") still quarantines; an
impossible year-first comma month-name date ("2026.Feb, 30")
is left untouched so the gates quarantine it normally; a
two-digit-year comma-after-month form ("26.Mar, 15") keeps the
day-first reading the other families give it — verified by probe
Dec 7, 2026, 21:05: bare and datetime forms, every separator
(dot, hyphen, slash, underscore, space), all read day-first
(2015-03-26), the same reading "15.Mar, 26" gives
(2026-03-15), so the "NN.Mon, NN" shape resolves day-first
consistently; the comma after the month does not mark the
leading number as the year — only a comma directly after the
leading number does that, as in "26, Mar 15" — and a
single-digit year ("26.Mar, 5") still quarantines, since %y
needs two digits), while a
two-digit-year comma-after-year form ("26, Mar 15") reads
year-first (2026-03-15) through a reorder to "Mar 15, 26" —
the comma marks the leading number as the year, and a plain
separator join would misparse it day-first), and month-first
comma month-name dates with no space after the comma such as
"Mar 15,2026" and "Mar 15,26" (the comma directly followed by
the year; the separator between the month and the day may be a
space, hyphen, slash, underscore, or dot, so "Mar.15,2026"
governs too, as does a period followed by a space, "Mar.
15,2026"; more than one space between the month and the day
also governs ("Sept  15,2026", "Mar  15,2026" — the separator
is one of -./_ or one or more spaces, so a doubled period
("Mar..15,2026") still never matches and still quarantines); two-digit-year and datetime forms included, only the
date part governs; an over-long year ("Mar 15,202610") or a
bad time ("Mar 15,2026 25:00:00") still quarantines), and
double-space month-name dates such as "15.  Mar-2026",
"15  Mar-2026", "2026.  Mar, 15", and "2026, Mar  15" (more
than one space in a separator position of the dot-mixed,
comma, and mixed joins above — including a dot followed by
spaces — governs the same way; verified by probe Dec 8, 2026,
03:05: 26 of 48 forms governed before the widening, the
month-first family already governing through the
space-insertion path; a doubled period with spaces
("15..  Mar-2026", "15.  .Mar-2026") still never matches and
still quarantines, as does an impossible "30.  Feb-2026"), and
numeric hyphen dates such as "03-15-2026", and
two-digit-year numeric hyphen dates such as "03-15-26" (a legacy
export convention; the two-digit year follows Python's %y pivot,
00-68 read as 2000-2068 and 69-99 as 1969-1999, with the same
US-first order), and
dot-separated datetimes such as "2026.03.15 10:30:00" (the
date part governs, the time part is dropped), and
AM/PM dot-separated datetimes such as "2026.03.15 10:30:00 AM"
(the marker is dropped, only the date part governs), and
hour-only AM/PM dot-separated datetimes such as
"2026.03.15 10 AM" (the hour is rewritten to a minutes-bearing
time first, "10:00 AM", so the marker strip and the %H:%M
formats govern it the same way; a suffix before the marker,
"10Z AM", is kept with the hour, while the marker-before-suffix
order, "10 AM Z", reaches the rewrite already stripped by the
marker-suffix step), and
AM/PM timezone-suffixed dot-separated datetimes such as
"2026.03.15 10:30:00 AM Z" (the suffix trailing the marker is
dropped first, then the marker, only the date part governs), and
underscore-separated dates such as "2026_03_15", and
single-digit year-first underscore dates such as "2026_3_15"
or "2026_03_5" (the way exports write a year-first underscore
date without zero-padding; bare and datetime forms included,
only the date part governs; an impossible single-digit date
("2026_2_30") is left untouched so the gates quarantine it
normally), and
two-digit-year underscore-separated dates such as "03_15_26"
(a legacy export convention; the two-digit year follows
Python's %y pivot, 00-68 read as 2000-2068 and 69-99 as
1969-1999, with the same US-first order), and
four-digit-year non-year-first underscore-separated dates
such as "03_15_2026" or "15_03_2026" (the year last, with the
same US-first order, so only an unambiguous day-first date
reads day-first), and
weekday-prefixed underscore-separated dates such as
"Sunday, 2026_03_15" (the weekday label is dropped, only the
underscore date governs), and
timezone-suffixed underscore datetimes such as
"2026_03_15 10:30:00Z" or "2026_03_15T09:00:00-04:00" (the suffix
is dropped, only the date part governs), and
fractional-second underscore datetimes such as
"2026_03_15 10:30:00.123Z" (the fractional seconds are dropped
with the time part, only the date part governs), and
AM/PM underscore datetimes such as "2026_03_15 10:30:00 AM"
(the marker is dropped, only the date part governs), and
hour-only AM/PM underscore datetimes such as
"2026_03_15 10 AM" (the hour is rewritten to a
minutes-bearing time first, "10:00 AM", so the marker strip
and the %H:%M formats govern it the same way; a suffix before
the marker, "10Z AM", is kept with the hour, while the
marker-before-suffix order, "10 AM Z", reaches the rewrite
already stripped by the marker-suffix step), and
AM/PM timezone-suffixed underscore datetimes such as
"2026_03_15 10:30:00 AM Z" (the suffix trailing the marker is
dropped first, then the marker, only the date part governs), and
colon-less underscore datetimes such as
"2026_03_15T103000z" or "2026_03_15 1030" (the time carries no
colons, six-digit or no-seconds, T- or space-separated, fractional
and timezone-suffixed and AM/PM forms included; only the date
part governs), and
timezone-suffixed compact datetimes such as
"20260315 10:30:00Z" or "20260315T09:00:00-04:00" (the suffix
is dropped, only the date part governs), and
fractional-second compact datetimes such as
"20260315 10:30:00.123Z" (the fractional seconds are dropped
with the time part, only the date part governs), and
AM/PM timezone-suffixed compact datetimes such as
"20260315 10:30:00 AM Z" (the suffix trailing the marker is
dropped first, then the marker, only the date part governs), and
hour-only AM/PM compact datetimes such as "20260315 10 AM"
(the hour is rewritten to a minutes-bearing time first,
"10:00 AM", so the marker strip and the %H:%M formats govern
it the same way; a suffix before the marker, "10Z AM", is kept
with the hour, while the marker-before-suffix order, "10 AM Z",
reaches the rewrite already stripped by the marker-suffix step), and
trailing-period AM/PM compact datetimes such as
"20260315 10:30:00 AM." or "20260315 10 AM." (a sentence-final
period after the marker, or after its zone suffix, "10:30 AM Z.",
is dropped before the marker strip, only the date part governs), and
trailing-period compact dates and datetimes such as "20260315."
or "20260315 10:30:00." (a sentence-final period after the year
or the time, or after its zone suffix, "10:30:00 Z.", is dropped
before parsing, only the date part governs), and
space-T one-digit-hour compact datetimes such as "20260315 T1:30:00"
(the hour may be one or two digits; no-seconds, fractional,
timezone-suffixed, AM/PM, and weekday-prefixed forms included,
only the date part governs), and
colon-less basic ISO datetimes such as
"20260315T103000" or "20260315T103000Z" (the basic ISO 8601 form,
the time part is dropped, only the date part governs), and
space-T colon-less basic ISO datetimes such as "20260315 T103000"
(the space-T separator with no colons in the time, the time part
is dropped, only the date part governs), and
two-digit-year compact dates such as "031526" (a legacy export
convention; the two-digit year follows Python's %y pivot, 00-68 read as
2000-2068 and 69-99 as 1969-1999, with the same US-first order), and
two-digit-year compact basic ISO datetimes such as "031526T103000"
(the basic ISO 8601 form on a two-digit-year date, the time part is
dropped, only the date part governs), and space-T one-digit-hour
two-digit-year compact datetimes such as "031526 T1:30:00" (the hour
may be one or two digits; no-seconds, fractional, timezone-suffixed,
AM/PM, and weekday-prefixed forms included, only the date part
governs), and space-T colon-less two-digit-year compact datetimes
such as "031526 T103000" (the space-T separator with no colons in
the time, the time part is dropped, only the date part governs), and
trailing-period two-digit-year compact datetimes such as
"031526 10:30:00 AM." or "031526." (a sentence-final period after
the marker, the year, or the time, or after its zone suffix,
"10:30:00 Z.", is dropped before parsing, only the date part
governs), and
Hour-only AM/PM two-digit-year compact datetimes such as
"031526 10 AM" (the hour is rewritten to a minutes-bearing time
first, "10:00 AM", so the marker strip and the %H:%M formats govern
it the same way; a suffix before the marker, "10Z AM", is kept with
the hour, while the marker-before-suffix order, "10 AM Z", reaches
the rewrite already stripped by the marker-suffix step), and
Unix epoch timestamps such as "1710460800" (seconds, nine or ten
digits), "1710460800000" (milliseconds, twelve or thirteen
digits), "1710460800000000" (microseconds, fifteen or sixteen
digits), or "1710460800000000000" (nanoseconds, eighteen or
nineteen digits, the way API and database exports write
timestamps) — the
UTC date governs, and fractional-second epoch timestamps such
as "1710460800.5" (seconds), "1710460800000.25"
(milliseconds), "1710460800000000.5" (microseconds), or
"1710460800000000000.5" (nanoseconds, the way
high-resolution API and database exports write timestamps as
a float) govern the same way — the sub-second part is
dropped, only the whole count is scaled — while an epoch
whose UTC date falls outside
2000-01-01..2100-01-01, or an eleven-digit bare number (ambiguous
between seconds and milliseconds), or a fourteen-digit bare number
(microseconds before 2000 only), or a seventeen-digit bare number
(nanoseconds before 2000 only), is left untouched so the gates
quarantine it normally, and
ordinal (Julian) dates such as "2026074" (YYYYDDD, the day-of-year
form the way mainframe exports write dates) or "2026-074" (the
ISO 8601 ordinal form) — the day of the year converts to its
calendar date (YYYY-MM-DD) and governs instead of quarantining
as unparseable_date; a day-of-year that is not a real day of that
year ("2026366" in 2026, which has 365 days, or "2026000") is
left untouched so the gates quarantine it normally, as is a
weekday-prefixed ordinal date with a bogus label ("Funday,
2026074"); ordinal datetimes ("2026074 10:30:00Z", fractional and
timezone-suffixed forms, named RFC 2822 zone forms such as
"2026074 10:30:00 GMT", and weekday-prefixed AM/PM forms such as
"Sunday, 2026075 10:30:00 am +05:30") normalize to their date
part the same way, as do space-separated timezone-suffixed
ordinal datetimes ("2026074 10:30:00 +05:00", "2026-074
10:30:00 Z"), and colon-less basic ISO ordinal datetimes such as
"2026074T103000" (the basic ISO 8601 form on an ordinal date,
the time part is dropped, only the date part governs), including
no-seconds, fractional-second, timezone-suffixed, space-separated,
space-T one-digit-hour, space-T colon-less, AM/PM (in both orders),
attached-marker, weekday-prefixed, hour-only forms such as
"2026074 10 AM" (whose hour is rewritten to a minutes-bearing
time first), and trailing-period forms such as "2026074." or
"2026074 10 AM." (whose single trailing period is dropped first)
forms; the quality gates stay strict and see only the
normalized value, and
two-digit-year ordinal (Julian) dates such as "26074" (YYDDD,
the day-of-year form the way legacy mainframe exports write
dates) or "26-074" (the ISO 8601 ordinal form with a two-digit
year) — the day of the year converts to its calendar date
(YYYY-MM-DD) and governs instead of quarantining as
unparseable_date; the two-digit year follows Python's %y pivot
(00-68 read as 2000-2068 and 69-99 as 1969-1999), so "99074"
governs as 1999-03-15 and "69074" as 1969-03-15, and a bare
five-digit number is read as a YYDDD ordinal date (so "12345"
governs as 2012-12-10, not as a bad epoch timestamp); a
day-of-year that is not a real day of that year ("26366" in
2026, which has 365 days, or "26000") is left untouched so the
gates quarantine it normally, as is a weekday-prefixed ordinal
date with a bogus label ("Funday, 26074"); two-digit-year
ordinal datetimes ("26-074 10:30:00", "26074T103000",
fractional-second, timezone-suffixed, named RFC 2822 zone,
space-T one-digit-hour, space-T colon-less, and AM/PM forms in both
orders (including hour-only forms such as "26074 10 AM", whose
hour is rewritten to a minutes-bearing time first), attached markers,
weekday-prefixed forms, and trailing-period forms such as "26074."
or "26074 10 AM." (whose single trailing period is dropped first)
included) normalize to their date part
the same way; the quality gates stay strict and see only the
normalized value, and
ISO week dates such as "2026-W11-1" (the ISO 8601 week-date form,
the way scheduling exports write dates) or "2026W111" (the compact
form) or "2026-W11" (the week alone, its Monday) or "2026W11" (the compact
week-only form, the way some scheduling exports write a bare week) — the ISO week
and weekday convert to their calendar date (YYYY-MM-DD) and govern
instead of quarantining as unparseable_date; a short week such as
"2026-W1" or "2026W1" (a one-digit week number, the way some exports
drop the leading zero) governs as the Monday of that week the same way;
a short week with a weekday digit ("2026-W1-1", "26-W1-1") governs as
that weekday, and a short week carrying a time ("2026-W1 10:30:00",
"2026W1T103000", "26-W1 10:30:00") governs as its Monday; a compact
short-week weekday form ("2026W11") is ambiguous with the week-only
reading (week 11) and is read as the week alone, never as week 1 day 1;
a week that does not
exist in that year ("2025-W53-1", a 52-week year) or a weekday
outside 1-7 ("2026-W11-8") is left untouched so the gates
quarantine it normally, as is a weekday-prefixed week date with a
bogus label ("Funday, 2026-W11-1"); week-date datetimes
("2026-W11-1 10:30:00Z", fractional, timezone-suffixed, and named
RFC 2822 zone forms such as "2026-W11-1 10:30:00 GMT") normalize
to their date part the same way, as do
space-separated timezone-suffixed week-date datetimes
("2026-W11-1 10:30:00 +05:00", "2026-W11-1 10:30:00 Z"), and
AM/PM week-date datetimes ("2026-W11-1 10:30:00 AM", with or
without a trailing named zone such as "2026-W11-1 10:30:00 PM
GMT", and with the zone before the marker such as
"2026-W11-1 10:30:00Z AM"); a space-T week-date datetime
("2026-W11-1 T10:30:00", with a space before the T, the way some
exports separate the date and the marker) normalizes the same way,
as do its timezone-suffixed, AM/PM, and colon-less forms
("2026-W11-1 T103000"), in both week-date spellings and for a
week-only date carrying a time ("2026-W11 T10:30:00", its Monday),
in both year lengths; a one-digit-hour week-date datetime
("2026-W11-1 1:30:00", with or without the space before the T)
normalizes the same way; a colon-less basic ISO week-date
datetime ("2026-W11-1T103000", the basic ISO 8601 form on a week
date, the way some API exports write week-date datetimes with no
colons in the time) normalizes the same way — the time part is
dropped and only the date part governs — as does a no-seconds form
("2026-W11-1T1030"), a fractional-second form
("2026-W11-1T103000.123"), a timezone-suffixed form
("2026-W11-1T103000Z", "2026-W11-1T103000+05:30", a colon-less
offset "2026-W11-1T103000+0530", or a named RFC 2822 zone
"2026-W11-1T103000 GMT"), a space-separated form ("2026-W11-1
103000"), an AM/PM form ("2026-W11-1T103000 AM", including
suffix-before-marker "2026-W11-1T103000Z AM" and
marker-before-suffix "2026-W11-1T103000 AM Z"), an attached-marker
form ("2026-W11-1T103000am"), and a weekday-prefixed form
("Sunday, 2026-W11-1T103000"), in both week-date spellings; an
impossible basic ISO week-date datetime ("2025-W53-1T103000"), an
out-of-range time ("2026-W11-1T256000"), a malformed suffix
("2026-W11-1T103000+99:99"), an unknown zone ("2026-W11-1T103000
XYZ"), or a malformed marker ("2026-W11-1T103000 XM") is left
untouched so the gates quarantine it normally; a week-only date carrying a time
("2026-W11 10:30:00" or the colon-less basic form "2026-W11T103000", the way
scheduling and API exports write a week with a timestamp) normalizes the same
way — the time part is dropped and only the Monday of that week governs — as do
a no-seconds form ("2026-W11 10:30"), a fractional-second form
("2026-W11 10:30:00.123"), a timezone-suffixed form ("2026-W11 10:30:00Z",
"2026-W11 10:30:00 +05:30", or a named RFC 2822 zone "2026-W11 10:30:00 GMT"),
an AM/PM form ("2026-W11 10:30:00 AM", including suffix-before-marker
"2026-W11 10:30:00Z AM" and marker-before-suffix "2026-W11 10:30:00 PM GMT"),
an attached-marker form ("2026-W11T103000am"), and a weekday-prefixed form
("Sunday, 2026-W11 10:30:00"), in both week-only spellings; an impossible
week-only datetime ("2025-W53 10:30:00"), an out-of-range time
("2026-W11 25:60:00"), a malformed suffix ("2026-W11 10:30:00+99:99"), an
unknown zone ("2026-W11 10:30:00 XYZ"), or a malformed marker
("2026-W11 10:30:00 XM") is left untouched so the gates quarantine it normally;
two-digit-year ISO week dates such as "26-W11-1" (the hyphenated week-date form),
"26W111" (the compact form), "26-W11" (the week alone, its Monday), or "26W11"
(the compact week-only form, the way legacy exports write week dates with a
two-digit year) normalize the same way — the ISO week and weekday convert to
their calendar date and govern instead of quarantining as unparseable_date — as
does a weekday-prefixed form ("Sunday, 26-W11-1"); the two-digit year follows
Python's %y pivot (00-68 read as 2000-2068, 69-99 as 1969-1999), so "99-W01-1"
governs as 1999-01-04 and "69W111" as 1969-03-10, while a week that does not
exist in that year ("25-W53-1", a 52-week year), a weekday outside 1-7
("26-W11-8"), a week outside 1-53 ("26-W00", "26-W54"), or a
weekday-prefixed week date with a bogus label ("Funday, 26-W11-1") is left
untouched so the gates quarantine it normally; a short week ("26-W1" or
"26W1", a one-digit week number) governs as the Monday of that week the
same way; two-digit-year week-date
datetimes ("26-W11-1 10:30:00", the colon form, or the colon-less basic form
"26W111T103000", the way legacy exports write week-date datetimes with a
two-digit year) normalize the same way — the time part is dropped and only the
date part governs — as do fractional-second, timezone-suffixed, space-separated,
and AM/PM forms, in both week-date spellings, and week-only datetimes
("26-W11 10:30:00", its Monday, the way legacy exports write a week with a
timestamp); an impossible two-digit-year week-date datetime ("25-W53-1
10:00:00"), an out-of-range time ("26-W11-1 25:60:00"), a malformed suffix
("26-W11-1 10:30:00+99:99"), an unknown zone ("26-W11-1 10:30:00 XYZ"), or a
malformed marker ("26-W11-1 10:30:00 XM") is left untouched so the gates
quarantine it normally; trailing-period two-digit-year week
dates and datetimes such as "26-W11-1.", "26W111.",
"26-W11.", "26-W11-1 10:30:00.", or a weekday-prefixed
"Sunday, 26-W11-7." (whose single trailing period is dropped
first, in both spellings, with marker or zone suffixes)
govern the same way; hour-only AM/PM two-digit-year week-date
datetimes such as "26-W11-1 10 AM", "26W111T10 AM", or a
week-only "26-W11 10 AM" (whose hour is rewritten to a
minutes-bearing time first, "10:00 AM", in both spellings, both
marker orders, and with a trailing period) govern the same way;
hour-only AM/PM four-digit-year week-date datetimes such as
"2026-W11-1 10 AM", "2026W111T10 AM", or a week-only
"2026-W11 10 AM" (whose hour is rewritten to a minutes-bearing
time first, "10:00 AM", in both spellings, both marker orders,
and with a trailing period) govern the same way;
the quality gates stay strict and
see only the normalized value, and
lowercase-w week dates such as "2026-w11-1", "2026w111",
"2026-w11", "26-w11-1", or "26w111" (a lowercase "w" designator,
the way some exports write ISO week dates without capitals)
normalize the same way — the designator reads as "W", so the date
governs, while every lowercase-w week date quarantined until now
(verified by probe before the fix), as do lowercase-w week-only
datetimes such as "2026-w11 10:30:00" (its Monday governs); trailing-
period week dates and datetimes such as "2026-W11-1.", "2026W111.",
"2026-W11.", "2026-W11-1 10:30:00.", or a weekday-prefixed "Sunday,
2026-W11-7." (whose single trailing period is dropped first, in both
spellings, with marker or zone suffixes) govern the same way — and
weekday-prefixed month-name dates such as "Sunday, March 15, 2026"
(the weekday label is dropped, only the date part governs), and
weekday-prefixed ISO dates such as "Sunday, 2026-03-15" (the
weekday label is dropped, only the ISO date governs), and
weekday-prefixed slash dates such as "Sunday, 03/15/2026" (the
weekday label is dropped, only the slash date governs), and
weekday-prefixed dot-separated dates such as "Sunday, 2026.03.15"
(the weekday label is dropped, only the dot date governs), and
weekday-prefixed numeric hyphen dates such as "Sunday, 03-15-2026"
(the weekday label is dropped, only the hyphen date governs), and
timezone-suffixed numeric hyphen datetimes such as
"03-15-2026 10:30:00Z" or "15-03-2026T09:00:00-04:00" (the suffix
is dropped, only the date part governs), and
space-separated timezone-suffixed numeric hyphen datetimes such as
"03-15-2026 10:30:00 +05:00" or "03-15-2026 10:30:00 Z" (the suffix
and its separating space are dropped, only the date part governs), and
fractional-second numeric hyphen datetimes such as
"03-15-2026 10:30:00.123Z" (the fractional seconds are dropped
with the time part, only the date part governs), and
AM/PM numeric hyphen datetimes such as "03-15-2026 10:30:00 AM"
(the marker is dropped, only the date part governs), and
hour-only AM/PM numeric hyphen datetimes such as
"03-15-2026 10 AM" (the hour is rewritten to a minutes-bearing
time first, "10:00 AM", so the marker strip and the %H:%M
formats govern it the same way; a suffix before the marker,
"10Z AM", is kept with the hour, while the
marker-before-suffix order, "10 AM Z", reaches the rewrite
already stripped by the marker-suffix step), and
month-name datetimes such as "Mar 15, 2026 10:30:00" (the date part
governs, the time part is dropped), and
lowercase month names such as "mar 15, 2026" or "15 march 2026"
(the way some exports write month names without capitals) normalize
the same way — the date governs, while every lowercase month-name
form quarantined until now (verified by probe before the fix) — and
lowercase-z month-name datetimes such as "mar 15, 2026 10:30:00z"
(a lowercase "z" reads as "Z", the suffix is dropped, only the date
part governs, while every lowercase-z month-name datetime
quarantined until now — verified by probe before the fix) — and
month-name dates without the comma such as "March 15 2026" (the
way some exports write month-first dates with no comma after the
day) normalize the same way — the date governs, and a no-comma
month-name datetime ("March 15 2026 10:30:00", fractional,
timezone-suffixed, AM/PM, and weekday-prefixed forms included)
normalizes to its date part — and
day-of-month-name dates such as "15th of March 2026" (the way
human-written exports spell the day, with or without the ordinal
suffix and with an optional leading "the") normalize the same
way — the date governs, as does a day-of date with a comma after
the month ("15th of March, 2026") and a month-first day-of date
("March 15th of 2026", the way human-written exports spell the
month first), and a day-of month-name datetime
("15th of March 2026 10:30:00", fractional, timezone-suffixed,
AM/PM, and weekday-prefixed forms included, and the same comma
and month-first variants) normalizes to its date part — and
fractional-second month-name datetimes such as
"Mar 15, 2026 10:30:00.123Z" (the fractional seconds are dropped
with the time part, only the date part governs), and
AM/PM month-name datetimes such as "Mar 15, 2026 10:30:00 AM" (the
marker is dropped, only the date part governs), a trailing period
after the marker such as "Mar 15, 2026 10:30 AM." (the way a
datetime copied out of a sentence carries its sentence-final
period — the period is dropped first, before the marker strip,
so the marker strips normally, whether the period trails the
marker or its zone suffix ("10:30 AM Z."); a double period still
quarantines), and hour-only
AM/PM month-name datetimes such as "Mar 15, 2026 10 AM" (the
hour is rewritten to a minutes-bearing time first, "10:00 AM",
so the marker strip and the %H:%M formats govern it the same
way; a suffix before the marker, "10Z AM", is kept with the
hour, while the marker-before-suffix order, "10 AM Z", reaches
the rewrite already stripped by the marker-suffix step), and
AM/PM timezone-suffixed month-name datetimes such as
"Mar 15, 2026 10:30:00 AM Z" (the suffix trailing the marker is
dropped first, then the marker, only the date part governs), and
space-separated timezone-suffixed month-name datetimes such as
"Mar 15, 2026 10:30:00 +05:00" or "Sun, 15 Mar 2026 10:30:00 GMT"
(the suffix and its separating space are dropped, only the date
part governs; named zones are the RFC 2822 list plus UTC), and
colon-less month-name datetimes such as "Mar 15, 2026T103000z" or
"15 Mar 2026 1030" (the way compact-timestamp exports write
month-name datetimes; the %H%M%S / %H%M formats parse the
colon-less time, six-digit and no-seconds, T- and space-separated
alike, across the month-first, day-first, and hyphenated shapes
and both year widths, with the same fractional, timezone-suffix,
AM/PM, weekday, ordinal, and day-of handling — only the date part
governs, while every colon-less month-name datetime quarantined
until now, verified by probe before the fix; a colon-less time
guard drops any candidate whose trailing time is not exactly six
digits with an optional one-to-six-digit fraction or exactly four
digits with no fraction, so a five-digit time ("Mar 15,
2026T10300z") or a fractional no-seconds time ("Mar 15,
2026T1030.123z") quarantines instead of governing on strptime
leniency — and the guard's space-separated arms anchor the time to
the month name, so a malformed space-separated time after a
two-digit-year day-first or no-comma month-first date ("15 Mar 26
10300", "March 15 26 1030.123") quarantines the same way while a
bare two-digit-year date ("March 15 26") still governs) — and
the "Sept" spelling such as "Sept 15, 2026" or "Sept. 15, 2026"
(the way some exports abbreviate September with four letters,
with an optional period) normalizes the same way — the token is
rewritten to "Sep" before parsing, so it governs, while
"September" is untouched and an impossible "Sept" date still
quarantines — and
abbreviated months with a trailing period such as "Mar. 15, 2026"
or "15 Mar. 2026" (the way some exports write the month
abbreviation with a period) have the period dropped before parsing,
so they govern, while an impossible "Feb. 30, 2026" still
quarantines — and full month names with a trailing period such as
"March. 15, 2026" or "15 March. 2026" have the period dropped the
same way, so they govern, while a double period ("March.. 15, 2026")
or a period followed by a letter ("March.ing 15, 2026") still
quarantines — and a trailing period after the year such as
"March 15, 2026." (the way a date copied out of a sentence carries
its sentence-final period, with the same handling after a time)
has the period dropped the same way, so it governs, while a double
period ("March 15, 2026..") or a period followed by anything else
("March 15, 2026.10:30:00", "March 15, 2026. XYZ") still
quarantines — and a missing space after the month period such as
"March.15, 2026" or "15 March.2026" (the way some exports write the
month name or abbreviation with a period and no space before the day
or the year) has a space inserted before parsing, so they govern,
while an impossible "Feb.30, 2026" date or a double period
("March..15, 2026") still quarantines — and a period after the
month in a hyphenated month-first date such as "Mar.15-2026" or
"Mar.15.2026" (the way some exports write the month abbreviation
with a period and no hyphen between the month and the day) has the
space and the hyphen or period between the day and the year replaced
with hyphens before parsing, so they govern, while an impossible
"Feb.30-2026" date or an over-long year ("Mar.15-202610") still
quarantines — and a no-seconds AM/PM time on a hyphenated
month-name date such as "Mar-15-2026 10:30 AM" or "15-Mar-2026
10:30 AM" (the way some exports write hyphenated month-name
datetimes on a 12-hour clock with no seconds) has its marker
dropped and normalizes to its date part, so it governs, with the
same timezone-suffix, two-digit-year, T-separated, and
weekday-prefixed handling as the seconds form, while an impossible
"Feb-30-2026 10:30 AM" date or a malformed marker still
quarantines — and a T-separated no-seconds AM/PM time on a comma
or space month-name date such as "Mar 15, 2026T10:30 AM" or
"15 Mar 2026T10:30 AM" (the way some exports write comma
month-name datetimes with a T separator and a 12-hour clock with
no seconds) has its marker dropped and normalizes to its date
part, so it governs, with the same two-digit-year,
timezone-suffix, and weekday-prefixed handling as the
space-separated form, while an impossible "Feb 30, 2026T10:30 AM"
date or a malformed marker still quarantines — and a space before
the T separator on a comma or space month-name datetime such as
"Mar 15, 2026 T10:30 AM" or "15 Mar 2026 T10:30 AM" (the way
some exports write comma month-name datetimes with a spaced T
separator and a 12-hour clock with no seconds) has its marker
dropped and normalizes to its date part, so it governs, with the
same two-digit-year, timezone-suffix, and weekday-prefixed
handling as the attached-T form, while an impossible
"Feb 30, 2026 T10:30 AM" date or a malformed marker still
quarantines — and a space before the T separator on a comma or
space month-name datetime carrying seconds such as
"Mar 15, 2026 T10:30:00" or "15 Mar 2026 T10:30:00 AM" (the way
some exports write comma month-name datetimes with a spaced T
separator and seconds) normalizes to its date part, so it governs,
with the same two-digit-year, timezone-suffix, and
weekday-prefixed handling as the attached-T form, while an
impossible "Feb 30, 2026 T10:30:00" date or a malformed marker
still quarantines — and a space before the T separator on a comma
or space month-name datetime carrying fractional seconds such as
"Mar 15, 2026 T10:30:00.123" or "15 Mar 2026 T10:30:00.123 AM"
(the way some exports write comma month-name datetimes with a
spaced T separator and fractional seconds) normalizes to its date
part, so it governs, with the same two-digit-year, timezone-suffix,
and weekday-prefixed handling as the attached-T form, while an
impossible "Feb 30, 2026 T10:30:00.123" date or a malformed marker
still quarantines — and a space before the T separator on a
hyphenated month-name datetime such as "Mar-15-2026 T10:30:00",
"15-Mar-2026 T10:30:00.123", or "Mar-15-2026 T10:30 AM" (the way
some exports write hyphenated month-name datetimes with a spaced T
separator) normalizes to its date part, so it governs, with the
same two-digit-year, timezone-suffix, and weekday-prefixed handling
as the attached-T form, while an impossible "Feb-30-2026 T10:30:00"
date or a malformed marker still quarantines — and the same spaced-T
hyphenated form carrying a colon-less time such as "Mar-15-2026
T103000" or "15-Mar-2026 T103000.123" (the way compact-timestamp
exports write hyphenated month-name datetimes) normalizes to its
date part the same way, with the same no-seconds, AM/PM,
timezone-suffix, and weekday-prefixed handling, while an impossible
date or a five-digit time still quarantines — and the same spaced-T
comma or space month-name form carrying a colon-less time such as
"Mar 15, 2026 T103000" or "15 Mar 2026 T103000.123" (the way
compact-timestamp exports write comma month-name datetimes)
normalizes to its date part the same way, with the same no-seconds,
AM/PM, timezone-suffix, and weekday-prefixed handling, while an
impossible date or a five-digit time still quarantines — and
two-digit-year month-name dates such as "Mar 15, 26" (a legacy export
convention; the two-digit year follows Python's %y pivot, 00-68 read as
2000-2068 and 69-99 as 1969-1999, with the same forms as the
four-digit-year month-name dates) — skips blank
rows outright, and still
fails closed on a header missing a required column. write_governed_csv
writes only governed records, under the fixed de-identified columns:
it never writes a raw member ID, patient name, or any other direct
identifier, even if one slipped into a governed record dict.
write_quarantine_csv writes quarantined (record, reason) pairs the
same way: the raw record is replaced by its member hash plus the
quarantine reason, so quarantine reports never leak identifiers;
its safe_harbor export mode carries the optional fields generalized
per-field (blank when ungeneralizable, never raw), matching the
governed safe_harbor shape.
write_audit_csv exports an AuditLog's trail to CSV for reviewers
who work in spreadsheets: one row per entry, under the fixed audit
columns, carrying only the hashed member reference the trail
already stores — never a raw identifier.
write_summary_json writes a run summary (the plain dict from
summarize_run, which contains counts and tallies and no record
data) to JSON so a run's outcome can be filed or reported without
any patient data attached.
A normalized date in a year below 1000 — "01120315", "03/15/0112",
"0112-03-15 10:30:00" — governs as a four-digit year ("0112-03-15"):
strftime does not zero-pad such years, so the short year is padded
back to four digits on read, once, for every date form; an
impossible date in such a year still quarantines.
"""

import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from .deidentification import (date_to_year, find_identifier_values,
                               generalize_age, generalize_zip,
                               hash_member_id, safe_diagnosis_code)

GOVERNED_COLUMNS = ("member_hash", "service_date",
                    "claim_amount", "diagnosis_code")
# Governed columns when the pipeline ran with
# governed_date_mode="year_only": service_year replaces service_date.
GOVERNED_YEAR_ONLY_COLUMNS = ("member_hash", "service_year",
                              "claim_amount", "diagnosis_code")
# Columns a claims CSV must carry for the quality gates to mean
# anything: without one of these, every row would quarantine as
# missing_required_field and the real problem — a malformed file —
# would hide inside the quarantine tally. diagnosis_code is
# deliberately NOT required (it defaults to "" for governed rows).
REQUIRED_COLUMNS = ("member_id", "service_date", "claim_amount")
QUARANTINE_COLUMNS = ("member_hash", "service_date",
                      "claim_amount", "diagnosis_code", "reason")
# Quarantine columns for a year-only export (date_mode="year_only"):
# service_year replaces service_date, for sharing outside the
# pipeline boundary.
QUARANTINE_YEAR_ONLY_COLUMNS = ("member_hash", "service_year",
                                "claim_amount", "diagnosis_code",
                                "reason")
AUDIT_COLUMNS = ("timestamp", "action", "member_hash", "reason")
# Extra governed columns a safe_harbor export may carry (already
# generalized: ZIP-3, "90+", year-only dates), in write order. Any
# other key on a governed record is still dropped by the writer.
GOVERNED_SAFE_HARBOR_EXTRA_COLUMNS = (
    "state", "zip_code", "postal_code", "zip", "age",
    "admission_year", "discharge_year", "birth_year")
# Same generalized extras, for a safe_harbor quarantine export
# (export_mode="safe_harbor"): the optional fields are generalized
# per-field on write, so a quarantined record can be shared with
# the same shape as a governed safe_harbor record.
QUARANTINE_SAFE_HARBOR_EXTRA_COLUMNS = GOVERNED_SAFE_HARBOR_EXTRA_COLUMNS


def read_claims_csv(path):
    """Read a claims CSV into a list of row dicts (string values).

    Fail closed on a malformed file: if the header (or an empty
    file, which has no header) is missing any REQUIRED_COLUMNS,
    raise ValueError naming the missing columns instead of
    returning rows that would all quarantine as missing fields.
    The CLI turns this into exit code 2 with no outputs written.
    Real exports are tolerated on the way in: a UTF-8 byte-order
    mark (the kind spreadsheet exports prepend) is stripped by the
    utf-8-sig encoding, and surrounding whitespace on headers and
    values is stripped, so " member_id " and " 2026-03-15 " mean
    the same as their clean forms instead of failing a gate.
    Headers are also matched case-insensitively: "Member_ID",
    "SERVICE_DATE", and "Claim_Amount" are read as member_id,
    service_date, and claim_amount, so an export's capitalisation
    no longer fails the file closed as missing columns; a header
    still missing a required column (in any case) raises
    ValueError naming that column.
    Blank rows — a commas-only line (",,") or a whitespace-only
    line, the kind trailing spreadsheet exports leave behind —
    are skipped outright: they carry no record, so counting one
    as a missing_required_field quarantine would inflate the
    quarantine tally with a non-record. A row with some fields
    filled and others empty is NOT blank and still quarantines
    normally. Currency formatting on claim_amount — a leading "$"
    and thousands commas, as in "$1,200.50" — is stripped on read,
    so a formatted amount governs instead of quarantining as
    invalid_amount; a value that is still not a number after
    stripping (e.g. "$abc") quarantines normally. A service_date
    in US slash form (MM/DD/YYYY, the convention in US healthcare
    exports) is normalized to ISO form (YYYY-MM-DD) on read, so
    "03/15/2026" governs instead of quarantining as
    unparseable_date; a slash date that is not a real calendar
    date (e.g. "02/30/2026") is left untouched so the gates
    quarantine it normally. The year-first slash form (YYYY/MM/DD,
    A slash date carrying a month name ("15/Mar/2026")
    is not claimed by this form — it falls through to
    the month-name forms below, which govern it.
    another export convention) normalizes the same way, so
    "2026/03/15" also governs; an impossible year-first date
    (e.g. "2026/02/30") is left untouched for the gates.
    A service_date in two-digit-year slash form (MM/DD/YY, the
    way legacy exports write dates) normalizes the same way, so
    "03/15/26" governs as 2026-03-15; the two-digit year follows
    Python's strptime %y pivot (00-68 read as 2000-2068, 69-99
    as 1969-1999), so "03/15/99" governs as 1999-03-15. The
    same US-first order holds ("03/04/26" reads as 2026-03-04,
    while an unambiguous day-first "15/03/26" governs as
    2026-03-15); a leading component above 12 with a two-digit
    year therefore reads day-first ("26/03/15" governs as
    2015-03-26), and there is no separate year-first two-digit
    form. Two-digit-year slash datetimes ("03/15/26 10:30:00",
    fractional and timezone-suffixed forms included) normalize
    to their date part the same way; an impossible two-digit
    date ("02/30/26") or a malformed suffix is left untouched
    so the gates quarantine it normally.
    The day-first slash form (DD/MM/YYYY, the convention in
    non-US healthcare exports) normalizes the same way, but
    only when it is unambiguous: the US form is tried first, so
    "15/03/2026" governs as 2026-03-15 while "03/04/2026" still
    reads as the US form (2026-03-04); a day-first date that is
    not a real calendar date (e.g. "32/03/2026" or "15/13/2026")
    is left untouched so the gates quarantine it normally.
    A service_date in slash form carrying a time stamp
    ("03/15/2026 10:30:00" or "03/15/2026T09:00:00", the way
    spreadsheet exports write slash datetimes) normalizes to
    its date part the same way, with the same US-first order;
    a fractional-second slash datetime ("03/15/2026
    10:30:00.123Z", "15/03/2026T09:00:00.5-04:00", or a
    weekday-prefixed "Sunday, 03/16/2026
    10:30:00.123456+05:30", the way high-resolution API and
    EHR exports write slash datetimes) normalizes the same
    way — the fractional seconds are dropped with the time
    part — as does a plain fractional-second slash datetime
    without a suffix ("03/18/2026 10:30:00.999"); an
    impossible slash datetime (e.g. "02/30/2026 10:00:00")
    or a garbage time part is left untouched so the gates
    quarantine it normally, as is a fractional slash datetime
    with a malformed suffix ("03/15/2026
    10:30:00.123+99:99"). A slash datetime carrying a named
    RFC 2822 zone ("03/15/2026 10:30:00 GMT",
    "03/15/2026T09:00:00 EST", or a weekday-prefixed "Sunday,
    03/15/2026 10:30:00 GMT", the way email headers write zoned
    slash timestamps) has the zone stripped on read and
    normalizes to its date part the same way, so it governs; the
    same holds for a named zone trailing the AM/PM marker
    ("03/15/2026 10:30:00 AM GMT") and for the
    suffix-before-marker order ("03/15/2026 10:30:00 GMT AM").
    Only the RFC 2822 obsolete-zone list plus UTC is accepted
    (UT, GMT, UTC, EST, EDT, CST, CDT, MST, MDT, PST, PDT), so
    an unknown zone (e.g. "03/15/2026 10:30:00 XYZ") is left in
    place and the gates quarantine it normally, as does an
    impossible date carrying a valid zone (e.g. "02/30/2026
    10:00:00 GMT"). A lowercase "z" reads as "Z" here, so
    "03/15/2026 10:30:00z", "03/15/2026t10:30:00z", and a
    weekday-prefixed "Sunday, 03/15/2026 10:30:00z" strip the
    same way and govern, while every lowercase-z slash form
    quarantined until now (verified by probe before the fix).
    A colon-less slash datetime ("03/15/2026T103000z",
    "15/03/2026T103000z", or the two-digit-year "03/15/26T103000z",
    the way compact-timestamp exports write slash datetimes
    without colons in the time) normalizes to its date part the
    same way: the %H%M%S formats parse the colon-less time, with
    fractional-second, timezone-suffixed, named-zone, AM/PM, and
    weekday-prefixed forms included, as does a no-seconds form
    ("03/15/2026T1030z", the %H%M formats parse it) and a
    space-separated form ("03/15/2026 103000z",
    "03/15/2026 1030z", the way exports write slash datetimes
    with a space before a colon-less time). Until now the slash
    datetime formats had no colon-less alternative, so every such
    form quarantined (verified by probe before the fix: 0 of 42
    forms governed). An impossible colon-less slash datetime
    ("02/30/2026T103000z"), a doubled suffix
    ("03/15/2026T103000zz"), a malformed suffix
    ("03/15/2026T103000+99:99"), a bogus weekday label ("Funday,
    03/15/2026T103000z"), a malformed marker
    ("03/15/2026T103000 XM"), an unknown zone
    ("03/15/2026T103000 XYZ"), or a time with too many digits
    ("03/15/2026T1030000z") is left
    untouched so the gates quarantine it normally. An
    out-of-range colon-less time ("03/15/2026T256000z",
    "03/15/2026T106000z", "03/15/2026T103060z"), a time with
    too many digits ("03/15/2026T1030000z"), or a fractional
    second longer than six digits
    ("03/15/2026T103000.1234567z") is left untouched so the
    gates quarantine it normally. A short colon-less time
    ("03/15/2026T10300z", "03/15/2026T103z") still governs —
    strptime reads one- or two-digit time components, the same
    leniency the colon forms already carry ("03/15/2026 1:30:00"
    governs), and only the date part governs, so the date is
    still correct — as does a fractional no-seconds form
    ("03/15/2026T1030.123z"), which the %H%M%S.%f format reads
    with the digits re-split; unlike the hyphen family, where
    the strict guard quarantines it by design. A space-T
    colon-less slash datetime ("03/15/2026 T103000",
    "15/03/2026 T103000.123", "2026/03/15 T1030", or the
    two-digit-year "03/15/26 T103000", the way exports write slash
    datetimes with a space before the T separator and no colons in
    the time) normalizes to its date part the same way: the
    " T%H%M%S" / " T%H%M" / " T%H%M%S.%f" formats parse the
    space-T colon-less time, six-digit and no-seconds, with
    fractional-second, timezone-suffixed, AM/PM, and
    weekday-prefixed forms included. Until now the slash datetime
    formats had no space-T colon-less alternative, so every such
    form quarantined. An impossible space-T colon-less slash
    datetime ("02/30/2026 T103000"), an out-of-range space-T
    colon-less time ("03/15/2026 T253000"), a wrong-length time
    ("03/15/2026 T10300"), a fractional second longer than six
    digits ("03/15/2026 T103000.1234567"), a bogus weekday label
    ("Funday, 03/15/2026 T103000"), or an unknown zone
    ("03/15/2026 T103000 XYZ") is left untouched so the gates
    quarantine it normally. A space-T colon-time slash datetime
    ("03/15/2026 T10:30:00", "15/03/2026 T10:30:00.123",
    "2026/03/15 T10:30", or the two-digit-year "03/15/26
    T10:30:00", the way exports write slash datetimes with a
    space before the T separator and colons in the time)
    normalizes to its date part the same way: the
    " T%H:%M:%S" / " T%H:%M" / " T%H:%M:%S.%f" formats
    parse the space-T colon time, seconds and no-seconds, with
    fractional-second, timezone-suffixed, AM/PM, and
    weekday-prefixed forms included. Until now the slash
    datetime formats had no space-T colon-time alternative, so
    every such form quarantined (verified by probe before the
    fix: 0 of 39 forms governed). An impossible space-T
    colon-time slash datetime ("02/30/2026 T10:30:00"), an
    out-of-range space-T colon time ("03/15/2026 T25:30:00"),
    a malformed time ("03/15/2026 T10:30:00:00"), a
    fractional second longer than six digits ("03/15/2026
    T10:30:00.1234567"), a bogus weekday label ("Funday,
    03/15/2026 T10:30:00"), or an unknown zone ("03/15/2026
    T10:30:00 XYZ") is left untouched so the gates quarantine
    it normally.
    A service_date carrying a time stamp
    (a space- or "T"-separated datetime such as "2026-03-15
    10:30:00" or "2026-03-15T09:00:00", the way spreadsheet
    exports write datetimes) is normalized to its date part
    (YYYY-MM-DD) on read, so it governs instead of quarantining
    as unparseable_date; a lowercase separator and designator
    ("2026-03-15t10:30:00", "2026-03-15t10:30:00z", or
    "2026-03-15T09:00:00z", the way some exports write ISO 8601
    in lowercase) normalize the same way — the separator and the
    designator are case-insensitive, so only the date part
    governs, while every lowercase form quarantined until now
    (verified by probe before the fix); a datetime that is not a
    real calendar date or has a garbage time part (e.g.
    "2026-02-30 10:00:00") is left untouched so the gates
    quarantine it normally. The quality
    gates themselves stay strict: they see only the normalized
    value, never the raw formatting. A space-T colon-less ISO
    datetime ("2026-03-15 T103000", "2026-03-15 T103000.123",
    or the no-seconds "2026-03-15 T1030", the way exports write
    ISO datetimes with a space before the T separator and no
    colons in the time) normalizes to its date part the same way:
    the " T%H%M%S" / " T%H%M" / " T%H%M%S.%f" formats parse the
    space-T colon-less time, six-digit and no-seconds, with
    fractional-second, timezone-suffixed, AM/PM, and
    weekday-prefixed forms included. Until now the ISO datetime
    formats had no space-T colon-less alternative, so every such
    form quarantined (verified by probe before the fix: 0 of 6
    forms governed). An impossible space-T colon-less ISO
    datetime ("2026-02-30 T103000"), an out-of-range space-T
    colon-less time ("2026-03-15 T253000"), a wrong-length time
    ("2026-03-15 T10300"), or a fractional second longer than
    six digits ("2026-03-15 T103000.1234567") is left untouched
    so the gates quarantine it normally. A space-T colon-time
    ISO datetime ("2026-03-15 T10:30:00", "2026-03-15
    T10:30:00.123", or the no-seconds "2026-03-15 T10:30",
    the way exports write ISO datetimes with a space before the
    T separator and colons in the time) normalizes to its date
    part the same way: the " T%H:%M:%S" / " T%H:%M" /
    " T%H:%M:%S.%f" formats parse the space-T colon time,
    seconds and no-seconds, with fractional-second,
    timezone-suffixed, AM/PM, and weekday-prefixed forms
    included. Until now the ISO datetime formats had no
    space-T colon-time alternative, so every such form
    quarantined. An impossible space-T colon-time ISO datetime
    ("2026-02-30 T10:30:00"), an out-of-range space-T colon
    time ("2026-03-15 T25:30:00"), a wrong-length time
    ("2026-03-15 T10:30:00:00"), or a fractional second
    longer than six digits ("2026-03-15 T10:30:00.1234567")
    is left untouched so the gates quarantine it normally.
    An AM/PM ISO datetime ("2026-03-15 10:30:00 AM" or
    "2026-03-15T09:00:00 PM", the way exports write ISO
    datetimes on a 12-hour clock) has its marker dropped on read
    and normalizes to its date part (YYYY-MM-DD) the same way,
    with the same marker handling for weekday-prefixed
    ("Sunday, 2026-03-16 09:00:00 pm") and attached-marker
    ("2026-03-15 2:30pm") forms, since the marker is stripped
    before the ISO datetime formats run; a timezone suffix
    trailing the marker ("2026-03-15 10:30:00 AM Z" or
    "2026-03-15T09:00:00 PM -04:00", or a named RFC 2822 zone
    such as "2026-03-15 10:30:00 AM GMT") is dropped first so the
    marker strips normally, as is a named zone in the
    suffix-before-marker order ("2026-03-15 10:30:00 GMT AM");
    while an impossible
    AM/PM ISO datetime ("2026-02-30 10:00:00 AM") or a
    malformed marker ("2026-03-15 10:30:00 XM") is left
    untouched so the gates quarantine it normally; the quality
    gates stay strict and see only the normalized value.
    An hour-only AM/PM ISO datetime ("2026-03-15 10 AM" or
    "2026-03-15T10 AM", the way human-written exports write
    an ISO datetime with only the hour on a 12-hour clock)
    has its hour rewritten to a minutes-bearing time
    ("10:00 AM") before the marker strips, so it governs the
    same way, with the same timezone-suffix, space-T, and
    weekday-prefixed handling; while an impossible hour-only
    AM/PM ISO datetime ("2026-03-15 25 AM") or a malformed
    marker ("2026-03-15 10 XM") is left untouched so the
    gates quarantine it normally. A numeric offset before the
    marker ("2026-03-15 10:30:00 +05:30 AM") strips the same
    way, and its separating space goes with it — the offset
    alone left a trailing space that strptime rejects, so the
    space-separated numeric-offset form quarantined until now
    while the named-zone order governed (verified by probe
    before the fix).
    A datetime-stamped date carrying a timezone suffix — a trailing
    "Z" (UTC), a numeric offset such as "+05:30" or "-0500", or a
    named RFC 2822 zone such as "GMT" or "EST" (the way email headers
    write zoned ISO timestamps), the way API and EHR exports write
    timestamps — has that suffix stripped before the datetime is
    parsed, so "2026-03-15T09:00:00Z", "2026-03-15 10:30:00+05:30",
    and "2026-03-15 10:30:00 GMT" also govern as their date part;
    a lowercase "z" reads as "Z", so "2026-03-15 10:30:00z"
    governs too; the offset itself is not converted (the gate needs the service
    date as written, not a shifted one). Only the RFC 2822
    obsolete-zone list plus UTC is accepted (UT, GMT, UTC, EST,
    EDT, CST, CDT, MST, MDT, PST, PDT), so an unknown zone
    (e.g. "2026-03-15 10:30:00 XYZ") is left in place and the gates
    quarantine it normally. A suffix that is not a well-formed UTC
    designator or offset (e.g. "+99:99") is not stripped, so the
    value stays unparseable and the gates quarantine it normally,
    as does an impossible date carrying a valid suffix (e.g.
    "2026-02-30T09:00:00Z" or "2026-02-30 10:00:00 GMT").
    A service_date in space-separated ISO form ("2026 03 15",
    the way some exports write a year-first date with spaces
    instead of hyphens) normalizes to ISO form (YYYY-MM-DD) on
    read, so it governs instead of quarantining as
    unparseable_date, as does a space-separated ISO datetime
    ("2026 03 15 10:30:00", the space-, T-, or lowercase-t-separated
    form, or a no-seconds form "2026 03 15 10:30", fractional,
    timezone-suffixed, named-zone, AM/PM, and weekday-prefixed
    forms included, which normalize to their date part); an
    impossible space-separated ISO date (e.g. "2026 02 30") is
    left untouched so the gates quarantine it normally.
    A service_date in two-digit-year or non-year-first
    space-separated form ("03 15 26", "15 03 26", "03 15 2026",
    or "15 03 2026", the way legacy exports write dates)
    normalizes the same way, so it governs; the US form is
    tried first, so only an unambiguous day-first date reads
    day-first ("26 03 15" governs as 2015-03-26, "15 03 26"
    as 2026-03-15) and there is no separate year-first
    two-digit form — the same convention as the two-digit-year
    dot and underscore forms. The two-digit year follows
    Python's strptime %y pivot (00-68 read as 2000-2068, 69-99
    as 1969-1999), so "03 15 99" governs as 1999-03-15.
    Two-digit-year and non-year-first space-separated datetimes
    ("03 15 26 10:30:00", fractional and timezone-suffixed
    forms included) normalize to their date part the same way;
    an impossible two-digit date ("02 30 26") or a malformed
    suffix is left untouched so the gates quarantine it
    normally.
    A service_date carrying tab separators — the kind a
    spreadsheet copy-paste leaves inside a CSV field, as in
    "2026\t03\t15", "03\t15\t2026", "2026\tMar\t15", or a
    tab-joined ISO datetime "2026-03-15\t10:30:00" — is read
    with each tab as a space, so it normalizes exactly like
    its space-separated equivalent and governs instead of
    quarantining as unparseable_date (verified by probe
    before the fix: the tab forms quarantined while every
    space equivalent governed). If the space form does not
    normalize to a real ISO calendar date — an impossible
    "2026\t02\t30", an out-of-range time, a bogus month —
    the original tabbed value is restored untouched, so the
    gates quarantine it normally and the quarantine export
    still shows the value as it arrived.
    A service_date in dot-separated form (YYYY.MM.DD, another
    export convention) normalizes to ISO form (YYYY-MM-DD) on
    read, so "2026.03.15" governs instead of quarantining as
    unparseable_date; an impossible dot-separated date (e.g.
    "2026.02.30") is left untouched so the gates quarantine it
    normally. A service_date in two-digit-year dot-separated
    form ("03.15.26" or "15.03.26", the way legacy exports
    write dates) normalizes the same way, so it governs; the
    two-digit year follows Python's strptime %y pivot (00-68
    read as 2000-2068, 69-99 as 1969-1999), so "03.15.99"
    governs as 1999-03-15. The same US-first order holds
    ("03.04.26" reads as 2026-03-04, while an unambiguous
    day-first "15.03.26" governs as 2026-03-15); a leading
    component above 12 with a two-digit year therefore reads
    day-first ("26.03.15" governs as 2015-03-26), and there
    is no separate year-first two-digit form. Two-digit-year
    dot datetimes ("03.15.26 10:30:00", fractional and
    timezone-suffixed forms included) normalize to their date
    part the same way; an impossible two-digit date
    ("02.30.26") or a malformed suffix is left untouched so
    the gates quarantine it normally. A service_date in
    four-digit-year non-year-first dot-separated form
    ("03.15.2026" or "15.03.2026", the way some exports write
    dot dates with the year last) normalizes the same way, so
    it governs; the same US-first order holds ("03.04.2026"
    reads as 2026-03-04, while an unambiguous day-first
    "15.03.2026" governs as 2026-03-15), and a leading
    component above 12 reads day-first ("26.03.2015" governs
    as 2015-03-26). Four-digit-year non-year-first dot
    datetimes ("03.15.2026 10:30:00", fractional and
    timezone-suffixed forms included) normalize to their date
    part the same way; an impossible date ("02.30.2026") or a
    malformed suffix is left untouched so the gates quarantine
    it normally. A dot-separated datetime ("2026.03.15 10:30:00"
    or "2026.03.15T09:00:00", the way some exports write dot
    dates with a time stamp) normalizes to its date part the
    same way, so it governs; an impossible dot datetime (e.g.
    "2026.02.30 10:00:00") or a garbage time part is left
    untouched so the gates quarantine it normally. An AM/PM dot
    datetime ("2026.03.15 10:30:00 AM" or a weekday-prefixed
    "Sunday, 2026.03.16 09:00:00 pm", the way exports write dot
    datetimes on a 12-hour clock) has its marker dropped on read
    and normalizes the same way; an impossible AM/PM dot datetime
    or a malformed marker is left untouched so the gates
    quarantine it normally. A named RFC 2822 zone on a dot
    datetime ("2026.03.15 10:30:00 GMT",
    "2026.03.15T09:00:00 EST", or a weekday-prefixed "Sunday,
    2026.03.15 10:30:00 GMT", the way email headers write zoned
    dot timestamps) has the zone stripped on read and normalizes
    to its date part the same way, so it governs; the same holds
    for a named zone trailing the AM/PM marker ("2026.03.15
    10:30:00 AM GMT") and for the suffix-before-marker order
    ("2026.03.15 10:30:00 GMT AM"). Only the RFC 2822
    obsolete-zone list plus UTC is accepted (UT, GMT, UTC, EST,
    EDT, CST, CDT, MST, MDT, PST, PDT), so an unknown zone
    (e.g. "2026.03.15 10:30:00 XYZ") is left in place and the
    gates quarantine it normally, as does an impossible date
    carrying a valid zone (e.g. "2026.02.30 10:00:00 GMT"). A
    lowercase "z" reads as "Z" here, so "2026.03.15 10:30:00z"
    strips the same way and governs, while every lowercase-z dot
    form quarantined until now (verified by probe before the
    fix). A colon-less dot datetime ("2026.03.15T103000z",
    "03.15.2026T103000z", or the two-digit-year
    "03.15.26T103000z", the way compact-timestamp exports write
    dot datetimes without colons in the time) normalizes to its
    date part the same way: the %H%M%S formats parse the
    colon-less time, with fractional-second,
    timezone-suffixed, named-zone, AM/PM, and weekday-prefixed
    forms included, as does a no-seconds form
    ("2026.03.15T1030z", the %H%M formats parse it) and a
    space-separated form ("2026.03.15 103000z",
    "2026.03.15 1030z", the way exports write dot datetimes
    with a space before a colon-less time). Until now the dot
    datetime formats had no colon-less alternative, so every
    such form quarantined (verified by probe before the fix: 0
    of 5 forms governed). An impossible colon-less dot datetime
    ("2026.02.30T103000z"), a doubled suffix
    ("2026.03.15T103000zz"), a malformed suffix
    ("2026.03.15T103000+99:99"), a bogus weekday label
    ("Funday, 2026.03.15T103000z"), a malformed marker
    ("2026.03.15T103000 XM"), an unknown zone
    ("2026.03.15T103000 XYZ"), or a time with too many digits
    ("2026.03.15T1030000z") is left untouched so the gates
    quarantine it normally. An out-of-range colon-less time
    ("2026.03.15T256000z", "2026.03.15T106000z",
    "2026.03.15T103060z") or a fractional second longer than
    six digits ("2026.03.15T103000.1234567z") is left untouched
    so the gates quarantine it normally. A short colon-less
    time ("2026.03.15T10300z", "2026.03.15T103z") still
    governs — strptime reads one- or two-digit time
    components, the same leniency the colon forms already
    carry ("2026.03.15 1:30:00" governs), and only the date
    part governs, so the date is still correct — as does a
    fractional no-seconds form ("2026.03.15T1030.123z"), which
    the %H%M%S.%f format reads with the digits re-split;
    unlike the hyphen family, where the strict guard
    quarantines it by design. A space-T colon-less dot datetime
    ("2026.03.15 T103000", "03.15.2026 T103000.123",
    "03.15.26 T1030", or the day-first "15.03.2026 T103000", the
    way exports write dot datetimes with a space before the T
    separator and no colons in the time) normalizes to its date
    part the same way: the " T%H%M%S" / " T%H%M" /
    " T%H%M%S.%f" formats parse the space-T colon-less time,
    six-digit and no-seconds, with fractional-second,
    timezone-suffixed, AM/PM, and weekday-prefixed forms
    included. Until now the dot datetime formats had no space-T
    colon-less alternative, so every such form quarantined. An
    impossible space-T colon-less dot datetime ("2026.02.30
    T103000"), an out-of-range space-T colon-less time
    ("03.15.2026 T106000"), a wrong-length time ("2026.03.15
    T10300"), a fractional second longer than six digits
    ("2026.03.15 T103000.1234567"), a bogus weekday label
    ("Funday, 2026.03.15 T103000"), or an unknown zone
    ("2026.03.15 T103000 XYZ") is left untouched so the gates
    quarantine it normally. A space-T colon-time dot datetime
    ("2026.03.15 T10:30:00", "03.15.2026 T10:30:00.123",
    "03.15.26 T10:30", or the day-first "15.03.2026
    T10:30:00", the way exports write dot datetimes with a
    space before the T separator and colons in the time)
    normalizes to its date part the same way: the
    " T%H:%M:%S" / " T%H:%M" / " T%H:%M:%S.%f" formats
    parse the space-T colon time, seconds and no-seconds, with
    fractional-second, timezone-suffixed, AM/PM, and
    weekday-prefixed forms included. Until now the dot datetime
    formats had no space-T colon-time alternative, so every
    such form quarantined. An impossible space-T colon-time dot
    datetime ("2026.02.30 T10:30:00"), an out-of-range
    space-T colon time ("03.15.2026 T10:60:00"), a malformed
    time ("2026.03.15 T10:30:00:00"), a fractional second
    longer than six digits ("2026.03.15 T10:30:00.1234567"),
    a bogus weekday label ("Funday, 2026.03.15 T10:30:00"),
    or an unknown zone ("2026.03.15 T10:30:00 XYZ") is left
    untouched so the gates quarantine it normally.
    A service_date in weekday-prefixed dot-separated
    form ("Sunday, 2026.03.15" or "Mon, 2026.03.16", the way
    email-style timestamps write dates) has its weekday label
    stripped on read and then normalizes the same way, so it
    governs; the weekday itself is not validated against the
    calendar date, while an impossible weekday-prefixed dot
    date ("Monday, 2026.02.30") or a bogus weekday label
    ("Funday, 2026.03.15") is left untouched so the gates
    quarantine it normally. A service_date written with a month name ("Mar 15,
    2026" or "15 Mar 2026", abbreviated or full month name, the
    way human-readable exports write dates) normalizes the same
    way, so it governs; a month name in lowercase ("mar 15, 2026"
    or "15 march 2026", the way some exports write month names
    without capitals) reads the same way — the dispatch guard
    matches month names without regard to case, and strptime
    already does — so it governs, while every lowercase month-name
    form quarantined until now (verified by probe before the
    fix); a month-name date without the comma
    ("March 15 2026" or "Mar 15 2026", the way some exports write
    month-first dates with no comma after the day) normalizes the
    same way too, so it governs, as does a no-comma month-name
    datetime ("March 15 2026 10:30:00", fractional,
    timezone-suffixed, AM/PM, and weekday-prefixed forms
    included, which normalize to their date part); a
    day-of-month-name date ("15th of March 2026" or "15 of
    Mar 2026", the way human-written exports spell the day,
    with or without the ordinal suffix and with an optional
    leading "the") normalizes the same way too, so it
    governs, as does a day-of date with a comma after the
    month ("15th of March, 2026") and a month-first day-of
    date ("March 15th of 2026"), and as does a day-of
    month-name datetime ("15th of March 2026 10:30:00",
    fractional, timezone-suffixed, AM/PM, and weekday-prefixed
    forms included, and the same comma and month-first
    variants, which normalize to their date part); an impossible
    month-name date (e.g.
    "Feb 30, 2026") or an unknown month name is left untouched
    so the gates quarantine it normally. A service_date in
    compact form (YYYYMMDD, the basic ISO 8601 form, another
    export convention) normalizes the same way, so "20260315"
    governs; a weekday-prefixed compact date ("Sunday,
    20260315" or "Mon, 20260316", the way email-style
    timestamps write dates) has its weekday label stripped
    on read and then normalizes the same way, so it governs;
    the weekday itself is not validated against the calendar
    date, while an impossible weekday-prefixed compact date
    ("Monday, 20260230") or a bogus weekday label ("Funday,
    20260315") is left untouched so the gates quarantine it
    normally; an impossible compact date (e.g. "20260230")
    is left untouched so the gates quarantine it normally.
    A timezone-suffixed compact datetime ("20260315
    10:30:00Z", "20260315T09:00:00-04:00", or a
    weekday-prefixed "Sunday, 20260316 10:30:00+05:30", the
    way API and EHR exports write compact datetimes with a
    zone) has its suffix stripped on read and normalizes to
    its date part the same way, so it governs; an impossible
    timezone-suffixed compact datetime ("20260230
    10:00:00Z") or a malformed suffix ("20260315
    10:30:00+99:99") is left untouched so the gates
    quarantine it normally. A fractional-second compact
    datetime ("20260315 10:30:00.123Z", the way
    high-resolution exports write compact datetimes)
    normalizes the same way — the fractional seconds are
    dropped with the time part — as does a plain
    fractional-second compact datetime without a suffix
    ("20260315 10:30:00.999"); an impossible fractional
    compact datetime or a malformed suffix is left
    untouched so the gates quarantine it normally. A plain
    compact datetime ("20260315 10:30:00",
    "20260315T09:00:00", or a weekday-prefixed "Sunday,
    20260316 10:30:00", the way exports write compact
    datetimes with no zone or marker) normalizes the same
    way — the time part is dropped and only the date part
    governs — as does a no-seconds form ("20260315 10:30");
    every suffixed and marked variant governed until now
    while the plain form quarantined (verified by probe
    before the fix). A colon-less basic ISO time
    ("20260315T103000", the basic ISO 8601 datetime form, the way
    some API exports write compact datetimes with no colons in the
    time) normalizes the same way — the time part is dropped and
    only the date part governs — as does a no-seconds form
    ("20260315T1030"), a fractional-second form
    ("20260315T103000.123"), a timezone-suffixed form
    ("20260315T103000Z", "20260315T103000+05:30", a colon-less
    offset "20260315T103000+0530", or a named RFC 2822 zone
    "20260315T103000 GMT"), and a weekday-prefixed form
    ("Sunday, 20260315T103000"); every colon form governed until
    now while the colon-less form quarantined (verified by probe
    before the fix) — the guard had no colon-less alternative, so
    the value never reached the parsers. An impossible basic ISO
    datetime ("20260230T103000"), an out-of-range time
    ("20260315T256000"), or a malformed suffix
    ("20260315T103000+99:99") is left untouched so the gates
    quarantine it normally. A lowercase "z" reads as "Z" here, so
    "20260315T103000z" strips the same way and governs, while
    every lowercase-z compact form quarantined until now (verified
    by probe before the fix). An impossible plain compact datetime
    ("20260230 10:00:00") is left untouched so the gates
    quarantine it normally. A service_date in four-digit-year
    non-year-first compact form ("03152026" or "15032026", the
    way some exports write compact dates with the year last)
    normalizes the same way, so it governs; the same US-first
    order holds ("03042026" reads as 2026-03-04, while an
    unambiguous day-first "15032026" governs as 2026-03-15),
    and a leading component above 12 reads day-first
    ("26032015" governs as 2015-03-26). Four-digit-year
    non-year-first compact datetimes ("03152026 10:30:00",
    fractional and timezone-suffixed forms included) normalize
    to their date part the same way; an impossible four-digit
    date ("02302026") or a malformed suffix is left untouched
    so the gates quarantine it normally. An AM/PM compact
    datetime ("20260315 10:30:00 AM", "20260315T09:00:00 PM", or a
    fractional-second "20260315 10:30:00.123 AM", the way
    exports write compact datetimes with an AM/PM marker)
    now has the marker dropped on read and normalizes to its
    date part (YYYY-MM-DD) and governs instead of quarantining
    as unparseable_date, with the same marker handling for
    weekday-prefixed ("Sunday, 20260316 09:00:00 pm") and
    attached-marker ("20260315 2:30pm") forms, since the
    marker is stripped as a candidate before the compact datetime
    formats run; while an impossible AM/PM compact datetime
    ("20260230 10:00:00 AM") or a malformed marker ("20260315
    10:30:00 XM") is left untouched so the gates quarantine it
    normally; the quality gates stay strict and see only the
    normalized value. An hour-only AM/PM compact datetime
    ("20260315 10 AM" or "20260315T10 AM", the way
    human-written exports write a compact datetime with only
    the hour on a 12-hour clock) has its hour rewritten to a
    minutes-bearing time ("10:00 AM") before the marker
    strips, so it governs the same way, with the same
    timezone-suffix, space-T, and weekday-prefixed handling;
    while an impossible hour-only AM/PM compact datetime
    ("20260315 25 AM") or a malformed marker ("20260315 10
    XM") is left untouched so the gates quarantine it
    normally. An AM/PM timezone-suffixed compact datetime
    ("20260315 10:30:00 AM Z", "20260315T09:00:00 PM -04:00",
    or a weekday-prefixed "Sunday, 20260316 10:30:00 am
    +05:30", the way exports write zoned 12-hour compact
    timestamps) has the suffix trailing the marker dropped
    first so the marker strips normally, then normalizes the
    same way; the suffix-before-marker order ("20260315
    10:30:00Z AM") governs too, via the suffix strip after
    the marker strip; while an impossible AM/PM
    timezone-suffixed compact datetime ("20260230 10:00:00
    AM Z") or a malformed suffix ("20260315 10:30:00 AM
    +99:99") is left untouched so the gates quarantine it
    normally. A named RFC 2822 zone on a compact datetime
    ("20260315 10:30:00 GMT", "20260315T09:00:00 EST", or a
    weekday-prefixed "Sunday, 20260315 10:30:00 GMT", the way
    email headers write zoned compact timestamps) has the zone
    stripped on read and normalizes to its date part the same
    way, so it governs; the same holds for a named zone trailing
    the AM/PM marker ("20260315 10:30:00 AM GMT") and for the
    suffix-before-marker order ("20260315 10:30:00 GMT AM").
    Only the RFC 2822 obsolete-zone list plus UTC is accepted
    (UT, GMT, UTC, EST, EDT, CST, CDT, MST, MDT, PST, PDT), so
    an unknown zone (e.g. "20260315 10:30:00 XYZ") is left in
    place and the gates quarantine it normally, as does an
    impossible date carrying a valid zone (e.g. "20260230
    10:00:00 GMT"). A service_date in hyphenated month-name
    form ("15-Mar-2026"
    or "Mar-15-2026", abbreviated or full month name, the way
    some exports write dates without spaces) normalizes the same
    way, so it governs; an impossible hyphenated month-name date
    (e.g. "30-Feb-2026") is left untouched so the gates
    quarantine it normally. A hyphenated month-name datetime
    carrying a no-seconds AM/PM time ("Mar-15-2026 10:30 AM" or
    "15-Mar-2026 10:30 AM", the way exports write hyphenated
    month-name datetimes on a 12-hour clock with no seconds) has
    its marker dropped on read and normalizes to its date part the
    same way, with the same timezone-suffix, two-digit-year,
    T-separated, and weekday-prefixed handling as the seconds form;
    an impossible no-seconds AM/PM hyphenated datetime ("Feb-30-2026
    10:30 AM") or a malformed marker ("Mar-15-2026 10:30 XM") is left
    untouched so the gates quarantine it normally. A service_date in numeric hyphen
    A service_date in slash-separated month-name form ("15/Mar/2026",
    "Mar/15/2026", or year-first "2026/Mar/15", abbreviated or full
    month name, the way some exports write month-name dates with
    slashes instead of hyphens or spaces) normalizes the same way,
    so it governs; an impossible slash month-name date (e.g.
    "30/Feb/2026") is left untouched so the gates quarantine it
    normally. A slash month-name datetime ("15/Mar/2026 10:30:00",
    fractional, timezone-suffixed, AM/PM, hour-only, colon-less,
    and weekday-prefixed forms included) normalizes to its date
    part the same way; a two-digit-year slash month-name date
    ("15/Mar/26", "Mar/15/26") governs with the same %y pivot,
    so "15/Mar/99" governs as 1999-03-15; a malformed colon-less
    slash month-name time ("15/Mar/2026T10300") is dropped by the
    colon-less guard, so it quarantines instead of governing on
    strptime leniency, the same strictness as the hyphenated
    month-name family.
    form ("03-15-2026", the way some exports write the US date
    with hyphens instead of slashes) normalizes the same way,
    with the US form keeping priority: "03-04-2026" reads as
    2026-03-04 while an unambiguous day-first form ("15-03-2026")
    governs as 2026-03-15; an impossible numeric hyphen date
    (e.g. "02-30-2026") is left untouched so the gates
    quarantine it normally. An already-ISO date ("2026-03-15")
    is not touched by this form — its four-digit first
    component does not match the numeric-hyphen pattern.
    A service_date in two-digit-year numeric hyphen form
    ("03-15-26" or "15-03-26", the way legacy exports write
    dates) normalizes the same way, so it governs; the
    two-digit year follows Python's %y pivot (00-68 read as
    2000-2068, 69-99 as 1969-1999), so "03-15-99" governs as
    1999-03-15. The same US-first order holds ("03-04-26"
    reads as 2026-03-04, while an unambiguous day-first
    "15-03-26" governs as 2026-03-15); a leading component
    above 12 with a two-digit year therefore reads day-first
    ("26-03-15" governs as 2015-03-26), and there is no
    separate year-first two-digit form. Two-digit-year
    hyphen datetimes ("03-15-26 10:30:00", fractional and
    timezone-suffixed forms included) normalize to their date
    part the same way; an impossible two-digit date
    ("02-30-26") or a malformed suffix is left untouched so
    the gates quarantine it normally.
    A numeric hyphen datetime ("03-15-2026 10:30:00") or a
    timezone-suffixed numeric hyphen datetime ("03-15-2026
    10:30:00Z", "15-03-2026T09:00:00-04:00", or a
    weekday-prefixed "Sunday, 03-16-2026 10:30:00+05:30")
    normalizes to its date part the same way, with the same
    US-first order; a fractional-second numeric hyphen datetime
    ("03-15-2026 10:30:00.123Z", the way high-resolution exports
    write hyphen datetimes) normalizes the same way — the
    fractional seconds are dropped with the time part. A
    space-separated suffix ("03-15-2026 10:30:00 +05:00" or
    "03-15-2026 10:30:00 Z", the way API and EHR exports write
    zoned hyphen timestamps with a space before the zone) strips
    the same way, and the separating space goes with it. An
    impossible timezone-suffixed numeric
    hyphen datetime ("02-30-2026 10:00:00Z") or a malformed
    suffix ("03-15-2026 10:30:00+99:99") is left untouched
    so the gates quarantine it normally. A named RFC 2822 zone
    on a numeric hyphen datetime ("03-15-2026 10:30:00 GMT",
    "15-03-2026T09:00:00 EST", or a weekday-prefixed "Sunday,
    03-16-2026 10:30:00 GMT", the way email headers write zoned
    hyphen timestamps) has the zone stripped on read and
    normalizes to its date part the same way, so it governs; the
    same holds for a named zone trailing the AM/PM marker
    ("03-15-2026 10:30:00 AM GMT") and for the
    suffix-before-marker order ("03-15-2026 10:30:00 GMT AM").
    An hour-only AM/PM numeric hyphen datetime ("03-15-2026
    10 AM" or "03-15-2026T10 AM", the way human-written
    exports write a hyphen datetime with only the hour on a
    12-hour clock) has its hour rewritten to a minutes-bearing
    time ("10:00 AM") before the marker strips, so it governs
    the same way, with the same timezone-suffix, space-T, and
    weekday-prefixed handling; while an impossible hour-only
    AM/PM numeric hyphen datetime ("03-15-2026 25 AM") or a
    malformed marker ("03-15-2026 10 XM") is left untouched so
    the gates quarantine it normally.
    Only the RFC 2822 obsolete-zone list plus UTC is accepted
    (UT, GMT, UTC, EST, EDT, CST, CDT, MST, MDT, PST, PDT), so
    an unknown zone (e.g. "03-15-2026 10:30:00 XYZ") is left in
    place and the gates quarantine it normally, as does an
    impossible date carrying a valid zone (e.g. "02-30-2026
    10:00:00 GMT"). A colon-less T-separated numeric hyphen
    datetime ("03-15-2026T103000Z", "15-03-2026T103000z", or a
    two-digit-year "03-15-26T103000z", the way compact-timestamp
    exports write hyphen datetimes without colons in the time)
    normalizes to its date part the same way, with fractional
    seconds, a zone suffix, and AM/PM forms included; an
    impossible colon-less hyphen datetime ("02-30-2026T103000z")
    or a malformed suffix ("03-15-2026T103000+99:99") is left
    untouched so the gates quarantine it normally. A no-seconds
    colon-less T-separated numeric hyphen datetime
    ("03-15-2026T1030z", "15-03-2026T1030z", or a two-digit-year
    "03-15-26T1030z", the way compact-timestamp exports write
    hyphen datetimes with no seconds and no colons in the time)
    normalizes to its date part the same way, with a zone suffix
    and AM/PM forms included; a fractional-second no-seconds form
    ("03-15-2026T1030.123z") is left untouched so the gates
    quarantine it normally, as is an impossible no-seconds
    colon-less hyphen datetime ("02-30-2026T1030z"), a wrong-length
    time ("03-15-2026T10300z", "03-15-2026T1030000z"), or a
    malformed suffix ("03-15-2026T1030+99:99"). A space-separated
    colon-less numeric hyphen datetime ("03-15-2026 103000z",
    "15-03-2026 103000z", or a two-digit-year "03-15-26 103000z",
    the way exports write hyphen datetimes with a space before a
    colon-less time) normalizes to its date part the same way, with
    fractional seconds, a zone suffix, and AM/PM forms included,
    as does a no-seconds space-separated form ("03-15-2026 1030z");
    an impossible space-separated colon-less hyphen datetime
    ("02-30-2026 103000z"), a wrong-length time
    ("03-15-2026 10300z", "03-15-2026 1030000z"), or a malformed
    suffix ("03-15-2026 103000+99:99") is left untouched so the
    gates quarantine it normally. A space-T colon-less numeric
    hyphen datetime ("03-15-2026 T103000", "15-03-2026
    T103000.123", or the two-digit-year "03-15-26 T1030", the
    way compact-timestamp exports write hyphen datetimes with a
    space before the T separator and no colons in the time)
    normalizes to its date part the same way: the guard arms
    above admit a space followed by T and six or four digits
    (fractional seconds and a zone suffix optional, AM/PM forms
    included), and the " T%H%M%S" / " T%H%M" / " T%H%M%S.%f"
    formats below parse the space-T colon-less time. Until now
    the guard and the format list had no space-T colon-less
    alternative, so every such form quarantined (verified by
    probe before the fix: 0 of 11 forms governed). An impossible
    space-T colon-less hyphen datetime ("02-30-2026 T103000"),
    an out-of-range space-T colon-less time ("03-15-2026
    T253000"), a wrong-length time ("03-15-2026 T10300"), a
    fractional second longer than six digits ("03-15-2026
    T103000.1234567"), a bogus weekday label ("Funday,
    03-15-2026 T103000"), or a malformed suffix ("03-15-2026
    T103000+99:99") is left untouched so the gates quarantine it
    normally. A space-T colon-time numeric hyphen datetime
    ("03-15-2026 T10:30:00", "15-03-2026 T10:30:00.123",
    or the two-digit-year "03-15-26 T10:30", the way
    compact-timestamp exports write hyphen datetimes with a
    space before the T separator and colons in the time)
    normalizes to its date part the same way: the guard arms
    above admit a space followed by T and a colon time,
    and the " T%H:%M:%S" / " T%H:%M" / " T%H:%M:%S.%f"
    formats below parse it, seconds and no-seconds, with
    fractional-second, timezone-suffixed, AM/PM, and
    weekday-prefixed forms included. A one-digit hour
    ("03-15-2026 T1:30:00", "15-03-2026 T1:30", or the
    two-digit-year "03-15-26 T1:30:00") normalizes the same
    way: the guard arms admit a one- or two-digit hour and
    strptime %H parses both, and the same holds for the
    attached-T ("03-15-2026T1:30:00") and plain-space
    ("03-15-2026 1:30:00") forms, whose guard arm is the
    same one. Until now the guard arms required a two-digit
    hour, so every one-digit-hour hyphen form quarantined
    (verified by probe before the fix: 0 of 11 forms
    governed). Until now the format list
    had no space-T colon-time alternative, so every such form
    quarantined. An impossible space-T colon-time hyphen
    datetime ("02-30-2026 T10:30:00"), an out-of-range
    space-T colon time ("03-15-2026 T25:30:00"), a malformed
    time ("03-15-2026 T10:30:00:00"), a fractional second
    longer than six digits ("03-15-2026 T10:30:00.1234567"),
    a bogus weekday label ("Funday, 03-15-2026 T10:30:00"),
    or a malformed suffix ("03-15-2026 T10:30:00+99:99") is
    left untouched so the gates quarantine it normally.
    A service_date in underscore-separated form (YYYY_MM_DD,
    the way some exports and file-naming conventions write
    dates) normalizes the same way, so "2026_03_15" governs;
    an impossible underscore-separated date (e.g.
    "2026_02_30") is left untouched so the gates quarantine
    it normally. A service_date in weekday-prefixed
    underscore-separated form ("Sunday, 2026_03_15" or "Mon,
    2026_03_16", the way email-style timestamps write dates)
    has its weekday label stripped on read and then normalizes
    the same way, so it governs; the weekday itself is not
    validated against the calendar date, while an impossible
    weekday-prefixed underscore date ("Monday, 2026_02_30")
    or a bogus weekday label ("Funday, 2026_03_15") is left
    untouched so the gates quarantine it normally.
    An underscore datetime ("2026_03_15 10:30:00") or a
    timezone-suffixed underscore datetime ("2026_03_15
    10:30:00Z", "2026_03_15T09:00:00-04:00", or a
    weekday-prefixed "Sunday, 2026_03_16 10:30:00+05:30")
    has its suffix stripped on read and normalizes to its
    date part the same way, so it governs; an impossible
    timezone-suffixed underscore datetime ("2026_02_30
    10:00:00Z") or a malformed suffix ("2026_03_15
    10:30:00+99:99") is left untouched so the gates
    quarantine it normally. A lowercase "z" reads as "Z"
    here, so "2026_03_15 10:30:00z" strips the same way
    and governs, while every lowercase-z underscore form
    quarantined until now (verified by probe before the
    fix). A service_date in
    two-digit-year underscore-separated form ("03_15_26"
    or "15_03_26", the way legacy exports write dates)
    normalizes the same way, so it governs; the two-digit
    year follows Python's strptime %y pivot (00-68 read as
    2000-2068, 69-99 as 1969-1999), so "03_15_99" governs
    as 1999-03-15. The same US-first order holds
    ("03_04_26" reads as 2026-03-04, while an unambiguous
    day-first "15_03_26" governs as 2026-03-15); a leading
    component above 12 with a two-digit year therefore
    reads day-first ("26_03_15" governs as 2015-03-26),
    and there is no separate year-first two-digit form.
    Two-digit-year underscore datetimes ("03_15_26
    10:30:00", fractional and timezone-suffixed forms
    included) normalize to their date part the same way;
    an impossible two-digit date ("02_30_26") or a
    malformed suffix is left untouched so the gates
    quarantine it normally. A service_date in
    four-digit-year non-year-first underscore-separated
    form ("03_15_2026" or "15_03_2026", the way some
    exports write underscore dates with the year last)
    normalizes the same way, so it governs; the same
    US-first order holds ("03_04_2026" reads as
    2026-03-04, while an unambiguous day-first
    "15_03_2026" governs as 2026-03-15); a leading
    component above 12 therefore reads day-first
    ("26_03_2015" governs as 2015-03-26). Four-digit-year
    non-year-first underscore datetimes ("03_15_2026
    10:30:00", fractional and timezone-suffixed forms
    included) normalize to their date part the same way;
    an impossible four-digit date ("02_30_2026") or a
    malformed suffix is left untouched so the gates
    quarantine it normally. A fractional-second underscore
    datetime ("2026_03_15 10:30:00.123Z",
    "2026_03_15T09:00:00.5-04:00", or a weekday-prefixed
    "Sunday, 2026_03_16 10:30:00.123456+05:30", the way
    high-resolution API and EHR exports write underscore
    datetimes) normalizes the same way — the fractional
    seconds are dropped with the time part — as does a plain
    fractional-second underscore datetime without a suffix
    ("2026_03_15 10:30:00.999"); an impossible fractional
    underscore datetime or a malformed suffix is left
    untouched so the gates quarantine it normally. A colon-less
    underscore datetime ("2026_03_15T103000z",
    "2026_03_15 1030", the way compact-timestamp exports write
    underscore datetimes) normalizes the same way: the %H%M%S /
    %H%M formats parse the colon-less time, six-digit and
    no-seconds, T- and space-separated alike, with fractional,
    timezone-suffixed, weekday-prefixed, and AM/PM forms
    included. Until now the dispatch guards had no colon-less
    alternative — their strict fullmatches required a colon in
    the time — so every such form quarantined (verified by probe
    before the fix: 0 of 28 forms governed). An impossible
    colon-less underscore datetime ("2026_02_30T103000z"), an
    out-of-range colon-less time ("2026_03_15T256000z"), a
    wrong-length colon-less time ("2026_03_15T10300z",
    "2026_03_15T1030000z"), a fractional second longer than six
    digits ("2026_03_15T103000.1234567z"), or a fractional
    no-seconds form ("2026_03_15T1030.123z", by design — a
    fractional part follows a seconds-bearing time only, the
    same rule the colon forms already carry) is left untouched
    so the gates quarantine it normally, as is an attached named
    zone ("2026_03_15T103000GMT"), matching the colon family
    exactly. A space-T colon-less underscore datetime
    ("2026_03_15 T103000", "03_15_2026 T103000.123",
    "03_15_26 T1030", or the day-first "15_03_2026 T103000",
    the way compact-timestamp exports write underscore datetimes
    with a space before the T separator and no colons in the
    time) normalizes to its date part the same way: the guard
    arms above admit a space followed by T and four or six digits
    (fractional seconds and a zone suffix optional, AM/PM forms
    included), and the " T%H%M%S" / " T%H%M" / " T%H%M%S.%f"
    formats below parse the space-T colon-less time. Until now
    the guard and the format lists had no space-T colon-less
    alternative, so every such form quarantined. An impossible
    space-T colon-less underscore datetime ("2026_02_30
    T103000"), an out-of-range space-T colon-less time
    ("2026_03_15 T103060"), a wrong-length colon-less time
    ("2026_03_15 T10300"), a fractional second longer than six
    digits ("2026_03_15 T103000.1234567"), a fractional
    no-seconds form ("2026_03_15 T1030.123", by design — a
    fractional part follows a seconds-bearing time only, the same
    rule the colon forms already carry), or a malformed suffix
    ("2026_03_15 T103000+99:99") is left untouched so the gates
    quarantine it normally. A space-T colon-time underscore
    datetime ("2026_03_15 T10:30:00", "03_15_2026
    T10:30:00.123", "03_15_26 T10:30", or the day-first
    "15_03_2026 T10:30:00", the way exports write underscore
    datetimes with a space before the T separator and colons in
    the time) normalizes to its date part the same way: the
    " T%H:%M:%S" / " T%H:%M" / " T%H:%M:%S.%f" formats
    parse the space-T colon time, seconds and no-seconds, with
    fractional-second, timezone-suffixed, AM/PM, and
    weekday-prefixed forms included. A one-digit hour
    ("2026_03_15 T1:30:00", "03_15_2026 T1:30", or the
    two-digit-year "03_15_26 T1:30:00") normalizes the same
    way: the guard arms admit a one- or two-digit hour and
    strptime %H parses both, and the same holds for the
    attached-T ("2026_03_15T1:30:00") and plain-space
    ("2026_03_15 1:30:00") forms, whose guard arm is the
    same one, for all three underscore date shapes. Until
    now the guard arms required a two-digit hour, so every
    one-digit-hour underscore form quarantined (verified by
    probe before the fix: 0 of 10 forms governed). Until now the guard and the
    format lists had no space-T colon-time alternative, so every
    such form quarantined. An impossible space-T colon-time underscore
    datetime ("2026_02_30 T10:30:00"), an out-of-range
    space-T colon time ("2026_03_15 T10:60:00"), a malformed
    time ("2026_03_15 T10:30:00:00"), a fractional second
    longer than six digits ("2026_03_15 T10:30:00.1234567"),
    a bogus weekday label ("Funday, 2026_03_15 T10:30:00"),
    or a malformed suffix ("2026_03_15 T10:30:00+99:99") is
    left untouched so the gates quarantine it normally.
    An AM/PM
    underscore datetime ("2026_03_15 10:30:00 AM",
    "2026_03_15T09:00:00 PM", or a fractional-second
    "2026_03_15 10:30:00.123 AM", the way exports write
    underscore datetimes with an AM/PM marker) now has the
    marker dropped on read and normalizes to its date part
    (YYYY-MM-DD) and governs instead of quarantining as
    unparseable_date, with the same marker handling for
    weekday-prefixed ("Sunday, 2026_03_16 09:00:00 pm") and
    attached-marker ("2026_03_15 2:30pm") forms, since the
    marker is stripped as a candidate before the underscore
    datetime formats run; while an impossible AM/PM underscore
    datetime ("2026_02_30 10:00:00 AM") or a malformed marker
    ("2026_03_15 10:30:00 XM") is left untouched so the gates
    quarantine it normally; the quality gates stay strict and
    see only the normalized value. An hour-only AM/PM
    underscore datetime ("2026_03_15 10 AM" or
    "2026_03_15T10 AM", the way human-written exports write
    an underscore datetime with only the hour on a 12-hour
    clock) has its hour rewritten to a minutes-bearing time
    ("10:00 AM") before the marker strips, so it governs the
    same way, with the same timezone-suffix, space-T, and
    weekday-prefixed handling; while an impossible hour-only
    AM/PM underscore datetime ("2026_02_30 10 AM") or a
    malformed marker ("2026_03_15 10 XM") is left untouched
    so the gates quarantine it normally. A named RFC 2822
    zone on an underscore datetime ("2026_03_15 10:30:00 GMT",
    "2026_03_15T09:00:00 EST", or a weekday-prefixed "Sunday,
    2026_03_15 10:30:00 GMT", the way email headers write zoned
    underscore timestamps) has the zone stripped on read and
    normalizes to its date part the same way, so it governs; the
    same holds for a named zone trailing the AM/PM marker
    ("2026_03_15 10:30:00 AM GMT") and for the
    suffix-before-marker order ("2026_03_15 10:30:00 GMT AM").
    Only the RFC 2822 obsolete-zone list plus UTC is accepted
    (UT, GMT, UTC, EST, EDT, CST, CDT, MST, MDT, PST, PDT), so
    an unknown zone (e.g. "2026_03_15 10:30:00 XYZ") is left in
    place and the gates quarantine it normally, as does an
    impossible date carrying a valid zone (e.g. "2026_02_30
    10:00:00 GMT").
    A service_date in weekday-prefixed month-name
    form ("Sunday, March 15, 2026" or "Mon, 16 Mar 2026", the
    way human-readable exports and email-style timestamps
    write dates) has its weekday label stripped on read and
    then normalizes the same way, so it governs; the weekday
    itself is not validated against the calendar date (it is
    a label, not the date), while an impossible weekday-
    prefixed date (e.g. "Monday, Feb 30, 2026") or a bogus
    weekday label (e.g. "Funday, March 15, 2026") is left
    untouched so the gates quarantine it normally. A
    weekday-prefixed ordinal date ("Sunday, March 15th,
    2026") strips both the weekday and the ordinal suffix
    before parsing and governs the same way. A service_date
    in two-digit-year month-name form ("Mar 15, 26" or
    "15 Mar 26", "15-Mar-26" or "Mar-15-26", the way legacy
    exports write dates) normalizes the same way, so it
    governs; the two-digit year follows Python's %y pivot
    (00-68 read as 2000-2068, 69-99 as 1969-1999), so
    "Mar 15, 99" governs as 1999-03-15. Two-digit-year
    month-name datetimes ("Mar 15, 26 10:30:00", fractional
    and timezone-suffixed forms included) and
    weekday-prefixed and ordinal forms ("Sunday, March 16,
    26 10:30:00 am +05:30", "March 15th, 26") normalize to
    their date part the same way; an impossible
    two-digit-year month-name date ("Feb 30, 26") or a
    malformed suffix is left untouched so the gates
    quarantine it normally. A service_date in two-digit-year
    compact form (MMDDYY or DDMMYY, "031526" or "150326",
    the way legacy mainframe exports write dates)
    normalizes the same way, so it governs; the two-digit
    year follows Python's %y pivot (00-68 read as
    2000-2068, 69-99 as 1969-1999), so "031599" governs as
    1999-03-15; the same US-first order holds, and a
    leading component above 12 reads day-first ("260315"
    governs as 2015-03-26), so there is no separate
    year-first two-digit form. Two-digit-year compact
    datetimes ("031526 10:30:00Z", fractional and
    timezone-suffixed forms, and weekday-prefixed AM/PM
    forms such as "Sunday, 031626 10:30:00 am +05:30")
    normalize to their date part the same way; a named RFC 2822
    zone on a two-digit-year compact datetime ("031526 10:30:00
    GMT", "031526T09:00:00 EST", a weekday-prefixed "Sunday,
    031626 10:30:00 GMT", or a zone trailing or preceding the
    AM/PM marker such as "031526 10:30:00 AM GMT" or "031526
    10:30:00 GMT AM", the way email headers write zoned compact
    timestamps) has the zone stripped the same way and normalizes
    to its date part; only the RFC 2822 obsolete-zone list plus
    UTC is accepted (UT, GMT, UTC, EST, EDT, CST, CDT, MST, MDT,
    PST, PDT), so an unknown zone ("031526 10:30:00 XYZ") is left
    in place and the gates quarantine it normally, as does an
    impossible date carrying a valid zone ("023026 10:00:00 GMT");
    while an impossible two-digit-year compact date ("023026") or a
    malformed suffix ("031526 10:30:00+99:99") is left
    untouched so the gates quarantine it normally; the
    quality gates stay strict and see only the normalized value.
    A plain two-digit-year compact datetime ("031526 10:30:00",
    "031526T09:00:00", or a weekday-prefixed "Sunday, 031626
    10:30:00", the way exports write compact datetimes with no
    zone or marker) normalizes the same way — the time part is
    dropped and only the date part governs — as does a
    no-seconds form ("031526 10:30"); every suffixed and marked
    variant governed until now while the plain form quarantined
    (verified by probe before the fix). An impossible plain
    two-digit-year compact datetime ("023026 10:00:00") fails
    parsing and is left untouched so the gates quarantine it
    normally, as does a bogus weekday label ("Funday, 031526
    10:30:00"), which the pattern does not strip. A colon-less
    basic ISO time on a two-digit-year date ("031526T103000",
    "031526 103000", no-seconds, fractional-second, and
    timezone-suffixed forms, AM/PM forms in both orders, and
    weekday-prefixed forms) normalizes the same way — the time
    part is dropped and only the date part governs — while an
    impossible basic ISO datetime ("023026T103000"), an
    out-of-range time ("031526T256000"), or a malformed suffix
    ("031526T103000+99:99") is left untouched so the gates
    quarantine it normally.
    A trailing period after the year, the time, or the AM/PM
    marker on a two-digit-year compact date or datetime
    ("031526.", "031526 10:30:00.", "031526 10:30:00 AM.",
    or a zone-suffixed "031526 10:30:00 Z.") has the single
    period dropped on read before the marker and timezone
    strips, so it governs the same way; a double period
    ("031526..") or an impossible date carrying a valid period
    ("023026.") is left untouched so the gates quarantine it
    normally.
    An hour-only AM/PM two-digit-year compact datetime ("031526 10 AM"
    or "031526T10 AM", the way human-written exports write a compact
    datetime with only the hour on a 12-hour clock) normalizes the same
    way — the hour is rewritten to a minutes-bearing time ("10:00 AM")
    so the marker strip below and the %H:%M formats then govern it the
    same way; only the date part governs, so the hour itself needs no
    conversion. The separator before the hour must be a space or a T, so
    a minutes component ("10:30 AM") is never rewritten — the digits
    there follow a colon, not a space or T — and a timezone suffix before
    the marker ("10Z AM", "10 +05:30 AM", "10 GMT AM") is kept with the
    hour, with its spacing preserved, so the timezone strip further down
    still drops it; the marker-before-suffix order ("10 AM Z") already
    reaches here stripped by the step above. A malformed marker
    ("10 XM"), an unknown zone ("10 AM XYZ"), or an impossible hour
    ("25 AM", rewritten to "25:00 AM" and then failing %H) still
    quarantines normally, as does an impossible date carrying a valid
    hour-only time ("023026 10 AM").
    A service_date written as a Unix epoch timestamp —
    UTC ("1710460800"), a twelve- or thirteen-digit count of
    milliseconds ("1710460800000"), a fifteen- or
    sixteen-digit count of microseconds ("1710460800000000"),
    or an eighteen- or nineteen-digit count of nanoseconds
    ("1710460800000000000"),
    the way API and database exports write timestamps —
    converts to its UTC date (YYYY-MM-DD) on read and governs
    instead of quarantining as unparseable_date; a
    fractional-second epoch timestamp ("1710460800.5",
    "1710460800000.25", "1710460800000000.5", or
    "1710460800000000000.5", the way high-resolution exports
    write timestamps as a float) governs the same way — the
    sub-second part is dropped and only the whole count is
    scaled, under the same 2000-01-01..2100-01-01 window and
    the same whole-part length rules (an eleven-, fourteen-,
    or seventeen-digit whole part stays quarantined); only epochs
    whose UTC date falls in 2000-01-01..2100-01-01 are accepted,
    so an epoch outside that window ("9999999999999999999" reads
    as 2286, "0000000000000000000" as 1970) or a bare number of any
    other length ("1234") is left untouched so the gates
    quarantine it normally — a five-digit bare number is not one
    of them: it is claimed by the two-digit-year ordinal form
    below, so "12345" governs as 2012-12-10 — as is an
    eleven-digit bare number,
    which is ambiguous between seconds and milliseconds, and a
    fourteen-digit bare number, which can only be microseconds
    before 2000, and a seventeen-digit bare number, which can
    only be nanoseconds before 2000; the quality gates stay
    strict and see only the normalized value. A service_date
    written as an ordinal (Julian) date — a seven-digit YYYYDDD
    day-of-year form ("2026074", the way mainframe exports write
    dates) or the ISO 8601 ordinal form ("2026-074") — converts
    to its calendar date (YYYY-MM-DD) on read and governs instead
    of quarantining as unparseable_date; a day-of-year that is not
    a real day of that year ("2026366" in 2026, which has 365
    days, or "2026000") is left untouched so the gates quarantine
    it normally, as is a weekday-prefixed ordinal date with a
    bogus label ("Funday, 2026074"), which the pattern does not
    strip. A weekday-prefixed ordinal date ("Sunday, 2026075" or
    "Mon, 2026-074", the way email-style timestamps write dates)
    has its weekday label stripped on read and then normalizes the
    same way, so it governs; the weekday itself is not validated
    against the calendar date. An ordinal datetime ("2026074
    10:30:00Z", "2026-074T09:00:00-04:00", or a weekday-prefixed
    "Sunday, 2026075 10:30:00+05:30", the way API and EHR exports
    write ordinal datetimes with a zone) has its suffix stripped
    on read and normalizes to its date part the same way, so it
    governs; the offset itself is not converted. A space-separated
    suffix ("2026074 10:30:00 +05:00" or "2026-074 10:30:00 Z",
    the way API and EHR exports write zoned ordinal timestamps
    with a space before the zone) strips the same way, and the
    separating space goes with it — stripping the suffix alone
    leaves a trailing space that strptime rejects, so the
    space-separated form quarantined until now while the attached
    form governed. A fractional-second
    ordinal datetime ("2026074 10:30:00.123Z", the way
    high-resolution exports write ordinal datetimes) normalizes
    the same way — the fractional seconds are dropped with the
    time part — as does a plain fractional-second ordinal datetime
    without a suffix ("2026074 10:30:00.999"). An AM/PM ordinal
    datetime ("2026074 10:30:00 AM", "2026-074T09:00:00 PM", or a
    fractional-second "2026074 10:30:00.123 AM", the way exports
    write ordinal datetimes on a 12-hour clock) has its marker
    dropped on read and normalizes to its date part the same way,
    with the same marker handling for weekday-prefixed ("Sunday,
    2026075 09:00:00 pm") and attached-marker ("2026074 2:30pm")
    forms, since the marker is stripped as a candidate before the
    ordinal datetime formats run; while an impossible AM/PM ordinal
    datetime ("2026366 10:00:00 AM") or a malformed marker
    ("2026074 10:30:00 XM") is left untouched so the gates
    quarantine it normally; the quality gates stay strict and see
    only the normalized value. An AM/PM timezone-suffixed ordinal
    datetime ("2026074 10:30:00 AM Z", "2026-074T09:00:00 PM
    -04:00", or a weekday-prefixed "Sunday, 2026075 10:30:00 am
    +05:30", the way exports write zoned 12-hour ordinal
    timestamps) has the suffix trailing the marker dropped first
    so the marker strips normally, then normalizes the same way;
    the suffix-before-marker order ("2026074 10:30:00Z AM")
    governs too, via the suffix strip after the marker strip;
    while an impossible AM/PM timezone-suffixed ordinal datetime
    ("2026366 10:00:00 AM Z") or a malformed suffix ("2026074
    10:30:00 AM +99:99") is left untouched so the gates quarantine
    it normally. A colon-less basic ISO time on an ordinal date
    ("2026074T103000", the basic ISO 8601 datetime form on an
    ordinal date, the way some API exports write ordinal datetimes
    with no colons in the time) normalizes the same way — the time
    part is dropped and only the date part governs — as does a
    no-seconds form ("2026074T1030"), a fractional-second form
    ("2026074T103000.123"), a timezone-suffixed form
    ("2026074T103000Z", "2026074T103000+05:30", a colon-less offset
    "2026074T103000+0530", or a named RFC 2822 zone
    "2026074T103000 GMT"), a space-separated form ("2026074
    103000"), an AM/PM form ("2026074T103000 AM", including
    suffix-before-marker "2026074T103000Z AM" and
    marker-before-suffix "2026074T103000 AM Z"), an attached-marker
    form ("2026074T103000am"), and a weekday-prefixed form
    ("Sunday, 2026074T103000"); every colon form governed until now
    while the colon-less form quarantined (verified by probe before
    the fix) — the guard had no colon-less alternative, so the value
    never reached the parsers. An impossible basic ISO ordinal
    datetime ("2026366T103000"), an out-of-range time
    ("2026074T256000"), or a malformed suffix
    ("2026074T103000+99:99") is left untouched so the gates
    quarantine it normally. An hour-only AM/PM ordinal datetime
    ("2026074 10 AM", "2026074T10 AM", "2026-074 10 AM", in both
    suffix orders and weekday-prefixed) has its hour rewritten to
    a minutes-bearing time ("10:00 AM") first, so it governs the
    same way; a trailing-period ordinal date or datetime
    ("2026074.", "2026074 10:30:00.", "2026074 10 AM.",
    "2026-074.", in both spellings, with marker or zone suffixes,
    and weekday-prefixed) has its single trailing period dropped
    first, so it governs the same way. A service_date written as a
    two-digit-year ordinal (Julian) date — a five-digit YYDDD
    day-of-year form ("26074", the way legacy mainframe exports
    write dates) or the ISO 8601 ordinal form with a two-digit
    year ("26-074") — converts to its calendar date (YYYY-MM-DD)
    on read and governs instead of quarantining as
    unparseable_date; the two-digit year follows Python's %y pivot
    (00-68 read as 2000-2068, 69-99 as 1969-1999), so "99074"
    governs as 1999-03-15 and "69074" as 1969-03-15, and a bare
    five-digit number is read as a YYDDD ordinal date, so "12345"
    governs as 2012-12-10 rather than quarantining as a bad epoch
    timestamp; a day-of-year that is not a real day of that year
    ("26366" in 2026, which has 365 days, or "26000") is left
    untouched so the gates quarantine it normally, as is a
    weekday-prefixed ordinal date with a bogus label ("Funday,
    26074"). A weekday-prefixed two-digit-year ordinal date
    ("Sunday, 26074" or "Mon, 26-074") has its weekday label
    stripped on read and then normalizes the same way, so it
    governs; the weekday itself is not validated against the
    calendar date. A two-digit-year ordinal datetime ("26-074
    10:30:00", "26074T103000", fractional-second,
    timezone-suffixed, named RFC 2822 zone, and AM/PM forms in
    both orders, attached markers and weekday-prefixed forms
    included) normalizes to its date part the same way, so it
    governs; an hour-only AM/PM two-digit-year ordinal datetime
    ("26074 10 AM", "26074T10 AM", "26-074 10 AM", in both suffix
    orders and weekday-prefixed) has its hour rewritten to a
    minutes-bearing time ("10:00 AM") first, so it governs the
    same way; a trailing-period two-digit-year ordinal date or
    datetime ("26074.", "26074 10:30:00.", "26074 10 AM.",
    "26-074.", in both spellings, with marker or zone suffixes,
    and weekday-prefixed) has its single trailing period dropped
    first, so it governs the same way; an impossible two-digit-year
    ordinal datetime
    ("26366 10:00:00 AM"), an out-of-range time ("26-074
    25:60:00"), a malformed suffix ("26074 10:30:00+99:99"), an
    unknown zone ("26074 10:30:00 XYZ"), or a malformed marker
    ("26074 10:30:00 XM") is left untouched so the gates
    quarantine it normally; the quality gates stay strict and see
    only the normalized value. A service_date
    in weekday-prefixed ISO form ("Sunday, 2026-03-15" or
    "Mon, 2026-03-16 10:30:00", the way email-style
    timestamps write dates) has its weekday label stripped
    on read and then normalizes the same way, so it
    governs; the weekday itself is not validated against
    the calendar date, while an impossible weekday-
    prefixed ISO date ("Monday, 2026-02-30") or a bogus
    weekday label ("Funday, 2026-03-15") is left untouched
    so the gates quarantine it normally. A service_date in
    weekday-prefixed slash form ("Sunday, 03/15/2026", "Mon,
    15/03/2026", or a weekday-prefixed slash datetime "Tues,
    03/16/2026 10:30:00", the way email-style timestamps write
    dates) has its weekday label stripped on read and then
    normalizes the same way as a plain slash date, with the
    same US-first order, so it governs; the weekday itself is
    not validated against the calendar date, while an
    impossible weekday-prefixed slash date ("Monday,
    02/30/2026") or a bogus weekday label ("Funday,
    03/15/2026") is left untouched so the gates quarantine
    it normally.
    """
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        header = [name.strip().lower() if name else name
                  for name in (reader.fieldnames or [])]
        reader.fieldnames = header
        missing = [col for col in REQUIRED_COLUMNS if col not in header]
        if missing:
            raise ValueError(
                f"claims CSV is missing required columns: "
                f"{', '.join(missing)}")
        rows = []
        for row in reader:
            cleaned = {key.strip(): (value.strip()
                                     if isinstance(value, str) else value)
                       for key, value in row.items() if key is not None}
            amount = cleaned.get("claim_amount")
            if isinstance(amount, str):
                cleaned["claim_amount"] = amount.replace(
                    "$", "").replace(",", "").strip()
            date = cleaned.get("service_date")
            # Tab separators inside the date field (spreadsheet
            # copy-paste): read each tab as a space so the value
            # normalizes exactly like its space-separated
            # equivalent below. The original is kept aside and
            # restored after the chain if the space form did
            # not normalize to a real ISO date, so an impossible
            # tabbed date stays untouched for the gates.
            tabbed_date = None
            if isinstance(date, str) and "\t" in date:
                tabbed_date = date
                date = date.replace("\t", " ")
                cleaned["service_date"] = date
            if isinstance(date, str) and "/" in date and not any(
                    month in date.lower() for month in
                    ("jan", "feb", "mar", "apr", "may", "jun",
                     "jul", "aug", "sep", "oct", "nov", "dec")):
                # A slash date carrying a month name
                # ("15/Mar/2026", "Mar/15/2026",
                # "2026/Mar/15") is NOT claimed here:
                # the numeric regexes below would fail
                # it, and the elif chain would then
                # never reach the month-name branch, so
                # every such form quarantined until now
                # (verified by probe before the fix:
                # 0 of 26 valid forms governed). The
                # exclusion uses the same month test as
                # the month-name dispatch below, so it
                # is exact — and no numeric slash form
                # can contain a month trigram (digits,
                # separators, AM/PM, zones, and weekday
                # names only), so nothing is lost.
                # Weekday-prefixed slash form: "Sunday, 03/15/2026"
                # or "Mon, 15/03/2026" — the weekday label is
                # dropped (it is not validated against the date)
                # and the remainder parses as a slash date. A
                # bogus label ("Funday, 03/15/2026") is not
                # stripped, so parsing fails and the gates
                # quarantine it normally, as does an impossible
                # weekday-prefixed date ("Monday, 02/30/2026").
                slash_date = re.sub(
                    r"^(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                    r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                    r"Thu|Fri|Sat|Sun)[,\s]+", "", date,
                    flags=re.IGNORECASE)
                # Trailing period after the year (or after the
                # time): "03/15/2026." or "03/15/2026 10:30:00.",
                # the way a date copied out of a sentence carries
                # its sentence-final period — strptime reads
                # "2026" but not "2026.", so every such form
                # quarantined until now (verified by probe before
                # the fix: 0 of 26 valid forms governed). A single
                # trailing period is dropped; a double period
                # ("03/15/2026..") drops to a single-period form
                # that still fails every format and quarantines,
                # and a period followed by anything else
                # ("03/15/2026.10:30:00", "03/15/2026. XYZ") is
                # not trailing and is left untouched. This runs
                # first in the slash branch — before the AM/PM
                # and timezone strips — so a period after a
                # marker or a suffix ("03/15/2026 10:30:00 AM.",
                # "03/15/2026 10:30:00 GMT.") leaves the marker
                # and the suffix at the end again and they strip
                # normally; an impossible "02/30/2026." date
                # still fails every format and quarantines
                # normally.
                slash_date = re.sub(r"\.$", "", slash_date)
                # AM/PM timezone-suffixed slash datetime:
                # "03/15/2026 10:30:00 AM Z" or
                # "03/15/2026T09:00:00 PM -04:00", the way
                # exports write zoned 12-hour slash timestamps
                # — the suffix trailing the marker (a "Z", a
                # well-formed numeric offset, or a named RFC 2822
                # zone such as "03/15/2026 10:30:00 AM GMT")
                # is dropped first so the marker strips normally
                # below; the suffix-before-marker order
                # ("03/15/2026 10:30:00Z AM") already governed
                # and still does, via the timezone branch
                # further down. A malformed suffix ("10:30:00 AM
                # +99:99") or an unknown zone ("10:30:00 AM XYZ")
                # is not stripped, so the marker does not strip
                # either and the gates quarantine it normally, as
                # does an impossible date carrying a valid suffix
                # ("02/30/2026 10:00:00 AM Z").
                slash_date = re.sub(
                    r"((?:AM|PM))\s+(Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                    r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)$",
                    r"\1", slash_date, flags=re.IGNORECASE)
                # Hour-only AM/PM slash datetime: "03/15/2026 10 AM"
                # or "15/03/2026 2 PM", the way human-written exports
                # write a slash datetime with only the hour on a
                # 12-hour clock — the hour is rewritten to a
                # minutes-bearing time ("10:00 AM") in the slash
                # branch, between the marker-suffix strip and the
                # marker strip, so the marker strip and the %H:%M
                # formats govern it the same way; only the date part
                # governs, so the hour itself needs no conversion.
                # Until now there was no rewrite here, so a two-digit
                # hour-only form governed only by accident — the
                # colon-less %H%M formats split "10" into hour 1,
                # minute 0 — and a one-digit hour ("1 AM") had no
                # format at all and quarantined, while an impossible
                # hour ("25 AM") split into hour 2, minute 5 and
                # governed (verified by probe before the fix: 27 of
                # 29 valid forms governed, 4 of 6 bad forms
                # quarantined). The separator before the hour must
                # be a space or a T, so a minutes component
                # ("10:30 AM") is never rewritten — the digits
                # there follow a colon, not a space or T — and a
                # timezone suffix before the marker ("10Z AM",
                # "10 +05:30 AM", "10 GMT AM") is kept with the
                # hour, with its spacing preserved, so the timezone
                # strip further down still drops it; the
                # marker-before-suffix order ("10 AM Z") already
                # reaches here stripped by the step above. A
                # malformed marker ("10 XM"), an unknown zone
                # ("10 AM XYZ"), or an impossible hour ("25 AM",
                # rewritten to "25:00 AM" and then failing %H)
                # still quarantines normally, as does an impossible
                # date carrying a valid hour-only time
                # ("02/30/2026 10 AM").
                slash_date = re.sub(
                    r"([ T])(\d{1,2})(\s*)(Z|[+-](?:0\d|1[0-4]):?"
                    r"[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|"
                    r"MDT|PST|PDT)?(\s*)(AM|PM)$",
                    r"\1\2:00\3\4\5\6", slash_date,
                    flags=re.IGNORECASE)
                # AM/PM slash datetime: "03/15/2026 10:30:00 AM"
                # or "15/03/2026 02:30 PM", the way exports write
                # slash datetimes on a 12-hour clock — the marker
                # (spaced or attached, either case) is dropped
                # and the remainder parses as a slash datetime;
                # only the date part governs, so the hour itself
                # needs no conversion. A malformed marker
                # ("10:30:00 XM") is not stripped, so parsing
                # fails and the gates quarantine it normally, as
                # does an impossible AM/PM datetime ("02/30/2026
                # 10:00:00 AM").
                slash_date = re.sub(
                    r"\s*(?:AM|PM)$", "", slash_date,
                    flags=re.IGNORECASE).rstrip()
                # Two-digit-year slash form: "03/15/26" or
                # "15/03/26", the way legacy exports write dates
                # — the two-digit year follows Python's %y pivot
                # (00-68 read as 2000-2068, 69-99 as 1969-1999).
                # The US form is tried first, mirroring the
                # four-digit rule, so only an unambiguous
                # day-first date reaches the DD/MM/YY attempt; a
                # leading component above 12 therefore reads
                # day-first ("26/03/15" governs as 2015-03-26)
                # and there is no separate year-first two-digit
                # form. A four-digit year never reaches the %y
                # formats: %Y matches it first, and %y fails on
                # it (it consumes two digits, then expects "/").
                for fmt in ("%m/%d/%Y", "%Y/%m/%d", "%d/%m/%Y",
                            "%m/%d/%y", "%d/%m/%y"):
                    try:
                        cleaned["service_date"] = datetime.strptime(
                            slash_date, fmt).strftime("%Y-%m-%d")
                        break
                    except ValueError:
                        continue
                if cleaned["service_date"] == date:
                    # Slash datetime: same date orders, plus a
                    # space- or "T"-separated time part, which is
                    # dropped — only the date part governs. A
                    # colon-less time ("03/15/2026T103000",
                    # "03/15/2026 1030", the way
                    # compact-timestamp exports write slash
                    # datetimes) normalizes the same way: the
                    # %H%M%S / %H%M formats below parse the
                    # colon-less time, six-digit and no-seconds,
                    # T- and space-separated alike. Until now
                    # the list had no colon-less alternative, so
                    # every such form quarantined (verified by
                    # probe before the fix: 0 of 42 forms
                    # governed). A short colon-less time
                    # ("03/15/2026T10300z") still governs —
                    # strptime reads one- or two-digit time
                    # components, the same leniency the colon
                    # forms already carry, and only the date
                    # part governs. A fractional no-seconds form
                    # ("03/15/2026T1030.123z") governs the same
                    # way via %H%M%S.%f, unlike the hyphen
                    # family where the strict guard quarantines
                    # it by design.
                    for fmt in ("%m/%d/%Y %H:%M:%S",
                                "%m/%d/%Y %H:%M",
                                "%m/%d/%Y %H:%M:%S.%f",
                                "%m/%d/%YT%H:%M:%S",
                                "%m/%d/%YT%H:%M",
                                "%m/%d/%YT%H:%M:%S.%f",
                                "%Y/%m/%d %H:%M:%S",
                                "%Y/%m/%d %H:%M",
                                "%Y/%m/%d %H:%M:%S.%f",
                                "%Y/%m/%dT%H:%M:%S",
                                "%Y/%m/%dT%H:%M:%S.%f",
                                "%d/%m/%Y %H:%M:%S",
                                "%d/%m/%Y %H:%M",
                                "%d/%m/%Y %H:%M:%S.%f",
                                "%d/%m/%YT%H:%M:%S",
                                "%d/%m/%YT%H:%M:%S.%f",
                                "%m/%d/%y %H:%M:%S",
                                "%m/%d/%y %H:%M",
                                "%m/%d/%y %H:%M:%S.%f",
                                "%m/%d/%yT%H:%M:%S",
                                "%m/%d/%yT%H:%M",
                                "%m/%d/%yT%H:%M:%S.%f",
                                "%d/%m/%y %H:%M:%S",
                                "%d/%m/%y %H:%M",
                                "%d/%m/%y %H:%M:%S.%f",
                                "%d/%m/%yT%H:%M:%S",
                                "%d/%m/%yT%H:%M:%S.%f",
                                "%m/%d/%YT%H%M%S",
                                "%m/%d/%YT%H%M",
                                "%m/%d/%YT%H%M%S.%f",
                                "%m/%d/%Y %H%M%S",
                                "%m/%d/%Y %H%M",
                                "%m/%d/%Y %H%M%S.%f",
                                "%Y/%m/%dT%H%M%S",
                                "%Y/%m/%dT%H%M",
                                "%Y/%m/%dT%H%M%S.%f",
                                "%Y/%m/%d %H%M%S",
                                "%Y/%m/%d %H%M",
                                "%Y/%m/%d %H%M%S.%f",
                                "%d/%m/%YT%H%M%S",
                                "%d/%m/%YT%H%M",
                                "%d/%m/%YT%H%M%S.%f",
                                "%d/%m/%Y %H%M%S",
                                "%d/%m/%Y %H%M",
                                "%d/%m/%Y %H%M%S.%f",
                                "%m/%d/%yT%H%M%S",
                                "%m/%d/%yT%H%M",
                                "%m/%d/%yT%H%M%S.%f",
                                "%m/%d/%y %H%M%S",
                                "%m/%d/%y %H%M",
                                "%m/%d/%y %H%M%S.%f",
                                "%d/%m/%yT%H%M%S",
                                "%d/%m/%yT%H%M",
                                "%d/%m/%yT%H%M%S.%f",
                                "%d/%m/%y %H%M%S",
                                "%d/%m/%y %H%M",
                                "%d/%m/%y %H%M%S.%f",
                                "%m/%d/%Y T%H%M%S",
                                "%m/%d/%Y T%H%M",
                                "%m/%d/%Y T%H%M%S.%f",
                                "%Y/%m/%d T%H%M%S",
                                "%Y/%m/%d T%H%M",
                                "%Y/%m/%d T%H%M%S.%f",
                                "%d/%m/%Y T%H%M%S",
                                "%d/%m/%Y T%H%M",
                                "%d/%m/%Y T%H%M%S.%f",
                                "%m/%d/%y T%H%M%S",
                                "%m/%d/%y T%H%M",
                                "%m/%d/%y T%H%M%S.%f",
                                "%d/%m/%y T%H%M%S",
                                "%d/%m/%y T%H%M",
                                "%d/%m/%y T%H%M%S.%f",
                                "%m/%d/%Y T%H:%M:%S",
                                "%m/%d/%Y T%H:%M",
                                "%m/%d/%Y T%H:%M:%S.%f",
                                "%Y/%m/%d T%H:%M:%S",
                                "%Y/%m/%d T%H:%M",
                                "%Y/%m/%d T%H:%M:%S.%f",
                                "%d/%m/%Y T%H:%M:%S",
                                "%d/%m/%Y T%H:%M",
                                "%d/%m/%Y T%H:%M:%S.%f",
                                "%m/%d/%y T%H:%M:%S",
                                "%m/%d/%y T%H:%M",
                                "%m/%d/%y T%H:%M:%S.%f",
                                "%d/%m/%y T%H:%M:%S",
                                "%d/%m/%y T%H:%M",
                                "%d/%m/%y T%H:%M:%S.%f"):
                        try:
                            cleaned["service_date"] = datetime.strptime(
                                slash_date, fmt).strftime("%Y-%m-%d")
                            break
                        except ValueError:
                            continue
                    if cleaned["service_date"] == date:
                        # Timezone-suffixed slash datetime:
                        # "03/15/2026 10:30:00Z" or
                        # "03/15/2026T09:00:00-04:00", the way
                        # API and EHR exports write slash
                        # datetimes with a zone — the suffix is
                        # stripped (a trailing "Z", a
                        # well-formed numeric offset, hours
                        # 00-14, minutes 00-59, colon optional,
                        # or a named RFC 2822 zone such as
                        # "03/15/2026 10:30:00 GMT", the way
                        # email headers write zoned slash
                        # timestamps) and the date part governs;
                        # a lowercase "z" reads as "Z" here, so
                        # "03/15/2026 10:30:00z" strips the same
                        # way. The offset itself is not converted.
                        # Only the RFC 2822 obsolete-zone list
                        # plus UTC is accepted (UT, GMT, UTC,
                        # EST, EDT, CST, CDT, MST, MDT, PST,
                        # PDT), so an unknown zone ("03/15/2026
                        # 10:30:00 XYZ") is left in place and the
                        # gates quarantine it normally. This step
                        # is also what catches the
                        # suffix-before-marker order ("03/15/2026
                        # 10:30:00 GMT AM"), where the marker
                        # strip above runs first and leaves the
                        # zone at the end. A space-separated
                        # suffix ("03/15/2026 10:30:00 +05:00"
                        # or "03/15/2026 10:30:00 Z", the way
                        # API and EHR exports write zoned slash
                        # timestamps with a space before the zone)
                        # strips the same way, and the separating
                        # space goes with it — stripping the suffix
                        # alone leaves a trailing space that
                        # strptime rejects, so the space-separated
                        # form quarantined until now while the
                        # attached form governed. A malformed
                        # suffix ("+99:99") or an unknown zone is
                        # left in place so parsing fails and the
                        # gates quarantine it normally, as does
                        # an impossible date carrying a valid
                        # suffix ("02/30/2026 10:00:00Z").
                        tz_stripped = slash_date
                        if tz_stripped.endswith(("Z", "z")):
                            tz_stripped = tz_stripped[:-1]
                        else:
                            suffix = re.search(
                                r"([+-](?:0\d|1[0-4]):?[0-5]\d)$",
                                tz_stripped)
                            if suffix is not None:
                                tz_stripped = tz_stripped[:-len(
                                    suffix.group(1))]
                            else:
                                named = re.search(
                                    r"\s+(?:UT|GMT|UTC|EST|EDT|CST|"
                                    r"CDT|MST|MDT|PST|PDT)$",
                                    tz_stripped,
                                    flags=re.IGNORECASE)
                                if named is not None:
                                    tz_stripped = tz_stripped[:-len(
                                        named.group(0))]
                        tz_stripped = tz_stripped.rstrip()
                        if tz_stripped != slash_date:
                            for fmt in ("%m/%d/%Y %H:%M:%S",
                                        "%m/%d/%Y %H:%M",
                                        "%m/%d/%Y %H:%M:%S.%f",
                                        "%m/%d/%YT%H:%M:%S",
                                        "%m/%d/%YT%H:%M",
                                        "%m/%d/%YT%H:%M:%S.%f",
                                        "%Y/%m/%d %H:%M:%S",
                                        "%Y/%m/%d %H:%M",
                                        "%Y/%m/%d %H:%M:%S.%f",
                                        "%Y/%m/%dT%H:%M:%S",
                                        "%Y/%m/%dT%H:%M:%S.%f",
                                        "%d/%m/%Y %H:%M:%S",
                                        "%d/%m/%Y %H:%M",
                                        "%d/%m/%Y %H:%M:%S.%f",
                                        "%d/%m/%YT%H:%M:%S",
                                        "%d/%m/%YT%H:%M:%S.%f",
                                        "%m/%d/%y %H:%M:%S",
                                        "%m/%d/%y %H:%M",
                                        "%m/%d/%y %H:%M:%S.%f",
                                        "%m/%d/%yT%H:%M:%S",
                                        "%m/%d/%yT%H:%M",
                                        "%m/%d/%yT%H:%M:%S.%f",
                                        "%d/%m/%y %H:%M:%S",
                                        "%d/%m/%y %H:%M",
                                        "%d/%m/%y %H:%M:%S.%f",
                                        "%d/%m/%yT%H:%M:%S",
                                        "%d/%m/%yT%H:%M:%S.%f",
                                        "%m/%d/%YT%H%M%S",
                                        "%m/%d/%YT%H%M",
                                        "%m/%d/%YT%H%M%S.%f",
                                        "%m/%d/%Y %H%M%S",
                                        "%m/%d/%Y %H%M",
                                        "%m/%d/%Y %H%M%S.%f",
                                        "%Y/%m/%dT%H%M%S",
                                        "%Y/%m/%dT%H%M",
                                        "%Y/%m/%dT%H%M%S.%f",
                                        "%Y/%m/%d %H%M%S",
                                        "%Y/%m/%d %H%M",
                                        "%Y/%m/%d %H%M%S.%f",
                                        "%d/%m/%YT%H%M%S",
                                        "%d/%m/%YT%H%M",
                                        "%d/%m/%YT%H%M%S.%f",
                                        "%d/%m/%Y %H%M%S",
                                        "%d/%m/%Y %H%M",
                                        "%d/%m/%Y %H%M%S.%f",
                                        "%m/%d/%yT%H%M%S",
                                        "%m/%d/%yT%H%M",
                                        "%m/%d/%yT%H%M%S.%f",
                                        "%m/%d/%y %H%M%S",
                                        "%m/%d/%y %H%M",
                                        "%m/%d/%y %H%M%S.%f",
                                        "%d/%m/%yT%H%M%S",
                                        "%d/%m/%yT%H%M",
                                        "%d/%m/%yT%H%M%S.%f",
                                        "%d/%m/%y %H%M%S",
                                        "%d/%m/%y %H%M",
                                        "%d/%m/%y %H%M%S.%f",
                                        "%m/%d/%Y T%H%M%S",
                                        "%m/%d/%Y T%H%M",
                                        "%m/%d/%Y T%H%M%S.%f",
                                        "%Y/%m/%d T%H%M%S",
                                        "%Y/%m/%d T%H%M",
                                        "%Y/%m/%d T%H%M%S.%f",
                                        "%d/%m/%Y T%H%M%S",
                                        "%d/%m/%Y T%H%M",
                                        "%d/%m/%Y T%H%M%S.%f",
                                        "%m/%d/%y T%H%M%S",
                                        "%m/%d/%y T%H%M",
                                        "%m/%d/%y T%H%M%S.%f",
                                        "%d/%m/%y T%H%M%S",
                                        "%d/%m/%y T%H%M",
                                        "%d/%m/%y T%H%M%S.%f",
                                        "%m/%d/%Y T%H:%M:%S",
                                        "%m/%d/%Y T%H:%M",
                                        "%m/%d/%Y T%H:%M:%S.%f",
                                        "%Y/%m/%d T%H:%M:%S",
                                        "%Y/%m/%d T%H:%M",
                                        "%Y/%m/%d T%H:%M:%S.%f",
                                        "%d/%m/%Y T%H:%M:%S",
                                        "%d/%m/%Y T%H:%M",
                                        "%d/%m/%Y T%H:%M:%S.%f",
                                        "%m/%d/%y T%H:%M:%S",
                                        "%m/%d/%y T%H:%M",
                                        "%m/%d/%y T%H:%M:%S.%f",
                                        "%d/%m/%y T%H:%M:%S",
                                        "%d/%m/%y T%H:%M",
                                        "%d/%m/%y T%H:%M:%S.%f"):
                                try:
                                    cleaned["service_date"] = (
                                        datetime.strptime(
                                            tz_stripped,
                                            fmt).strftime("%Y-%m-%d"))
                                    break
                                except ValueError:
                                    continue
                # else: not a real calendar date in any slash
                # form: left untouched, gates quarantine it.
                # The US form is tried first, so only an
                # unambiguous day-first date (first component
                # above 12) reaches the DD/MM/YYYY attempt.
            elif isinstance(date, str) and (
                    (re.match(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                        r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                        r"Thu|Fri|Sat|Sun)[,\s]+)?\d{4}\.",
                        date, flags=re.IGNORECASE)
                     and not any(
                        month in date.lower() for month in
                        ("jan", "feb", "mar", "apr", "may", "jun",
                         "jul", "aug", "sep", "oct", "nov", "dec")))
                    or re.match(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                        r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                        r"Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}\.\d{1,2}\.\d{2}(?:[ T]|\.?$)",
                        date, flags=re.IGNORECASE)
                    or re.match(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                        r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                        r"Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}\.\d{1,2}\.\d{4}(?:[ T]|\.?$)",
                        date, flags=re.IGNORECASE)):
                # Dot-separated form only: the branch claims
                # year-first dot dates ("2026.03.15", optionally
                # weekday-prefixed) — but NOT a year-first dot
                # date carrying a month name ("2026.Mar.15"):
                # the numeric formats below would fail it, and
                # the elif chain would then never reach the
                # month-name branch, so every such form
                # quarantined until now (verified by probe before
                # the fix: 0 of 5 valid year-first forms governed,
                # while the day-first twin "15.Mar.2026" already
                # governed through the month-name branch — the
                # same class of dispatch bug the slash branch
                # fixed the same way). The exclusion uses the
                # same month test as the month-name dispatch
                # below, so it is exact — and no numeric dot
                # form can contain a month trigram (digits,
                # separators, AM/PM, zones, and weekday names
                # only), so nothing is lost. Two-digit-year dot
                # dates
                # ("03.15.26", "15.03.26", optionally
                # weekday-prefixed or carrying a time part), and
                # four-digit-year non-year-first dot dates
                # ("03.15.2026", "15.03.2026", optionally
                # weekday-prefixed or carrying a time part), not
                # every value carrying a dot — a fractional second
                # in another family ("03-15-2026 10:30:00.123Z",
                # "2026-03-15T09:00:00.123Z") must fall through
                # to its own branch instead of being claimed
                # here and left unparseable. The two-digit-year
                # guard requires the two-digit year to be
                # followed by the end of the value or a space or
                # "T", and the four-digit-year guard requires
                # the same after its four-digit year, so a
                # fractional second in another family is still
                # not claimed by either.
                # weekday-prefixed dot form ("Sunday, 2026.03.15"
                # or "Mon, 2026.03.16") has its weekday label
                # dropped (it is not validated against the date)
                # and the remainder parses as a dot-separated
                # date. A bogus label ("Funday, 2026.03.15") is
                # not stripped, so parsing fails and the gates
                # quarantine it normally, as does an impossible
                # weekday-prefixed date ("Monday, 2026.02.30").
                dot_date = re.sub(
                    r"^(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                    r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                    r"Thu|Fri|Sat|Sun)[,\s]+", "", date,
                    flags=re.IGNORECASE)
                # Trailing period after the year (or after the
                # time): "2026.03.15." or "2026.03.15 10:30:00.",
                # the way a date copied out of a sentence carries
                # its sentence-final period — strptime reads
                # "2026" but not "2026.", so every such form
                # quarantined until now (verified by probe before
                # the fix: 0 of 29 valid dot, underscore, and
                # numeric hyphen forms governed). A single
                # trailing period is dropped; a double period
                # ("2026.03.15..") drops to a single-period form
                # that still fails every format and quarantines,
                # and a period followed by anything else
                # ("2026.03.15.10:30:00", "2026.03.15. XYZ") is
                # not trailing and is left untouched. This runs
                # first in the dot branch — before the AM/PM
                # and timezone strips — so a period after a
                # marker or a suffix ("2026.03.15 10:30:00 AM.",
                # "2026.03.15 10:30:00 GMT.") leaves the marker
                # and the suffix at the end again and they strip
                # normally; an impossible "2026.02.30." date
                # still fails every format and quarantines
                # normally. The two non-year-first guard arms
                # above widen the same way, admitting an
                # optional trailing period after the year, so a
                # bare "03.15.2026." is claimed here instead of
                # falling through to quarantine.
                dot_date = re.sub(r"\.$", "", dot_date)
                # AM/PM timezone-suffixed dot datetime:
                # "2026.03.15 10:30:00 AM Z" or
                # "2026.03.15T09:00:00 PM -04:00", the way
                # exports write zoned 12-hour dot timestamps
                # — the suffix trailing the marker (a "Z", a
                # well-formed numeric offset, or a named RFC
                # 2822 zone such as "2026.03.15 10:30:00 AM
                # GMT") is dropped first so the marker strips
                # normally below; the suffix-before-marker order
                # ("2026.03.15 10:30:00Z AM") already governed
                # and still does, via the timezone branch
                # further down. A malformed suffix ("10:30:00
                # AM +99:99") or an unknown zone ("10:30:00 AM
                # XYZ") is not stripped, so the marker does not
                # strip either and the gates quarantine it
                # normally, as does an impossible date carrying
                # a valid suffix ("2026.02.30 10:00:00 AM Z").
                dot_date = re.sub(
                    r"((?:AM|PM))\s+(Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                    r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)$",
                    r"\1", dot_date, flags=re.IGNORECASE)
                # Hour-only AM/PM dot datetime: "2026.03.15 10 AM"
                # or "03.15.2026 2 PM", the way human-written exports
                # write a dot datetime with only the hour on a
                # 12-hour clock — the hour is rewritten to a
                # minutes-bearing time ("10:00 AM") in the dot
                # branch, between the marker-suffix strip and the
                # marker strip, so the marker strip and the %H:%M
                # formats govern it the same way; only the date part
                # governs, so the hour itself needs no conversion.
                # Until now there was no rewrite here, so a two-digit
                # hour-only form governed only by accident — the
                # colon-less %H%M formats split "10" into hour 1,
                # minute 0 — and a one-digit hour ("1 AM") had no
                # format at all and quarantined, while an impossible
                # hour ("25 AM") split into hour 2, minute 5 and
                # governed (verified by probe before the fix: 27 of
                # 29 valid forms governed, 4 of 6 bad forms
                # quarantined). The separator before the hour must
                # be a space or a T, so a minutes component
                # ("10:30 AM") is never rewritten — the digits
                # there follow a colon, not a space or T — and a
                # timezone suffix before the marker ("10Z AM",
                # "10 +05:30 AM", "10 GMT AM") is kept with the
                # hour, with its spacing preserved, so the timezone
                # strip further down still drops it; the
                # marker-before-suffix order ("10 AM Z") already
                # reaches here stripped by the step above. A
                # malformed marker ("10 XM"), an unknown zone
                # ("10 AM XYZ"), or an impossible hour ("25 AM",
                # rewritten to "25:00 AM" and then failing %H)
                # still quarantines normally, as does an impossible
                # date carrying a valid hour-only time
                # ("2026.02.30 10 AM").
                dot_date = re.sub(
                    r"([ T])(\d{1,2})(\s*)(Z|[+-](?:0\d|1[0-4]):?"
                    r"[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|"
                    r"MDT|PST|PDT)?(\s*)(AM|PM)$",
                    r"\1\2:00\3\4\5\6", dot_date,
                    flags=re.IGNORECASE)
                # AM/PM dot datetime: "2026.03.15 10:30:00 AM"
                # or "2026.03.15 10:30:00.123 AM", the way
                # exports write dot datetimes on a 12-hour
                # clock — the marker (spaced or attached,
                # either case) is dropped and the remainder
                # parses as a dot datetime; only the date part
                # governs, so the hour itself needs no
                # conversion. A malformed marker
                # ("10:30:00 XM") is not stripped, so parsing
                # fails and the gates quarantine it normally,
                # as does an impossible AM/PM datetime
                # ("2026.02.30 10:00:00 AM").
                dot_date = re.sub(
                    r"\s*(?:AM|PM)$", "", dot_date,
                    flags=re.IGNORECASE).rstrip()
                # Two-digit-year dot form: "03.15.26" or
                # "15.03.26", the way legacy exports write dates
                # — the two-digit year follows Python's %y pivot
                # (00-68 read as 2000-2068, 69-99 as 1969-1999).
                # The US form is tried first, mirroring the
                # four-digit rule, so only an unambiguous
                # day-first date reaches the DD.MM.YY attempt; a
                # leading component above 12 therefore reads
                # day-first ("26.03.15" governs as 2015-03-26)
                # and there is no separate year-first two-digit
                # form. A four-digit year never reaches the %y
                # formats: %Y matches it first, and %y fails on
                # it (it consumes two digits, then expects ".").
                # Four-digit-year non-year-first dot form:
                # "03.15.2026" or "15.03.2026", the way some
                # exports write dot dates with the year last —
                # the same US-first order holds, so only an
                # unambiguous day-first date reaches the
                # DD.MM.YYYY attempt; a leading component above
                # 12 therefore reads day-first ("26.03.2015"
                # governs as 2015-03-26).
                for fmt in ("%Y.%m.%d", "%m.%d.%y", "%d.%m.%y",
                            "%m.%d.%Y", "%d.%m.%Y"):
                    try:
                        cleaned["service_date"] = datetime.strptime(
                            dot_date, fmt).strftime("%Y-%m-%d")
                        break
                    except ValueError:
                        continue
                if cleaned["service_date"] == date:
                    # Dot-separated datetime: "2026.03.15 10:30:00"
                    # or "2026.03.15T09:00:00", the way some
                    # exports write dot dates with a time stamp
                    # — the date part governs, the time part is
                    # dropped. An impossible dot datetime (e.g.
                    # "2026.02.30 10:00:00") or a garbage time
                    # part fails every format and is left
                    # untouched so the gates quarantine it.
                    # Two-digit-year dot datetimes ("03.15.26
                    # 10:30:00", fractional and timezone-suffixed
                    # forms included) normalize to their date part
                    # the same way. Four-digit-year non-year-first
                    # dot datetimes ("03.15.2026 10:30:00",
                    # fractional and timezone-suffixed forms
                    # included) normalize to their date part the
                    # same way, with the same US-first order. A
                    # colon-less time ("2026.03.15T103000",
                    # "2026.03.15 1030", the way
                    # compact-timestamp exports write dot
                    # datetimes) normalizes the same way: the
                    # %H%M%S / %H%M formats below parse the
                    # colon-less time, six-digit and no-seconds,
                    # T- and space-separated alike. Until now
                    # the list had no colon-less alternative, so
                    # every such form quarantined (verified by
                    # probe before the fix: 0 of 5 forms
                    # governed). A short colon-less time
                    # ("2026.03.15T10300z") still governs —
                    # strptime reads one- or two-digit time
                    # components, the same leniency the colon
                    # forms already carry, and only the date
                    # part governs. A fractional no-seconds form
                    # ("2026.03.15T1030.123z") governs the same
                    # way via %H%M%S.%f, unlike the hyphen
                    # family where the strict guard quarantines
                    # it by design.
                    for fmt in ("%Y.%m.%d %H:%M:%S",
                                "%Y.%m.%d %H:%M",
                                "%Y.%m.%d %H:%M:%S.%f",
                                "%Y.%m.%dT%H:%M:%S",
                                "%Y.%m.%dT%H:%M",
                                "%Y.%m.%dT%H:%M:%S.%f",
                                "%m.%d.%y %H:%M:%S",
                                "%m.%d.%y %H:%M",
                                "%m.%d.%y %H:%M:%S.%f",
                                "%m.%d.%yT%H:%M:%S",
                                "%m.%d.%yT%H:%M",
                                "%m.%d.%yT%H:%M:%S.%f",
                                "%d.%m.%y %H:%M:%S",
                                "%d.%m.%y %H:%M",
                                "%d.%m.%y %H:%M:%S.%f",
                                "%d.%m.%yT%H:%M:%S",
                                "%d.%m.%yT%H:%M",
                                "%d.%m.%yT%H:%M:%S.%f",
                                "%m.%d.%Y %H:%M:%S",
                                "%m.%d.%Y %H:%M",
                                "%m.%d.%Y %H:%M:%S.%f",
                                "%m.%d.%YT%H:%M:%S",
                                "%m.%d.%YT%H:%M",
                                "%m.%d.%YT%H:%M:%S.%f",
                                "%d.%m.%Y %H:%M:%S",
                                "%d.%m.%Y %H:%M",
                                "%d.%m.%Y %H:%M:%S.%f",
                                "%d.%m.%YT%H:%M:%S",
                                "%d.%m.%YT%H:%M",
                                "%d.%m.%YT%H:%M:%S.%f",
                                "%Y.%m.%dT%H%M%S",
                                "%Y.%m.%dT%H%M",
                                "%Y.%m.%dT%H%M%S.%f",
                                "%Y.%m.%d %H%M%S",
                                "%Y.%m.%d %H%M",
                                "%Y.%m.%d %H%M%S.%f",
                                "%m.%d.%yT%H%M%S",
                                "%m.%d.%yT%H%M",
                                "%m.%d.%yT%H%M%S.%f",
                                "%m.%d.%y %H%M%S",
                                "%m.%d.%y %H%M",
                                "%m.%d.%y %H%M%S.%f",
                                "%d.%m.%yT%H%M%S",
                                "%d.%m.%yT%H%M",
                                "%d.%m.%yT%H%M%S.%f",
                                "%d.%m.%y %H%M%S",
                                "%d.%m.%y %H%M",
                                "%d.%m.%y %H%M%S.%f",
                                "%m.%d.%YT%H%M%S",
                                "%m.%d.%YT%H%M",
                                "%m.%d.%YT%H%M%S.%f",
                                "%m.%d.%Y %H%M%S",
                                "%m.%d.%Y %H%M",
                                "%m.%d.%Y %H%M%S.%f",
                                "%d.%m.%YT%H%M%S",
                                "%d.%m.%YT%H%M",
                                "%d.%m.%YT%H%M%S.%f",
                                "%d.%m.%Y %H%M%S",
                                "%d.%m.%Y %H%M",
                                "%d.%m.%Y %H%M%S.%f",
                                "%Y.%m.%d T%H%M%S",
                                "%Y.%m.%d T%H%M",
                                "%Y.%m.%d T%H%M%S.%f",
                                "%m.%d.%y T%H%M%S",
                                "%m.%d.%y T%H%M",
                                "%m.%d.%y T%H%M%S.%f",
                                "%d.%m.%y T%H%M%S",
                                "%d.%m.%y T%H%M",
                                "%d.%m.%y T%H%M%S.%f",
                                "%m.%d.%Y T%H%M%S",
                                "%m.%d.%Y T%H%M",
                                "%m.%d.%Y T%H%M%S.%f",
                                "%d.%m.%Y T%H%M%S",
                                "%d.%m.%Y T%H%M",
                                "%d.%m.%Y T%H%M%S.%f",
                                "%Y.%m.%d T%H:%M:%S",
                                "%Y.%m.%d T%H:%M",
                                "%Y.%m.%d T%H:%M:%S.%f",
                                "%m.%d.%y T%H:%M:%S",
                                "%m.%d.%y T%H:%M",
                                "%m.%d.%y T%H:%M:%S.%f",
                                "%d.%m.%y T%H:%M:%S",
                                "%d.%m.%y T%H:%M",
                                "%d.%m.%y T%H:%M:%S.%f",
                                "%m.%d.%Y T%H:%M:%S",
                                "%m.%d.%Y T%H:%M",
                                "%m.%d.%Y T%H:%M:%S.%f",
                                "%d.%m.%Y T%H:%M:%S",
                                "%d.%m.%Y T%H:%M",
                                "%d.%m.%Y T%H:%M:%S.%f"):
                        try:
                            cleaned["service_date"] = datetime.strptime(
                                dot_date, fmt).strftime("%Y-%m-%d")
                            break
                        except ValueError:
                            continue
                    if cleaned["service_date"] == date:
                        # Timezone-suffixed dot datetime:
                        # "2026.03.15 10:30:00Z" or
                        # "2026.03.15T09:00:00-04:00", the way
                        # API and EHR exports write dot
                        # datetimes with a zone — the suffix is
                        # stripped (a trailing "Z", a
                        # well-formed numeric offset, hours
                        # 00-14, minutes 00-59, colon optional,
                        # or a named RFC 2822 zone such as
                        # "2026.03.15 10:30:00 GMT", the way
                        # email headers write zoned dot
                        # timestamps) and the date part governs;
                        # the offset itself is not converted. A
                        # lowercase "z" reads as "Z" here, so
                        # "2026.03.15 10:30:00z" strips the same
                        # way. Only the RFC 2822 obsolete-zone list
                        # plus UTC is accepted (UT, GMT, UTC,
                        # EST, EDT, CST, CDT, MST, MDT, PST,
                        # PDT), so an unknown zone ("2026.03.15
                        # 10:30:00 XYZ") is left in place and the
                        # gates quarantine it normally. A
                        # space-separated suffix ("2026.03.15
                        # 10:30:00 +05:00" or "2026.03.15
                        # 10:30:00 Z", the way API and EHR
                        # exports write zoned dot timestamps
                        # with a space before the zone) strips
                        # the same way, and the separating space
                        # goes with it — stripping the suffix
                        # alone leaves a trailing space that
                        # strptime rejects, so the space-separated
                        # form quarantined until now while the
                        # attached form governed. A malformed
                        # suffix ("+99:99") is left in place so
                        # parsing fails and the gates quarantine
                        # it normally, as does an impossible date
                        # carrying a valid suffix
                        # ("2026.02.30 10:00:00Z").
                        tz_stripped = dot_date
                        if tz_stripped.endswith(("Z", "z")):
                            tz_stripped = tz_stripped[:-1]
                        else:
                            suffix = re.search(
                                r"([+-](?:0\d|1[0-4]):?[0-5]\d)$",
                                tz_stripped)
                            if suffix is not None:
                                tz_stripped = tz_stripped[:-len(
                                    suffix.group(1))]
                            else:
                                named = re.search(
                                    r"\s+(?:UT|GMT|UTC|EST|EDT|CST|"
                                    r"CDT|MST|MDT|PST|PDT)$",
                                    tz_stripped,
                                    flags=re.IGNORECASE)
                                if named is not None:
                                    tz_stripped = tz_stripped[:-len(
                                        named.group(0))]
                        tz_stripped = tz_stripped.rstrip()
                        if tz_stripped != dot_date:
                            for fmt in ("%Y.%m.%d %H:%M:%S",
                                        "%Y.%m.%d %H:%M",
                                        "%Y.%m.%d %H:%M:%S.%f",
                                        "%Y.%m.%dT%H:%M:%S",
                                        "%Y.%m.%dT%H:%M",
                                        "%Y.%m.%dT%H:%M:%S.%f",
                                        "%m.%d.%y %H:%M:%S",
                                        "%m.%d.%y %H:%M",
                                        "%m.%d.%y %H:%M:%S.%f",
                                        "%m.%d.%yT%H:%M:%S",
                                        "%m.%d.%yT%H:%M",
                                        "%m.%d.%yT%H:%M:%S.%f",
                                        "%d.%m.%y %H:%M:%S",
                                        "%d.%m.%y %H:%M",
                                        "%d.%m.%y %H:%M:%S.%f",
                                        "%d.%m.%yT%H:%M:%S",
                                        "%d.%m.%yT%H:%M",
                                        "%d.%m.%yT%H:%M:%S.%f",
                                        "%m.%d.%Y %H:%M:%S",
                                        "%m.%d.%Y %H:%M",
                                        "%m.%d.%Y %H:%M:%S.%f",
                                        "%m.%d.%YT%H:%M:%S",
                                        "%m.%d.%YT%H:%M",
                                        "%m.%d.%YT%H:%M:%S.%f",
                                        "%d.%m.%Y %H:%M:%S",
                                        "%d.%m.%Y %H:%M",
                                        "%d.%m.%Y %H:%M:%S.%f",
                                        "%d.%m.%YT%H:%M:%S",
                                        "%d.%m.%YT%H:%M",
                                        "%d.%m.%YT%H:%M:%S.%f",
                                        "%Y.%m.%dT%H%M%S",
                                        "%Y.%m.%dT%H%M",
                                        "%Y.%m.%dT%H%M%S.%f",
                                        "%Y.%m.%d %H%M%S",
                                        "%Y.%m.%d %H%M",
                                        "%Y.%m.%d %H%M%S.%f",
                                        "%m.%d.%yT%H%M%S",
                                        "%m.%d.%yT%H%M",
                                        "%m.%d.%yT%H%M%S.%f",
                                        "%m.%d.%y %H%M%S",
                                        "%m.%d.%y %H%M",
                                        "%m.%d.%y %H%M%S.%f",
                                        "%d.%m.%yT%H%M%S",
                                        "%d.%m.%yT%H%M",
                                        "%d.%m.%yT%H%M%S.%f",
                                        "%d.%m.%y %H%M%S",
                                        "%d.%m.%y %H%M",
                                        "%d.%m.%y %H%M%S.%f",
                                        "%m.%d.%YT%H%M%S",
                                        "%m.%d.%YT%H%M",
                                        "%m.%d.%YT%H%M%S.%f",
                                        "%m.%d.%Y %H%M%S",
                                        "%m.%d.%Y %H%M",
                                        "%m.%d.%Y %H%M%S.%f",
                                        "%d.%m.%YT%H%M%S",
                                        "%d.%m.%YT%H%M",
                                        "%d.%m.%YT%H%M%S.%f",
                                        "%d.%m.%Y %H%M%S",
                                        "%d.%m.%Y %H%M",
                                        "%d.%m.%Y %H%M%S.%f",
                                        "%Y.%m.%d T%H%M%S",
                                        "%Y.%m.%d T%H%M",
                                        "%Y.%m.%d T%H%M%S.%f",
                                        "%m.%d.%y T%H%M%S",
                                        "%m.%d.%y T%H%M",
                                        "%m.%d.%y T%H%M%S.%f",
                                        "%d.%m.%y T%H%M%S",
                                        "%d.%m.%y T%H%M",
                                        "%d.%m.%y T%H%M%S.%f",
                                        "%m.%d.%Y T%H%M%S",
                                        "%m.%d.%Y T%H%M",
                                        "%m.%d.%Y T%H%M%S.%f",
                                        "%d.%m.%Y T%H%M%S",
                                        "%d.%m.%Y T%H%M",
                                        "%d.%m.%Y T%H%M%S.%f",
                                        "%Y.%m.%d T%H:%M:%S",
                                        "%Y.%m.%d T%H:%M",
                                        "%Y.%m.%d T%H:%M:%S.%f",
                                        "%m.%d.%y T%H:%M:%S",
                                        "%m.%d.%y T%H:%M",
                                        "%m.%d.%y T%H:%M:%S.%f",
                                        "%d.%m.%y T%H:%M:%S",
                                        "%d.%m.%y T%H:%M",
                                        "%d.%m.%y T%H:%M:%S.%f",
                                        "%m.%d.%Y T%H:%M:%S",
                                        "%m.%d.%Y T%H:%M",
                                        "%m.%d.%Y T%H:%M:%S.%f",
                                        "%d.%m.%Y T%H:%M:%S",
                                        "%d.%m.%Y T%H:%M",
                                        "%d.%m.%Y T%H:%M:%S.%f"):
                                try:
                                    cleaned["service_date"] = (
                                        datetime.strptime(
                                            tz_stripped,
                                            fmt).strftime("%Y-%m-%d"))
                                    break
                                except ValueError:
                                    continue
                    # else: not a real calendar date in dot form:
                    # left untouched, gates quarantine it
            elif isinstance(date, str) and (
                    # Single-digit year-first underscore dates:
                    # "2026_3_15" or "2026_03_5", the way exports
                    # write a year-first underscore date without
                    # zero-padding — the month and day in every
                    # year-first arm below are one or two digits,
                    # so bare and datetime forms reach the branch
                    # and strptime reads them unpadded; an
                    # impossible single-digit date ("2026_2_30")
                    # still fails every format and quarantines
                    # normally. The day-first and two-digit-year
                    # arms already carried \d{1,2} components.
                    re.fullmatch(r"\d{4}_\d{1,2}_\d{1,2}\.?", date)
                    or re.fullmatch(
                        r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                        r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                        r"Thu|Fri|Sat|Sun)[,\s]+\d{4}_\d{1,2}_\d{1,2}\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{4}_\d{1,2}_\d{1,2}[ T](?:\d{1,2}:\d{2}"
                        r"(?::\d{2}(?:\.\d+)?)?|\d{4}(?:\d{2}(?:\.\d+)?)?)"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{4}_\d{1,2}_\d{1,2}[ T](?:\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?|\d{4}(?:\d{2}(?:\.\d+)?)?)"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{4}_\d{1,2}_\d{1,2}[ T](?:\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?|\d{4}(?:\d{2}(?:\.\d+)?)?)"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{4}_\d{1,2}_\d{1,2}[ T](?:\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?|\d{4}(?:\d{2}(?:\.\d+)?)?)"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{4}_\d{1,2}_\d{1,2} T\d{1,2}:\d{2}"
                        r"(?::\d{2}(?:\.\d+)?)?"
                        r"(?:\s*(?:(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{4}_\d{1,2}_\d{1,2} T\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{4}_\d{1,2}_\d{1,2} T\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?\s*(?:AM|PM)\s+"
                        r"(?:(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{4}_\d{1,2}_\d{1,2} T\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?(?:\s*(?:(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{4}_\d{1,2}_\d{1,2} T\d{4}(?:\d{2}(?:\.\d+)?)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{4}_\d{1,2}_\d{1,2} T\d{4}(?:\d{2}(?:\.\d+)?)?"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{4}_\d{1,2}_\d{1,2} T\d{4}(?:\d{2}(?:\.\d+)?)?"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{4}_\d{1,2}_\d{1,2} T\d{4}(?:\d{2}(?:\.\d+)?)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(r"\d{1,2}_\d{1,2}_\d{4}\.?", date)
                    or re.fullmatch(
                        r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                        r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                        r"Thu|Fri|Sat|Sun)[,\s]+\d{1,2}_\d{1,2}_\d{4}\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{4}[ T](?:\d{1,2}:\d{2}"
                        r"(?::\d{2}(?:\.\d+)?)?|\d{4}(?:\d{2}(?:\.\d+)?)?)"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{4}[ T](?:\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?|\d{4}(?:\d{2}(?:\.\d+)?)?)"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{4}[ T](?:\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?|\d{4}(?:\d{2}(?:\.\d+)?)?)"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{4}[ T](?:\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?|\d{4}(?:\d{2}(?:\.\d+)?)?)"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{4} T\d{1,2}:\d{2}"
                        r"(?::\d{2}(?:\.\d+)?)?"
                        r"(?:\s*(?:(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{4} T\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{4} T\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?\s*(?:AM|PM)\s+"
                        r"(?:(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{4} T\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?(?:\s*(?:(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{4} T\d{4}(?:\d{2}(?:\.\d+)?)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{4} T\d{4}(?:\d{2}(?:\.\d+)?)?"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{4} T\d{4}(?:\d{2}(?:\.\d+)?)?"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{4} T\d{4}(?:\d{2}(?:\.\d+)?)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(r"\d{1,2}_\d{1,2}_\d{2}\.?", date)
                    or re.fullmatch(
                        r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                        r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                        r"Thu|Fri|Sat|Sun)[,\s]+\d{1,2}_\d{1,2}_\d{2}\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{2}[ T](?:\d{1,2}:\d{2}"
                        r"(?::\d{2}(?:\.\d+)?)?|\d{4}(?:\d{2}(?:\.\d+)?)?)"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{2}[ T](?:\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?|\d{4}(?:\d{2}(?:\.\d+)?)?)"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{2}[ T](?:\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?|\d{4}(?:\d{2}(?:\.\d+)?)?)"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{2}[ T](?:\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?|\d{4}(?:\d{2}(?:\.\d+)?)?)"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{2} T\d{1,2}:\d{2}"
                        r"(?::\d{2}(?:\.\d+)?)?"
                        r"(?:\s*(?:(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{2} T\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{2} T\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?\s*(?:AM|PM)\s+"
                        r"(?:(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{2} T\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?(?:\s*(?:(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{2} T\d{4}(?:\d{2}(?:\.\d+)?)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{2} T\d{4}(?:\d{2}(?:\.\d+)?)?"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{2} T\d{4}(?:\d{2}(?:\.\d+)?)?"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{2} T\d{4}(?:\d{2}(?:\.\d+)?)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{4}_\d{1,2}_\d{1,2}[ T]\d{1,2}\s*(?:AM|PM)"
                        r"(?:\s+(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{4}_\d{1,2}_\d{1,2}[ T]\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{4}_\d{1,2}_\d{1,2} T\d{1,2}\s*(?:AM|PM)"
                        r"(?:\s+(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{4}_\d{1,2}_\d{1,2} T\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{4}[ T]\d{1,2}\s*(?:AM|PM)"
                        r"(?:\s+(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{4}[ T]\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{4} T\d{1,2}\s*(?:AM|PM)"
                        r"(?:\s+(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{4} T\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{2}[ T]\d{1,2}\s*(?:AM|PM)"
                        r"(?:\s+(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{2}[ T]\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{2} T\d{1,2}\s*(?:AM|PM)"
                        r"(?:\s+(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}_\d{1,2}_\d{2} T\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)):
                # Underscore-separated form: YYYY_MM_DD (the way
                # some exports and file-naming conventions write
                # dates), or the weekday-prefixed form ("Sunday,
                # 2026_03_15" or "Mon, 2026_03_16", the way
                # email-style timestamps write dates) — the
                # weekday label is dropped (it is not validated
                # against the date) and the remainder parses as
                # an underscore-separated date. An underscore
                # datetime ("2026_03_15 10:30:00", the way some
                # exports write underscore dates with a time
                # stamp) normalizes to its date part the same
                # way, as does a timezone-suffixed underscore
                # datetime ("2026_03_15 10:30:00Z",
                # "2026_03_15T09:00:00-04:00", or a
                # weekday-prefixed "Sunday, 2026_03_16
                # 10:30:00+05:30", the way API and EHR exports
                # write underscore datetimes with a zone) — the
                # suffix is stripped (a trailing "Z", or a
                # well-formed numeric offset, hours 00-14,
                # minutes 00-59, colon optional) and the date
                # part governs; the offset itself is not
                # converted. A space-separated suffix
                # ("2026_03_15 10:30:00 +05:00" or
                # "2026_03_15 10:30:00 Z", the way API and EHR
                # exports write zoned underscore timestamps
                # with a space before the zone) strips the same
                # way, and the separating space goes with it —
                # stripping the suffix alone leaves a trailing
                # space that strptime rejects, so the
                # space-separated form quarantined until now
                # while the attached form governed (verified by
                # probe before the fix; the guard arms are
                # strict fullmatches, so they widen to accept
                # an optional space before the trailing zone
                # too; the same latent issue still stands in
                # the two-digit-year compact family for a later
                # run). A fractional-second
                # underscore datetime ("2026_03_15 10:30:00.123Z", the
                # way high-resolution exports write underscore
                # datetimes) normalizes the same way — the
                # fractional seconds are dropped with the time
                # part. An AM/PM underscore datetime
                # ("2026_03_15 10:30:00 AM", the way exports
                # write underscore datetimes on a 12-hour
                # clock) has its marker dropped on read and
                # normalizes to its date part the same way,
                # with the same marker handling for
                # weekday-prefixed ("Sunday, 2026_03_16
                # 09:00:00 pm") and attached-marker
                # ("2026_03_15 2:30pm") forms, since the marker
                # is stripped as a candidate before the
                # underscore datetime formats run; while an
                # impossible AM/PM underscore datetime
                # ("2026_02_30 10:00:00 AM") or a malformed
                # marker ("2026_03_15 10:30:00 XM") is left
                # untouched so the gates quarantine it
                # normally. An AM/PM timezone-suffixed
                # underscore datetime ("2026_03_15 10:30:00
                # AM Z", "2026_03_15T09:00:00 PM -04:00", or a
                # weekday-prefixed "Sunday, 2026_03_16
                # 10:30:00 am +05:30") has the suffix trailing
                # the marker dropped first so the marker
                # strips normally, and the suffix-before-
                # marker order ("2026_03_15 10:30:00Z AM")
                # governs too; while an impossible AM/PM
                # timezone-suffixed underscore datetime
                # ("2026_02_30 10:00:00 AM Z") or a malformed
                # suffix ("2026_03_15 10:30:00 AM +99:99") is
                # left untouched so the gates quarantine it
                # normally. A named RFC 2822 zone on an
                # underscore datetime ("2026_03_15 10:30:00
                # GMT", "2026_03_15T09:00:00 EST", or a
                # weekday-prefixed "Sunday, 2026_03_15
                # 10:30:00 GMT", the way email headers write
                # zoned underscore timestamps) has the zone
                # stripped the same way and normalizes to its
                # date part; only the RFC 2822 obsolete-zone
                # list plus UTC is accepted (UT, GMT, UTC, EST,
                # EDT, CST, CDT, MST, MDT, PST, PDT), so an
                # unknown zone ("2026_03_15 10:30:00 XYZ") is
                # left in place and the gates quarantine it
                # normally, as does an impossible date carrying
                # a valid zone ("2026_02_30 10:00:00 GMT").
                # The same holds for a named zone trailing the
                # AM/PM marker ("2026_03_15 10:30:00 AM GMT")
                # and for the suffix-before-marker order
                # ("2026_03_15 10:30:00 GMT AM"), which governs
                # via the suffix strip after the marker strip.
                # A two-digit-year underscore date
                # ("03_15_26" or "15_03_26", the way legacy
                # exports write dates) normalizes the same way:
                # the guard admits a two-digit year alongside
                # the four-digit one, and the %y formats below
                # follow Python's strptime pivot (00-68 read as
                # 2000-2068, 69-99 as 1969-1999). The US form
                # is tried first, so only an unambiguous
                # day-first date reaches the DD_MM_YY attempt; a
                # leading component above 12 therefore reads
                # day-first ("26_03_15" governs as 2015-03-26)
                # and there is no separate year-first two-digit
                # form. Two-digit-year underscore datetimes
                # (fractional and timezone-suffixed forms
                # included) normalize to their date part the
                # same way; an impossible two-digit date
                # ("02_30_26") or a malformed suffix is left
                # untouched so the gates quarantine it normally.
                # An impossible date fails parsing
                # and is left untouched so the gates quarantine
                # it, as does a bogus weekday label ("Funday,
                # 2026_03_15"), which the pattern does not
                # strip, and a malformed suffix ("2026_03_15
                # 10:30:00+99:99"), which the guard does not
                # match, so the value falls through to the
                # generic datetime branch and quarantines.
                underscore_date = re.sub(
                    r"^(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                    r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                    r"Thu|Fri|Sat|Sun)[,\s]+", "", date,
                    flags=re.IGNORECASE)
                # Trailing period after the year (or after the
                # time): "2026_03_15." or "2026_03_15 10:30:00.",
                # the way a date copied out of a sentence carries
                # its sentence-final period — strptime reads
                # "2026" but not "2026.", so every such form
                # quarantined until now (verified by probe before
                # the fix: 0 of 29 valid dot, underscore, and
                # numeric hyphen forms governed). A single
                # trailing period is dropped; a double period
                # ("2026_03_15..") drops to a single-period form
                # that still fails every format and quarantines,
                # and a period followed by anything else
                # ("2026_03_15.10:30:00", "2026_03_15. XYZ") is
                # not trailing and is left untouched. This runs
                # first in the underscore branch — before the
                # AM/PM and timezone strips — so a period after
                # a marker or a suffix ("2026_03_15 10:30:00
                # AM.", "2026_03_15 10:30:00 GMT.") leaves the
                # marker and the suffix at the end again and
                # they strip normally; an impossible
                # "2026_02_30." date still fails every format
                # and quarantines normally. Every guard arm
                # above admits an optional trailing period, so
                # a bare "2026_03_15." is claimed here instead
                # of falling through to quarantine.
                underscore_date = re.sub(r"\.$", "", underscore_date)
                # AM/PM timezone-suffixed underscore datetime:
                # "2026_03_15 10:30:00 AM Z" or
                # "2026_03_15T09:00:00 PM -04:00", the way
                # exports write zoned 12-hour underscore
                # timestamps — the suffix trailing the marker
                # (a "Z", a well-formed numeric offset, or a
                # named RFC 2822 zone such as "2026_03_15
                # 10:30:00 AM GMT") is dropped first so the
                # marker strips normally below; the
                # suffix-before-marker order ("2026_03_15
                # 10:30:00Z AM") governs too, via the suffix
                # strip after the marker strip further down. A
                # malformed suffix ("10:30:00 AM +99:99") or an
                # unknown zone ("10:30:00 AM XYZ") is not
                # stripped, so the marker does not strip either
                # and the gates quarantine it normally, as does an
                # impossible date carrying a valid suffix
                # ("2026_02_30 10:00:00 AM Z").
                underscore_date = re.sub(
                    r"((?:AM|PM))\s+(Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                    r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)$",
                    r"\1", underscore_date, flags=re.IGNORECASE)
                # Hour-only AM/PM underscore datetime: "2026_03_15 10 AM"
                # or "2026_03_15T10 AM", the way human-written
                # exports write a underscore datetime with only the
                # hour on a 12-hour clock — the hour is rewritten to
                # a minutes-bearing time ("10:00 AM") so the marker
                # strip below and the %H:%M formats then govern it
                # the same way; only the date part governs, so the
                # hour itself needs no conversion. The separator
                # before the hour must be a space or a T, so a
                # minutes component ("10:30 AM") is never rewritten
                # — the digits there follow a colon, not a space or
                # T — and a timezone suffix before the marker ("10Z
                # AM", "10 +05:30 AM", "10 GMT AM") is kept with
                # the hour, with its spacing preserved, so the
                # timezone strip further down still drops it; the
                # marker-before-suffix order ("10 AM Z") already
                # reaches here stripped by the step above. A
                # malformed marker ("10 XM"), an unknown zone
                # ("10 AM XYZ"), or an impossible hour ("25 AM",
                # rewritten to "25:00 AM" and then failing %H)
                # still quarantines normally, as does an impossible
                # date carrying a valid hour-only time ("2026_02_30
                # 10 AM").
                underscore_date = re.sub(
                    r"([ T])(\d{1,2})(\s*)(Z|[+-](?:0\d|1[0-4]):?"
                    r"[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|"
                    r"MDT|PST|PDT)?(\s*)(AM|PM)$",
                    r"\1\2:00\3\4\5\6", underscore_date,
                    flags=re.IGNORECASE)
                # AM/PM underscore datetime: "2026_03_15 10:30:00 AM"
                # or "2026_03_15 10:30:00.123 AM", the way
                # exports write underscore datetimes on a 12-hour
                # clock — the marker (spaced or attached,
                # either case) is dropped and the remainder
                # parses as an underscore datetime; only the date
                # part governs, so the hour itself needs no
                # conversion. A malformed marker
                # ("10:30:00 XM") is not stripped, so parsing
                # fails and the gates quarantine it normally, as
                # does an impossible AM/PM datetime
                # ("2026_02_30 10:00:00 AM").
                underscore_date = re.sub(
                    r"\s*(?:AM|PM)$", "", underscore_date,
                    flags=re.IGNORECASE).rstrip()
                # A lowercase "z" reads as "Z" here, so
                # "2026_03_15 10:30:00z" strips the same way.
                if underscore_date.endswith(("Z", "z")):
                    underscore_date = underscore_date[:-1]
                else:
                    suffix = re.search(
                        r"([+-](?:0\d|1[0-4]):?[0-5]\d)$",
                        underscore_date)
                    if suffix is not None:
                        underscore_date = underscore_date[:-len(
                            suffix.group(1))]
                    else:
                        named = re.search(
                            r"\s+(?:UT|GMT|UTC|EST|EDT|CST|CDT|"
                            r"MST|MDT|PST|PDT)$",
                            underscore_date,
                            flags=re.IGNORECASE)
                        if named is not None:
                            underscore_date = underscore_date[:-len(
                                named.group(0))]
                # A space-separated suffix ("2026_03_15 10:30:00
                # +05:00") leaves a trailing space behind after
                # the strip above, which strptime rejects, so the
                # space goes with the suffix.
                underscore_date = underscore_date.rstrip()
                try:
                    cleaned["service_date"] = datetime.strptime(
                        underscore_date, "%Y_%m_%d").strftime("%Y-%m-%d")
                except ValueError:
                    for fmt in ("%Y_%m_%d %H:%M:%S.%f",
                                "%Y_%m_%dT%H:%M:%S.%f",
                                "%Y_%m_%d %H:%M:%S",
                                "%Y_%m_%d %H:%M",
                                "%Y_%m_%dT%H:%M:%S",
                                "%Y_%m_%dT%H:%M",
                                "%Y_%m_%d %H%M%S.%f",
                                "%Y_%m_%dT%H%M%S.%f",
                                "%Y_%m_%d %H%M%S",
                                "%Y_%m_%d %H%M",
                                "%Y_%m_%dT%H%M%S",
                                "%Y_%m_%dT%H%M",
                                "%Y_%m_%d T%H%M%S.%f",
                                "%Y_%m_%d T%H%M%S",
                                "%Y_%m_%d T%H%M",
                                "%Y_%m_%d T%H:%M:%S.%f",
                                "%Y_%m_%d T%H:%M:%S",
                                "%Y_%m_%d T%H:%M"):
                        try:
                            cleaned["service_date"] = datetime.strptime(
                                underscore_date, fmt).strftime("%Y-%m-%d")
                            break
                        except ValueError:
                            continue
                    if cleaned["service_date"] == date:
                        # Four-digit-year non-year-first underscore
                        # form: "03_15_2026" or "15_03_2026", the
                        # way some exports write underscore dates
                        # with the year last — the same US-first
                        # order holds, so only an unambiguous
                        # day-first date reaches the DD_MM_YYYY
                        # attempt; a leading component above 12
                        # therefore reads day-first ("26_03_2015"
                        # governs as 2015-03-26). Four-digit-year
                        # non-year-first underscore datetimes
                        # (fractional and timezone-suffixed forms
                        # included) normalize to their date part
                        # the same way; an impossible four-digit
                        # date ("02_30_2026") or a malformed
                        # suffix is left untouched so the gates
                        # quarantine it normally.
                        for fmt in ("%m_%d_%Y %H:%M:%S.%f",
                                    "%m_%d_%YT%H:%M:%S.%f",
                                    "%d_%m_%Y %H:%M:%S.%f",
                                    "%d_%m_%YT%H:%M:%S.%f",
                                    "%m_%d_%Y %H:%M:%S", "%m_%d_%Y %H:%M",
                                    "%m_%d_%YT%H:%M:%S", "%m_%d_%YT%H:%M",
                                    "%d_%m_%Y %H:%M:%S", "%d_%m_%Y %H:%M",
                                    "%d_%m_%YT%H:%M:%S", "%d_%m_%YT%H:%M",
                                    "%m_%d_%Y %H%M%S.%f",
                                    "%m_%d_%YT%H%M%S.%f",
                                    "%d_%m_%Y %H%M%S.%f",
                                    "%d_%m_%YT%H%M%S.%f",
                                    "%m_%d_%Y %H%M%S", "%m_%d_%Y %H%M",
                                    "%m_%d_%YT%H%M%S", "%m_%d_%YT%H%M",
                                    "%d_%m_%Y %H%M%S", "%d_%m_%Y %H%M",
                                    "%d_%m_%YT%H%M%S", "%d_%m_%YT%H%M",
                                    "%m_%d_%Y T%H%M%S.%f",
                                    "%m_%d_%Y T%H%M%S", "%m_%d_%Y T%H%M",
                                    "%d_%m_%Y T%H%M%S.%f",
                                    "%d_%m_%Y T%H%M%S", "%d_%m_%Y T%H%M",
                                    "%m_%d_%Y T%H:%M:%S.%f",
                                    "%m_%d_%Y T%H:%M:%S", "%m_%d_%Y T%H:%M",
                                    "%d_%m_%Y T%H:%M:%S.%f",
                                    "%d_%m_%Y T%H:%M:%S", "%d_%m_%Y T%H:%M",
                                    "%m_%d_%Y", "%d_%m_%Y"):
                            try:
                                cleaned["service_date"] = (
                                    datetime.strptime(
                                        underscore_date,
                                        fmt).strftime("%Y-%m-%d"))
                                break
                            except ValueError:
                                continue
                    if cleaned["service_date"] == date:
                        # Two-digit-year underscore form: "03_15_26"
                        # or "15_03_26", the way legacy exports
                        # write dates — the two-digit year follows
                        # Python's %y pivot (00-68 read as
                        # 2000-2068, 69-99 as 1969-1999). The US
                        # form is tried first, mirroring the
                        # four-digit rule, so only an unambiguous
                        # day-first date reaches the DD_MM_YY
                        # attempt; a leading component above 12
                        # therefore reads day-first ("26_03_15"
                        # governs as 2015-03-26) and there is no
                        # separate year-first two-digit form.
                        # Two-digit-year underscore datetimes
                        # (fractional and timezone-suffixed forms
                        # included) normalize to their date part
                        # the same way; an impossible two-digit
                        # date ("02_30_26") or a malformed suffix
                        # is left untouched so the gates quarantine
                        # it normally.
                        for fmt in ("%m_%d_%y %H:%M:%S.%f",
                                    "%m_%d_%yT%H:%M:%S.%f",
                                    "%d_%m_%y %H:%M:%S.%f",
                                    "%d_%m_%yT%H:%M:%S.%f",
                                    "%m_%d_%y %H:%M:%S", "%m_%d_%y %H:%M",
                                    "%m_%d_%yT%H:%M:%S", "%m_%d_%yT%H:%M",
                                    "%d_%m_%y %H:%M:%S", "%d_%m_%y %H:%M",
                                    "%d_%m_%yT%H:%M:%S", "%d_%m_%yT%H:%M",
                                    "%m_%d_%y %H%M%S.%f",
                                    "%m_%d_%yT%H%M%S.%f",
                                    "%d_%m_%y %H%M%S.%f",
                                    "%d_%m_%yT%H%M%S.%f",
                                    "%m_%d_%y %H%M%S", "%m_%d_%y %H%M",
                                    "%m_%d_%yT%H%M%S", "%m_%d_%yT%H%M",
                                    "%d_%m_%y %H%M%S", "%d_%m_%y %H%M",
                                    "%d_%m_%yT%H%M%S", "%d_%m_%yT%H%M",
                                    "%m_%d_%y T%H%M%S.%f",
                                    "%m_%d_%y T%H%M%S", "%m_%d_%y T%H%M",
                                    "%d_%m_%y T%H%M%S.%f",
                                    "%d_%m_%y T%H%M%S", "%d_%m_%y T%H%M",
                                    "%m_%d_%y T%H:%M:%S.%f",
                                    "%m_%d_%y T%H:%M:%S", "%m_%d_%y T%H:%M",
                                    "%d_%m_%y T%H:%M:%S.%f",
                                    "%d_%m_%y T%H:%M:%S", "%d_%m_%y T%H:%M",
                                    "%m_%d_%y", "%d_%m_%y"):
                            try:
                                cleaned["service_date"] = (
                                    datetime.strptime(
                                        underscore_date,
                                        fmt).strftime("%Y-%m-%d"))
                                break
                            except ValueError:
                                continue
            elif isinstance(date, str) and any(
                    month in date.lower() for month in
                    ("jan", "feb", "mar", "apr", "may", "jun",
                     "jul", "aug", "sep", "oct", "nov", "dec")):
                # Month-name form: "Mar 15, 2026" or "15 Mar 2026",
                # abbreviated or full month name, including the
                # hyphenated forms "15-Mar-2026" and "Mar-15-2026",
                # the slash-separated forms "15/Mar/2026",
                # "Mar/15/2026", and "2026/Mar/15" (the slash
                # branch above does not claim dates carrying
                # a month name, so they reach this branch),
                # the no-comma month-first form "March 15 2026",
                # and the day-of form "15th of March 2026" (the
                # day-first forms governed until now while the
                # day-of form quarantined, verified by probe
                # before the fix — no candidate rewrote "15 of
                # March" into a day-first month-name date, so
                # the value never reached the parsers).
                # A month name in lowercase ("mar 15, 2026" or
                # "15 march 2026", the way some exports write
                # month names without capitals) reads the same
                # way: the guard above matches month names
                # without regard to case, and strptime already
                # does, so only the dispatch was missing — every
                # lowercase month-name form quarantined until
                # now (verified by probe before the fix).
                # A name that is not a real month, or an impossible
                # day, fails every format and is left untouched so
                # the gates quarantine it normally. Ordinal day
                # suffixes ("March 15th, 2026", "15th Mar 2026",
                # the way human-written exports spell the day)
                # are stripped before the second attempt, so the
                # ordinal form governs too; an impossible
                # ordinal date ("Feb 30th, 2026") still fails
                # every format and quarantines normally. A
                # month-name datetime ("Mar 15, 2026 10:30:00"
                # or "15 Mar 2026T09:00:00", the way exports
                # write month-name dates with a time stamp)
                # normalizes to its date part the same way, so
                # it governs; an impossible month-name datetime
                # (e.g. "Feb 30, 2026 10:00:00") or a garbage
                # time part is left untouched so the gates
                # quarantine it normally. A fractional-second
                # month-name datetime ("Mar 15, 2026
                # 10:30:00.123Z" or "15 Mar 2026T09:00:00.5-04:00",
                # the way high-resolution exports write
                # month-name datetimes) normalizes the same way
                # — the fractional seconds are dropped with the
                # time part — as does a plain fractional-second
                # month-name datetime without a suffix ("Mar 15,
                # 2026 10:30:00.999"); an impossible fractional
                # month-name datetime or a malformed suffix is
                # left untouched so the gates quarantine it
                # normally. A weekday-prefixed
                # month-name datetime ("Sunday, Mar 15, 2026
                # 10:30:00") strips the weekday label first and
                # then normalizes the same way. A timezone
                # suffix on a month-name datetime ("Mar 15,
                # 2026 10:30:00Z" or "15 Mar 2026T09:00:00-04:00",
                # the way exports write month-name datetimes
                # with a zone) is stripped before parsing, so
                # it governs; a malformed suffix ("Mar 15,
                # 2026 10:30:00+99:99") is left in place so the
                # gates quarantine it normally. A space-separated
                # suffix ("Mar 15, 2026 10:30:00 +05:00") or a
                # named RFC 2822 zone ("Sun, 15 Mar 2026
                # 10:30:00 GMT") strips the same way — see the
                # timezone step below; an unknown zone is left
                # in place so the gates quarantine it normally. A T-separated
                # hyphenated month-name datetime
                # ("15-Mar-2026T09:00:00" or
                # "Mar-15-2026T09:00:00.123Z", the way exports
                # write hyphenated month-name datetimes with a
                # T separator) normalizes to its date part the
                # same way, with the same timezone-suffix and
                # fractional-second handling; an impossible
                # T-separated hyphenated month-name datetime
                # or a malformed suffix is left untouched so
                # the gates quarantine it normally. An AM/PM
                # month-name datetime ("Mar 15, 2026 10:30:00
                # AM" or "15 Mar 2026 02:30 PM", the way exports
                # write month-name datetimes on a 12-hour
                # clock) has its marker dropped and normalizes
                # the same way; an impossible AM/PM datetime
                # or a malformed marker ("10:30:00 XM") is left
                # untouched so the gates quarantine it normally.
                # An AM/PM timezone-suffixed month-name
                # datetime ("Mar 15, 2026 10:30:00 AM Z" or
                # "15 Mar 2026T09:00:00 PM -04:00", the way
                # exports write zoned 12-hour month-name
                # timestamps) has the suffix trailing the
                # marker dropped first so the marker strips
                # normally, and the suffix-before-marker
                # order ("Mar 15, 2026 10:30:00Z AM") governs
                # too; while an impossible AM/PM
                # timezone-suffixed month-name datetime
                # ("Feb 30, 2026 10:00:00 AM Z") or a
                # malformed suffix ("Mar 15, 2026 10:30:00
                # AM +99:99") is left untouched so the gates
                # quarantine it normally. A colon-less
                # month-name datetime ("Mar 15, 2026T103000z"
                # or "15 Mar 2026 1030", the way
                # compact-timestamp exports write month-name
                # datetimes) normalizes the same way: the
                # %H%M%S / %H%M formats below parse the
                # colon-less time, six-digit and no-seconds,
                # T- and space-separated alike, across the
                # month-first, day-first, and hyphenated shapes
                # and both year widths, with the same
                # fractional, timezone-suffix, AM/PM, weekday,
                # ordinal, and day-of handling — the candidate
                # stripping above is time-agnostic, so no
                # guard change was needed. Until now the list
                # had no colon-less alternative, so every such
                # form quarantined (verified by probe before
                # the fix: 0 of 30 forms governed). The list
                # below carries no guard of its own — the
                # dispatch above is only "contains a month
                # name" — so a colon-less time guard runs over
                # the candidates just before the format loop:
                # strptime reads one- or two-digit time
                # components, so without it a five-digit time
                # ("Mar 15, 2026T10300z") or a fractional
                # no-seconds time ("Mar 15, 2026T1030.123z")
                # would parse as some other hour/minute/second
                # and govern, the same leniency the underscore
                # and hyphen families already refuse via their
                # strict guards. A candidate carrying a
                # malformed colon-less time is dropped by the
                # guard, so the gates quarantine it normally;
                # a fractional no-seconds form therefore
                # quarantines by design — a fractional part
                # follows a seconds-bearing time only, the same
                # rule the colon forms already carry — and an
                # attached named zone ("Mar 15,
                # 2026T103000GMT") quarantines, matching the
                # colon family exactly. Space-separated times
                # after a two-digit-year day-first or no-comma
                # month-first date ("15 Mar 26 10300", "March
                # 15 26 1030.123") are guarded too — the guard
                # arms below anchor the time to the month name,
                # so a bare two-digit-year date ("March 15 26")
                # is never mistaken for a date plus a two-digit
                # time: a bare " \d{2} (\d+)$" arm would read
                # its day as the year and its year as the time
                # and drop the date itself. With the month-name
                # anchor, a five-digit time ("15 Mar 26 10300")
                # or a fractional no-seconds time ("March 15 26
                # 1030.123") is dropped by the guard, so the
                # gates quarantine it normally, while a valid
                # six-digit or no-seconds time ("15 Mar 26
                # 103000", "March 15 26 1030") still governs;
                # weekday-prefixed, AM/PM, and hyphenated
                # forms funnel through the same stripped
                # candidates, so they are guarded the same way.
                # A two-digit-year
                # month-name date ("Mar 15, 26" or "15 Mar 26",
                # "15-Mar-26" or "Mar-15-26", the way legacy
                # exports write dates) normalizes the same way:
                # the %y formats below follow Python's strptime
                # pivot (00-68 read as 2000-2068, 69-99 as
                # 1969-1999), so "Mar 15, 99" governs as
                # 1999-03-15; the four-digit formats are tried
                # first, so a four-digit year never reaches a
                # %y format. Two-digit-year month-name
                # datetimes (fractional and timezone-suffixed
                # forms included) and weekday-prefixed and
                # ordinal forms ("Sunday, March 16, 26
                # 10:30:00 am +05:30", "March 15th, 26")
                # normalize to their date part the same way,
                # through the same candidate stripping; an
                # impossible two-digit-year month-name date
                # ("Feb 30, 26") or a malformed suffix is left
                # untouched so the gates quarantine it normally.
                candidates = [date]
                # Weekday-prefixed form: "Sunday, March 15, 2026"
                # or "Mon, 16 Mar 2026" — the weekday label is
                # dropped (it is not validated against the date)
                # and the remainder parses as a month-name date.
                # Full weekday names come first in the pattern
                # so "Tuesday" is not half-stripped as "Tue".
                weekday_stripped = re.sub(
                    r"^(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                    r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                    r"Thu|Fri|Sat|Sun)[,\s]+", "", date,
                    flags=re.IGNORECASE)
                if weekday_stripped != date:
                    candidates.append(weekday_stripped)
                # Trailing period after the AM/PM marker:
                # "Mar 15, 2026 10:30 AM." or "15 Mar 2026
                # 10 AM.", the way a datetime copied out of a
                # sentence carries its sentence-final period —
                # the marker strip below anchors on AM/PM at
                # the end of the string, so the period blocks
                # it and every such form quarantined until
                # now (verified by probe before the fix: 0 of
                # 30 valid forms governed). The single trailing
                # period is dropped here, before the
                # marker-suffix step — the period may trail
                # the marker itself or its zone suffix, so
                # the stripped candidate
                # flows through the marker-suffix, hour-only,
                # and marker strips normally — including a
                # marker-suffix form ("10:30 AM Z.") and an
                # hour-only form ("10 AM."), which reaches the
                # hour-only rewrite as "10 AM". A double period
                # ("10:30 AM..") drops to a single-period form
                # that still fails the marker strip and
                # quarantines, and a period after anything
                # other than the marker ("10:30 AM XYZ.") is
                # left untouched. Only AM/PM is matched, so a
                # trailing period after the year or the time
                # ("March 15, 2026.", "10:30:00.") is left
                # for the trailing-period step further down.
                for base in list(candidates):
                    marker_period_stripped = re.sub(
                        r"((?:AM|PM)(?:\s+(?:Z|[+-](?:0\d|1[0-4]):?"
                        r"[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|"
                        r"MDT|PST|PDT))?)\.$", r"\1", base,
                        flags=re.IGNORECASE)
                    if (marker_period_stripped != base
                            and marker_period_stripped
                            not in candidates):
                        candidates.append(marker_period_stripped)
                # AM/PM timezone-suffixed month-name datetime:
                # "Mar 15, 2026 10:30:00 AM Z" or "15 Mar
                # 2026T09:00:00 PM -04:00", the way exports
                # write zoned 12-hour month-name timestamps —
                # the suffix trailing the marker (a "Z", or a
                # well-formed numeric offset) is dropped first
                # so the marker strips normally in the step
                # below; the suffix-before-marker order
                # ("Mar 15, 2026 10:30:00Z AM") governs too,
                # via the suffix strip after the marker strip
                # further down. A malformed suffix ("Mar 15,
                # 2026 10:30:00 AM +99:99") is not stripped,
                # so the marker does not strip either and the
                # gates quarantine it normally, as does an
                # impossible date carrying a valid suffix
                # ("Feb 30, 2026 10:00:00 AM Z").
                for base in list(candidates):
                    marker_suffix_stripped = re.sub(
                        r"((?:AM|PM))\s+"
                        r"(Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)$",
                        r"\1", base, flags=re.IGNORECASE)
                    if (marker_suffix_stripped != base
                            and marker_suffix_stripped not in candidates):
                        candidates.append(marker_suffix_stripped)
                # Hour-only AM/PM month-name datetime: "Mar 15, 2026
                # 10 AM" or "15 Mar 2026 2 PM", the way human-written
                # exports write a month-name datetime with only the
                # hour on a 12-hour clock — the hour is rewritten to
                # a minutes-bearing time ("10:00 AM") so the marker
                # strip below and the %H:%M formats then govern it
                # the same way; only the date part governs, so the
                # hour itself needs no conversion. The separator
                # before the hour must be a space or a T, so a
                # minutes component ("10:30 AM") is never rewritten
                # — the digits there follow a colon, not a space or
                # T — and a timezone suffix before the marker ("10Z
                # AM", "10 +05:30 AM", "10 GMT AM") is kept with
                # the hour, with its spacing preserved, so the
                # timezone strip further down still drops it; the
                # marker-before-suffix order ("10 AM Z") already
                # reaches here stripped by the step above. A
                # malformed marker ("10 XM"), an unknown zone
                # ("10 AM XYZ"), or an impossible hour ("25 AM",
                # rewritten to "25:00 AM" and then failing %H)
                # still quarantines normally, as does an impossible
                # date carrying a valid hour-only time ("Feb 30,
                # 2026 10 AM").
                for base in list(candidates):
                    hour_only = re.sub(
                        r"([ T])(\d{1,2})(\s*)(Z|[+-](?:0\d|1[0-4]):?"
                        r"[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|"
                        r"MDT|PST|PDT)?(\s*)(AM|PM)$",
                        r"\1\2:00\3\4\5\6", base, flags=re.IGNORECASE)
                    if (hour_only != base
                            and hour_only not in candidates):
                        candidates.append(hour_only)
                # AM/PM form: "Mar 15, 2026 10:30:00 AM" or
                # "15 Mar 2026 02:30 PM", the way exports write
                # month-name datetimes on a 12-hour clock — the
                # marker (spaced or attached, either case) is
                # dropped and the remainder parses as a
                # month-name datetime; only the date part
                # governs, so the hour itself needs no
                # conversion. A malformed marker ("10:30:00 XM")
                # is not stripped, so parsing fails and the
                # gates quarantine it normally, as does an
                # impossible AM/PM datetime ("Feb 30, 2026
                # 10:00:00 AM"). Added before the ordinal and
                # timezone steps so those also apply to the
                # AM/PM-stripped candidates.
                for base in list(candidates):
                    ampm_stripped = re.sub(
                        r"\s*(?:AM|PM)$", "", base,
                        flags=re.IGNORECASE).rstrip()
                    if (ampm_stripped != base
                            and ampm_stripped not in candidates):
                        candidates.append(ampm_stripped)
                for base in list(candidates):
                    stripped = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", base)
                    if stripped != base and stripped not in candidates:
                        candidates.append(stripped)
                # Day-of-month-name form: "15th of March 2026"
                # or "15 of Mar 2026", the way human-written
                # exports spell a date — the ordinal step above
                # already drops the suffix, so "15th of March
                # 2026" reaches here as "15 of March 2026";
                # the "of" is then dropped so the remainder
                # parses as a day-first month-name date, and a
                # leading "the" ("the 15th of March 2026") is
                # dropped the same way. A comma after the month
                # ("15th of March, 2026", the way human-written
                # exports put the comma before the year) is
                # dropped with the "of", so the remainder parses
                # the same way — the old strip matched only the
                # three-letter month prefix and left the comma
                # behind, so "15 March, 2026" matched no format
                # and quarantined. A month-first day-of form
                # ("March 15th of 2026", the way human-written
                # exports spell the month first) has the "of"
                # before a numeric year dropped instead, so the
                # remainder parses as a no-comma month-first
                # date. Only a real month name after "of" is
                # rewritten, so "15 of Foo 2026" is left
                # untouched and the gates quarantine it normally,
                # as is an impossible day-of date ("30th of
                # February 2026") or a month-first day-of form
                # with no numeric year ("March 15th of Foo").
                # Added after the ordinal step and before the
                # timezone step so the timezone and AM/PM
                # handling also applies to the rewritten
                # candidates.
                for base in list(candidates):
                    the_stripped = re.sub(
                        r"^the\s+", "", base, flags=re.IGNORECASE)
                    if (the_stripped != base
                            and the_stripped not in candidates):
                        candidates.append(the_stripped)
                for base in list(candidates):
                    of_stripped = re.sub(
                        r"(\d{1,2})\s+of\s+((?:Jan|Feb|Mar|Apr|"
                        r"May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*),?",
                        r"\1 \2", base, flags=re.IGNORECASE)
                    if (of_stripped != base
                            and of_stripped not in candidates):
                        candidates.append(of_stripped)
                for base in list(candidates):
                    month_of_stripped = re.sub(
                        r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|"
                        r"Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2})"
                        r"\s+of\s+(\d{2,4})",
                        r"\1 \2", base, flags=re.IGNORECASE)
                    if (month_of_stripped != base
                            and month_of_stripped not in candidates):
                        candidates.append(month_of_stripped)
                # Space-separated timezone suffix on a month-name
                # datetime ("Mar 15, 2026 10:30:00 +05:00" or
                # "15 Mar 2026 10:30:00 -0400", the way API and
                # EHR exports write zoned month-name timestamps
                # with a space before the offset): the offset
                # is stripped, and the separating space goes
                # with it — stripping the suffix alone leaves
                # a trailing space that strptime rejects, so
                # the space-separated form quarantined until
                # now while the attached form governed. A space
                # before a "Z" ("Mar 15, 2026 10:30:00 Z")
                # strips the same way. A lowercase "z" reads
                # as "Z" here, so "Mar 15, 2026 10:30:00z"
                # strips the same way and governs, while every
                # lowercase-z month-name datetime quarantined
                # until now (verified by probe before the fix).
                # A named RFC 2822 zone
                # ("Sun, 15 Mar 2026 10:30:00 GMT", "15 Mar
                # 2026 10:30:00 EST", "Mar 15, 2026 10:30:00
                # UTC", the way email headers write zoned
                # month-name timestamps) is stripped too, but
                # only from the RFC 2822 obsolete-zone list
                # plus UTC — UT, GMT, UTC, EST, EDT, CST, CDT,
                # MST, MDT, PST, PDT — so an unknown zone
                # ("15 Mar 2026 10:30:00 XYZ") is left in place
                # and the gates quarantine it normally, as is
                # a malformed numeric suffix ("Mar 15, 2026
                # 10:30:00 +99:99") or an impossible date
                # carrying a valid suffix ("Feb 30, 2026
                # 10:00:00 GMT"). Only the date part governs,
                # so no zone is ever converted. The AM/PM
                # marker step above already drops a named zone
                # trailing a marker ("10:30:00 AM GMT").
                for base in list(candidates):
                    tz_stripped = base
                    if tz_stripped.endswith(("Z", "z")):
                        tz_stripped = tz_stripped[:-1]
                    else:
                        suffix = re.search(
                            r"([+-](?:0\d|1[0-4]):?[0-5]\d)$",
                            tz_stripped)
                        if suffix is not None:
                            tz_stripped = tz_stripped[:-len(
                                suffix.group(1))]
                        else:
                            named = re.search(
                                r"\s+(?:UT|GMT|UTC|EST|EDT|CST|CDT|"
                                r"MST|MDT|PST|PDT)$",
                                tz_stripped, flags=re.IGNORECASE)
                            if named is not None:
                                tz_stripped = tz_stripped[:-len(
                                    named.group(0))]
                    tz_stripped = tz_stripped.rstrip()
                    if (tz_stripped != base
                            and tz_stripped not in candidates):
                        candidates.append(tz_stripped)
                # Missing space after the month period:
                # "March.15, 2026" or "15 March.2026", the way
                # some exports write the month name or
                # abbreviation with a period and no space before
                # the day or the year — a space is inserted after
                # the period and the month token kept as written,
                # so the period-drop rewrites below can then drop
                # the period and the remainder parses as a
                # month-name date. The period must be followed by
                # a digit, so a word such as "March.ing" is
                # untouched, and the "Sept" spelling is included
                # ("Sept.15, 2026" becomes "Sept. 15, 2026" and
                # then governs through the "Sept" rewrite). This
                # runs before the "Sept" and period-drop rewrites
                # — those drop the period, so after them the space
                # could never be inserted ("March.15, 2026" would
                # already have become "March15, 2026") — and after
                # every other candidate step, so a weekday-prefixed
                # ("Sunday, March.15, 2026"), ordinal ("March.15th,
                # 2026"), day-of ("15th of March.2026"), or
                # timezone-stripped ("March.15, 2026 10:30:00")
                # form gets its space inserted too, and a malformed
                # "March.15, 2026T10300z" time is still dropped by
                # the colon-less guard instead of governing through
                # its rewritten twin; an impossible "Feb.30, 2026"
                # date or a double period ("March..15, 2026") still
                # fails every format and quarantines normally. A
                # hyphenated form with the period before the year
                # ("15-Mar.2026") leaves mixed separators
                # ("15-Mar 2026") that no format reads — the
                # hyphen-join rewrite below turns them back
                # into a hyphenated date, so it governs.
                for base in list(candidates):
                    space_normalized = re.sub(
                        r"\b(January|February|March|April|"
                        r"May|June|July|August|September|"
                        r"October|November|December|Sept|"
                        r"Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|"
                        r"Oct|Nov|Dec)\.(\d)",
                        r"\1. \2", base, flags=re.IGNORECASE)
                    if (space_normalized != base
                            and space_normalized not in candidates):
                        candidates.append(space_normalized)
                # "Sept" spelling: "Sept 15, 2026" or "Sept. 15,
                # 2026", the way some exports abbreviate September
                # with four letters (and sometimes a period) —
                # strptime %b reads "Sep" and %B reads "September"
                # but neither reads "Sept", so every such form
                # quarantined until now (verified by probe before
                # the fix: 0 of 16 valid forms governed). The
                # token is rewritten to "Sep" (dropping an
                # optional trailing period). This runs after every
                # other candidate step — the weekday step only
                # strips the original date, so a normalized
                # candidate made here first would never get its
                # weekday stripped ("Sunday, Sept 15, 2026"
                # stayed quarantined until the rewrite moved
                # here) — and before the colon-less guard, so a
                # malformed "Sept" time ("Sept 15, 2026T10300z")
                # is still dropped by the guard instead of
                # governing on strptime leniency through its
                # rewritten twin. The lookahead keeps "September"
                # untouched — "Sept" followed by a letter is not
                # a "Sept" token — and it also excludes a
                # following period, so a doubled period
                # ("Sept..15,2026") is never rewritten and still
                # quarantines: before this guard the rewrite ate
                # one period and left "Sep.15,2026", which
                # governed, while the plain twin "Mar..15,2026"
                # quarantined. The negative letter
                # lookbehind keeps words such as "Septimus"
                # and "XSept" untouched too; an impossible
                # "Sept" date ("Sept 31, 2026") still fails
                # every format and quarantines normally. The
                # lookbehind is a letter test, not a word
                # boundary, because "_" is a word character:
                # a \b before "Sept" never fires after an
                # underscore, so "15_Sept_2026" and
                # "2026_Sept_15" stayed "Sept" forms and
                # quarantined until now (verified by probe
                # before this fix: the month-first twin
                # "Sept_15_2026" already governed, since
                # "Sept" sits at the start there).
                for base in list(candidates):
                    sept_normalized = re.sub(
                        r"(?<![A-Za-z])Sept\.?(?![A-Za-z.])",
                        "Sep", base, flags=re.IGNORECASE)
                    if (sept_normalized != base
                            and sept_normalized not in candidates):
                        candidates.append(sept_normalized)
                # Day-first dot-mixed month-name date:
                # "15.Mar-2026", "15.Mar_2026", "15.Mar/2026",
                # "15.Mar 2026", the way some exports mix a
                # period with a second, different separator
                # around the month name — the period-drop
                # rewrites below drop the period after "Mar"
                # and leave "15Mar-2026", which no format
                # reads, so every such form quarantined until
                # now (verified by probe before the fix: 0 of
                # 15 valid day-first, month-first, and
                # year-first dot-mixed forms governed). Each
                # separator position accepts any of hyphen,
                # slash, underscore, space, or dot, with at
                # least one dot in the pair, and both are
                # replaced with hyphens, so the remainder
                # parses as a hyphenated month-name date. This
                # runs HERE — after the "Sept" rewrite, so a
                # "Sept" form ("15.Sept-2026") reaches here
                # through it, and BEFORE the period-drop
                # rewrites, which is the whole point: the
                # mixed joins below run after the period-drop
                # rewrites and deliberately exclude the dot,
                # because the rewrites turn a doubled period
                # ("15.Mar..2026") into a single-dot candidate
                # ("15.Mar.2026") that a dot-inclusive join
                # would then let govern. Here the raw form
                # still carries its doubled period, and the
                # regex needs exactly one separator character
                # in each position, so "15.Mar..2026" never
                # matches and still quarantines. A uniform
                # dot form ("15.Mar.2026") also matches, but
                # it produces the same hyphenated candidate
                # the dot join below already adds, so the
                # candidate list is unchanged for it. The
                # lookahead keeps the year to two or four
                # digits followed by the end, a space, or a T,
                # so an over-long year ("15.Mar-202610") or a
                # separator followed by a time
                # ("15.Mar-2026_10:30:00") is untouched and
                # still quarantines, and junk after the year
                # ("15.Mar-2026 XYZ") still fails every format
                # and quarantines; it also allows a single
                # trailing period ("15.Mar-2026."), whose
                # joined twin ("15-Mar-2026.") the
                # trailing-period rewrite below then strips,
                # while a double trailing period
                # ("15.Mar-2026..") matches neither alternative
                # and still quarantines. A doubled separator
                # ("15.Mar--2026") never matches, and a
                # trailing separator ("15.Mar-2026_") is
                # untouched and still quarantines — no strip
                # is invented. This runs before the colon-less
                # guard, so a malformed "15.Mar-2026T10300z"
                # time is still dropped by the guard instead
                # of governing through its joined twin; an
                # impossible "30.Feb-2026" date still fails
                # every format and quarantines normally. A
                # two-digit-year form ("15.Mar-26") joins to
                # "15-Mar-26" and reads through the %y formats
                # the same way.
                for base in list(candidates):
                    day_first_dot_mixed_joined = re.sub(
                        r"\b(\d{1,2})(?:[-./_]|\. +| +)((?:Jan|Feb|Mar|"
                        r"Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|"
                        r"Dec)[a-z]*)(?:[-./_]|\. +| +)(\d{2,4})"
                        r"(?=$|\.$|[\sT])",
                        r"\1-\2-\3", base, flags=re.IGNORECASE)
                    if (day_first_dot_mixed_joined != base
                            and day_first_dot_mixed_joined
                            not in candidates):
                        candidates.append(day_first_dot_mixed_joined)
                # Day-first comma month-name date:
                # "15.Mar, 2026", "15_Mar, 2026", "15-Mar, 2026",
                # "15/Mar, 2026", "15.March, 2026", the way some
                # exports write the day-first month-name date with
                # a comma after the month, US-style — the comma
                # sits where the second separator belongs, so no
                # format reads it and every such form quarantined
                # until now (verified by probe before the fix: 0
                # of 11 valid bare forms and 0 of 8 datetime
                # forms governed, while the month-first twin
                # "Mar.15, 2026" already governed). The day-month
                # separator may be a hyphen, slash, underscore,
                # space, or dot, and the comma plus any spaces
                # after it are replaced with hyphens, so the
                # remainder parses as a hyphenated month-name
                # date. This runs HERE — right after the
                # day-first dot-mixed join and before the
                # period-drop rewrites, so a doubled period
                # ("15.Mar., 2026") still carries its period
                # and never matches, and a "Sept" form
                # ("15.Sept, 2026") reaches here through the
                # "Sept" rewrite; the regex needs exactly one
                # comma, so a doubled comma ("15.Mar,, 2026")
                # never matches and still quarantines, and the
                # lookahead keeps the year to two or four digits
                # followed by the end, a space, or a T, so an
                # over-long year ("15.Mar, 202610"), a separator
                # followed by a time ("15.Mar, 2026_10:30:00"),
                # or a period followed by a time
                # ("15.Mar, 2026.10:30:00") is untouched and
                # still quarantines, and junk after the year
                # ("15.Mar, 2026 XYZ") still fails every format
                # and quarantines; a trailing comma after the
                # year ("15.Mar, 2026,") joins to a form no
                # format reads and still quarantines, as does a
                # leading comma (",15.Mar, 2026") and a comma
                # in the wrong place ("15., Mar 2026"). This
                # runs before the colon-less guard, so a
                # malformed "15.Mar, 2026T10300z" time is still
                # dropped by the guard instead of governing
                # through its joined twin; an impossible
                # "30.Feb, 2026" date still fails every format
                # and quarantines normally. A two-digit-year
                # form ("15.Mar, 26") joins to "15-Mar-26" and
                # reads through the %y formats the same way.
                for base in list(candidates):
                    day_first_comma_joined = re.sub(
                        r"\b(\d{1,2})(?:[-./_]|\. +| +)((?:Jan|Feb|Mar|"
                        r"Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|"
                        r"Dec)[a-z]*),\s*(\d{2,4})"
                        r"(?=$|\.$|[\sT])",
                        r"\1-\2-\3", base, flags=re.IGNORECASE)
                    if (day_first_comma_joined != base
                            and day_first_comma_joined
                            not in candidates):
                        candidates.append(day_first_comma_joined)
                # Month-first dot-mixed month-name date:
                # "Mar.15_2026", "Mar.15/2026", "Mar.15 2026",
                # the same export quirk in month-first order —
                # the period sits between the month and the day
                # with a second, different separator between
                # the day and the year, so every such form
                # quarantined until now (verified by probe
                # before the fix: 0 of 6 valid month-first
                # dot-mixed forms governed). Both separators
                # are replaced with hyphens, so the remainder
                # parses as a hyphenated month-name date; the
                # lookahead keeps the year to two or four
                # digits followed by the end, a space, or a T,
                # and also allows a single trailing period, so
                # an over-long year ("Mar.15-202610") or a
                # separator followed by a time
                # ("Mar.15-2026_10:30:00") is untouched and
                # still quarantines, and junk after the year
                # ("Mar.15-2026 XYZ") still fails every format
                # and quarantines. This runs in the same spot
                # as the day-first join above — after the
                # "Sept" rewrite and before the period-drop
                # rewrites, so a doubled period
                # ("Mar..15-2026") still carries both periods
                # and never matches, and a "Sept" form
                # ("Sept.15-2026") reaches here through the
                # "Sept" rewrite — and before the colon-less
                # guard, so a malformed "Mar.15-2026T10300z"
                # time is still dropped by the guard instead
                # of governing through its joined twin; an
                # impossible "Feb.30-2026" date still fails
                # every format and quarantines normally. A
                # two-digit-year form ("Mar.15-26") joins to
                # "Mar-15-26" and reads through the %y formats
                # the same way.
                for base in list(candidates):
                    month_first_dot_mixed_joined = re.sub(
                        r"\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|"
                        r"Aug|Sep|Oct|Nov|Dec)[a-z]*)(?:[-./_]|\. +| +)"
                        r"(\d{1,2})(?:[-./_]|\. +| +)(\d{2,4})"
                        r"(?=$|\.$|[\sT])",
                        r"\1-\2-\3", base, flags=re.IGNORECASE)
                    if (month_first_dot_mixed_joined != base
                            and month_first_dot_mixed_joined
                            not in candidates):
                        candidates.append(month_first_dot_mixed_joined)
                # Year-first dot-mixed month-name date:
                # "2026.Mar-15", "2026.Mar_15", "2026.Mar/15",
                # "2026_Mar.15", the same export quirk in
                # year-first order — a period sits in one of
                # the two separator positions with a second,
                # different separator in the other, so every
                # such form quarantined until now (verified by
                # probe before the fix: 0 of 6 valid year-first
                # dot-mixed forms governed). Both separators
                # are replaced with hyphens, so the remainder
                # parses as a hyphenated month-name date; the
                # lookahead keeps the day to one or two digits
                # followed by the end, a space, or a T, and
                # also allows a single trailing period, so an
                # over-long day ("2026.Mar-150") or a separator
                # followed by a time ("2026.Mar-15_10:30:00")
                # is untouched and still quarantines, and junk
                # after the day ("2026.Mar-15 XYZ") still fails
                # every format and quarantines. This runs in
                # the same spot as the joins above — after the
                # "Sept" rewrite and before the period-drop
                # rewrites, so a doubled period
                # ("2026.Mar..15") still carries both periods
                # and never matches, and a "Sept" form
                # ("2026.Sept-15") reaches here through the
                # "Sept" rewrite — and before the colon-less
                # guard, so a malformed "2026.Mar-15T10300z"
                # time is still dropped by the guard instead
                # of governing through its joined twin; an
                # impossible "2026.Feb-30" date still fails
                # every format and quarantines normally. A
                # two-digit-year year-first form ("26.Mar-15")
                # joins to "26-Mar-15" and reads day-first
                # through the %d-%b-%y formats, the same
                # reading the hyphenated, slash, dot, and
                # underscore families already give it.
                for base in list(candidates):
                    year_first_dot_mixed_joined = re.sub(
                        r"\b(\d{2,4})(?:[-./_]|\. +| +)((?:Jan|Feb|Mar|Apr|"
                        r"May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
                        r"[a-z]*)(?:[-./_]|\. +| +)(\d{1,2})"
                        r"(?=$|\.$|[\sT])",
                        r"\1-\2-\3", base, flags=re.IGNORECASE)
                    if (year_first_dot_mixed_joined != base
                            and year_first_dot_mixed_joined
                            not in candidates):
                        candidates.append(year_first_dot_mixed_joined)
                # Year-first comma month-name date:
                # "2026.Mar, 15", "2026-Mar, 15", "2026/Mar, 15",
                # "2026_Mar, 15", and "2026, Mar 15", the same
                # export quirk in year-first order — the comma
                # sits where the second separator belongs (after
                # the month) or where the first separator belongs
                # (after the year), so no format reads either
                # shape and every such form quarantined until
                # now (verified by probe before the fix: 0 of 13
                # valid year-first comma bare forms and 0 of 7
                # datetime forms governed, while the day-first
                # twin "15.Mar, 2026" already governed). The
                # year-month separator may be a hyphen, slash,
                # underscore, space, or dot, and the comma plus
                # any spaces after it are replaced with hyphens
                # (or, for the comma-after-year shape, the comma
                # plus spaces between the year and the month are
                # replaced with a hyphen), so the remainder
                # parses as a hyphenated month-name date. This
                # runs HERE — right after the year-first
                # dot-mixed join and before the period-drop
                # rewrites, so a doubled period
                # ("2026.Mar., 15") still carries its period
                # and never matches, and a "Sept" form
                # ("2026.Sept, 15") reaches here through the
                # "Sept" rewrite; each regex needs exactly one
                # comma, so a doubled comma ("2026.Mar,, 15")
                # or a comma after both the year and the month
                # ("2026, Mar, 15") never matches and still
                # quarantines, and the lookahead keeps the day
                # to one or two digits followed by the end, a
                # space, or a T, so an over-long day
                # ("2026.Mar, 1510"), a separator followed by
                # a time ("2026.Mar, 15_10:30:00"), or a period
                # followed by a time ("2026.Mar,
                # 15.10:30:00") is untouched and still
                # quarantines, and junk after the day
                # ("2026.Mar, 15 XYZ") still fails every format
                # and quarantines; a trailing comma after the
                # day ("2026.Mar, 15,") joins to a form no
                # format reads and still quarantines, as does a
                # leading comma (",2026.Mar, 15"). This runs
                # before the colon-less guard, so a malformed
                # "2026.Mar, 15T10300z" time is still dropped
                # by the guard instead of governing through its
                # joined twin; an impossible "2026.Feb, 30"
                # date still fails every format and quarantines
                # normally. Only a four-digit year joins here:
                # a two-digit-year form ("26.Mar, 15") keeps
                # the reading the dot-mixed join already gives
                # it, day-first (2015-03-26).
                for base in list(candidates):
                    year_first_comma_joined = re.sub(
                        r"\b(\d{4})(?:[-./_]|\. +| +)((?:Jan|Feb|Mar|"
                        r"Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|"
                        r"Dec)[a-z]*),\s*(\d{1,2})"
                        r"(?=$|\.$|[\sT])",
                        r"\1-\2-\3", base, flags=re.IGNORECASE)
                    if (year_first_comma_joined != base
                            and year_first_comma_joined
                            not in candidates):
                        candidates.append(year_first_comma_joined)
                for base in list(candidates):
                    year_first_comma_year_joined = re.sub(
                        r"\b(\d{4}),\s*((?:Jan|Feb|Mar|Apr|"
                        r"May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
                        r"[a-z]*) +(\d{1,2})"
                        r"(?=$|\.$|[\sT])",
                        r"\1-\2-\3", base, flags=re.IGNORECASE)
                    if (year_first_comma_year_joined != base
                            and year_first_comma_year_joined
                            not in candidates):
                        candidates.append(year_first_comma_year_joined)
                # Two-digit-year comma-after-year month-name date:
                # "26, Mar 15" and "26,Mar 15", the same export
                # quirk with a two-digit year — the comma sits
                # after the year, so no format reads the form
                # and every such form quarantined until now
                # (verified by probe before the fix: 0 of 6
                # valid bare forms and 0 of 5 datetime forms
                # governed, while the four-digit twin "2026,
                # Mar 15" already governed). The comma is the
                # disambiguator here: it marks the leading
                # number as the year, exactly as in the
                # four-digit twin, so the form reads year-first
                # (2026-03-15) — NOT day-first. A plain
                # separator join to "26-Mar-15" would misparse
                # it as 2015-03-26, because "%d-%b-%y" precedes
                # "%b-%d-%y" in the format list, so this join
                # REORDERS instead: "26, Mar 15" becomes
                # "Mar 15, 26", which "%b %d, %y" reads as
                # 2026-03-15 — the same date the month-first
                # two-digit-year form "Mar 15,26" already
                # gives. That is the whole point of the comma:
                # without it, "26 Mar 15" still reads day-first
                # (2015-03-26) through "%d %b %y", and this
                # join never touches it. The regex needs exactly
                # one comma, so a doubled comma ("26,, Mar 15")
                # or a comma after both the year and the month
                # ("26, Mar, 15") never matches and still
                # quarantines, and the lookahead keeps the day
                # to one or two digits followed by the end, a
                # space, or a T, so a separator followed by a
                # time ("26, Mar 15_10:30:00") is untouched and
                # still quarantines, and junk after the day
                # ("26, Mar 15 XYZ") still fails every format
                # and quarantines; a trailing comma after the
                # day ("26, Mar 15,") joins to a form no format
                # reads and still quarantines, as does a leading
                # comma (",26, Mar 15", whose leading comma
                # survives the reorder). This runs in the same
                # spot as the joins above — after the "Sept"
                # rewrite and before the period-drop rewrites —
                # and before the colon-less guard, so a
                # malformed "26, Mar 15T10300z" time is still
                # dropped by the guard instead of governing
                # through its joined twin; an impossible "26,
                # Feb 30" date still fails every format and
                # quarantines normally.
                for base in list(candidates):
                    two_digit_year_comma_year_joined = re.sub(
                        r"\b(\d{2}),\s*((?:Jan|Feb|Mar|Apr|"
                        r"May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
                        r"[a-z]*) +(\d{1,2})"
                        r"(?=$|\.$|[\sT])",
                        r"\2 \3, \1", base, flags=re.IGNORECASE)
                    if (two_digit_year_comma_year_joined != base
                            and two_digit_year_comma_year_joined
                            not in candidates):
                        candidates.append(
                            two_digit_year_comma_year_joined)
                # Month-first comma month-name date with no space
                # after the comma: "Mar 15,2026" and "Mar 15,26",
                # the way some exports write the month-first
                # comma date without the space — strptime reads
                # "Mar 15, 2026" but not "Mar 15,2026", so both
                # forms quarantined until now (verified by probe
                # before the fix: 0 of 2 governed, while the
                # spaced twin "Mar 15, 2026" already governed).
                # The separator between the month and the day
                # may be a space, hyphen, slash, underscore, or
                # dot, so a dot-mixed form ("Mar.15,2026",
                # "Mar.15,26") joins here too — it quarantined
                # until now (verified by probe before the fix: 0
                # of 10 valid bare forms and 0 of 6 datetime
                # forms governed) because the dot-mixed join
                # needs a separator from [-./_ ] where the comma
                # sits, and this join needed a literal space
                # where the dot sits. A period followed by a
                # space ("Mar. 15,2026") joins through the
                # second loop below — the abbreviated-period
                # rewrite runs after the joins, so without it
                # that form would still quarantine. More than
                # one space between the month and the day also
                # joins here ("Sept  15,2026" and "Mar  15,2026"
                # quarantined until now — verified by probe
                # before the fix: 0 of 2 governed, while the
                # single-space twins already governed — because
                # the separator was a single character from
                # [-./_ ]; it is now one of -./_ or one or more
                # spaces, so a doubled period ("Mar..15,2026")
                # still never matches and still quarantines).
                # The comma
                # with no space after it is replaced with a
                # hyphen, so the remainder parses as a
                # hyphenated month-name date; each regex needs
                # the comma directly followed by the year, so
                # the spaced form is untouched here and a
                # doubled comma ("Mar.15,, 2026") never matches
                # and still quarantines, and the lookahead
                # keeps the year to two or four digits followed
                # by the end, a space, or a T, so an over-long
                # year ("Mar 15,202610") is untouched and still
                # quarantines. This runs in the same spot as the
                # joins above — after the "Sept" rewrite and
                # before the period-drop rewrites — and before
                # the colon-less guard, so a malformed "Mar
                # 15,2026T10300z" time is still dropped by the
                # guard instead of governing through its joined
                # twin; an impossible "Mar 32,2026" date still
                # fails every format and quarantines normally.
                # A two-digit-year form ("Mar 15,26") joins to
                # "Mar-15-26" and reads through the %y formats
                # the same way.
                for base in list(candidates):
                    month_first_comma_nospace_joined = re.sub(
                        r"\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|"
                        r"Aug|Sep|Oct|Nov|Dec)[a-z]*)(?:[-./_]| +)"
                        r"(\d{1,2}),(\d{2,4})"
                        r"(?=$|\.$|[\sT])",
                        r"\1-\2-\3", base, flags=re.IGNORECASE)
                    if (month_first_comma_nospace_joined != base
                            and month_first_comma_nospace_joined
                            not in candidates):
                        candidates.append(
                            month_first_comma_nospace_joined)
                for base in list(candidates):
                    month_first_comma_nospace_period_joined = re.sub(
                        r"\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|"
                        r"Aug|Sep|Oct|Nov|Dec)[a-z]*)\.\s+"
                        r"(\d{1,2}),(\d{2,4})"
                        r"(?=$|\.$|[\sT])",
                        r"\1-\2-\3", base, flags=re.IGNORECASE)
                    if (month_first_comma_nospace_period_joined != base
                            and month_first_comma_nospace_period_joined
                            not in candidates):
                        candidates.append(
                            month_first_comma_nospace_period_joined)
                # Abbreviated month with a trailing period:
                # "Mar. 15, 2026" or "15 Mar. 2026", the way
                # some exports abbreviate the month with a
                # period — strptime %b reads "Mar" but not
                # "Mar.", so every such form quarantined until
                # now (verified by probe before the fix: the
                # month-first, day-first, no-comma, and
                # datetime forms all quarantined). The period
                # is dropped and the month token kept as
                # written, so a lowercase "mar." rewrites to
                # "mar" (strptime %b reads it
                # case-insensitively) and a full month name is
                # never touched — only the twelve abbreviations
                # match, and the lookahead keeps a period
                # followed by a letter (a word such as
                # "Jan.itor") untouched. This runs in the same
                # spot as the "Sept" rewrite — after every
                # other candidate step and before the
                # colon-less guard — so a weekday-prefixed
                # "Mar." date gets its weekday stripped and a
                # malformed "Mar." time ("Mar. 15,
                # 2026T10300z") is still dropped by the guard
                # instead of governing through its rewritten
                # twin; an impossible "Mar." date ("Feb. 30,
                # 2026") still fails every format and
                # quarantines normally.
                for base in list(candidates):
                    period_normalized = re.sub(
                        r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|"
                        r"Sep|Oct|Nov|Dec)\.(?![A-Za-z])",
                        lambda m: m.group(1), base,
                        flags=re.IGNORECASE)
                    if (period_normalized != base
                            and period_normalized not in candidates):
                        candidates.append(period_normalized)
                # Full month name with a trailing period:
                # "March. 15, 2026" or "15 March. 2026", the way
                # some exports write the full month name with a
                # period — strptime %B reads "March" but not
                # "March.", so every such form quarantined until
                # now (verified by probe before the fix: 0 of 16
                # valid forms governed). The period is dropped
                # and the month token kept as written, so a
                # lowercase "march." rewrites to "march"
                # (strptime %B reads it case-insensitively) and
                # the lookahead keeps a period followed by a
                # letter (a word such as "March.ing") untouched;
                # a double period ("March.. 15, 2026") rewrites
                # to a single-period form that still fails every
                # format and quarantines. This runs in the same
                # spot as the "Sept" and abbreviated-period
                # rewrites — after every other candidate step
                # and before the colon-less guard — so a
                # weekday-prefixed "March." date gets its
                # weekday stripped and a malformed "March."
                # time ("March. 15, 2026T10300z") is still
                # dropped by the guard instead of governing
                # through its rewritten twin; an impossible
                # "March." date ("February. 30, 2026") still
                # fails every format and quarantines normally.
                for base in list(candidates):
                    full_period_normalized = re.sub(
                        r"\b(January|February|March|April|"
                        r"May|June|July|August|September|"
                        r"October|November|December)"
                        r"\.(?![A-Za-z])",
                        lambda m: m.group(1), base,
                        flags=re.IGNORECASE)
                    if (full_period_normalized != base
                            and full_period_normalized
                            not in candidates):
                        candidates.append(full_period_normalized)
                # Trailing period after the year (or after the
                # time): "March 15, 2026." or "March 15, 2026
                # 10:30:00.", the way a date copied out of a
                # sentence carries its sentence-final period —
                # strptime reads "2026" but not "2026.", so
                # every such form quarantined until now
                # (verified by probe before the fix: 0 of 16
                # valid forms governed). A single trailing
                # period is dropped; a double period ("March
                # 15, 2026..") rewrites to a single-period form
                # that still fails every format and quarantines,
                # and a period followed by anything else ("March
                # 15, 2026.10:30:00", "March 15, 2026. XYZ")
                # is not trailing and is left untouched. This
                # runs in the same spot as the "Sept",
                # abbreviated-period, and full-period rewrites
                # — after every other candidate step and before
                # the colon-less guard — so a weekday-prefixed
                # "March 15, 2026." date gets its weekday
                # stripped first and a malformed "March 15,
                # 2026T10300." time is still dropped by the
                # guard instead of governing through its
                # rewritten twin (the rewrite strips the period
                # first, leaving the five-digit time for the
                # guard); an impossible "February 30, 2026."
                # date still fails every format and quarantines
                # normally, as does a period followed by a time
                # ("March 15, 2026. 10300").
                for base in list(candidates):
                    trailing_period_normalized = re.sub(
                        r"\.$", "", base)
                    if (trailing_period_normalized != base
                            and trailing_period_normalized
                            not in candidates):
                        candidates.append(
                            trailing_period_normalized)
                # Hyphenated month-name date with a period
                # before the year: "15-Mar.2026" or
                # "15-March.2026", the way some exports write
                # the month abbreviation with a period where
                # the hyphen belongs — the space insertion
                # above turns it into "15-Mar. 2026" and the
                # period-drop rewrites then leave mixed
                # separators ("15-Mar 2026") that no format
                # reads, so every such form quarantined until
                # now (verified by probe before the fix: 0 of
                # 18 valid day-first forms governed). The space
                # between
                # the hyphenated day-month part and the year
                # is replaced with a hyphen, so the remainder
                # parses as a hyphenated month-name date; the
                # lookahead keeps the year to two or four
                # digits followed by the end, a space, or a
                # T, so an over-long year ("15-Mar.202610")
                # or junk after the year ("15-Mar.2026 XYZ")
                # is untouched and still quarantines, and a
                # period followed by a time ("15-Mar.2026.
                # 10300") never reaches this shape. This runs
                # after the period-drop and trailing-period
                # rewrites — the space only exists once the
                # period has been dropped, and a trailing
                # period ("15-Mar.2026.") is dropped first —
                # and before the colon-less guard, so a
                # malformed "15-Mar.2026T10300z" time is
                # still dropped by the guard instead of
                # governing through its joined twin; an
                # impossible "30-Feb.2026" date still fails
                # every format and quarantines normally. A
                # "Sept" form ("15-Sept.2026") reaches here
                # through the "Sept" rewrite, and a full
                # month name ("15-March.2026") through the
                # full-period rewrite.
                for base in list(candidates):
                    hyphen_joined = re.sub(
                        r"\b(\d{1,2}-(?:Jan|Feb|Mar|Apr|May|"
                        r"Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*)"
                        r"\s+(\d{2,4})(?=$|[\sT])",
                        r"\1-\2", base, flags=re.IGNORECASE)
                    if (hyphen_joined != base
                            and hyphen_joined not in candidates):
                        candidates.append(hyphen_joined)
                # Month-first hyphenated month-name date with
                # a period before the year: "Mar-15.2026",
                # the same export quirk in month-first order
                # — the period sits between the day and the
                # year, where no earlier rewrite touches it
                # (the space insertion only fires on a period
                # directly after the month), so every such
                # form quarantined until now (verified by
                # probe before the fix: 0 of 4 valid forms
                # governed). The period is replaced with a
                # hyphen, so the remainder parses as a
                # hyphenated month-name date; the lookahead
                # keeps the year to two or four digits
                # followed by the end, a space, or a T, so a
                # double period ("Mar-15..2026"), a period
                # followed by a time ("Mar-15.2026.10:30:00"),
                # or junk after the year ("Mar-15.2026 XYZ")
                # is untouched and still quarantines. This
                # runs in the same spot as the day-first join
                # above — after the trailing-period rewrite,
                # so "Mar-15.2026." is dropped to "Mar-15.2026"
                # first — and before the colon-less guard, so
                # a malformed "Mar-15.2026T10300z" time is
                # still dropped by the guard instead of
                # governing through its joined twin.
                for base in list(candidates):
                    month_first_joined = re.sub(
                        r"\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|"
                        r"Aug|Sep|Oct|Nov|Dec)[a-z]*)-"
                        r"(\d{1,2})\.(\d{2,4})(?=$|[\sT])",
                        r"\1-\2-\3", base, flags=re.IGNORECASE)
                    if (month_first_joined != base
                            and month_first_joined
                            not in candidates):
                        candidates.append(month_first_joined)
                # Month-first month-name date with a period
                # after the month and a hyphen or period
                # before the year: "Mar.15-2026",
                # "Mar. 15-2026", or "Mar.15.2026", the way
                # some exports write the month abbreviation
                # with a period and no hyphen between the
                # month and the day — the space insertion
                # above turns it into "Mar. 15-2026" and the
                # period-drop rewrites then leave mixed
                # separators ("Mar 15-2026" or "Mar 15.2026")
                # that no format reads, so every such form
                # quarantined until now (verified by probe
                # before the fix: 0 of 24 valid forms
                # governed). The space between the month and
                # the day and the hyphen or period between
                # the day and the year are both replaced
                # with hyphens, so the remainder parses as a
                # hyphenated month-name date; the lookahead
                # keeps the year to two or four digits
                # followed by the end, a space, or a T, so
                # an over-long year ("Mar.15-202610") or a
                # period followed by a time
                # ("Mar.15-2026.10:30:00") is untouched and
                # still quarantines, and junk after the year
                # ("Mar.15-2026 XYZ") still fails every
                # format and quarantines. This runs in the
                # same spot as the hyphen joins above —
                # after the period-drop and trailing-period
                # rewrites, so the space only exists once
                # the period has been dropped and a trailing
                # period ("Mar.15-2026.") is dropped first —
                # and before the colon-less guard, so a
                # malformed "Mar.15-2026T10300z" time is
                # still dropped by the guard instead of
                # governing through its joined twin; an
                # impossible "Feb.30-2026" date still fails
                # every format and quarantines normally. A
                # "Sept" form ("Sept.15-2026") reaches here
                # through the "Sept" rewrite, and a full
                # month name ("March.15-2026") through the
                # full-period rewrite. A bare "Mar 15-2026"
                # with no period after the month governs
                # through this same join as a side effect,
                # verified, not claimed as a separate
                # feature.
                for base in list(candidates):
                    month_first_space_joined = re.sub(
                        r"\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|"
                        r"Aug|Sep|Oct|Nov|Dec)[a-z]*)\s+"
                        r"(\d{1,2})[-.](\d{2,4})(?=$|[\sT])",
                        r"\1-\2-\3", base, flags=re.IGNORECASE)
                    if (month_first_space_joined != base
                            and month_first_space_joined
                            not in candidates):
                        candidates.append(month_first_space_joined)
                # Day-first dot-separated month-name date:
                # "15.Mar.2026" or "15.March.26", the way some
                # exports write the month abbreviation with
                # periods as the separators — the space
                # insertion above turns it into "15.Mar. 2026"
                # and the period-drop rewrites then leave mixed
                # separators ("15.Mar 2026") that no format
                # reads, so every such form quarantined until
                # now (verified by probe before the fix: 0 of
                # 15 valid day-first forms governed, while the
                # month-first twin "Mar.15.2026" already governed
                # through the join above). The dot between the
                # day and the month and the space between the
                # month and the year are both replaced with
                # hyphens, so the remainder parses as a
                # hyphenated month-name date; the lookahead
                # keeps the year to two or four digits
                # followed by the end, a space, or a T, so an
                # over-long year ("15.Mar.202610") or a period
                # followed by a time ("15.Mar.2026.10:30:00")
                # is untouched and still quarantines, and junk
                # after the year ("15.Mar.2026 XYZ") still fails
                # every format and quarantines. This runs in the
                # same spot as the joins above — after the
                # period-drop and trailing-period rewrites, so
                # the space only exists once the period has been
                # dropped and a trailing period ("15.Mar.2026.")
                # is dropped first — and before the colon-less
                # guard, so a malformed "15.Mar.2026T10300z"
                # time is still dropped by the guard instead of
                # governing through its joined twin; an
                # impossible "30.Feb.2026" date still fails
                # every format and quarantines normally. A
                # "Sept" form ("15.Sept.2026") reaches here
                # through the "Sept" rewrite, and a full month
                # name ("15.March.2026") through the
                # full-period rewrite. A two-digit-year form
                # ("15.Mar.26") joins to "15-Mar-26" and reads
                # through the %y formats the same way.
                for base in list(candidates):
                    day_first_dot_joined = re.sub(
                        r"\b(\d{1,2})\.((?:Jan|Feb|Mar|Apr|"
                        r"May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
                        r"[a-z]*)\s+(\d{2,4})(?=$|[\sT])",
                        r"\1-\2-\3", base, flags=re.IGNORECASE)
                    if (day_first_dot_joined != base
                            and day_first_dot_joined
                            not in candidates):
                        candidates.append(day_first_dot_joined)
                # Year-first dot-separated month-name date:
                # "2026.Mar.15" or "2026.March.15", the same
                # export quirk in year-first order — the space
                # insertion above turns it into "2026.Mar. 15"
                # and the period-drop rewrites then leave mixed
                # separators ("2026.Mar 15") that no format
                # reads, so every such form quarantined until
                # now (verified by probe before the fix: 0 of
                # 5 valid year-first forms governed). The dot
                # between the year and the month and the space
                # between the month and the day are both
                # replaced with hyphens, so the remainder parses
                # as a hyphenated month-name date; the lookahead
                # keeps the day to one or two digits followed by
                # the end, a space, or a T, so an over-long day
                # ("2026.Mar.150") or a period followed by a
                # time ("2026.Mar.15.10:30:00") is untouched
                # and still quarantines, and junk after the day
                # ("2026.Mar.15 XYZ") still fails every format
                # and quarantines. This runs in the same spot as
                # the joins above — after the period-drop and
                # trailing-period rewrites, so a trailing period
                # ("2026.Mar.15.") is dropped first — and before
                # the colon-less guard, so a malformed
                # "2026.Mar.15T10300z" time is still dropped by
                # the guard instead of governing through its
                # joined twin; an impossible "2026.Feb.30" date
                # still fails every format and quarantines
                # normally. A "Sept" form ("2026.Sept.15")
                # reaches here through the "Sept" rewrite, and a
                # full month name ("2026.March.15") through the
                # full-period rewrite. A two-digit-year
                # year-first form ("26.Mar.15") joins to
                # "26-Mar-15" and reads day-first through the
                # %d-%b-%y formats, the same reading the
                # hyphenated and slash families already give it.
                for base in list(candidates):
                    year_first_dot_joined = re.sub(
                        r"\b(\d{2,4})\.((?:Jan|Feb|Mar|Apr|"
                        r"May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
                        r"[a-z]*)\s+(\d{1,2})(?=$|[\sT])",
                        r"\1-\2-\3", base, flags=re.IGNORECASE)
                    if (year_first_dot_joined != base
                            and year_first_dot_joined
                            not in candidates):
                        candidates.append(year_first_dot_joined)
                # Day-first underscore-separated month-name date:
                # "15_Mar_2026" or "15_March_26", the way some
                # exports write the month abbreviation with
                # underscores as the separators — no earlier
                # rewrite touches underscores (the space
                # insertion only fires on a period after the
                # month, and the period-drop rewrites only drop
                # periods), so every such form quarantined
                # until now (verified by probe before the fix:
                # 0 of 15 valid day-first forms governed). Both
                # underscores are replaced with hyphens, so the
                # remainder parses as a hyphenated month-name
                # date; the lookahead keeps the year to two or
                # four digits followed by the end, a space, or
                # a T, so an over-long year ("15_Mar_202610")
                # or an underscore followed by a time
                # ("15_Mar_2026_10:30:00") is untouched and
                # still quarantines, and junk after the year
                # ("15_Mar_2026 XYZ") still fails every format
                # and quarantines. This runs in the same spot
                # as the dot joins above — after the
                # period-drop and trailing-period rewrites, so
                # a "Sept" form ("15_Sept_2026") reaches here
                # through the "Sept" rewrite, and a full month
                # name ("15_March_2026") through the
                # full-period rewrite — and before the
                # colon-less guard, so a malformed
                # "15_Mar_2026T10300z" time is still dropped
                # by the guard instead of governing through
                # its joined twin; an impossible "30_Feb_2026"
                # date still fails every format and quarantines
                # normally. A two-digit-year form ("15_Mar_26")
                # joins to "15-Mar-26" and reads through the
                # %y formats the same way. A trailing
                # underscore ("15_Mar_2026_") is untouched and
                # still quarantines — the numeric underscore
                # family has no trailing-underscore strip, so
                # this fix does not invent one.
                for base in list(candidates):
                    day_first_underscore_joined = re.sub(
                        r"\b(\d{1,2})_((?:Jan|Feb|Mar|Apr|"
                        r"May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
                        r"[a-z]*)_(\d{2,4})(?=$|[\sT])",
                        r"\1-\2-\3", base, flags=re.IGNORECASE)
                    if (day_first_underscore_joined != base
                            and day_first_underscore_joined
                            not in candidates):
                        candidates.append(day_first_underscore_joined)
                # Month-first underscore-separated month-name
                # date: "Mar_15_2026" or "March_15_26", the
                # same export quirk in month-first order — the
                # month-first space join above needs a space
                # after the month and a hyphen or period
                # between the day and the year, so an
                # underscore form never reaches it, and every
                # such form quarantined until now (verified by
                # probe before the fix: 0 of 5 valid
                # month-first forms governed). Both underscores
                # are replaced with hyphens, so the remainder
                # parses as a hyphenated month-name date; the
                # lookahead keeps the year to two or four
                # digits followed by the end, a space, or a T,
                # so an over-long year ("Mar_15_202610") or an
                # underscore followed by a time
                # ("Mar_15_2026_10:30:00") is untouched and
                # still quarantines, and junk after the year
                # ("Mar_15_2026 XYZ") still fails every format
                # and quarantines. This runs in the same spot
                # as the joins above and before the colon-less
                # guard, so a malformed "Mar_15_2026T10300z"
                # time is still dropped by the guard instead
                # of governing through its joined twin; an
                # impossible "Feb_30_2026" date still fails
                # every format and quarantines normally. A
                # "Sept" form ("Sept_15_2026") reaches here
                # through the "Sept" rewrite, and a full month
                # name ("March_15_2026") through the
                # full-period rewrite. A two-digit-year form
                # ("Mar_15_26") joins to "Mar-15-26" and reads
                # through the %y formats the same way.
                for base in list(candidates):
                    month_first_underscore_joined = re.sub(
                        r"\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|"
                        r"Aug|Sep|Oct|Nov|Dec)[a-z]*)_"
                        r"(\d{1,2})_(\d{2,4})(?=$|[\sT])",
                        r"\1-\2-\3", base, flags=re.IGNORECASE)
                    if (month_first_underscore_joined != base
                            and month_first_underscore_joined
                            not in candidates):
                        candidates.append(month_first_underscore_joined)
                # Year-first underscore-separated month-name
                # date: "2026_Mar_15" or "2026_March_15", the
                # same export quirk in year-first order — no
                # earlier rewrite touches underscores, so every
                # such form quarantined until now (verified by
                # probe before the fix: 0 of 5 valid year-first
                # forms governed). Both underscores are replaced
                # with hyphens, so the remainder parses as a
                # hyphenated month-name date; the lookahead
                # keeps the day to one or two digits followed
                # by the end, a space, or a T, so an over-long
                # day ("2026_Mar_150") or an underscore
                # followed by a time ("2026_Mar_15_10:30:00")
                # is untouched and still quarantines, and junk
                # after the day ("2026_Mar_15 XYZ") still fails
                # every format and quarantines. This runs in the
                # same spot as the joins above and before the
                # colon-less guard, so a malformed
                # "2026_Mar_15T10300z" time is still dropped by
                # the guard instead of governing through its
                # joined twin; an impossible "2026_Feb_30" date
                # still fails every format and quarantines
                # normally. A "Sept" form ("2026_Sept_15")
                # reaches here through the "Sept" rewrite, and
                # a full month name ("2026_March_15") through
                # the full-period rewrite. A two-digit-year
                # year-first form ("26_Mar_15") joins to
                # "26-Mar-15" and reads day-first through the
                # %d-%b-%y formats, the same reading the
                # hyphenated, slash, and dot families already
                # give it.
                for base in list(candidates):
                    year_first_underscore_joined = re.sub(
                        r"\b(\d{2,4})_((?:Jan|Feb|Mar|Apr|"
                        r"May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
                        r"[a-z]*)_(\d{1,2})(?=$|[\sT])",
                        r"\1-\2-\3", base, flags=re.IGNORECASE)
                    if (year_first_underscore_joined != base
                            and year_first_underscore_joined
                            not in candidates):
                        candidates.append(year_first_underscore_joined)
                # Day-first mixed-separator month-name date:
                # "15_Mar-2026", "15-Mar_2026", "15/Mar_2026",
                # "15 Mar_2026", the way some exports mix two
                # different separators around the month name —
                # no single-separator join matches, because the
                # hyphen join needs hyphens in both spots, the
                # underscore join needs underscores in both, and
                # so on, so every such form quarantined until
                # now (verified by probe before the fix: 0 of
                # 21 valid day-first, month-first, and
                # year-first mixed forms governed). Each
                # separator position accepts any of hyphen,
                # slash, underscore, or space, and both are
                # replaced with hyphens, so the remainder parses
                # as a hyphenated month-name date; a dot is
                # deliberately NOT in the class, even though a
                # dot-mixed form ("15.Mar-2026") is a real
                # mixed form — the period-drop rewrites above
                # turn a doubled period ("15.Mar..2026") into a
                # single-dot candidate ("15.Mar.2026") that no
                # format reads on its own, and a dot in this
                # class would let that deliberately-invalid
                # form govern through the dropped-period twin
                # (verified: with a dot in the class the three
                # bad dot/period tests each lose one row);
                # dot-mixed forms stay a gap for a later run,
                # which needs a join that runs before the
                # period-drop rewrites. A uniform form also
                # matches, but it produces the same hyphenated
                # candidate the uniform join already added, so
                # the candidate list is unchanged for it. The
                # lookahead keeps the year to two or
                # four digits followed by the end, a space, or
                # a T, so an over-long year ("15_Mar-202610")
                # or a separator followed by a time
                # ("15_Mar-2026_10:30:00") is untouched and
                # still quarantines, and junk after the year
                # ("15_Mar-2026 XYZ") still fails every format
                # and quarantines. A doubled separator
                # ("15_Mar--2026") never matches, and a trailing
                # separator ("15_Mar-2026_") is untouched and
                # still quarantines — no strip is invented. This
                # runs in the same spot as the joins above —
                # after the period-drop and trailing-period
                # rewrites, so a "Sept" form ("15_Sept-2026")
                # reaches here through the "Sept" rewrite, and a
                # full month name ("15_March-2026") through the
                # full-period rewrite — and before the
                # colon-less guard, so a malformed
                # "15_Mar-2026T10300z" time is still dropped by
                # the guard instead of governing through its
                # joined twin; an impossible "30_Feb-2026" date
                # still fails every format and quarantines
                # normally. A two-digit-year form ("15_Mar-26")
                # joins to "15-Mar-26" and reads through the
                # %y formats the same way.
                for base in list(candidates):
                    day_first_mixed_joined = re.sub(
                        r"\b(\d{1,2})(?:[-/_]| +)((?:Jan|Feb|Mar|"
                        r"Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|"
                        r"Dec)[a-z]*)(?:[-/_]| +)(\d{2,4})"
                        r"(?=$|[\sT])",
                        r"\1-\2-\3", base, flags=re.IGNORECASE)
                    if (day_first_mixed_joined != base
                            and day_first_mixed_joined
                            not in candidates):
                        candidates.append(day_first_mixed_joined)
                # Month-first mixed-separator month-name date:
                # "Mar_15-2026", "Mar-15_2026", "Mar 15_2026",
                # "Mar/15_2026", the same export quirk in
                # month-first order — the month-first space join
                # above needs a space after the month and a
                # hyphen or period between the day and the year,
                # and the single-separator joins need the same
                # separator twice, so every such form
                # quarantined until now (verified by probe
                # before the fix: 0 of 6 valid month-first
                # mixed forms governed). Both separators are
                # replaced with hyphens, so the remainder parses
                # as a hyphenated month-name date; the lookahead
                # keeps the year to two or four digits followed
                # by the end, a space, or a T, so an over-long
                # year ("Mar_15-202610") or a separator
                # followed by a time ("Mar_15-2026_10:30:00")
                # is untouched and still quarantines, and junk
                # after the year ("Mar_15-2026 XYZ") still fails
                # every format and quarantines. This runs in the
                # same spot as the joins above and before the
                # colon-less guard, so a malformed
                # "Mar_15-2026T10300z" time is still dropped by
                # the guard instead of governing through its
                # joined twin; an impossible "Feb_30-2026" date
                # still fails every format and quarantines
                # normally. A "Sept" form ("Sept_15-2026")
                # reaches here through the "Sept" rewrite, and a
                # full month name ("March_15-2026") through the
                # full-period rewrite. A two-digit-year form
                # ("Mar_15-26") joins to "Mar-15-26" and reads
                # through the %y formats the same way.
                for base in list(candidates):
                    month_first_mixed_joined = re.sub(
                        r"\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|"
                        r"Aug|Sep|Oct|Nov|Dec)[a-z]*)(?:[-/_]| +)"
                        r"(\d{1,2})(?:[-/_]| +)(\d{2,4})"
                        r"(?=$|[\sT])",
                        r"\1-\2-\3", base, flags=re.IGNORECASE)
                    if (month_first_mixed_joined != base
                            and month_first_mixed_joined
                            not in candidates):
                        candidates.append(month_first_mixed_joined)
                # Year-first mixed-separator month-name date:
                # "2026_Mar-15", "2026-Mar_15", "2026/Mar_15",
                # the same export quirk in year-first order — no
                # earlier rewrite touches a mixed form, so every
                # such form quarantined until now (verified by
                # probe before the fix: 0 of 5 valid year-first
                # mixed forms governed). Both separators are
                # replaced with hyphens, so the remainder parses
                # as a hyphenated month-name date; the lookahead
                # keeps the day to one or two digits followed by
                # the end, a space, or a T, so an over-long day
                # ("2026_Mar-150") or a separator followed by a
                # time ("2026_Mar-15_10:30:00") is untouched and
                # still quarantines, and junk after the day
                # ("2026_Mar-15 XYZ") still fails every format
                # and quarantines. This runs in the same spot as
                # the joins above and before the colon-less
                # guard, so a malformed "2026_Mar-15T10300z"
                # time is still dropped by the guard instead of
                # governing through its joined twin; an
                # impossible "2026_Feb-30" date still fails
                # every format and quarantines normally. A
                # "Sept" form ("2026_Sept-15") reaches here
                # through the "Sept" rewrite, and a full month
                # name ("2026_March-15") through the
                # full-period rewrite. A two-digit-year
                # year-first form ("26_Mar-15") joins to
                # "26-Mar-15" and reads day-first through the
                # %d-%b-%y formats, the same reading the
                # hyphenated, slash, dot, and underscore
                # families already give it.
                for base in list(candidates):
                    year_first_mixed_joined = re.sub(
                        r"\b(\d{2,4})(?:[-/_]| +)((?:Jan|Feb|Mar|"
                        r"Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|"
                        r"Dec)[a-z]*)(?:[-/_]| +)(\d{1,2})"
                        r"(?=$|[\sT])",
                        r"\1-\2-\3", base, flags=re.IGNORECASE)
                    if (year_first_mixed_joined != base
                            and year_first_mixed_joined
                            not in candidates):
                        candidates.append(year_first_mixed_joined)
                # Colon-less time guard (see the comment
                # above): drop any candidate whose trailing
                # colon-less time is not exactly six digits
                # (with an optional one-to-six-digit fraction)
                # or exactly four digits with no fraction.
                # A T-separated time is always a time; a
                # space-separated time is checked after a
                # four-digit year, after a comma two-digit
                # year, or after a two-digit-year day-first
                # or no-comma month-first date, where the arm
                # is anchored to the month name so the year
                # cannot be mistaken for the time itself.
                # The two-digit-year arms have slash twins, so a
                # space-separated colon-less time after a
                # two-digit-year slash month-name date is checked
                # the same way.
                for candidate in list(candidates):
                    time_match = re.search(
                        r"T(\d+)(?:\.(\d+))?$", candidate)
                    if time_match is None:
                        time_match = re.search(
                            r"\d{4} (\d+)(?:\.(\d+))?$", candidate)
                    if time_match is None:
                        time_match = re.search(
                            r", \d{2} (\d+)(?:\.(\d+))?$", candidate)
                    if time_match is None:
                        time_match = re.search(
                            r"\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|"
                            r"Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{2} "
                            r"(\d+)(?:\.(\d+))?$", candidate,
                            flags=re.IGNORECASE)
                    if time_match is None:
                        time_match = re.search(
                            r"\d{1,2}-(?:Jan|Feb|Mar|Apr|May|Jun|"
                            r"Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*-\d{2} "
                            r"(\d+)(?:\.(\d+))?$", candidate,
                            flags=re.IGNORECASE)
                    if time_match is None:
                        time_match = re.search(
                            r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|"
                            r"Sep|Oct|Nov|Dec)[a-z]* \d{1,2} \d{2} "
                            r"(\d+)(?:\.(\d+))?$", candidate,
                            flags=re.IGNORECASE)
                    if time_match is None:
                        time_match = re.search(
                            r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|"
                            r"Sep|Oct|Nov|Dec)[a-z]*-\d{1,2}-\d{2} "
                            r"(\d+)(?:\.(\d+))?$", candidate,
                            flags=re.IGNORECASE)
                    if time_match is None:
                        time_match = re.search(
                            r"\d{1,2}/(?:Jan|Feb|Mar|Apr|May|Jun|"
                            r"Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*/\d{2} "
                            r"(\d+)(?:\.(\d+))?$", candidate,
                            flags=re.IGNORECASE)
                    if time_match is None:
                        time_match = re.search(
                            r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|"
                            r"Sep|Oct|Nov|Dec)[a-z]*/\d{1,2}/\d{2} "
                            r"(\d+)(?:\.(\d+))?$", candidate,
                            flags=re.IGNORECASE)
                    if time_match is not None:
                        digits, frac = time_match.groups()
                        if not ((len(digits) == 6
                                 and (frac is None
                                      or 1 <= len(frac) <= 6))
                                or (len(digits) == 4
                                    and frac is None)):
                            candidates.remove(candidate)
                for candidate in candidates:
                    for fmt in ("%b %d, %Y", "%B %d, %Y",
                                "%b %d %Y", "%B %d %Y",
                                "%d %b %Y", "%d %B %Y",
                                "%d-%b-%Y", "%b-%d-%Y",
                                "%d-%B-%Y", "%B-%d-%Y",
                                "%Y-%b-%d", "%Y-%B-%d",
                                "%d/%b/%Y", "%b/%d/%Y",
                                "%d/%B/%Y", "%B/%d/%Y",
                                "%Y/%b/%d", "%Y/%B/%d",
                                "%Y-%b-%d %H:%M:%S",
                                "%Y-%B-%d %H:%M:%S",
                                "%Y/%b/%d %H:%M:%S",
                                "%Y/%B/%d %H:%M:%S",
                                "%Y-%b-%d %H:%M",
                                "%Y-%B-%d %H:%M",
                                "%Y/%b/%d %H:%M",
                                "%Y/%B/%d %H:%M",
                                "%Y-%b-%dT%H:%M:%S",
                                "%Y-%B-%dT%H:%M:%S",
                                "%Y/%b/%dT%H:%M:%S",
                                "%Y/%B/%dT%H:%M:%S",
                                "%Y-%b-%dT%H:%M",
                                "%Y-%B-%dT%H:%M",
                                "%Y/%b/%dT%H:%M",
                                "%Y/%B/%dT%H:%M",
                                "%Y-%b-%d T%H:%M",
                                "%Y-%B-%d T%H:%M",
                                "%Y/%b/%d T%H:%M",
                                "%Y/%B/%d T%H:%M",
                                "%Y-%b-%d T%H:%M:%S",
                                "%Y-%B-%d T%H:%M:%S",
                                "%Y/%b/%d T%H:%M:%S",
                                "%Y/%B/%d T%H:%M:%S",
                                "%Y-%b-%d %H:%M:%S.%f",
                                "%Y-%B-%d %H:%M:%S.%f",
                                "%Y/%b/%d %H:%M:%S.%f",
                                "%Y/%B/%d %H:%M:%S.%f",
                                "%Y-%b-%dT%H:%M:%S.%f",
                                "%Y-%B-%dT%H:%M:%S.%f",
                                "%Y/%b/%dT%H:%M:%S.%f",
                                "%Y/%B/%dT%H:%M:%S.%f",
                                "%Y-%b-%d T%H:%M:%S.%f",
                                "%Y-%B-%d T%H:%M:%S.%f",
                                "%Y/%b/%d T%H:%M:%S.%f",
                                "%Y/%B/%d T%H:%M:%S.%f",
                                "%Y-%b-%dT%H%M%S",
                                "%Y-%B-%dT%H%M%S",
                                "%Y/%b/%dT%H%M%S",
                                "%Y/%B/%dT%H%M%S",
                                "%Y-%b-%d %H%M%S",
                                "%Y-%B-%d %H%M%S",
                                "%Y/%b/%d %H%M%S",
                                "%Y/%B/%d %H%M%S",
                                "%Y-%b-%dT%H%M",
                                "%Y-%B-%dT%H%M",
                                "%Y/%b/%dT%H%M",
                                "%Y/%B/%dT%H%M",
                                "%Y-%b-%d %H%M",
                                "%Y-%B-%d %H%M",
                                "%Y/%b/%d %H%M",
                                "%Y/%B/%d %H%M",
                                "%Y-%b-%dT%H%M%S.%f",
                                "%Y-%B-%dT%H%M%S.%f",
                                "%Y/%b/%dT%H%M%S.%f",
                                "%Y/%B/%dT%H%M%S.%f",
                                "%Y-%b-%d %H%M%S.%f",
                                "%Y-%B-%d %H%M%S.%f",
                                "%Y/%b/%d %H%M%S.%f",
                                "%Y/%B/%d %H%M%S.%f",
                                "%b %d, %Y %H:%M:%S",
                                "%B %d, %Y %H:%M:%S",
                                "%b %d %Y %H:%M:%S",
                                "%B %d %Y %H:%M:%S",
                                "%b %d, %Y %H:%M",
                                "%B %d, %Y %H:%M",
                                "%b %d %Y %H:%M",
                                "%B %d %Y %H:%M",
                                "%b %d, %YT%H:%M:%S",
                                "%B %d, %YT%H:%M:%S",
                                "%b %d %YT%H:%M:%S",
                                "%B %d %YT%H:%M:%S",
                                "%d %b %Y %H:%M:%S",
                                "%d %B %Y %H:%M:%S",
                                "%d %b %Y %H:%M",
                                "%d %B %Y %H:%M",
                                "%d %b %YT%H:%M:%S",
                                "%d %B %YT%H:%M:%S",
                                "%b %d, %YT%H:%M",
                                "%B %d, %YT%H:%M",
                                "%b %d %YT%H:%M",
                                "%B %d %YT%H:%M",
                                "%d %b %YT%H:%M",
                                "%d %B %YT%H:%M",
                                "%b %d, %Y T%H:%M",
                                "%B %d, %Y T%H:%M",
                                "%b %d %Y T%H:%M",
                                "%B %d %Y T%H:%M",
                                "%d %b %Y T%H:%M",
                                "%d %B %Y T%H:%M",
                                "%b %d, %Y T%H:%M:%S",
                                "%B %d, %Y T%H:%M:%S",
                                "%b %d %Y T%H:%M:%S",
                                "%B %d %Y T%H:%M:%S",
                                "%d %b %Y T%H:%M:%S",
                                "%d %B %Y T%H:%M:%S",
                                "%b %d, %Y T%H:%M:%S.%f",
                                "%B %d, %Y T%H:%M:%S.%f",
                                "%b %d %Y T%H:%M:%S.%f",
                                "%B %d %Y T%H:%M:%S.%f",
                                "%d %b %Y T%H:%M:%S.%f",
                                "%d %B %Y T%H:%M:%S.%f",
                                "%d-%b-%Y %H:%M:%S",
                                "%b-%d-%Y %H:%M:%S",
                                "%d-%B-%Y %H:%M:%S",
                                "%B-%d-%Y %H:%M:%S",
                                "%d/%b/%Y %H:%M:%S",
                                "%b/%d/%Y %H:%M:%S",
                                "%d/%B/%Y %H:%M:%S",
                                "%B/%d/%Y %H:%M:%S",
                                "%d-%b-%Y %H:%M",
                                "%b-%d-%Y %H:%M",
                                "%d-%B-%Y %H:%M",
                                "%B-%d-%Y %H:%M",
                                "%d/%b/%Y %H:%M",
                                "%b/%d/%Y %H:%M",
                                "%d/%B/%Y %H:%M",
                                "%B/%d/%Y %H:%M",
                                "%d-%b-%YT%H:%M:%S",
                                "%b-%d-%YT%H:%M:%S",
                                "%d-%B-%YT%H:%M:%S",
                                "%B-%d-%YT%H:%M:%S",
                                "%d/%b/%YT%H:%M:%S",
                                "%b/%d/%YT%H:%M:%S",
                                "%d/%B/%YT%H:%M:%S",
                                "%B/%d/%YT%H:%M:%S",
                                "%d-%b-%YT%H:%M",
                                "%b-%d-%YT%H:%M",
                                "%d-%B-%YT%H:%M",
                                "%B-%d-%YT%H:%M",
                                "%d/%b/%YT%H:%M",
                                "%b/%d/%YT%H:%M",
                                "%d/%B/%YT%H:%M",
                                "%B/%d/%YT%H:%M",
                                "%d-%b-%Y T%H:%M",
                                "%b-%d-%Y T%H:%M",
                                "%d-%B-%Y T%H:%M",
                                "%B-%d-%Y T%H:%M",
                                "%d/%b/%Y T%H:%M",
                                "%b/%d/%Y T%H:%M",
                                "%d/%B/%Y T%H:%M",
                                "%B/%d/%Y T%H:%M",
                                "%d-%b-%Y T%H:%M:%S",
                                "%b-%d-%Y T%H:%M:%S",
                                "%d-%B-%Y T%H:%M:%S",
                                "%B-%d-%Y T%H:%M:%S",
                                "%d/%b/%Y T%H:%M:%S",
                                "%b/%d/%Y T%H:%M:%S",
                                "%d/%B/%Y T%H:%M:%S",
                                "%B/%d/%Y T%H:%M:%S",
                                "%d-%b-%Y T%H:%M:%S.%f",
                                "%b-%d-%Y T%H:%M:%S.%f",
                                "%d-%B-%Y T%H:%M:%S.%f",
                                "%B-%d-%Y T%H:%M:%S.%f",
                                "%d/%b/%Y T%H:%M:%S.%f",
                                "%b/%d/%Y T%H:%M:%S.%f",
                                "%d/%B/%Y T%H:%M:%S.%f",
                                "%B/%d/%Y T%H:%M:%S.%f",
                                "%b %d, %Y %H:%M:%S.%f",
                                "%B %d, %Y %H:%M:%S.%f",
                                "%b %d %Y %H:%M:%S.%f",
                                "%B %d %Y %H:%M:%S.%f",
                                "%b %d, %YT%H:%M:%S.%f",
                                "%B %d, %YT%H:%M:%S.%f",
                                "%b %d %YT%H:%M:%S.%f",
                                "%B %d %YT%H:%M:%S.%f",
                                "%d %b %Y %H:%M:%S.%f",
                                "%d %B %Y %H:%M:%S.%f",
                                "%d %b %YT%H:%M:%S.%f",
                                "%d %B %YT%H:%M:%S.%f",
                                "%d-%b-%Y %H:%M:%S.%f",
                                "%b-%d-%Y %H:%M:%S.%f",
                                "%d-%B-%Y %H:%M:%S.%f",
                                "%B-%d-%Y %H:%M:%S.%f",
                                "%d/%b/%Y %H:%M:%S.%f",
                                "%b/%d/%Y %H:%M:%S.%f",
                                "%d/%B/%Y %H:%M:%S.%f",
                                "%B/%d/%Y %H:%M:%S.%f",
                                "%d-%b-%YT%H:%M:%S.%f",
                                "%b-%d-%YT%H:%M:%S.%f",
                                "%d-%B-%YT%H:%M:%S.%f",
                                "%B-%d-%YT%H:%M:%S.%f",
                                "%d/%b/%YT%H:%M:%S.%f",
                                "%b/%d/%YT%H:%M:%S.%f",
                                "%d/%B/%YT%H:%M:%S.%f",
                                "%B/%d/%YT%H:%M:%S.%f",
                                "%b %d, %y", "%B %d, %y",
                                "%b %d %y", "%B %d %y",
                                "%d %b %y", "%d %B %y",
                                "%d-%b-%y", "%b-%d-%y",
                                "%d-%B-%y", "%B-%d-%y",
                                "%d/%b/%y", "%b/%d/%y",
                                "%d/%B/%y", "%B/%d/%y",
                                "%b %d, %y %H:%M:%S",
                                "%B %d, %y %H:%M:%S",
                                "%b %d %y %H:%M:%S",
                                "%B %d %y %H:%M:%S",
                                "%b %d, %y %H:%M",
                                "%B %d, %y %H:%M",
                                "%b %d %y %H:%M",
                                "%B %d %y %H:%M",
                                "%b %d, %yT%H:%M:%S",
                                "%B %d, %yT%H:%M:%S",
                                "%b %d %yT%H:%M:%S",
                                "%B %d %yT%H:%M:%S",
                                "%d %b %y %H:%M:%S",
                                "%d %B %y %H:%M:%S",
                                "%d %b %y %H:%M",
                                "%d %B %y %H:%M",
                                "%d %b %yT%H:%M:%S",
                                "%d %B %yT%H:%M:%S",
                                "%b %d, %yT%H:%M",
                                "%B %d, %yT%H:%M",
                                "%b %d %yT%H:%M",
                                "%B %d %yT%H:%M",
                                "%d %b %yT%H:%M",
                                "%d %B %yT%H:%M",
                                "%b %d, %y T%H:%M",
                                "%B %d, %y T%H:%M",
                                "%b %d %y T%H:%M",
                                "%B %d %y T%H:%M",
                                "%d %b %y T%H:%M",
                                "%d %B %y T%H:%M",
                                "%b %d, %y T%H:%M:%S",
                                "%B %d, %y T%H:%M:%S",
                                "%b %d %y T%H:%M:%S",
                                "%B %d %y T%H:%M:%S",
                                "%d %b %y T%H:%M:%S",
                                "%d %B %y T%H:%M:%S",
                                "%b %d, %y T%H:%M:%S.%f",
                                "%B %d, %y T%H:%M:%S.%f",
                                "%b %d %y T%H:%M:%S.%f",
                                "%B %d %y T%H:%M:%S.%f",
                                "%d %b %y T%H:%M:%S.%f",
                                "%d %B %y T%H:%M:%S.%f",
                                "%d-%b-%y %H:%M:%S",
                                "%b-%d-%y %H:%M:%S",
                                "%d-%B-%y %H:%M:%S",
                                "%B-%d-%y %H:%M:%S",
                                "%d/%b/%y %H:%M:%S",
                                "%b/%d/%y %H:%M:%S",
                                "%d/%B/%y %H:%M:%S",
                                "%B/%d/%y %H:%M:%S",
                                "%d-%b-%y %H:%M",
                                "%b-%d-%y %H:%M",
                                "%d-%B-%y %H:%M",
                                "%B-%d-%y %H:%M",
                                "%d/%b/%y %H:%M",
                                "%b/%d/%y %H:%M",
                                "%d/%B/%y %H:%M",
                                "%B/%d/%y %H:%M",
                                "%d-%b-%yT%H:%M:%S",
                                "%b-%d-%yT%H:%M:%S",
                                "%d-%B-%yT%H:%M:%S",
                                "%B-%d-%yT%H:%M:%S",
                                "%d/%b/%yT%H:%M:%S",
                                "%b/%d/%yT%H:%M:%S",
                                "%d/%B/%yT%H:%M:%S",
                                "%B/%d/%yT%H:%M:%S",
                                "%d-%b-%yT%H:%M",
                                "%b-%d-%yT%H:%M",
                                "%d-%B-%yT%H:%M",
                                "%B-%d-%yT%H:%M",
                                "%d/%b/%yT%H:%M",
                                "%b/%d/%yT%H:%M",
                                "%d/%B/%yT%H:%M",
                                "%B/%d/%yT%H:%M",
                                "%d-%b-%y T%H:%M",
                                "%b-%d-%y T%H:%M",
                                "%d-%B-%y T%H:%M",
                                "%B-%d-%y T%H:%M",
                                "%d/%b/%y T%H:%M",
                                "%b/%d/%y T%H:%M",
                                "%d/%B/%y T%H:%M",
                                "%B/%d/%y T%H:%M",
                                "%d-%b-%y T%H:%M:%S",
                                "%b-%d-%y T%H:%M:%S",
                                "%d-%B-%y T%H:%M:%S",
                                "%B-%d-%y T%H:%M:%S",
                                "%d/%b/%y T%H:%M:%S",
                                "%b/%d/%y T%H:%M:%S",
                                "%d/%B/%y T%H:%M:%S",
                                "%B/%d/%y T%H:%M:%S",
                                "%d-%b-%y T%H:%M:%S.%f",
                                "%b-%d-%y T%H:%M:%S.%f",
                                "%d-%B-%y T%H:%M:%S.%f",
                                "%B-%d-%y T%H:%M:%S.%f",
                                "%d/%b/%y T%H:%M:%S.%f",
                                "%b/%d/%y T%H:%M:%S.%f",
                                "%d/%B/%y T%H:%M:%S.%f",
                                "%B/%d/%y T%H:%M:%S.%f",
                                "%b %d, %y %H:%M:%S.%f",
                                "%B %d, %y %H:%M:%S.%f",
                                "%b %d %y %H:%M:%S.%f",
                                "%B %d %y %H:%M:%S.%f",
                                "%b %d, %yT%H:%M:%S.%f",
                                "%B %d, %yT%H:%M:%S.%f",
                                "%b %d %yT%H:%M:%S.%f",
                                "%B %d %yT%H:%M:%S.%f",
                                "%d %b %y %H:%M:%S.%f",
                                "%d %B %y %H:%M:%S.%f",
                                "%d %b %yT%H:%M:%S.%f",
                                "%d %B %yT%H:%M:%S.%f",
                                "%d-%b-%y %H:%M:%S.%f",
                                "%b-%d-%y %H:%M:%S.%f",
                                "%d-%B-%y %H:%M:%S.%f",
                                "%B-%d-%y %H:%M:%S.%f",
                                "%d/%b/%y %H:%M:%S.%f",
                                "%b/%d/%y %H:%M:%S.%f",
                                "%d/%B/%y %H:%M:%S.%f",
                                "%B/%d/%y %H:%M:%S.%f",
                                "%d-%b-%yT%H:%M:%S.%f",
                                "%b-%d-%yT%H:%M:%S.%f",
                                "%d-%B-%yT%H:%M:%S.%f",
                                "%B-%d-%yT%H:%M:%S.%f",
                                "%d/%b/%yT%H:%M:%S.%f",
                                "%b/%d/%yT%H:%M:%S.%f",
                                "%d/%B/%yT%H:%M:%S.%f",
                                "%B/%d/%yT%H:%M:%S.%f",
                                "%b %d, %YT%H%M%S",
                                "%B %d, %YT%H%M%S",
                                "%b %d %YT%H%M%S",
                                "%B %d %YT%H%M%S",
                                "%b %d, %Y %H%M%S",
                                "%B %d, %Y %H%M%S",
                                "%b %d %Y %H%M%S",
                                "%B %d %Y %H%M%S",
                                "%d %b %YT%H%M%S",
                                "%d %B %YT%H%M%S",
                                "%d %b %Y %H%M%S",
                                "%d %B %Y %H%M%S",
                                "%d-%b-%YT%H%M%S",
                                "%b-%d-%YT%H%M%S",
                                "%d-%B-%YT%H%M%S",
                                "%B-%d-%YT%H%M%S",
                                "%d/%b/%YT%H%M%S",
                                "%b/%d/%YT%H%M%S",
                                "%d/%B/%YT%H%M%S",
                                "%B/%d/%YT%H%M%S",
                                "%d-%b-%Y %H%M%S",
                                "%b-%d-%Y %H%M%S",
                                "%d-%B-%Y %H%M%S",
                                "%B-%d-%Y %H%M%S",
                                "%d/%b/%Y %H%M%S",
                                "%b/%d/%Y %H%M%S",
                                "%d/%B/%Y %H%M%S",
                                "%B/%d/%Y %H%M%S",
                                "%b %d, %YT%H%M",
                                "%B %d, %YT%H%M",
                                "%b %d %YT%H%M",
                                "%B %d %YT%H%M",
                                "%b %d, %Y %H%M",
                                "%B %d, %Y %H%M",
                                "%b %d %Y %H%M",
                                "%B %d %Y %H%M",
                                "%d %b %YT%H%M",
                                "%d %B %YT%H%M",
                                "%d %b %Y %H%M",
                                "%d %B %Y %H%M",
                                "%d-%b-%YT%H%M",
                                "%b-%d-%YT%H%M",
                                "%d-%B-%YT%H%M",
                                "%B-%d-%YT%H%M",
                                "%d/%b/%YT%H%M",
                                "%b/%d/%YT%H%M",
                                "%d/%B/%YT%H%M",
                                "%B/%d/%YT%H%M",
                                "%d-%b-%Y %H%M",
                                "%b-%d-%Y %H%M",
                                "%d-%B-%Y %H%M",
                                "%B-%d-%Y %H%M",
                                "%d/%b/%Y %H%M",
                                "%b/%d/%Y %H%M",
                                "%d/%B/%Y %H%M",
                                "%B/%d/%Y %H%M",
                                "%b %d, %YT%H%M%S.%f",
                                "%B %d, %YT%H%M%S.%f",
                                "%b %d %YT%H%M%S.%f",
                                "%B %d %YT%H%M%S.%f",
                                "%b %d, %Y %H%M%S.%f",
                                "%B %d, %Y %H%M%S.%f",
                                "%b %d %Y %H%M%S.%f",
                                "%B %d %Y %H%M%S.%f",
                                "%d %b %YT%H%M%S.%f",
                                "%d %B %YT%H%M%S.%f",
                                "%d %b %Y %H%M%S.%f",
                                "%d %B %Y %H%M%S.%f",
                                "%d-%b-%YT%H%M%S.%f",
                                "%b-%d-%YT%H%M%S.%f",
                                "%d-%B-%YT%H%M%S.%f",
                                "%B-%d-%YT%H%M%S.%f",
                                "%d/%b/%YT%H%M%S.%f",
                                "%b/%d/%YT%H%M%S.%f",
                                "%d/%B/%YT%H%M%S.%f",
                                "%B/%d/%YT%H%M%S.%f",
                                "%d-%b-%Y %H%M%S.%f",
                                "%b-%d-%Y %H%M%S.%f",
                                "%d-%B-%Y %H%M%S.%f",
                                "%B-%d-%Y %H%M%S.%f",
                                "%d/%b/%Y %H%M%S.%f",
                                "%b/%d/%Y %H%M%S.%f",
                                "%d/%B/%Y %H%M%S.%f",
                                "%B/%d/%Y %H%M%S.%f",
                                "%d-%b-%Y T%H%M%S",
                                "%b-%d-%Y T%H%M%S",
                                "%d-%B-%Y T%H%M%S",
                                "%B-%d-%Y T%H%M%S",
                                "%d/%b/%Y T%H%M%S",
                                "%b/%d/%Y T%H%M%S",
                                "%d/%B/%Y T%H%M%S",
                                "%B/%d/%Y T%H%M%S",
                                "%d-%b-%Y T%H%M",
                                "%b-%d-%Y T%H%M",
                                "%d-%B-%Y T%H%M",
                                "%B-%d-%Y T%H%M",
                                "%d/%b/%Y T%H%M",
                                "%b/%d/%Y T%H%M",
                                "%d/%B/%Y T%H%M",
                                "%B/%d/%Y T%H%M",
                                "%d-%b-%Y T%H%M%S.%f",
                                "%b-%d-%Y T%H%M%S.%f",
                                "%d-%B-%Y T%H%M%S.%f",
                                "%B-%d-%Y T%H%M%S.%f",
                                "%d/%b/%Y T%H%M%S.%f",
                                "%b/%d/%Y T%H%M%S.%f",
                                "%d/%B/%Y T%H%M%S.%f",
                                "%B/%d/%Y T%H%M%S.%f",
                                "%b %d, %Y T%H%M%S",
                                "%B %d, %Y T%H%M%S",
                                "%b %d %Y T%H%M%S",
                                "%B %d %Y T%H%M%S",
                                "%d %b %Y T%H%M%S",
                                "%d %B %Y T%H%M%S",
                                "%b %d, %Y T%H%M",
                                "%B %d, %Y T%H%M",
                                "%b %d %Y T%H%M",
                                "%B %d %Y T%H%M",
                                "%d %b %Y T%H%M",
                                "%d %B %Y T%H%M",
                                "%b %d, %Y T%H%M%S.%f",
                                "%B %d, %Y T%H%M%S.%f",
                                "%b %d %Y T%H%M%S.%f",
                                "%B %d %Y T%H%M%S.%f",
                                "%d %b %Y T%H%M%S.%f",
                                "%d %B %Y T%H%M%S.%f",
                                "%b %d, %yT%H%M%S",
                                "%B %d, %yT%H%M%S",
                                "%b %d %yT%H%M%S",
                                "%B %d %yT%H%M%S",
                                "%b %d, %y %H%M%S",
                                "%B %d, %y %H%M%S",
                                "%b %d %y %H%M%S",
                                "%B %d %y %H%M%S",
                                "%d %b %yT%H%M%S",
                                "%d %B %yT%H%M%S",
                                "%d %b %y %H%M%S",
                                "%d %B %y %H%M%S",
                                "%d-%b-%yT%H%M%S",
                                "%b-%d-%yT%H%M%S",
                                "%d-%B-%yT%H%M%S",
                                "%B-%d-%yT%H%M%S",
                                "%d/%b/%yT%H%M%S",
                                "%b/%d/%yT%H%M%S",
                                "%d/%B/%yT%H%M%S",
                                "%B/%d/%yT%H%M%S",
                                "%d-%b-%y %H%M%S",
                                "%b-%d-%y %H%M%S",
                                "%d-%B-%y %H%M%S",
                                "%B-%d-%y %H%M%S",
                                "%d/%b/%y %H%M%S",
                                "%b/%d/%y %H%M%S",
                                "%d/%B/%y %H%M%S",
                                "%B/%d/%y %H%M%S",
                                "%b %d, %yT%H%M",
                                "%B %d, %yT%H%M",
                                "%b %d %yT%H%M",
                                "%B %d %yT%H%M",
                                "%b %d, %y %H%M",
                                "%B %d, %y %H%M",
                                "%b %d %y %H%M",
                                "%B %d %y %H%M",
                                "%d %b %yT%H%M",
                                "%d %B %yT%H%M",
                                "%d %b %y %H%M",
                                "%d %B %y %H%M",
                                "%d-%b-%yT%H%M",
                                "%b-%d-%yT%H%M",
                                "%d-%B-%yT%H%M",
                                "%B-%d-%yT%H%M",
                                "%d/%b/%yT%H%M",
                                "%b/%d/%yT%H%M",
                                "%d/%B/%yT%H%M",
                                "%B/%d/%yT%H%M",
                                "%d-%b-%y %H%M",
                                "%b-%d-%y %H%M",
                                "%d-%B-%y %H%M",
                                "%B-%d-%y %H%M",
                                "%d/%b/%y %H%M",
                                "%b/%d/%y %H%M",
                                "%d/%B/%y %H%M",
                                "%B/%d/%y %H%M",
                                "%b %d, %yT%H%M%S.%f",
                                "%B %d, %yT%H%M%S.%f",
                                "%b %d %yT%H%M%S.%f",
                                "%B %d %yT%H%M%S.%f",
                                "%b %d, %y %H%M%S.%f",
                                "%B %d, %y %H%M%S.%f",
                                "%b %d %y %H%M%S.%f",
                                "%B %d %y %H%M%S.%f",
                                "%d %b %yT%H%M%S.%f",
                                "%d %B %yT%H%M%S.%f",
                                "%d %b %y %H%M%S.%f",
                                "%d %B %y %H%M%S.%f",
                                "%d-%b-%yT%H%M%S.%f",
                                "%b-%d-%yT%H%M%S.%f",
                                "%d-%B-%yT%H%M%S.%f",
                                "%B-%d-%yT%H%M%S.%f",
                                "%d/%b/%yT%H%M%S.%f",
                                "%b/%d/%yT%H%M%S.%f",
                                "%d/%B/%yT%H%M%S.%f",
                                "%B/%d/%yT%H%M%S.%f",
                                "%d-%b-%y %H%M%S.%f",
                                "%b-%d-%y %H%M%S.%f",
                                "%d-%B-%y %H%M%S.%f",
                                "%B-%d-%y %H%M%S.%f",
                                "%d/%b/%y %H%M%S.%f",
                                "%b/%d/%y %H%M%S.%f",
                                "%d/%B/%y %H%M%S.%f",
                                "%B/%d/%y %H%M%S.%f",
                                "%d-%b-%y T%H%M%S",
                                "%b-%d-%y T%H%M%S",
                                "%d-%B-%y T%H%M%S",
                                "%B-%d-%y T%H%M%S",
                                "%d/%b/%y T%H%M%S",
                                "%b/%d/%y T%H%M%S",
                                "%d/%B/%y T%H%M%S",
                                "%B/%d/%y T%H%M%S",
                                "%d-%b-%y T%H%M",
                                "%b-%d-%y T%H%M",
                                "%d-%B-%y T%H%M",
                                "%B-%d-%y T%H%M",
                                "%d/%b/%y T%H%M",
                                "%b/%d/%y T%H%M",
                                "%d/%B/%y T%H%M",
                                "%B/%d/%y T%H%M",
                                "%d-%b-%y T%H%M%S.%f",
                                "%b-%d-%y T%H%M%S.%f",
                                "%d-%B-%y T%H%M%S.%f",
                                "%B-%d-%y T%H%M%S.%f",
                                "%d/%b/%y T%H%M%S.%f",
                                "%b/%d/%y T%H%M%S.%f",
                                "%d/%B/%y T%H%M%S.%f",
                                "%B/%d/%y T%H%M%S.%f",
                                "%b %d, %y T%H%M%S",
                                "%B %d, %y T%H%M%S",
                                "%b %d %y T%H%M%S",
                                "%B %d %y T%H%M%S",
                                "%d %b %y T%H%M%S",
                                "%d %B %y T%H%M%S",
                                "%b %d, %y T%H%M",
                                "%B %d, %y T%H%M",
                                "%b %d %y T%H%M",
                                "%B %d %y T%H%M",
                                "%d %b %y T%H%M",
                                "%d %B %y T%H%M",
                                "%b %d, %y T%H%M%S.%f",
                                "%B %d, %y T%H%M%S.%f",
                                "%b %d %y T%H%M%S.%f",
                                "%B %d %y T%H%M%S.%f",
                                "%d %b %y T%H%M%S.%f",
                                "%d %B %y T%H%M%S.%f"):
                        try:
                            cleaned["service_date"] = datetime.strptime(
                                candidate, fmt).strftime("%Y-%m-%d")
                            break
                        except ValueError:
                            continue
                    if cleaned["service_date"] != date:
                        break
            elif isinstance(date, str) and (
                    re.fullmatch(r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2})\.?", date)
                    or re.fullmatch(
                        r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                        r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                        r"Thu|Fri|Sat|Sun)[,\s]+\d{1,2}-\d{1,2}-(?:\d{4}|\d{2})\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2})[ T]\d{1,2}:\d{2}"
                        r"(?::\d{2}(?:\.\d+)?)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2})[ T]\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2})[ T]\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2})[ T]\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) T\d{1,2}:\d{2}"
                        r"(?::\d{2}(?:\.\d+)?)?"
                        r"(?:\s*(?:(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) T\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) T\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?\s*(?:AM|PM)\s+"
                        r"(?:(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) T\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?(?:\s*(?:(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2})T\d{6}"
                        r"(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2})T\d{6}"
                        r"(?:\.\d+)?\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2})T\d{6}"
                        r"(?:\.\d+)?\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2})T\d{6}"
                        r"(?:\.\d+)?(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2})T\d{4}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2})T\d{4}"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2})T\d{4}"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2})T\d{4}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) T\d{6}"
                        r"(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) T\d{6}"
                        r"(?:\.\d+)?\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) T\d{6}"
                        r"(?:\.\d+)?\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) T\d{6}"
                        r"(?:\.\d+)?(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) T\d{4}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) T\d{4}"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) T\d{4}"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) T\d{4}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) \d{6}"
                        r"(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) \d{6}"
                        r"(?:\.\d+)?\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) \d{6}"
                        r"(?:\.\d+)?\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) \d{6}"
                        r"(?:\.\d+)?(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) \d{4}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) \d{4}"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) \d{4}"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) \d{4}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2})[ T]\d{1,2}\s*(?:AM|PM)"
                        r"(?:\s+(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2})[ T]\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) T\d{1,2}\s*(?:AM|PM)"
                        r"(?:\s+(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{1,2}-\d{1,2}-(?:\d{4}|\d{2}) T\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)):
                # Numeric hyphen form: "03-15-2026" (US) or an
                # unambiguous day-first "15-03-2026", or the
                # weekday-prefixed form ("Sunday, 03-15-2026" or
                # "Mon, 15-03-2026", the way email-style
                # timestamps write dates) — the weekday label is
                # dropped (it is not validated against the date)
                # and the remainder parses as a numeric hyphen
                # date. The US form is tried first, mirroring the
                # slash-date rule, so only a first component
                # above 12 reaches the DD-MM-YYYY attempt. An ISO
                # date never reaches here: its four-digit first
                # component does not match the pattern. An
                # impossible date fails every format and is left
                # untouched so the gates quarantine it normally,
                # as does a bogus weekday label ("Funday,
                # 03-15-2026"), which the pattern does not strip.
                # A numeric hyphen datetime ("03-15-2026
                # 10:30:00", the way some exports write hyphen
                # dates with a time stamp) normalizes to its
                # date part the same way, as does a
                # timezone-suffixed numeric hyphen datetime
                # ("03-15-2026 10:30:00Z",
                # "15-03-2026T09:00:00-04:00", or a
                # weekday-prefixed "Sunday, 03-16-2026
                # 10:30:00+05:30", the way API and EHR exports
                # write hyphen datetimes with a zone) — the
                # suffix is stripped (a trailing "Z", or a
                # well-formed numeric offset, hours 00-14,
                # minutes 00-59, colon optional) and the date
                # part governs; the offset itself is not
                # converted. A space-separated suffix
                # ("03-15-2026 10:30:00 +05:00" or
                # "03-15-2026 10:30:00 Z", the way API and EHR
                # exports write zoned hyphen timestamps with a
                # space before the zone) strips the same way,
                # and the separating space goes with it —
                # stripping the suffix alone leaves a trailing
                # space that strptime rejects, so the
                # space-separated form quarantined until now
                # while the attached form governed (verified by
                # probe before the fix; the guard arms are
                # strict fullmatches, so they widen to accept
                # an optional space before the trailing zone
                # too; the same latent issue still stands in
                # the two-digit-year compact family for a later
                # run). A fractional-second hyphen datetime
                # ("03-15-2026 10:30:00.123Z", the way
                # high-resolution exports write hyphen datetimes)
                # normalizes the same way — the fractional
                # seconds are dropped with the time part. A
                # colon-less T-separated numeric hyphen datetime
                # ("03-15-2026T103000Z", "15-03-2026T103000z",
                # or the two-digit-year "03-15-26T103000z", the
                # way compact-timestamp exports write hyphen
                # datetimes without colons in the time)
                # normalizes to its date part the same way: the
                # guard arms above admit a T followed by six
                # digits (fractional seconds and a zone suffix
                # optional, AM/PM forms included), and the
                # %H%M%S formats below parse the colon-less
                # time. Until now the guard and the format list
                # had no colon-less time alternative, so every
                # such form quarantined in either case
                # (verified by probe before the fix: 0 of 20
                # forms governed, including the uppercase-Z
                # forms). A no-seconds colon-less T-separated
                # numeric hyphen datetime ("03-15-2026T1030z",
                # "15-03-2026T1030z", or the two-digit-year
                # "03-15-26T1030z", the way compact-timestamp
                # exports write hyphen datetimes with no seconds
                # and no colons in the time) normalizes the same
                # way: the guard arms above admit a T followed by
                # four digits (a zone suffix optional, AM/PM
                # forms included, no fractional seconds), and the
                # %H%M formats below parse the colon-less time.
                # A space-separated colon-less numeric hyphen
                # datetime ("03-15-2026 103000z",
                # "15-03-2026 103000z", or the two-digit-year
                # "03-15-26 103000z", the way exports write
                # hyphen datetimes with a space before a
                # colon-less time) normalizes the same way: the
                # guard arms above admit a space followed by six
                # digits (fractional seconds and a zone suffix
                # optional, AM/PM forms included), and the
                # %H%M%S formats below parse the colon-less
                # time, as does a no-seconds space-separated form
                # ("03-15-2026 1030z") via the %H%M formats.
                # Until now the guard admitted six-digit
                # T-separated times only, so every no-seconds
                # and space-separated colon-less hyphen form
                # quarantined (verified by probe before the fix:
                # 0 of 29 forms governed). An impossible colon-less hyphen
                # datetime ("02-30-2026T103000z"), a doubled
                # suffix ("03-15-2026T103000zz"), a malformed
                # suffix ("03-15-2026T103000+99:99"), a bogus
                # weekday label ("Funday, 03-15-2026T103000z"),
                # or a malformed marker ("03-15-2026T103000 XM")
                # is left untouched so the gates quarantine it
                # normally. An
                # AM/PM numeric hyphen datetime ("03-15-2026
                # 10:30:00 AM", the way exports write hyphen
                # datetimes on a 12-hour clock) has its marker
                # dropped on read and normalizes to its date
                # part the same way, with the same marker
                # handling for weekday-prefixed ("Sunday,
                # 03-16-2026 09:00:00 pm") and attached-marker
                # ("03-15-2026 2:30pm") forms, since the marker
                # is stripped before the hyphen datetime formats
                # run; while an impossible AM/PM hyphen datetime
                # ("02-30-2026 10:00:00 AM") or a malformed
                # marker ("03-15-2026 10:30:00 XM") is left
                # untouched so the gates quarantine it normally.
                # An AM/PM timezone-suffixed numeric hyphen
                # datetime ("03-15-2026 10:30:00 AM Z",
                # "15-03-2026T09:00:00 PM -04:00", or a
                # weekday-prefixed "Sunday, 03-16-2026
                # 10:30:00 am +05:30") has the suffix trailing
                # the marker dropped first so the marker
                # strips normally, and the suffix-before-
                # marker order ("03-15-2026 10:30:00Z AM")
                # governs too; while an impossible AM/PM
                # timezone-suffixed hyphen datetime
                # ("02-30-2026 10:00:00 AM Z") or a malformed
                # suffix ("03-15-2026 10:30:00 AM +99:99") is
                # left untouched so the gates quarantine it
                # normally. A malformed suffix ("03-15-2026
                # 10:30:00+99:99") does not match the guard, so
                # the value falls through to the generic
                # datetime branch and quarantines. A named
                # RFC 2822 zone on a numeric hyphen datetime
                # ("03-15-2026 10:30:00 GMT",
                # "15-03-2026T09:00:00 EST", or a
                # weekday-prefixed "Sunday, 03-16-2026
                # 10:30:00 GMT", the way email headers write
                # zoned hyphen timestamps) has the zone
                # stripped on read and normalizes to its date
                # part the same way, so it governs; the same
                # holds for a named zone trailing the AM/PM
                # marker ("03-15-2026 10:30:00 AM GMT") and
                # for the suffix-before-marker order
                # ("03-15-2026 10:30:00 GMT AM"), which
                # governs via the suffix strip after the
                # marker strip. Only the RFC 2822
                # obsolete-zone list plus UTC is accepted (UT,
                # GMT, UTC, EST, EDT, CST, CDT, MST, MDT,
                # PST, PDT), so an unknown zone ("03-15-2026
                # 10:30:00 XYZ") is left in place and the
                # gates quarantine it normally, as does an
                # impossible date carrying a valid zone
                # ("02-30-2026 10:00:00 GMT").
                # A two-digit-year numeric hyphen date
                # ("03-15-26" or "15-03-26", the way legacy
                # exports write dates) normalizes the same way:
                # the guard admits a two-digit year alongside
                # the four-digit one, and the %y formats below
                # follow Python's strptime pivot (00-68 read as
                # 2000-2068, 69-99 as 1969-1999). The US form
                # is tried first, so only an unambiguous
                # day-first date reaches the DD-MM-YY attempt; a
                # leading component above 12 therefore reads
                # day-first ("26-03-15" governs as 2015-03-26)
                # and there is no separate year-first two-digit
                # form. Two-digit-year hyphen datetimes
                # (fractional and timezone-suffixed forms
                # included) normalize to their date part the
                # same way; an impossible two-digit date
                # ("02-30-26") or a malformed suffix is left
                # untouched so the gates quarantine it normally.
                hyphen_date = re.sub(
                    r"^(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                    r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                    r"Thu|Fri|Sat|Sun)[,\s]+", "", date,
                    flags=re.IGNORECASE)
                # Trailing period after the year (or after the
                # time): "03-15-2026." or "03-15-2026 10:30:00.",
                # the way a date copied out of a sentence carries
                # its sentence-final period — strptime reads
                # "2026" but not "2026.", so every such form
                # quarantined until now (verified by probe before
                # the fix: 0 of 29 valid dot, underscore, and
                # numeric hyphen forms governed). A single
                # trailing period is dropped; a double period
                # ("03-15-2026..") drops to a single-period form
                # that still fails every format and quarantines,
                # and a period followed by anything else
                # ("03-15-2026.10:30:00", "03-15-2026. XYZ") is
                # not trailing and is left untouched. This runs
                # first in the hyphen branch — before the AM/PM
                # and timezone strips — so a period after a
                # marker or a suffix ("03-15-2026 10:30:00 AM.",
                # "03-15-2026 10:30:00 GMT.") leaves the marker
                # and the suffix at the end again and they strip
                # normally; an impossible "02-30-2026." date
                # still fails every format and quarantines
                # normally. Every guard arm above admits an
                # optional trailing period, so a bare
                # "03-15-2026." is claimed here instead of
                # falling through to quarantine.
                hyphen_date = re.sub(r"\.$", "", hyphen_date)
                # Hour-only AM/PM numeric hyphen datetime: "03-15-2026 10 AM"
                # or "03-15-2026T10 AM", the way human-written
                # exports write a numeric hyphen datetime with only the
                # hour on a 12-hour clock — the hour is rewritten to
                # a minutes-bearing time ("10:00 AM") so the marker
                # strip below and the %H:%M formats then govern it
                # the same way; only the date part governs, so the
                # hour itself needs no conversion. The separator
                # before the hour must be a space or a T, so a
                # minutes component ("10:30 AM") is never rewritten
                # — the digits there follow a colon, not a space or
                # T — and a timezone suffix before the marker ("10Z
                # AM", "10 +05:30 AM", "10 GMT AM") is kept with
                # the hour, with its spacing preserved, so the
                # timezone strip further down still drops it; the
                # marker-before-suffix order ("10 AM Z") already
                # reaches here stripped by the step above. A
                # malformed marker ("10 XM"), an unknown zone
                # ("10 AM XYZ"), or an impossible hour ("25 AM",
                # rewritten to "25:00 AM" and then failing %H)
                # still quarantines normally, as does an impossible
                # date carrying a valid hour-only time ("02-30-2026
                # 10 AM").
                hyphen_date = re.sub(
                    r"([ T])(\d{1,2})(\s*)(Z|[+-](?:0\d|1[0-4]):?"
                    r"[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|"
                    r"MDT|PST|PDT)?(\s*)(AM|PM)$",
                    r"\1\2:00\3\4\5\6", hyphen_date,
                    flags=re.IGNORECASE)
                # AM/PM numeric hyphen datetime: "03-15-2026
                # 10:30:00 AM" or "03-15-2026 10:30:00.123 AM",
                # the way exports write hyphen datetimes on a
                # 12-hour clock — the marker (spaced or attached,
                # either case) is dropped and the remainder
                # parses as a numeric hyphen datetime; only the
                # date part governs, so the hour itself needs no
                # conversion. A malformed marker
                # ("10:30:00 XM") is not stripped, so parsing
                # fails and the gates quarantine it normally, as
                # does an impossible AM/PM datetime
                # ("02-30-2026 10:00:00 AM").
                # AM/PM timezone-suffixed numeric hyphen
                # datetime: "03-15-2026 10:30:00 AM Z" or
                # "03-15-2026T09:00:00 PM -04:00", the way
                # exports write zoned 12-hour hyphen
                # timestamps — the suffix trailing the marker
                # (a "Z", a well-formed numeric offset, or a
                # named RFC 2822 zone such as "03-15-2026
                # 10:30:00 AM GMT") is
                # dropped first so the marker strips normally
                # below; the suffix-before-marker order
                # ("03-15-2026 10:30:00Z AM") governs too, via
                # the suffix strip after the marker strip
                # further down. A malformed suffix
                # ("10:30:00 AM +99:99") or an unknown zone
                # ("10:30:00 AM XYZ") is not stripped, so
                # the marker does not strip either and the
                # gates quarantine it normally, as does an
                # impossible date carrying a valid suffix
                # ("02-30-2026 10:00:00 AM Z").
                hyphen_date = re.sub(
                    r"((?:AM|PM))\s+(Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                    r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)$",
                    r"\1", hyphen_date, flags=re.IGNORECASE)
                hyphen_date = re.sub(
                    r"\s*(?:AM|PM)$", "", hyphen_date,
                    flags=re.IGNORECASE).rstrip()
                # A lowercase "z" reads as "Z" here, so
                # "03-15-2026 10:30:00z" governs the same way.
                if hyphen_date.endswith(("Z", "z")):
                    hyphen_date = hyphen_date[:-1]
                else:
                    suffix = re.search(
                        r"([+-](?:0\d|1[0-4]):?[0-5]\d)$",
                        hyphen_date)
                    if suffix is not None:
                        hyphen_date = hyphen_date[:-len(
                            suffix.group(1))]
                    else:
                        named = re.search(
                            r"\s+(?:UT|GMT|UTC|EST|EDT|CST|"
                            r"CDT|MST|MDT|PST|PDT)$",
                            hyphen_date,
                            flags=re.IGNORECASE)
                        if named is not None:
                            hyphen_date = hyphen_date[:-len(
                                named.group(0))]
                # A space-separated suffix ("03-15-2026 10:30:00
                # +05:00") leaves a trailing space behind after
                # the strip above, which strptime rejects, so the
                # space goes with the suffix.
                hyphen_date = hyphen_date.rstrip()
                for fmt in ("%m-%d-%Y %H:%M:%S.%f",
                            "%m-%d-%YT%H:%M:%S.%f",
                            "%d-%m-%Y %H:%M:%S.%f",
                            "%d-%m-%YT%H:%M:%S.%f",
                            "%m-%d-%YT%H%M%S.%f",
                            "%d-%m-%YT%H%M%S.%f",
                            "%m-%d-%Y %H%M%S.%f",
                            "%d-%m-%Y %H%M%S.%f",
                            "%m-%d-%Y %H:%M:%S", "%m-%d-%Y %H:%M",
                            "%m-%d-%YT%H:%M:%S", "%m-%d-%YT%H:%M",
                            "%d-%m-%Y %H:%M:%S", "%d-%m-%Y %H:%M",
                            "%d-%m-%YT%H:%M:%S", "%d-%m-%YT%H:%M",
                            "%m-%d-%YT%H%M%S", "%d-%m-%YT%H%M%S",
                            "%m-%d-%YT%H%M", "%d-%m-%YT%H%M",
                            "%m-%d-%Y %H%M%S", "%d-%m-%Y %H%M%S",
                            "%m-%d-%Y %H%M", "%d-%m-%Y %H%M",
                            "%m-%d-%Y T%H%M%S.%f",
                            "%d-%m-%Y T%H%M%S.%f",
                            "%m-%d-%Y T%H%M%S", "%d-%m-%Y T%H%M%S",
                            "%m-%d-%Y T%H%M", "%d-%m-%Y T%H%M",
                            "%m-%d-%Y T%H:%M:%S.%f",
                            "%d-%m-%Y T%H:%M:%S.%f",
                            "%m-%d-%Y T%H:%M:%S", "%d-%m-%Y T%H:%M:%S",
                            "%m-%d-%Y T%H:%M", "%d-%m-%Y T%H:%M",
                            "%m-%d-%Y", "%d-%m-%Y",
                            "%m-%d-%y %H:%M:%S.%f",
                            "%m-%d-%yT%H:%M:%S.%f",
                            "%d-%m-%y %H:%M:%S.%f",
                            "%d-%m-%yT%H:%M:%S.%f",
                            "%m-%d-%yT%H%M%S.%f",
                            "%d-%m-%yT%H%M%S.%f",
                            "%m-%d-%y %H%M%S.%f",
                            "%d-%m-%y %H%M%S.%f",
                            "%m-%d-%y %H:%M:%S", "%m-%d-%y %H:%M",
                            "%m-%d-%yT%H:%M:%S", "%m-%d-%yT%H:%M",
                            "%d-%m-%y %H:%M:%S", "%d-%m-%y %H:%M",
                            "%d-%m-%yT%H:%M:%S", "%d-%m-%yT%H:%M",
                            "%m-%d-%yT%H%M%S", "%d-%m-%yT%H%M%S",
                            "%m-%d-%yT%H%M", "%d-%m-%yT%H%M",
                            "%m-%d-%y %H%M%S", "%d-%m-%y %H%M%S",
                            "%m-%d-%y %H%M", "%d-%m-%y %H%M",
                            "%m-%d-%y T%H%M%S.%f",
                            "%d-%m-%y T%H%M%S.%f",
                            "%m-%d-%y T%H%M%S", "%d-%m-%y T%H%M%S",
                            "%m-%d-%y T%H%M", "%d-%m-%y T%H%M",
                            "%m-%d-%y T%H:%M:%S.%f",
                            "%d-%m-%y T%H:%M:%S.%f",
                            "%m-%d-%y T%H:%M:%S", "%d-%m-%y T%H:%M:%S",
                            "%m-%d-%y T%H:%M", "%d-%m-%y T%H:%M",
                            "%m-%d-%y", "%d-%m-%y"):
                    try:
                        cleaned["service_date"] = datetime.strptime(
                            hyphen_date, fmt).strftime("%Y-%m-%d")
                        break
                    except ValueError:
                        continue
            elif isinstance(date, str) and (
                    (date.isdigit() and len(date) == 8)
                    or re.fullmatch(r"\d{8}\.", date)
                    or re.fullmatch(
                        r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                        r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                        r"Thu|Fri|Sat|Sun)[,\s]+\d{8}\.?", date,
                        flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8}[ T]\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8} T\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8}[ T]\d{1,2}:\d{2}(?::\d{2})?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8} T\d{1,2}:\d{2}(?::\d{2})?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8}[ T]\d{1,2}:\d{2}:\d{2}\.\d+"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8} T\d{1,2}:\d{2}:\d{2}\.\d+"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8}[ T]\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8} T\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8}[ T]\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8} T\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8}[ T]\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8} T\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8}T\d{6}(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8}T\d{4}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8} \d{6}(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8} T\d{6}(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8} \d{4}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8} T\d{4}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8}[T ](?:\d{6}(?:\.\d+)?|\d{4})"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8} T(?:\d{6}(?:\.\d+)?|\d{4})"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8}[T ](?:\d{6}(?:\.\d+)?|\d{4})"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8} T(?:\d{6}(?:\.\d+)?|\d{4})"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8}[T ](?:\d{6}(?:\.\d+)?|\d{4})"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8} T(?:\d{6}(?:\.\d+)?|\d{4})"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8}[ T]\d{1,2}\s*(?:AM|PM)"
                        r"(?:\s+(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8}[ T]\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8} T\d{1,2}\s*(?:AM|PM)"
                        r"(?:\s+(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{8} T\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)):
                # Compact form: YYYYMMDD (basic ISO 8601, the way
                # some EHR and API exports write dates), or the
                # weekday-prefixed compact form ("Sunday,
                # 20260315" or "Mon, 20260316", the way
                # email-style timestamps write dates) — the
                # weekday label is dropped (it is not validated
                # against the date) and the remainder parses as
                # a compact date. A timezone-suffixed compact
                # datetime ("20260315 10:30:00Z",
                # "20260315T09:00:00-04:00", or a weekday-prefixed
                # "Sunday, 20260316 10:30:00+05:30", the way API
                # and EHR exports write compact datetimes with a
                # zone) has its suffix stripped (a trailing "Z",
                # or a well-formed numeric offset, hours 00-14,
                # minutes 00-59, colon optional) and normalizes
                # to its date part the same way; the offset
                # itself is not converted. A space-separated
                # suffix ("20260315 10:30:00 +05:00" or
                # "20260315 10:30:00 Z", the way API and EHR
                # exports write zoned compact timestamps with a
                # space before the zone) strips the same way,
                # and the separating space goes with it —
                # stripping the suffix alone leaves a trailing
                # space that strptime rejects, so the
                # space-separated form quarantined until now
                # while the attached form governed (verified by
                # probe before the fix; the same latent issue
                # in the two-digit-year compact family was
                # closed by a later run, as were the
                # underscore and numeric-hyphen families). A named
                # RFC 2822 zone on a compact datetime ("20260315
                # 10:30:00 GMT", "20260315T09:00:00 EST", or a
                # weekday-prefixed "Sunday, 20260315 10:30:00 GMT",
                # the way email headers write zoned compact
                # timestamps) has the zone stripped the same way
                # and normalizes to its date part; only the RFC
                # 2822 obsolete-zone list plus UTC is accepted
                # (UT, GMT, UTC, EST, EDT, CST, CDT, MST, MDT,
                # PST, PDT), so an unknown zone ("20260315
                # 10:30:00 XYZ") is left in place and the gates
                # quarantine it normally, as does an impossible
                # date carrying a valid zone ("20260230 10:00:00
                # GMT"). The same holds for a named zone trailing
                # the AM/PM marker ("20260315 10:30:00 AM GMT")
                # and for the suffix-before-marker order
                # ("20260315 10:30:00 GMT AM"), which governs via
                # the suffix strip after the marker strip. A fractional-second
                # compact datetime ("20260315 10:30:00.123Z",
                # "20260315T09:00:00.5-04:00", or a
                # weekday-prefixed "Sunday, 20260316
                # 10:30:00.123456+05:30", the way high-resolution
                # API and EHR exports write compact datetimes)
                # normalizes the same way — the fractional
                # seconds are dropped with the time part — as
                # does a plain fractional-second compact
                # datetime without a suffix ("20260315
                # 10:30:00.999"). A plain compact datetime
                # ("20260315 10:30:00", "20260315T09:00:00",
                # or a weekday-prefixed "Sunday, 20260316
                # 10:30:00", the way exports write compact
                # datetimes with no zone or marker) normalizes
                # the same way — the time part is dropped and
                # only the date part governs — as does a
                # no-seconds form ("20260315 10:30"); every
                # suffixed and marked variant governed until
                # now while the plain form quarantined (verified
                # by probe before the fix). A trailing period
                # after the year or the time ("20260315." or
                # "20260315 10:30:00.", the way a date copied out
                # of a sentence carries its sentence-final period)
                # has the single period dropped on read before
                # the marker and timezone strips, so it governs
                # the same way — as does a period after a zone
                # suffix ("20260315 10:30:00 Z.") or a fractional
                # time ("20260315 10:30:00.999."), and a
                # weekday-prefixed form ("Sunday, 20260315.");
                # a double period ("20260315..") drops to a
                # single-period form that still fails parsing and
                # quarantines, as does an impossible date carrying
                # a valid period ("20260230."). A colon-less basic ISO
                # time ("20260315T103000", the basic ISO 8601
                # datetime form, the way some API exports write
                # compact datetimes with no colons in the time)
                # normalizes the same way — the time part is
                # dropped and only the date part governs — as does
                # a no-seconds form ("20260315T1030"), a
                # fractional-second form ("20260315T103000.123"),
                # a timezone-suffixed form ("20260315T103000Z",
                # "20260315T103000+05:30", a colon-less offset
                # "20260315T103000+0530", or a named RFC 2822
                # zone "20260315T103000 GMT"), and a
                # weekday-prefixed form ("Sunday,
                # 20260315T103000"); every colon form governed
                # until now while the colon-less form quarantined
                # (verified by probe before the fix) — the guard
                # above had no colon-less alternative, so the
                # value never reached the parsers. An impossible
                # basic ISO datetime ("20260230T103000"), an
                # out-of-range time ("20260315T256000"), or a
                # malformed suffix ("20260315T103000+99:99") is
                # left untouched so the gates quarantine it
                # normally. A space-separated basic ISO time
                # ("20260315 103000", the way some exports write
                # a compact datetime with a space instead of
                # the "T" separator) normalizes the same way —
                # the time part is dropped and only the date
                # part governs — as does a no-seconds form
                # ("20260315 1030"), a fractional-second form
                # ("20260315 103000.123"), a timezone-suffixed
                # form ("20260315 103000Z", "20260315
                # 103000+05:30", a colon-less offset "20260315
                # 103000+0530", or a named RFC 2822 zone
                # "20260315 103000 GMT"), and a weekday-prefixed
                # form ("Sunday, 20260316 103000"); every
                # T-separated form governed until now while the
                # space-separated form quarantined (verified by
                # probe before the fix) — the guard above had no
                # space-separated alternative, so the value never
                # reached the parsers. An impossible
                # space-separated basic ISO datetime
                # ("20260230 103000"), an out-of-range time
                # ("20260315 256000"), or a malformed suffix
                # ("20260315 103000+99:99") is left untouched so
                # the gates quarantine it normally. An AM/PM basic
                # ISO time ("20260315T103000 AM", the way some
                # exports write a compact datetime on a 12-hour
                # clock with no colons in the time) normalizes
                # the same way — the marker is dropped and only
                # the date part governs, so the hour itself needs
                # no conversion — as does a no-seconds form
                # ("20260315T1030 AM"), a fractional-second form
                # ("20260315T103000.123 AM"), a timezone-suffixed
                # form ("20260315T103000 AM Z", "20260315T103000
                # AM +05:30", a named RFC 2822 zone
                # "20260315T103000 AM GMT", or the
                # suffix-before-marker order "20260315T103000Z
                # AM"), a space-separated form ("20260315 103000
                # AM", "20260315 1030 PM"), an attached-marker
                # form ("20260315T103000am"), and a
                # weekday-prefixed form ("Sunday, 20260315T103000
                # AM"); every 24-hour basic ISO form governed
                # until now while the AM/PM form quarantined
                # (verified by probe before the fix) — the guard
                # above had no AM/PM alternative for a colon-less
                # time, so the value never reached the parsers.
                # An impossible AM/PM basic ISO datetime
                # ("20260230T103000 AM"), an out-of-range time
                # ("20260315T256000 AM"), a malformed suffix
                # ("20260315T103000 AM +99:99"), an unknown zone
                # ("20260315T103000 AM XYZ"), or a malformed
                # marker ("20260315T103000 XM") is left untouched
                # so the gates quarantine it normally. An impossible plain
                # compact datetime ("20260230 10:00:00") fails
                # parsing and is left untouched so the gates
                # quarantine it normally, as does a bogus
                # weekday label ("Funday, 20260315"), which the
                # pattern does not strip, and a malformed suffix
                # ("20260315 10:30:00+99:99"), which the guard
                # does not match, so the value falls through to
                # the generic datetime branch and quarantines.
                compact_date = re.sub(
                    r"^(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                    r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                    r"Thu|Fri|Sat|Sun)[,\s]+", "", date,
                    flags=re.IGNORECASE)
                # Trailing period after the year (or after the
                # time): "20260315." or "20260315 10:30:00.",
                # the way a date copied out of a sentence carries
                # its sentence-final period — strptime reads
                # "20260315" but not "20260315.", so every such
                # form quarantined until now (verified by probe
                # before the fix: 0 of 16 valid forms governed).
                # A single trailing period is dropped; a double
                # period ("20260315..") drops to a single-period
                # form that still fails every format and
                # quarantines, and a period followed by anything
                # else ("20260315.10:30:00") is not trailing and
                # is left untouched. This runs first in the
                # compact branch — before the AM/PM and timezone
                # strips — so a period after a marker or a suffix
                # ("20260315 10:30:00 AM.", "20260315 10:30:00
                # GMT.") leaves the marker and the suffix at the
                # end again and they strip normally; an impossible
                # "20260230." date still fails every format and
                # quarantines normally.
                compact_date = re.sub(r"\.$", "", compact_date)
                # Trailing period after the AM/PM marker:
                # "20260315 10:30:00 AM." or "20260315 10 AM.",
                # the way a datetime copied out of a sentence
                # carries its sentence-final period — the marker
                # strip below anchors on AM/PM at the end of the
                # string, so the period blocks it and every such
                # form quarantined until now (verified by probe
                # before the fix: 0 of 10 valid forms governed).
                # The single trailing period is dropped here,
                # before the marker-suffix step — the period may
                # trail the marker itself or its zone suffix, so
                # the stripped value flows through the
                # marker-suffix, hour-only, and marker strips
                # normally — including a marker-suffix form
                # ("10:30 AM Z.") and an hour-only form ("10
                # AM."), which reaches the hour-only rewrite as
                # "10 AM". A double period ("10:30 AM..") drops
                # to a single-period form that still fails the
                # marker strip and quarantines, and a period
                # after anything other than the marker
                # ("10:30 AM XYZ.") is left untouched. The plain
                # trailing-period strip above already drops a
                # period after the marker or its suffix, so this
                # step now only fires when the period trails the
                # marker in a form the plain strip did not reach;
                # a trailing period after the year or the time
                # ("20260315.", "20260315 10:30:00.") is dropped
                # by that plain strip instead.
                compact_date = re.sub(
                    r"((?:AM|PM)(?:\s+(?:Z|[+-](?:0\d|1[0-4]):?"
                    r"[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|"
                    r"MDT|PST|PDT))?)\.$", r"\1", compact_date,
                    flags=re.IGNORECASE)
                # AM/PM timezone-suffixed compact datetime:
                # "20260315 10:30:00 AM Z" or
                # "20260315T09:00:00 PM -04:00", the way
                # exports write zoned 12-hour compact timestamps
                # — the suffix trailing the marker (a "Z", a
                # well-formed numeric offset, or a named RFC 2822
                # zone such as "20260315 10:30:00 AM GMT") is
                # dropped first
                # so the marker strips normally below; the
                # suffix-before-marker order ("20260315
                # 10:30:00Z AM") governs too, via the suffix
                # strip after the marker strip further down. A
                # malformed suffix ("10:30:00 AM +99:99") or an
                # unknown zone ("10:30:00 AM XYZ") is not
                # stripped, so the marker does not strip either
                # and the gates quarantine it normally, as does
                # an impossible date carrying a valid suffix
                # ("20260230 10:00:00 AM Z").
                compact_date = re.sub(
                    r"((?:AM|PM))\s+(Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                    r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)$",
                    r"\1", compact_date, flags=re.IGNORECASE)
                # Hour-only AM/PM compact datetime: "20260315 10 AM"
                # or "20260315T10 AM", the way human-written
                # exports write a compact datetime with only the
                # hour on a 12-hour clock — the hour is rewritten to
                # a minutes-bearing time ("10:00 AM") so the marker
                # strip below and the %H:%M formats then govern it
                # the same way; only the date part governs, so the
                # hour itself needs no conversion. The separator
                # before the hour must be a space or a T, so a
                # minutes component ("10:30 AM") is never rewritten
                # — the digits there follow a colon, not a space or
                # T — and a timezone suffix before the marker ("10Z
                # AM", "10 +05:30 AM", "10 GMT AM") is kept with
                # the hour, with its spacing preserved, so the
                # timezone strip further down still drops it; the
                # marker-before-suffix order ("10 AM Z") already
                # reaches here stripped by the step above. A
                # malformed marker ("10 XM"), an unknown zone
                # ("10 AM XYZ"), or an impossible hour ("25 AM",
                # rewritten to "25:00 AM" and then failing %H)
                # still quarantines normally, as does an impossible
                # date carrying a valid hour-only time ("20260230
                # 10 AM").
                compact_date = re.sub(
                    r"([ T])(\d{1,2})(\s*)(Z|[+-](?:0\d|1[0-4]):?"
                    r"[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|"
                    r"MDT|PST|PDT)?(\s*)(AM|PM)$",
                    r"\1\2:00\3\4\5\6", compact_date,
                    flags=re.IGNORECASE)
                # AM/PM compact datetime: "20260315 10:30:00 AM"
                # or "20260315 10:30:00.123 AM", the way
                # exports write compact datetimes on a 12-hour
                # clock — the marker (spaced or attached,
                # either case) is dropped and the remainder
                # parses as a compact datetime; only the date
                # part governs, so the hour itself needs no
                # conversion. A malformed marker
                # ("10:30:00 XM") is not stripped, so parsing
                # fails and the gates quarantine it normally,
                # as does an impossible AM/PM datetime
                # ("20260230 10:00:00 AM").
                compact_date = re.sub(
                    r"\s*(?:AM|PM)$", "", compact_date,
                    flags=re.IGNORECASE).rstrip()
                # A lowercase "z" reads as "Z" here, so
                # "20260315T103000z" strips the same way.
                if compact_date.endswith(("Z", "z")):
                    compact_date = compact_date[:-1]
                else:
                    suffix = re.search(
                        r"([+-](?:0\d|1[0-4]):?[0-5]\d)$",
                        compact_date)
                    if suffix is not None:
                        compact_date = compact_date[:-len(
                            suffix.group(1))]
                    else:
                        named = re.search(
                            r"\s+(?:UT|GMT|UTC|EST|EDT|CST|"
                            r"CDT|MST|MDT|PST|PDT)$",
                            compact_date,
                            flags=re.IGNORECASE)
                        if named is not None:
                            compact_date = compact_date[:-len(
                                named.group(0))]
                # A space-separated suffix ("20260315 10:30:00
                # +05:00") leaves a trailing space behind after
                # the strip above, which strptime rejects, so the
                # space goes with the suffix.
                compact_date = compact_date.rstrip()
                try:
                    cleaned["service_date"] = datetime.strptime(
                        compact_date, "%Y%m%d").strftime("%Y-%m-%d")
                except ValueError:
                    for fmt in ("%Y%m%d %H:%M:%S.%f",
                                "%Y%m%dT%H:%M:%S.%f",
                                "%Y%m%d T%H:%M:%S.%f",
                                "%Y%m%d %H:%M:%S", "%Y%m%d %H:%M",
                                "%Y%m%dT%H:%M:%S", "%Y%m%dT%H:%M",
                                "%Y%m%d T%H:%M:%S", "%Y%m%d T%H:%M",
                                "%Y%m%dT%H%M%S.%f",
                                "%Y%m%dT%H%M%S", "%Y%m%dT%H%M",
                                "%Y%m%d %H%M%S.%f",
                                "%Y%m%d T%H%M%S.%f",
                                "%Y%m%d %H%M%S", "%Y%m%d %H%M",
                                "%Y%m%d T%H%M%S", "%Y%m%d T%H%M"):
                        try:
                            cleaned["service_date"] = datetime.strptime(
                                compact_date, fmt).strftime("%Y-%m-%d")
                            break
                        except ValueError:
                            continue
                    if cleaned["service_date"] == date:
                        # Four-digit-year non-year-first compact
                        # form: "03152026" or "15032026", the way
                        # some exports write compact dates with the
                        # year last — the same US-first order holds,
                        # so only an unambiguous day-first date
                        # reaches the DDMMYYYY attempt; a leading
                        # component above 12 therefore reads
                        # day-first ("26032015" governs as
                        # 2015-03-26). Four-digit-year non-year-first
                        # compact datetimes (fractional and
                        # timezone-suffixed forms included) normalize
                        # to their date part the same way; an
                        # impossible four-digit date ("02302026") or
                        # a malformed suffix is left untouched so the
                        # gates quarantine it normally.
                        for fmt in ("%m%d%Y %H:%M:%S.%f",
                                    "%m%d%YT%H:%M:%S.%f",
                                    "%d%m%Y %H:%M:%S.%f",
                                    "%d%m%YT%H:%M:%S.%f",
                                    "%m%d%Y T%H:%M:%S.%f",
                                    "%d%m%Y T%H:%M:%S.%f",
                                    "%m%d%Y %H:%M:%S", "%m%d%Y %H:%M",
                                    "%m%d%YT%H:%M:%S", "%m%d%YT%H:%M",
                                    "%d%m%Y %H:%M:%S", "%d%m%Y %H:%M",
                                    "%d%m%YT%H:%M:%S", "%d%m%YT%H:%M",
                                    "%m%d%Y T%H:%M:%S", "%m%d%Y T%H:%M",
                                    "%d%m%Y T%H:%M:%S", "%d%m%Y T%H:%M",
                                    "%m%d%YT%H%M%S.%f",
                                    "%d%m%YT%H%M%S.%f",
                                    "%m%d%YT%H%M%S", "%m%d%YT%H%M",
                                    "%d%m%YT%H%M%S", "%d%m%YT%H%M",
                                    "%m%d%Y %H%M%S.%f",
                                    "%m%d%Y T%H%M%S.%f",
                                    "%d%m%Y %H%M%S.%f",
                                    "%d%m%Y T%H%M%S.%f",
                                    "%m%d%Y %H%M%S", "%m%d%Y %H%M",
                                    "%m%d%Y T%H%M%S", "%m%d%Y T%H%M",
                                    "%d%m%Y %H%M%S", "%d%m%Y %H%M",
                                    "%d%m%Y T%H%M%S", "%d%m%Y T%H%M",
                                    "%m%d%Y", "%d%m%Y"):
                            try:
                                cleaned["service_date"] = (
                                    datetime.strptime(
                                        compact_date,
                                        fmt).strftime("%Y-%m-%d"))
                                break
                            except ValueError:
                                continue
            elif isinstance(date, str) and (
                    (date.isdigit() and len(date) == 6)
                    or re.fullmatch(r"\d{6}\.", date)
                    or re.fullmatch(
                        r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                        r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                        r"Thu|Fri|Sat|Sun)[,\s]+\d{6}\.?", date,
                        flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6}[ T]\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6} T\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6}[ T]\d{1,2}:\d{2}(?::\d{2})?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6} T\d{1,2}:\d{2}(?::\d{2})?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6}[ T]\d{1,2}:\d{2}:\d{2}\.\d+"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6} T\d{1,2}:\d{2}:\d{2}\.\d+"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6}[ T]\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6} T\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6}[ T]\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6} T\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6}[ T]\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6} T\d{1,2}:\d{2}(?::\d{2})?"
                        r"(?:\.\d+)?(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6}[ T]\d{1,2}\s*(?:AM|PM)"
                        r"(?:\s+(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6}[ T]\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6} T\d{1,2}\s*(?:AM|PM)"
                        r"(?:\s+(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6} T\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6}T\d{6}(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6}T\d{4}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6} \d{6}(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6} T\d{6}(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6} \d{4}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6} T\d{4}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6}[T ](?:\d{6}(?:\.\d+)?|\d{4})"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6} T(?:\d{6}(?:\.\d+)?|\d{4})"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6}[T ](?:\d{6}(?:\.\d+)?|\d{4})"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6} T(?:\d{6}(?:\.\d+)?|\d{4})"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6}[T ](?:\d{6}(?:\.\d+)?|\d{4})"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"\d{6} T(?:\d{6}(?:\.\d+)?|\d{4})"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)):
                # Two-digit-year compact form: MMDDYY or DDMMYY
                # ("031526" or "150326", the way legacy mainframe
                # exports write dates) — the two-digit year
                # follows Python's %y pivot (00-68 read as
                # 2000-2068, 69-99 as 1969-1999), so "031599"
                # governs as 1999-03-15; the same US-first order
                # holds, and a leading component above 12 reads
                # day-first ("260315" governs as 2015-03-26),
                # so there is no separate year-first two-digit
                # form. Weekday-prefixed, timezone-suffixed,
                # fractional-second, and AM/PM forms normalize
                # the same way as the eight-digit compact forms
                # above. A space-separated suffix ("031526
                # 10:30:00 +05:00" or "031526 10:30:00 Z", the
                # way API and EHR exports write zoned compact
                # timestamps with a space before the zone)
                # strips the same way, and the separating space
                # goes with it — stripping the suffix alone
                # leaves a trailing space that strptime rejects,
                # so the space-separated form quarantined until
                # now while the attached form governed (verified
                # by probe before the fix). This closes the last
                # latent trailing-space gap: the month-name,
                # slash, dot, compact, underscore, and
                # numeric-hyphen families were all closed by
                # earlier runs. A plain two-digit-year compact
                # datetime ("031526 10:30:00", "031526T09:00:00",
                # or a weekday-prefixed "Sunday, 031626
                # 10:30:00", the way exports write compact
                # datetimes with no zone or marker) normalizes
                # the same way — the time part is dropped and
                # only the date part governs — as does a
                # no-seconds form ("031526 10:30"); every
                # suffixed and marked variant governed until
                # now while the plain form quarantined (verified
                # by probe before the fix), because the guard
                # above had no plain alternative. An impossible
                # date ("023026") or
                # a malformed suffix ("031526 10:30:00+99:99")
                # fails parsing and is left untouched so the
                # gates quarantine it normally. A colon-less basic ISO time
                # ("031526T103000", the basic ISO 8601 datetime form on a
                # two-digit-year date, the way some API exports write
                # compact datetimes with no colons in the time) normalizes
                # the same way — the time part is dropped and only the date
                # part governs — as does a no-seconds form ("031526T1030"),
                # a fractional-second form ("031526T103000.123"), a
                # timezone-suffixed form ("031526T103000Z",
                # "031526T103000+05:30", a colon-less offset
                # "031526T103000+0530", or a named RFC 2822 zone
                # "031526T103000 GMT"), a space-separated form ("031526
                # 103000"), an AM/PM form ("031526T103000 AM", including
                # suffix-before-marker "031526T103000Z AM" and
                # marker-before-suffix "031526T103000 AM Z"), a day-first
                # form ("150326T103000" governs as 2026-03-15), and a
                # weekday-prefixed form ("Sunday, 031626T103000"); every
                # colon form governed until now while the colon-less form
                # quarantined (verified by probe before the fix) — the guard
                # above had no colon-less alternative, so the value never
                # reached the parsers. An impossible basic ISO datetime
                # ("023026T103000"), an out-of-range time ("031526T256000"),
                # or a malformed suffix ("031526T103000+99:99") is left
                # untouched so the gates quarantine it normally.
                short_compact_date = re.sub(
                    r"^(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                    r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                    r"Thu|Fri|Sat|Sun)[,\s]+", "", date,
                    flags=re.IGNORECASE)
                # Trailing period after the year (or after the
                # time): "031526." or "031526 10:30:00.", the way
                # a date copied out of a sentence carries its
                # sentence-final period — strptime reads "031526"
                # but not "031526.", so every such form
                # quarantined until now (verified by probe before
                # the fix: 0 of 16 valid forms governed). A single
                # trailing period is dropped; a double period
                # ("031526..") drops to a single-period form that
                # still fails every format and quarantines, and a
                # period followed by anything else ("031526.10:30:00")
                # is not trailing and is left untouched. This runs
                # first in the two-digit-year compact branch —
                # before the AM/PM and timezone strips — so a period
                # after a marker or a suffix ("031526 10:30:00 AM.",
                # "031526 10:30:00 GMT.") leaves the marker and the
                # suffix at the end again and they strip normally;
                # an impossible "023026." date still fails every
                # format and quarantines normally.
                short_compact_date = re.sub(r"\.$", "", short_compact_date)
                # Trailing period after the AM/PM marker:
                # "031526 10:30:00 AM.", the way a datetime copied
                # out of a sentence carries its sentence-final
                # period — the marker strip below anchors on AM/PM
                # at the end of the string, so the period blocks
                # it and every such form quarantined until now
                # (verified by probe before the fix: 0 of 11 valid
                # forms governed). The single trailing period is
                # dropped here, before the marker-suffix step — the
                # period may trail the marker itself or its zone
                # suffix, so the stripped value flows through the
                # marker-suffix and marker strips normally —
                # including a marker-suffix form ("10:30 AM Z.").
                # A double period ("10:30 AM..") drops to a
                # single-period form that still fails the marker
                # strip and quarantines, and a period after
                # anything other than the marker ("10:30 AM XYZ.")
                # is left untouched. The plain trailing-period
                # strip above already drops a period after the
                # marker or its suffix, so this step now only fires
                # when the period trails the marker in a form the
                # plain strip did not reach; a trailing period
                # after the year or the time ("031526.",
                # "031526 10:30:00.") is dropped by that plain
                # strip instead.
                short_compact_date = re.sub(
                    r"((?:AM|PM)(?:\s+(?:Z|[+-](?:0\d|1[0-4]):?"
                    r"[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|"
                    r"MDT|PST|PDT))?)\.$", r"\1", short_compact_date,
                    flags=re.IGNORECASE)
                # AM/PM timezone-suffixed compact datetime:
                # "031526 10:30:00 AM Z" or
                # "031526T09:00:00 PM -04:00" — the suffix
                # trailing the marker (a "Z", a well-formed
                # numeric offset, or a named RFC 2822 zone such
                # as "031526 10:30:00 AM GMT") is dropped first
                # so the marker strips normally below; the
                # suffix-before-marker order ("031526
                # 10:30:00Z AM") governs too, via the suffix
                # strip after the marker strip further down. A
                # malformed suffix ("10:30:00 AM +99:99") or an
                # unknown zone ("10:30:00 AM XYZ") is not
                # stripped, so the marker does not strip either
                # and the gates quarantine it normally, as does
                # an impossible date carrying a valid suffix
                # ("023026 10:00:00 AM Z").
                short_compact_date = re.sub(
                    r"((?:AM|PM))\s+(Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                    r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)$",
                    r"\1", short_compact_date, flags=re.IGNORECASE)
                # Hour-only AM/PM two-digit-year compact
                # datetime: "031526 10 AM" or "031526T10 AM", the way
                # human-written exports write a compact datetime with
                # only the hour on a 12-hour clock — the hour is
                # rewritten to a minutes-bearing time ("10:00 AM") so
                # the marker strip below and the %H:%M formats then
                # govern it the same way; only the date part governs,
                # so the hour itself needs no conversion. The separator
                # before the hour must be a space or a T, so a minutes
                # component ("10:30 AM") is never rewritten — the
                # digits there follow a colon, not a space or T — and
                # a timezone suffix before the marker ("10Z AM",
                # "10 +05:30 AM", "10 GMT AM") is kept with the hour,
                # with its spacing preserved, so the timezone strip
                # further down still drops it; the marker-before-suffix
                # order ("10 AM Z") already reaches here stripped by
                # the step above. A malformed marker ("10 XM"), an
                # unknown zone ("10 AM XYZ"), or an impossible hour
                # ("25 AM", rewritten to "25:00 AM" and then failing
                # %H) still quarantines normally, as does an impossible
                # date carrying a valid hour-only time ("023026
                # 10 AM").
                short_compact_date = re.sub(
                    r"([ T])(\d{1,2})(\s*)(Z|[+-](?:0\d|1[0-4]):?"
                    r"[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|"
                    r"MDT|PST|PDT)?(\s*)(AM|PM)$",
                    r"\1\2:00\3\4\5\6", short_compact_date,
                    flags=re.IGNORECASE)
                # AM/PM compact datetime: "031526 10:30:00 AM"
                # or "031526 10:30:00.123 AM" — the marker
                # (spaced or attached, either case) is dropped
                # and the remainder parses as a compact
                # datetime; only the date part governs. A
                # malformed marker ("10:30:00 XM") is not
                # stripped, so parsing fails and the gates
                # quarantine it normally, as does an impossible
                # AM/PM datetime ("023026 10:00:00 AM").
                short_compact_date = re.sub(
                    r"\s*(?:AM|PM)$", "", short_compact_date,
                    flags=re.IGNORECASE).rstrip()
                # A lowercase "z" reads as "Z" here, so
                # "031526 10:30:00z" governs the same way.
                if short_compact_date.endswith(("Z", "z")):
                    short_compact_date = short_compact_date[:-1]
                else:
                    suffix = re.search(
                        r"([+-](?:0\d|1[0-4]):?[0-5]\d)$",
                        short_compact_date)
                    if suffix is not None:
                        short_compact_date = short_compact_date[:-len(
                            suffix.group(1))]
                    else:
                        named = re.search(
                            r"\s+(?:UT|GMT|UTC|EST|EDT|CST|"
                            r"CDT|MST|MDT|PST|PDT)$",
                            short_compact_date,
                            flags=re.IGNORECASE)
                        if named is not None:
                            short_compact_date = short_compact_date[:-len(
                                named.group(0))]
                # A space-separated suffix ("031526 10:30:00
                # +05:00") leaves a trailing space behind after
                # the strip above, which strptime rejects, so the
                # space goes with the suffix.
                short_compact_date = short_compact_date.rstrip()
                for fmt in ("%m%d%y", "%d%m%y"):
                    try:
                        cleaned["service_date"] = datetime.strptime(
                            short_compact_date, fmt).strftime("%Y-%m-%d")
                        break
                    except ValueError:
                        continue
                else:
                    for fmt in ("%m%d%y %H:%M:%S.%f",
                                "%m%d%yT%H:%M:%S.%f",
                                "%d%m%y %H:%M:%S.%f",
                                "%d%m%yT%H:%M:%S.%f",
                                "%m%d%y T%H:%M:%S.%f",
                                "%d%m%y T%H:%M:%S.%f",
                                "%m%d%y %H:%M:%S", "%m%d%y %H:%M",
                                "%m%d%yT%H:%M:%S", "%m%d%yT%H:%M",
                                "%d%m%y %H:%M:%S", "%d%m%y %H:%M",
                                "%d%m%yT%H:%M:%S", "%d%m%yT%H:%M",
                                "%m%d%y T%H:%M:%S", "%m%d%y T%H:%M",
                                "%d%m%y T%H:%M:%S", "%d%m%y T%H:%M",
                                "%m%d%yT%H%M%S.%f",
                                "%m%d%y %H%M%S.%f",
                                "%m%d%y T%H%M%S.%f",
                                "%d%m%yT%H%M%S.%f",
                                "%d%m%y %H%M%S.%f",
                                "%d%m%y T%H%M%S.%f",
                                "%m%d%yT%H%M%S", "%m%d%y %H%M%S",
                                "%m%d%yT%H%M", "%m%d%y %H%M",
                                "%m%d%y T%H%M%S", "%m%d%y T%H%M",
                                "%d%m%yT%H%M%S", "%d%m%y %H%M%S",
                                "%d%m%yT%H%M", "%d%m%y %H%M",
                                "%d%m%y T%H%M%S", "%d%m%y T%H%M"):
                        try:
                            cleaned["service_date"] = datetime.strptime(
                                short_compact_date, fmt).strftime("%Y-%m-%d")
                            break
                        except ValueError:
                            continue
            elif isinstance(date, str) and (
                    (date.isdigit() and len(date) == 7)
                    or re.fullmatch(r"\d{7}\.", date)
                    or re.fullmatch(r"\d{4}-\d{3}\.?", date)
                    or re.fullmatch(
                        r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                        r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                        r"Thu|Fri|Sat|Sun)[,\s]+(?:\d{7}|\d{4}-\d{3})\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3})[ T]\d{1,2}:\d{2}"
                        r"(?::\d{2})?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3}) T\d{1,2}:\d{2}"
                        r"(?::\d{2})?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3})[ T]\d{1,2}:\d{2}:\d{2}\.\d+"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3}) T\d{1,2}:\d{2}:\d{2}\.\d+"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3})[ T]\d{1,2}:\d{2}"
                        r"(?::\d{2})?(?:\.\d+)?\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3}) T\d{1,2}:\d{2}"
                        r"(?::\d{2})?(?:\.\d+)?\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3})[ T]\d{1,2}:\d{2}"
                        r"(?::\d{2})?(?:\.\d+)?\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3}) T\d{1,2}:\d{2}"
                        r"(?::\d{2})?(?:\.\d+)?\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3})[ T]\d{1,2}:\d{2}"
                        r"(?::\d{2})?(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3}) T\d{1,2}:\d{2}"
                        r"(?::\d{2})?(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3})[ T]"
                        r"\d{1,2}"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3}) T"
                        r"\d{1,2}"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3})[ T]"
                        r"\d{1,2}"
                        r"\s*(?:AM|PM)\s+"
r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3}) T"
                        r"\d{1,2}"
                        r"\s*(?:AM|PM)\s+"
r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3})[ T]"
                        r"\d{1,2}"
r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3}) T"
                        r"\d{1,2}"
r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3})T\d{6}(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3})T\d{4}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3}) \d{6}(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3}) T\d{6}(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3}) \d{4}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3}) T\d{4}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3})[T ]"
                        r"(?:\d{6}(?:\.\d+)?|\d{4})"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3}) T"
                        r"(?:\d{6}(?:\.\d+)?|\d{4})"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3})[T ]"
                        r"(?:\d{6}(?:\.\d+)?|\d{4})"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3}) T"
                        r"(?:\d{6}(?:\.\d+)?|\d{4})"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3})[T ]"
                        r"(?:\d{6}(?:\.\d+)?|\d{4})"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{7}|\d{4}-\d{3}) T"
                        r"(?:\d{6}(?:\.\d+)?|\d{4})"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)):
                # Ordinal (Julian) form: YYYYDDD ("2026074") or the
                # ISO 8601 ordinal form ("2026-074"), the way
                # mainframe exports write dates — the day of the
                # year converts to its calendar date and governs
                # instead of quarantining as unparseable_date. A
                # weekday-prefixed ordinal date ("Sunday, 2026075"
                # or "Mon, 2026-074", the way email-style
                # timestamps write dates) has its weekday label
                # dropped (it is not validated against the date)
                # and the remainder parses as an ordinal date. A
                # timezone-suffixed ordinal datetime ("2026074
                # 10:30:00Z", "2026-074T09:00:00-04:00", or a
                # weekday-prefixed "Sunday, 2026075
                # 10:30:00+05:30", the way API and EHR exports
                # write ordinal datetimes with a zone) has its
                # suffix stripped (a trailing "Z", or a
                # well-formed numeric offset, hours 00-14,
                # minutes 00-59, colon optional) and normalizes
                # to its date part the same way; the offset
                # itself is not converted. A space-separated
                # suffix ("2026074 10:30:00 +05:00" or
                # "2026-074 10:30:00 Z", the way API and EHR
                # exports write zoned ordinal timestamps with a
                # space before the zone) strips the same way,
                # and the separating space goes with it —
                # stripping the suffix alone leaves a trailing
                # space that strptime rejects, so the
                # space-separated form quarantined until now
                # while the attached form governed. A
                # fractional-second
                # ordinal datetime ("2026074 10:30:00.123Z", the
                # way high-resolution exports write ordinal
                # datetimes) normalizes the same way — the
                # fractional seconds are dropped with the time
                # part. An AM/PM ordinal datetime ("2026074
                # 10:30:00 AM", the way exports write ordinal
                # datetimes on a 12-hour clock) has its marker
                # dropped on read and normalizes to its date
                # part the same way, with the same marker
                # handling for weekday-prefixed ("Sunday,
                # 2026075 09:00:00 pm") and attached-marker
                # ("2026074 2:30pm") forms, since the marker is
                # stripped as a candidate before the ordinal
                # datetime formats run; while an impossible
                # AM/PM ordinal datetime ("2026366 10:00:00 AM")
                # or a malformed marker ("2026074 10:30:00 XM")
                # is left untouched so the gates quarantine it
                # normally. An AM/PM timezone-suffixed ordinal
                # datetime ("2026074 10:30:00 AM Z",
                # "2026-074T09:00:00 PM -04:00", or a
                # weekday-prefixed "Sunday, 2026075 10:30:00 am
                # +05:30") has the suffix trailing the marker
                # dropped first so the marker strips normally,
                # and the suffix-before-marker order ("2026074
                # 10:30:00Z AM") governs too; while an
                # impossible AM/PM timezone-suffixed ordinal
                # datetime ("2026366 10:00:00 AM Z") or a
                # malformed suffix ("2026074 10:30:00 AM
                # +99:99") is left untouched so the gates
                # quarantine it normally. A named RFC 2822
                # zone on an ordinal datetime ("2026074
                # 10:30:00 GMT", "2026-074T09:00:00 EST", or
                # a weekday-prefixed "Sunday, 2026075
                # 10:30:00 GMT", the way email headers write
                # zoned ordinal timestamps) has the zone
                # stripped on read and normalizes to its date
                # part the same way, so it governs; the same
                # holds for a named zone trailing the AM/PM
                # marker ("2026074 10:30:00 AM GMT") and for
                # the suffix-before-marker order ("2026074
                # 10:30:00 GMT AM"). Only the RFC 2822
                # obsolete-zone list plus UTC is accepted (UT,
                # GMT, UTC, EST, EDT, CST, CDT, MST, MDT,
                # PST, PDT), so an unknown zone (e.g.
                # "2026074 10:30:00 XYZ") is left in place
                # and the gates quarantine it normally, as
                # does an impossible date carrying a valid
                # zone (e.g. "2026366 10:00:00 GMT"). A
                # day-of-year that is
                # not a real day of that year ("2026366" in
                # 2026, which has 365 days, or "2026000") is
                # left untouched so the gates quarantine it
                # normally: strptime's %j rolls a too-large day
                # into the next year instead of failing, so the
                # parsed year is checked against the written
                # year and a mismatch rejects the value. A bogus
                # weekday label ("Funday, 2026074") is not
                # stripped by the pattern, so the value falls
                # through to the generic datetime branch and
                # quarantines, as does a malformed suffix
                # ("2026074 10:30:00+99:99"), which the guard
                # does not match.
                ordinal_date = re.sub(
                    r"^(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                    r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                    r"Thu|Fri|Sat|Sun)[,\s]+", "", date,
                    flags=re.IGNORECASE)
                # Trailing period after the year (or after the
                # time): "2026074." or "2026074 10:30:00.", the way
                # a date copied out of a sentence carries its
                # sentence-final period — strptime reads "2026074"
                # but not "2026074.", so every such form
                # quarantined until now (verified by probe before
                # the fix: 0 of 12 valid forms governed). A single
                # trailing period is dropped; a double period
                # ("2026074..") is not admitted by the guard, so it
                # never reaches the branch and quarantines, and a
                # period followed by anything else ("2026074.10:30:00")
                # is not trailing and is left untouched. This runs
                # first in the four-digit-year ordinal branch —
                # before the AM/PM and timezone strips — so a period
                # after a marker or a suffix ("2026074 10:30:00 AM.",
                # "2026074 10:30:00 GMT.") leaves the marker and the
                # suffix at the end again and they strip normally;
                # an impossible "2026366." date still fails every
                # format and quarantines normally.
                ordinal_date = re.sub(r"\.$", "", ordinal_date)
                # AM/PM timezone-suffixed ordinal datetime:
                # "2026074 10:30:00 AM Z" or
                # "2026-074T09:00:00 PM -04:00", the way
                # exports write zoned 12-hour ordinal
                # timestamps — the suffix trailing the marker
                # (a "Z", a well-formed numeric offset, or a
                # named RFC 2822 zone such as "2026074
                # 10:30:00 AM GMT") is dropped first so the
                # marker strips normally below; the
                # suffix-before-marker order
                # ("2026074 10:30:00Z AM") governs too, via the
                # suffix strip after the marker strip further
                # down. A malformed suffix ("10:30:00 AM
                # +99:99") or an unknown zone ("10:30:00 AM
                # XYZ") is not stripped, so the marker does
                # not strip either and the gates quarantine it
                # normally, as does an impossible date carrying
                # a valid suffix ("2026366 10:00:00 AM Z").
                ordinal_date = re.sub(
                    r"((?:AM|PM))\s+(Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                    r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)$",
                    r"\1", ordinal_date, flags=re.IGNORECASE)
                # Hour-only AM/PM ordinal datetime: "2026074 10 AM"
                # or "2026074T10 AM", the way human-written exports
                # write an ordinal datetime with only the hour on a
                # 12-hour clock — the hour is rewritten to a
                # minutes-bearing time ("10:00 AM") so the marker
                # strip below and the %H:%M formats then govern it
                # the same way; only the date part governs, so the
                # hour itself needs no conversion. The separator
                # before the hour must be a space or a T, so a
                # minutes component ("10:30 AM") is never rewritten
                # — the digits there follow a colon, not a space or
                # T — and a timezone suffix before the marker
                # ("10Z AM", "10 +05:30 AM", "10 GMT AM") is kept
                # with the hour, with its spacing preserved, so the
                # timezone strip further down still drops it; the
                # marker-before-suffix order ("10 AM Z") already
                # reaches here stripped by the step above. A
                # malformed marker ("10 XM"), an unknown zone
                # ("10 AM XYZ"), or an impossible hour ("25 AM",
                # rewritten to "25:00 AM" and then failing %H)
                # still quarantines normally, as does an impossible
                # date carrying a valid hour-only time ("2026366
                # 10 AM").
                ordinal_date = re.sub(
                    r"([ T])(\d{1,2})(\s*)(Z|[+-](?:0\d|1[0-4]):?"
                    r"[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|"
                    r"MDT|PST|PDT)?(\s*)(AM|PM)$",
                    r"\1\2:00\3\4\5\6", ordinal_date,
                    flags=re.IGNORECASE)
                # AM/PM ordinal datetime: "2026074 10:30:00 AM"
                # or "2026074 10:30:00.123 AM", the way exports
                # write ordinal datetimes on a 12-hour clock —
                # the marker (spaced or attached, either case)
                # is dropped and the remainder parses as an
                # ordinal datetime; only the date part governs,
                # so the hour itself needs no conversion. A
                # malformed marker ("10:30:00 XM") is not
                # stripped, so parsing fails and the gates
                # quarantine it normally, as does an impossible
                # AM/PM datetime ("2026366 10:00:00 AM").
                ordinal_date = re.sub(
                    r"\s*(?:AM|PM)$", "", ordinal_date,
                    flags=re.IGNORECASE).rstrip()
                # A lowercase "z" reads as "Z" here, so
                # "2026-074 10:30:00z" governs the same way.
                if ordinal_date.endswith(("Z", "z")):
                    ordinal_date = ordinal_date[:-1]
                else:
                    suffix = re.search(
                        r"([+-](?:0\d|1[0-4]):?[0-5]\d)$",
                        ordinal_date)
                    if suffix is not None:
                        ordinal_date = ordinal_date[:-len(
                            suffix.group(1))]
                    else:
                        named = re.search(
                            r"\s+(?:UT|GMT|UTC|EST|EDT|CST|"
                            r"CDT|MST|MDT|PST|PDT)$",
                            ordinal_date, flags=re.IGNORECASE)
                        if named is not None:
                            ordinal_date = ordinal_date[:-len(
                                named.group(0))]
                # A space-separated suffix ("2026074 10:30:00
                # +05:00") leaves a trailing space behind after
                # the strip above, which strptime rejects, so the
                # space goes with the suffix.
                ordinal_date = ordinal_date.rstrip()
                ordinal_year = int(ordinal_date[:4])
                parsed = None
                # A colon-less basic ISO time ("2026074T103000",
                # the basic ISO 8601 datetime form on an ordinal
                # date) normalizes the same way — the time part
                # is dropped and only the date part governs — as
                # do no-seconds, fractional-second,
                # timezone-suffixed (already stripped above),
                # space-separated, and AM/PM (already stripped
                # above) forms, in both ordinal spellings; every
                # colon form governed until now while the
                # colon-less form quarantined (verified by probe
                # before the fix) — the guard had no colon-less
                # alternative, so the value never reached the
                # parsers. The year check below rejects a
                # day-of-year that rolls into the next year
                # ("2026366" in 2026) the same way it does for
                # the colon forms.
                for fmt in ("%Y%j", "%Y-%j"):
                    try:
                        candidate_parsed = datetime.strptime(
                            ordinal_date, fmt)
                        if candidate_parsed.year == ordinal_year:
                            parsed = candidate_parsed
                        break
                    except ValueError:
                        continue
                if parsed is None:
                    for fmt in ("%Y%j %H:%M:%S.%f",
                                "%Y%jT%H:%M:%S.%f",
                                "%Y-%j %H:%M:%S.%f",
                                "%Y-%jT%H:%M:%S.%f",
                                "%Y%j T%H:%M:%S.%f",
                                "%Y-%j T%H:%M:%S.%f",
                                "%Y%j %H:%M:%S", "%Y%j %H:%M",
                                "%Y%jT%H:%M:%S", "%Y%jT%H:%M",
                                "%Y-%j %H:%M:%S", "%Y-%j %H:%M",
                                "%Y-%jT%H:%M:%S", "%Y-%jT%H:%M",
                                "%Y%j T%H:%M:%S", "%Y%j T%H:%M",
                                "%Y-%j T%H:%M:%S", "%Y-%j T%H:%M",
                                "%Y%jT%H%M%S.%f",
                                "%Y%j %H%M%S.%f",
                                "%Y%j T%H%M%S.%f",
                                "%Y-%jT%H%M%S.%f",
                                "%Y-%j %H%M%S.%f",
                                "%Y-%j T%H%M%S.%f",
                                "%Y%jT%H%M%S", "%Y%j %H%M%S",
                                "%Y%jT%H%M", "%Y%j %H%M",
                                "%Y%j T%H%M%S", "%Y%j T%H%M",
                                "%Y-%jT%H%M%S", "%Y-%j %H%M%S",
                                "%Y-%jT%H%M", "%Y-%j %H%M",
                                "%Y-%j T%H%M%S", "%Y-%j T%H%M"):
                        try:
                            candidate_parsed = datetime.strptime(
                                ordinal_date, fmt)
                            if candidate_parsed.year == ordinal_year:
                                parsed = candidate_parsed
                            break
                        except ValueError:
                            continue
                if parsed is not None:
                    cleaned["service_date"] = parsed.strftime("%Y-%m-%d")
            elif isinstance(date, str) and (
                    re.fullmatch(r"\d{4}-W\d{1,2}-[1-7]\.?", date,
                                 flags=re.IGNORECASE)
                    or re.fullmatch(r"\d{4}W\d{2}[1-7]\.?", date,
                                    flags=re.IGNORECASE)
                    or re.fullmatch(r"\d{4}-W\d{1,2}\.?", date,
                                    flags=re.IGNORECASE)
                    or re.fullmatch(r"\d{4}W\d{1,2}\.?", date,
                                    flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                        r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                        r"Thu|Fri|Sat|Sun)[,\s]+(?:\d{4}-W\d{1,2}-[1-7]|"
                        r"\d{4}W\d{2}[1-7]|\d{4}-W\d{1,2}|\d{4}W\d{1,2})\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r"[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r" T\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r"[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r" ?(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r" T\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r" ?(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r"[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r" T\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r"[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r" T\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r"[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r" T\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r"[ T]\d{4,6}(?:\.\d+)?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r" T\d{4,6}(?:\.\d+)?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r"[ T]\d{4,6}(?:\.\d+)?"
                        r" ?(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r" T\d{4,6}(?:\.\d+)?"
                        r" ?(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r"[ T]\d{4,6}(?:\.\d+)?"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r" T\d{4,6}(?:\.\d+)?"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r"[ T]\d{4,6}(?:\.\d+)?"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r" T\d{4,6}(?:\.\d+)?"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r"[ T]\d{4,6}(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r" T\d{4,6}(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r"[ T]\d{1,2}"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r" T\d{1,2}"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r"[ T]\d{1,2}"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r" T\d{1,2}"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r"[ T]\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}-[1-7]|\d{4}W\d{2}[1-7])"
                        r" T\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r"[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r" T\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r"[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r" ?(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r" T\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r" ?(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r"[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r" T\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r"[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r" T\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r"[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r" T\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r"[ T]\d{4,6}(?:\.\d+)?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r" T\d{4,6}(?:\.\d+)?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r"[ T]\d{4,6}(?:\.\d+)?"
                        r" ?(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r" T\d{4,6}(?:\.\d+)?"
                        r" ?(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r"[ T]\d{4,6}(?:\.\d+)?"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r" T\d{4,6}(?:\.\d+)?"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r"[ T]\d{4,6}(?:\.\d+)?"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r" T\d{4,6}(?:\.\d+)?"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r"[ T]\d{4,6}(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r" T\d{4,6}(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r"[ T]\d{1,2}"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r" T\d{1,2}"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r"[ T]\d{1,2}"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r" T\d{1,2}"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r"[ T]\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})"
                        r" T\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)):
                # ISO week dates: "2026-W11-1" (the ISO 8601
                # week-date form), "2026W111" (the compact form),
                # or "2026-W11" (the week alone, its Monday), the
                # way scheduling exports write dates — the ISO week
                # and weekday convert to their calendar date and
                # govern instead of quarantining as
                # unparseable_date. A weekday-prefixed week date
                # ("Sunday, 2026-W11-2", the way email-style
                # timestamps write dates) has its weekday label
                # dropped (it is not validated against the date)
                # and the remainder parses as a week date. A
                # week-date datetime ("2026-W11-1 10:30:00Z", or a
                # fractional-second "2026-W11-1T09:00:00.123-04:00",
                # the way API and EHR exports write week-date
                # datetimes with a zone) has its suffix stripped
                # and normalizes to its date part the same way; the
                # offset itself is not converted. A lowercase "z"
                # reads as "Z" here, so "2026-W11-1 10:30:00z"
                # governs the same way. A named RFC 2822
                # zone ("2026-W11-1 10:30:00 GMT", the way email
                # headers write zoned week-date timestamps) strips
                # the same way; only the RFC 2822 obsolete-zone
                # list plus UTC is accepted (UT, GMT, UTC, EST,
                # EDT, CST, CDT, MST, MDT, PST, PDT), so an unknown
                # zone ("2026-W11-1 10:30:00 XYZ") is left in place
                # and the gates quarantine it normally. A space-separated
                # suffix ("2026-W11-1 10:30:00 +05:00" or
                # "2026-W11-1 10:30:00 Z", the way API and EHR
                # exports write zoned week-date timestamps with a
                # space before the zone) strips the same way, and
                # the separating space goes with it — stripping the
                # suffix alone leaves a trailing space that
                # strptime rejects, so the space-separated form
                # quarantined until now while the attached form
                # governed. An AM/PM week-date datetime
                # ("2026-W11-1 10:30:00 AM", the way exports
                # write week-date datetimes on a 12-hour clock)
                # has its marker dropped and normalizes the
                # same way, as does an AM/PM form carrying a
                # zone after the marker ("2026-W11-1 10:30:00
                # PM GMT") or before it ("2026-W11-1
                # 10:30:00Z AM"); only the date part governs,
                # so the hour needs no conversion, and a
                # malformed marker ("10:30:00 XM") or a
                # malformed zone after the marker ("10:30:00
                # AM +99:99") is left in place and the gates
                # quarantine it normally. A week that does not exist in that year
                # ("2025-W53-1", a 52-week year) or a weekday
                # outside 1-7 ("2026-W11-8") is
                # left untouched so the gates quarantine it
                # normally, as is a weekday-prefixed week date with
                # a bogus label ("Funday, 2026-W11-1") or a
                # malformed suffix ("2026-W11-1 10:30:00+99:99"),
                # which the guard does not match. A trailing-period
                # week date or datetime ("2026-W11-1.", "2026W111.",
                # "2026-W11.", "2026-W11-1 10:30:00.", in both
                # spellings, with marker or zone suffixes, and
                # weekday-prefixed included) has its single trailing
                # period dropped first, so it governs the same way;
                # a double period ("2026-W11-1..") is not admitted
                # by the guard and quarantines, and a period followed
                # by anything else ("2026-W11-1.10:30:00") is not
                # trailing and is left untouched. strptime's
                # %G-W%V-%u raises on a week that does not exist,
                # and the parsed ISO year and week are checked
                # against the written ones; the week-only form has
                # no weekday for strptime to take, so it parses via
                # fromisocalendar instead.
                week_date = re.sub(
                    r"^(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                    r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                    r"Thu|Fri|Sat|Sun)[,\s]+", "", date,
                    flags=re.IGNORECASE)
                # Trailing period after the week date (or after
                # the time): "2026-W11-1." or "2026-W11-1
                # 10:30:00.", the way a date copied out of a
                # sentence carries its sentence-final period —
                # strptime reads "2026-W11-1" but not
                # "2026-W11-1.", so every such form quarantined
                # until now (verified by probe before the fix: 1
                # of 8 valid forms governed, only the no-period
                # control). A single trailing period is dropped;
                # a double period ("2026-W11-1..") is not
                # admitted by the guard, so it never reaches the
                # branch and quarantines, and a period followed by
                # anything else ("2026-W11-1.10:30:00") is not
                # trailing and is left untouched. This runs first
                # in the ISO week-date branch — before the AM/PM
                # and timezone strips — so a period after a marker
                # or a suffix ("2026-W11-1 10:30:00 AM.",
                # "2026-W11-1 10:30:00 GMT.") leaves the marker
                # and the suffix at the end again and they strip
                # normally; an impossible "2025-W53-1." date still
                # fails every format and quarantines normally.
                week_date = re.sub(r"\.$", "", week_date)
                # AM/PM timezone-suffixed week-date datetime:
                # "2026-W11-1 10:30:00 AM Z" or
                # "2026-W11-1T09:00:00 PM -04:00", the way
                # exports write zoned 12-hour week-date
                # timestamps — the suffix trailing the marker
                # (a "Z", a well-formed numeric offset, or a
                # named RFC 2822 zone such as "2026-W11-1
                # 10:30:00 AM GMT") is dropped first so the
                # marker strips normally below; the
                # suffix-before-marker order ("2026-W11-1
                # 10:30:00Z AM") governs too, via the suffix
                # strip after the marker strip further down. A
                # malformed suffix ("10:30:00 AM +99:99") or
                # an unknown zone ("10:30:00 AM XYZ") is not
                # stripped, so the marker does not strip
                # either and the gates quarantine it normally,
                # as does an impossible date carrying a valid
                # suffix ("2025-W53-1 10:00:00 AM Z").
                week_date = re.sub(
                    r"((?:AM|PM))\s+(Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                    r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)$",
                    r"\1", week_date, flags=re.IGNORECASE)
                # Hour-only AM/PM ISO week-date datetime:
                # "2026-W11-1 10 AM" or "2026W111T10 AM", the
                # way human-written exports write a week-date
                # datetime with only the hour on a 12-hour clock —
                # the hour is rewritten to a minutes-bearing time
                # ("10:00 AM") so the marker strip below and the
                # %H:%M formats then govern it the same way; only
                # the date part governs, so the hour itself needs
                # no conversion. The separator before the hour must
                # be a space or a T, so a minutes component
                # ("10:30 AM") is never rewritten — the digits
                # there follow a colon, not a space or T — and a
                # timezone suffix before the marker ("10Z AM",
                # "10 +05:30 AM", "10 GMT AM") is kept with the
                # hour, with its spacing preserved, so the
                # timezone strip further down still drops it; the
                # marker-before-suffix order ("10 AM Z") already
                # reaches here stripped by the step above. A
                # malformed marker ("10 XM"), an unknown zone
                # ("10 AM XYZ"), or an impossible hour ("25 AM",
                # rewritten to "25:00 AM" and then failing %H)
                # still quarantines normally, as does an impossible
                # date carrying a valid hour-only time ("2025-W53-1
                # 10 AM"). A week-only date carrying an hour-only
                # time ("2026-W11 10 AM") normalizes the same way —
                # its Monday governs.
                week_date = re.sub(
                    r"([ T])(\d{1,2})(\s*)(Z|[+-](?:0\d|1[0-4]):?"
                    r"[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|"
                    r"MDT|PST|PDT)?(\s*)(AM|PM)$",
                    r"\1\2:00\3\4\5\6", week_date,
                    flags=re.IGNORECASE)
                # AM/PM week-date datetime: "2026-W11-1
                # 10:30:00 AM" or "2026-W11-1 10:30:00.123
                # AM", the way exports write week-date
                # datetimes on a 12-hour clock — the marker
                # (spaced or attached, either case) is dropped
                # and the remainder parses as a week-date
                # datetime; only the date part governs, so the
                # hour itself needs no conversion. A malformed
                # marker ("10:30:00 XM") is not stripped, so
                # parsing fails and the gates quarantine it
                # normally, as does an impossible AM/PM
                # datetime ("2025-W53-1 10:00:00 AM").
                week_date = re.sub(
                    r"\s*(?:AM|PM)$", "", week_date,
                    flags=re.IGNORECASE).rstrip()
                # A lowercase "z" reads as "Z" here, so
                # "2026-W11-1 10:30:00z" governs the same way.
                if week_date.endswith(("Z", "z")):
                    week_date = week_date[:-1]
                else:
                    suffix = re.search(
                        r"([+-](?:0\d|1[0-4]):?[0-5]\d)$",
                        week_date)
                    if suffix is not None:
                        week_date = week_date[:-len(suffix.group(1))]
                    else:
                        named = re.search(
                            r"\s+(?:UT|GMT|UTC|EST|EDT|CST|"
                            r"CDT|MST|MDT|PST|PDT)$",
                            week_date, flags=re.IGNORECASE)
                        if named is not None:
                            week_date = week_date[:-len(
                                named.group(0))]
                week_date = week_date.rstrip()
                iso_year = int(week_date[:4])
                # The week is read from the "W" designator
                # itself, not from fixed positions: a short
                # week ("2026-W1-1", "2026-W1T103000") puts a
                # "-" or a "T" where the second week digit
                # used to sit, so position slicing reads "1-"
                # or "1T" and int() raises — the designator
                # search reads the one- or two-digit week
                # either way, and strptime below already
                # parses a one-digit %V ("2026-W1-1").
                iso_week = int(re.search(
                    r"W(\d{1,2})", week_date,
                    flags=re.IGNORECASE).group(1))
                parsed = None
                # A week alone, in either spelling ("2026-W11" or
                # "2026W11"), is its Monday — the compact bare week
                # quarantined until now while the hyphenated form
                # governed (verified by probe before the fix): the
                # guard had no compact week-only alternative and
                # the parser below only took the hyphenated form. A
                # lowercase "w" designator ("2026-w11", the way some
                # exports write the week designator without capitals)
                # reads the same way — the designator matches either
                # case here — so it governs, while every lowercase-w
                # bare week date quarantined until now (verified by
                # probe before the fix). A short week ("2026-W1" or
                # "2026W1", a one-digit week number, the way some
                # exports drop the leading zero) governs as the
                # Monday of that week the same way — the week is
                # read as an integer, so the one-digit form needs
                # no padding, and a week outside 1-53 ("2026-W0",
                # "2026-W54") still fails fromisocalendar and
                # quarantines normally.
                if (re.fullmatch(r"\d{4}-W\d{1,2}", week_date,
                                 flags=re.IGNORECASE)
                        or re.fullmatch(r"\d{4}W\d{1,2}", week_date,
                                        flags=re.IGNORECASE)):
                    try:
                        parsed = datetime.fromisocalendar(
                            iso_year, iso_week, 1)
                    except ValueError:
                        parsed = None
                # A week-only date carrying a time ("2026-W11
                # 10:30:00" or the colon-less basic form
                # "2026-W11T103000", the way scheduling and API
                # exports write a week with a timestamp)
                # normalizes the same way — the time part is
                # dropped and only the Monday of that week
                # governs — as do fractional-second,
                # timezone-suffixed (already stripped above),
                # space-separated, and AM/PM (already stripped
                # above) forms, in both week-only spellings;
                # the bare week alone governed until now while a
                # week carrying a time quarantined (verified by
                # probe before the fix) — the guard had no
                # week-only datetime alternative, so the value
                # never reached the parsers. The time part is
                # parsed only to validate it: an out-of-range
                # time ("2026-W11 25:60:00") or a week that
                # does not exist in that year ("2025-W53
                # 10:30:00") leaves parsed unset so the gates
                # quarantine it normally. A lowercase "w"
                # designator ("2026-w11 10:30:00", the way some
                # exports write the week designator without
                # capitals) reads the same way — the designator
                # matches either case here — so it governs, while
                # every lowercase-w week-only datetime
                # quarantined until now (verified by probe before
                # the fix).
                if parsed is None:
                    week_time = re.fullmatch(
                        r"(?:\d{4}-W\d{1,2}|\d{4}W\d{1,2})(?:[ T]| T)"
                        r"(\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?|"
                        r"\d{4,6}(?:\.\d+)?)",
                        week_date, flags=re.IGNORECASE)
                    if week_time is not None:
                        time_valid = None
                        for time_fmt in ("%H:%M:%S.%f", "%H:%M:%S",
                                        "%H:%M", "%H%M%S.%f",
                                        "%H%M%S", "%H%M"):
                            try:
                                time_valid = datetime.strptime(
                                    week_time.group(1), time_fmt)
                                break
                            except ValueError:
                                continue
                        if time_valid is not None:
                            try:
                                parsed = datetime.fromisocalendar(
                                    iso_year, iso_week, 1)
                            except ValueError:
                                parsed = None
                # A colon-less basic ISO time ("2026-W11-1T103000",
                # the basic ISO 8601 datetime form on a week date)
                # normalizes the same way — the time part is
                # dropped and only the date part governs — as
                # do no-seconds, fractional-second,
                # timezone-suffixed (already stripped above),
                # space-separated, and AM/PM (already stripped
                # above) forms, in both week-date spellings;
                # every colon form governed until now while the
                # colon-less form quarantined (verified by probe
                # before the fix) — the guard had no colon-less
                # alternative, so the value never reached the
                # parsers. The ISO year/week check below rejects
                # a week that does not exist in that year
                # ("2025-W53-1") the same way it does for the
                # colon forms.
                if parsed is None:
                    for fmt in ("%G-W%V-%u", "%GW%V%u",
                                "%G-W%V-%u %H:%M:%S.%f",
                                "%G-W%V-%uT%H:%M:%S.%f",
                                "%GW%V%u %H:%M:%S.%f",
                                "%GW%V%uT%H:%M:%S.%f",
                                "%G-W%V-%u %H:%M:%S",
                                "%G-W%V-%u %H:%M",
                                "%G-W%V-%uT%H:%M:%S",
                                "%G-W%V-%uT%H:%M",
                                "%GW%V%u %H:%M:%S",
                                "%GW%V%u %H:%M",
                                "%GW%V%uT%H:%M:%S",
                                "%GW%V%uT%H:%M",
                                "%G-W%V-%uT%H%M%S.%f",
                                "%G-W%V-%u %H%M%S.%f",
                                "%GW%V%uT%H%M%S.%f",
                                "%GW%V%u %H%M%S.%f",
                                "%G-W%V-%uT%H%M%S",
                                "%G-W%V-%u %H%M%S",
                                "%G-W%V-%uT%H%M",
                                "%G-W%V-%u %H%M",
                                "%GW%V%uT%H%M%S",
                                "%GW%V%u %H%M%S",
                                "%GW%V%uT%H%M",
                                "%GW%V%u %H%M",
                                "%G-W%V-%u T%H:%M:%S.%f",
                                "%GW%V%u T%H:%M:%S.%f",
                                "%G-W%V-%u T%H:%M:%S",
                                "%GW%V%u T%H:%M:%S",
                                "%G-W%V-%u T%H:%M",
                                "%GW%V%u T%H:%M",
                                "%G-W%V-%u T%H%M%S.%f",
                                "%GW%V%u T%H%M%S.%f",
                                "%G-W%V-%u T%H%M%S",
                                "%GW%V%u T%H%M%S",
                                "%G-W%V-%u T%H%M",
                                "%GW%V%u T%H%M"):
                        try:
                            candidate_parsed = datetime.strptime(
                                week_date, fmt)
                            iso = candidate_parsed.isocalendar()
                            if iso[0] == iso_year and iso[1] == iso_week:
                                parsed = candidate_parsed
                            break
                        except ValueError:
                            continue
                if parsed is not None:
                    cleaned["service_date"] = parsed.strftime("%Y-%m-%d")
            elif isinstance(date, str) and (
                    re.fullmatch(r"\d{2}-W\d{1,2}-[1-7]\.?", date,
                                 flags=re.IGNORECASE)
                    or re.fullmatch(r"\d{2}W\d{2}[1-7]\.?", date,
                                    flags=re.IGNORECASE)
                    or re.fullmatch(r"\d{2}-W\d{1,2}\.?", date,
                                    flags=re.IGNORECASE)
                    or re.fullmatch(r"\d{2}W\d{1,2}\.?", date,
                                    flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                        r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                        r"Thu|Fri|Sat|Sun)[,\s]+(?:\d{2}-W\d{1,2}-[1-7]|"
                        r"\d{2}W\d{2}[1-7]|\d{2}-W\d{1,2}|\d{2}W\d{1,2})\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r"[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r" T\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r"[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r" ?(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r" T\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r" ?(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r"[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r" T\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r"[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r" T\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r"[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r" T\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r"[ T]\d{4,6}(?:\.\d+)?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r" T\d{4,6}(?:\.\d+)?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r"[ T]\d{4,6}(?:\.\d+)?"
                        r" ?(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r" T\d{4,6}(?:\.\d+)?"
                        r" ?(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r"[ T]\d{4,6}(?:\.\d+)?"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r" T\d{4,6}(?:\.\d+)?"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r"[ T]\d{4,6}(?:\.\d+)?"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r" T\d{4,6}(?:\.\d+)?"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r"[ T]\d{4,6}(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r" T\d{4,6}(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r"[ T]\d{1,2}"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r" T\d{1,2}"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r"[ T]\d{1,2}"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r" T\d{1,2}"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r"[ T]\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}-[1-7]|\d{2}W\d{2}[1-7])"
                        r" T\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r"[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r" T\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r"[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r" ?(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r" T\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r" ?(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r"[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r" T\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r"[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r" T\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r"[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r" T\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r"[ T]\d{4,6}(?:\.\d+)?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r" T\d{4,6}(?:\.\d+)?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r"[ T]\d{4,6}(?:\.\d+)?"
                        r" ?(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r" T\d{4,6}(?:\.\d+)?"
                        r" ?(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r"[ T]\d{4,6}(?:\.\d+)?"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r" T\d{4,6}(?:\.\d+)?"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r"[ T]\d{4,6}(?:\.\d+)?"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r" T\d{4,6}(?:\.\d+)?"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r"[ T]\d{4,6}(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r" T\d{4,6}(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|"
                        r"UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r"[ T]\d{1,2}"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r" T\d{1,2}"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r"[ T]\d{1,2}"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r" T\d{1,2}"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{1,2}|\d{2}W\d{1,2})"
                        r"[ T]\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{2}-W\d{2}|\d{2}W\d{2})"
                        r" T\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)):
                # Two-digit-year ISO week dates: "26-W11-1" (the
                # hyphenated week-date form), "26W111" (the compact
                # form), "26-W11" (the week alone, its Monday), or
                # "26W11" (the compact week-only form), the way
                # legacy exports write week dates with a two-digit
                # year — the ISO week and weekday convert to their
                # calendar date (YYYY-MM-DD) and govern instead of
                # quarantining as unparseable_date. A weekday-prefixed
                # two-digit-year week date ("Sunday, 26-W11-1", the
                # way email-style timestamps write dates) has its
                # weekday label dropped (it is not validated against
                # the date) and the remainder parses the same way.
                # The two-digit year follows Python's %y pivot
                # (00-68 read as 2000-2068, 69-99 as 1969-1999),
                # so "99-W01-1" governs as 1999-01-04 and "69W111"
                # as 1969-03-10; the pivot is taken from strptime
                # itself so it cannot drift from the other
                # two-digit-year forms. A week that does not exist
                # in that year ("25-W53-1", a 52-week year) or a
                # weekday outside 1-7 ("26-W11-8") is left untouched
                # so the gates quarantine it normally, as is a
                # weekday-prefixed week date with a bogus label
                # ("Funday, 26-W11-1") or a week outside 1-53
                # ("26-W00", "26-W54"). A short week ("26-W1" or
                # "26W1", a one-digit week number, the way some
                # exports drop the leading zero) governs as the
                # Monday of that week the same way — the week is
                # read as an integer, so the one-digit form needs
                # no padding. fromisocalendar
                # raises on a week that does not exist, and the
                # week-only form has no weekday, so it parses as
                # the Monday of that week.
                week_date = re.sub(
                    r"^(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                    r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                    r"Thu|Fri|Sat|Sun)[,\s]+", "", date,
                    flags=re.IGNORECASE)
                # Trailing period after the week date (or after
                # the time): "26-W11-1." or "26-W11-1
                # 10:30:00.", the way a date copied out of a
                # sentence carries its sentence-final period —
                # strptime reads "26-W11-1" but not
                # "26-W11-1.", so every such form quarantined
                # until now (verified by probe before the fix: 1
                # of 8 valid forms governed, only the no-period
                # control). A single trailing period is dropped;
                # a double period ("26-W11-1..") is not
                # admitted by the guard, so it never reaches the
                # branch and quarantines, and a period followed by
                # anything else ("26-W11-1.10:30:00") is not
                # trailing and is left untouched. This runs first
                # in the two-digit-year ISO week-date branch —
                # before the AM/PM and timezone strips — so a
                # period after a marker or a suffix ("26-W11-1
                # 10:30:00 AM.", "26-W11-1 10:30:00 GMT.") leaves
                # the marker and the suffix at the end again and
                # they strip normally; an impossible "25-W53-1."
                # date still fails every format and quarantines
                # normally.
                week_date = re.sub(r"\.$", "", week_date)
                # A two-digit-year week-date datetime ("26-W11-1
                # 10:30:00", the colon form, or the colon-less basic
                # form "26W111T103000", the way legacy exports write
                # week-date datetimes with a two-digit year) has its
                # suffix and marker stripped the same way as the
                # four-digit forms above — an AM/PM form carrying a
                # zone after the marker ("26-W11-1 10:30:00 PM GMT")
                # or before it ("26-W11-1 10:30:00Z AM"), a
                # space-separated suffix ("26-W11-1 10:30:00
                # +05:00"), a named RFC 2822 zone ("26-W11-1
                # 10:30:00 GMT"), and an attached marker
                # ("26W111T103000am") all strip to the bare
                # datetime; only the date part governs, so the hour
                # needs no conversion. The time part is parsed only
                # to validate it: an out-of-range time ("26-W11-1
                # 25:60:00") or a week that does not exist in that
                # year ("25-W53-1 10:00:00") leaves parsed unset so
                # the gates quarantine it normally, as does a
                # malformed marker ("26-W11-1 10:30:00 XM"), a
                # malformed suffix ("26-W11-1 10:30:00+99:99"), or
                # an unknown zone ("26-W11-1 10:30:00 XYZ"), which
                # the guard does not match. The two-digit year is
                # taken from strptime's %y pivot, the same pivot
                # the date-only forms use, and the date part parses
                # via fromisocalendar, so no %y/%G strptime mix is
                # needed. A week-only date carrying a time
                # ("26-W11 10:30:00") normalizes the same way — the
                # time part is dropped and only the Monday of that
                # week governs.
                week_date = re.sub(
                    r"((?:AM|PM))\s+(Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                    r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)$",
                    r"\1", week_date, flags=re.IGNORECASE)
                # Hour-only AM/PM two-digit-year ISO week-date
                # datetime: "26-W11-1 10 AM" or "26W111T10 AM",
                # the way human-written exports write a week-date
                # datetime with only the hour on a 12-hour clock —
                # the hour is rewritten to a minutes-bearing time
                # ("10:00 AM") so the marker strip below and the
                # %H:%M formats then govern it the same way; only
                # the date part governs, so the hour itself needs
                # no conversion. The separator before the hour must
                # be a space or a T, so a minutes component
                # ("10:30 AM") is never rewritten — the digits
                # there follow a colon, not a space or T — and a
                # timezone suffix before the marker ("10Z AM",
                # "10 +05:30 AM", "10 GMT AM") is kept with the
                # hour, with its spacing preserved, so the
                # timezone strip further down still drops it; the
                # marker-before-suffix order ("10 AM Z") already
                # reaches here stripped by the step above. A
                # malformed marker ("10 XM"), an unknown zone
                # ("10 AM XYZ"), or an impossible hour ("25 AM",
                # rewritten to "25:00 AM" and then failing %H)
                # still quarantines normally, as does an impossible
                # date carrying a valid hour-only time ("25-W53-1
                # 10 AM"). A week-only date carrying an hour-only
                # time ("26-W11 10 AM") normalizes the same way —
                # its Monday governs.
                week_date = re.sub(
                    r"([ T])(\d{1,2})(\s*)(Z|[+-](?:0\d|1[0-4]):?"
                    r"[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|"
                    r"MDT|PST|PDT)?(\s*)(AM|PM)$",
                    r"\1\2:00\3\4\5\6", week_date,
                    flags=re.IGNORECASE)
                week_date = re.sub(
                    r"\s*(?:AM|PM)$", "", week_date,
                    flags=re.IGNORECASE).rstrip()
                # A lowercase "z" reads as "Z" here, so
                # "26-W11-1 10:30:00z" governs the same way.
                if week_date.endswith(("Z", "z")):
                    week_date = week_date[:-1]
                else:
                    suffix = re.search(
                        r"([+-](?:0\d|1[0-4]):?[0-5]\d)$",
                        week_date)
                    if suffix is not None:
                        week_date = week_date[:-len(suffix.group(1))]
                    else:
                        named = re.search(
                            r"\s+(?:UT|GMT|UTC|EST|EDT|CST|"
                            r"CDT|MST|MDT|PST|PDT)$",
                            week_date, flags=re.IGNORECASE)
                        if named is not None:
                            week_date = week_date[:-len(
                                named.group(0))]
                week_date = week_date.rstrip()
                iso_year = datetime.strptime(week_date[:2], "%y").year
                parsed = None
                # A lowercase "w" designator ("26-w11-1 10:30:00",
                # the way some exports write the week designator
                # without capitals) reads the same way — the
                # designator matches either case in every check
                # below — so it governs, while every lowercase-w
                # two-digit-year week date quarantined until now
                # (verified by probe before the fix).
                week_datetime = re.fullmatch(
                    r"\d{2}-W\d{1,2}-[1-7](?:[ T]| T)"
                    r"(\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?|"
                    r"\d{4,6}(?:\.\d+)?)",
                    week_date, flags=re.IGNORECASE)
                if week_datetime is None:
                    week_datetime = re.fullmatch(
                        r"\d{2}W\d{2}[1-7](?:[ T]| T)"
                        r"(\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?|"
                        r"\d{4,6}(?:\.\d+)?)",
                        week_date, flags=re.IGNORECASE)
                if week_datetime is not None:
                    time_valid = None
                    for time_fmt in ("%H:%M:%S.%f", "%H:%M:%S",
                                    "%H:%M", "%H%M%S.%f",
                                    "%H%M%S", "%H%M"):
                        try:
                            time_valid = datetime.strptime(
                                week_datetime.group(1), time_fmt)
                            break
                        except ValueError:
                            continue
                    if time_valid is not None:
                        # Week and weekday come from the "W"
                        # designator, not fixed positions: a
                        # short week ("26-W1-1 10:30:00") puts
                        # a "-" where the second week digit
                        # used to sit, so position slicing
                        # reads "1-" and int() raises.
                        week_match = re.search(
                            r"W(\d{1,2})-?([1-7])", week_date,
                            flags=re.IGNORECASE)
                        iso_week = int(week_match.group(1))
                        iso_weekday = int(week_match.group(2))
                        try:
                            parsed = datetime.fromisocalendar(
                                iso_year, iso_week, iso_weekday)
                        except ValueError:
                            parsed = None
                if parsed is None:
                    week_only_datetime = re.fullmatch(
                        r"\d{2}-W\d{1,2}(?:[ T]| T)"
                        r"(\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?|"
                        r"\d{4,6}(?:\.\d+)?)",
                        week_date, flags=re.IGNORECASE)
                    if week_only_datetime is None:
                        week_only_datetime = re.fullmatch(
                            r"\d{2}W\d{1,2}(?:[ T]| T)"
                            r"(\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?|"
                            r"\d{4,6}(?:\.\d+)?)",
                            week_date, flags=re.IGNORECASE)
                    if week_only_datetime is not None:
                        time_valid = None
                        for time_fmt in ("%H:%M:%S.%f", "%H:%M:%S",
                                        "%H:%M", "%H%M%S.%f",
                                        "%H%M%S", "%H%M"):
                            try:
                                time_valid = datetime.strptime(
                                    week_only_datetime.group(1),
                                    time_fmt)
                                break
                            except ValueError:
                                continue
                        if time_valid is not None:
                            # The week comes from the "W"
                            # designator, not fixed positions:
                            # a short week ("26-W1T103000")
                            # puts a "T" where the second week
                            # digit used to sit, so position
                            # slicing reads "1T" and int()
                            # raises.
                            iso_week = int(re.search(
                                r"W(\d{1,2})", week_date,
                                flags=re.IGNORECASE).group(1))
                            try:
                                parsed = datetime.fromisocalendar(
                                    iso_year, iso_week, 1)
                            except ValueError:
                                parsed = None
                if parsed is None and (
                        re.fullmatch(r"\d{2}-W\d{1,2}-[1-7]", week_date,
                                     flags=re.IGNORECASE)
                        or re.fullmatch(r"\d{2}W\d{2}[1-7]", week_date,
                                        flags=re.IGNORECASE)
                        or re.fullmatch(r"\d{2}-W\d{1,2}", week_date,
                                        flags=re.IGNORECASE)
                        or re.fullmatch(r"\d{2}W\d{1,2}", week_date,
                                        flags=re.IGNORECASE)):
                    # Date-only forms only: a datetime whose time
                    # failed validation above ("26-W11-1 25:60:00")
                    # must not fall through here — the position-based
                    # parse below would read its week and govern it
                    # as a bare date, so the fallback is gated on the
                    # value still being a bare date after stripping.
                    # Week and weekday come from the "W"
                    # designator, not fixed positions or
                    # lengths: a short week ("26-W1-1") is
                    # seven characters, not eight, so the
                    # length check read its weekday as 1
                    # whatever the digit said, and position
                    # slicing reads "1-" and int() raises.
                    week_match = re.search(
                        r"W(\d{1,2})(?:-?([1-7]))?$", week_date,
                        flags=re.IGNORECASE)
                    iso_week = int(week_match.group(1))
                    iso_weekday = (int(week_match.group(2))
                                   if week_match.group(2) is not None
                                   else 1)
                    try:
                        parsed = datetime.fromisocalendar(
                            iso_year, iso_week, iso_weekday)
                    except ValueError:
                        parsed = None
                if parsed is not None:
                    cleaned["service_date"] = parsed.strftime("%Y-%m-%d")
            elif isinstance(date, str) and (
                    (date.isdigit() and len(date) == 5)
                    or re.fullmatch(r"\d{5}\.", date)
                    or re.fullmatch(r"\d{2}-\d{3}\.?", date)
                    or re.fullmatch(
                        r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                        r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                        r"Thu|Fri|Sat|Sun)[,\s]+(?:\d{5}|\d{2}-\d{3})\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3})[ T]\d{1,2}:\d{2}"
                        r"(?::\d{2})?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3}) T\d{1,2}:\d{2}"
                        r"(?::\d{2})?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3})[ T]\d{1,2}:\d{2}:\d{2}\.\d+"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3}) T\d{1,2}:\d{2}:\d{2}\.\d+"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3})[ T]\d{1,2}:\d{2}"
                        r"(?::\d{2})?(?:\.\d+)?\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3}) T\d{1,2}:\d{2}"
                        r"(?::\d{2})?(?:\.\d+)?\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3})[ T]\d{1,2}:\d{2}"
                        r"(?::\d{2})?(?:\.\d+)?\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3}) T\d{1,2}:\d{2}"
                        r"(?::\d{2})?(?:\.\d+)?\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3})[ T]\d{1,2}:\d{2}"
                        r"(?::\d{2})?(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3}) T\d{1,2}:\d{2}"
                        r"(?::\d{2})?(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3})[ T]\d{1,2}"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3}) T\d{1,2}"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3})[ T]\d{1,2}"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3}) T\d{1,2}"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|"
                        r"UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3})[ T]\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3}) T\d{1,2}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3})T\d{6}(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3})T\d{4}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3}) \d{6}(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3}) T\d{6}(?:\.\d+)?"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3}) \d{4}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3}) T\d{4}"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))?\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3})[T ]"
                        r"(?:\d{6}(?:\.\d+)?|\d{4})"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3}) T"
                        r"(?:\d{6}(?:\.\d+)?|\d{4})"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3})[T ]"
                        r"(?:\d{6}(?:\.\d+)?|\d{4})"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3}) T"
                        r"(?:\d{6}(?:\.\d+)?|\d{4})"
                        r"\s*(?:AM|PM)\s+"
                        r"(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|GMT|UTC|"
                        r"EST|EDT|CST|CDT|MST|MDT|PST|PDT)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3})[T ]"
                        r"(?:\d{6}(?:\.\d+)?|\d{4})"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)
                    or re.fullmatch(
                        r"(?:(?:Monday|Tuesday|Wednesday|Thursday|"
                        r"Friday|Saturday|Sunday|Mon|Tues|Tue|Wed|"
                        r"Thurs|Thur|Thu|Fri|Sat|Sun)[,\s]+)?"
                        r"(?:\d{5}|\d{2}-\d{3}) T"
                        r"(?:\d{6}(?:\.\d+)?|\d{4})"
                        r"(?:\s*(?:Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                        r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT))"
                        r"\s*(?:AM|PM)\.?",
                        date, flags=re.IGNORECASE)):
                # Two-digit-year ordinal (Julian) dates: "26074"
                # (YYDDD) or "26-074" (the ISO 8601 ordinal form
                # with a two-digit year), the way legacy mainframe
                # exports write dates — the day of the year converts
                # to its calendar date (YYYY-MM-DD) and governs
                # instead of quarantining as unparseable_date. A
                # weekday-prefixed two-digit-year ordinal date
                # ("Sunday, 26074" or "Mon, 26-074") has its weekday
                # label dropped (it is not validated against the
                # date) and the remainder parses as an ordinal date.
                # The two-digit year follows Python's %y pivot
                # (00-68 read as 2000-2068, 69-99 as 1969-1999),
                # so "99074" governs as 1999-03-15 and "69074" as
                # 1969-03-15; the pivot is taken from strptime
                # itself so it cannot drift from the other
                # two-digit-year forms. A day-of-year that is not a
                # real day of that year ("26366" in 2026, which has
                # 365 days, or "26000") is left untouched so the
                # gates quarantine it normally: strptime's %j rolls
                # a too-large day into the next year instead of
                # failing, so the parsed year is checked against the
                # pivot year and a mismatch rejects the value. A
                # bogus weekday label ("Funday, 26074") is not
                # stripped by the pattern, so the value falls
                # through to the generic datetime branch and
                # quarantines. Two-digit-year ordinal datetimes
                # ("26-074 10:30:00", the colon form, or the
                # colon-less basic form "26074T103000", the way
                # legacy exports write ordinal datetimes with a
                # two-digit year) normalize the same way — the time
                # part is dropped and only the date part governs —
                # as do fractional-second, timezone-suffixed
                # (attached and space-separated), named RFC 2822
                # zone, and AM/PM forms (in both orders, attached
                # markers included), and weekday-prefixed forms, in
                # both ordinal spellings. A trailing-period
                # two-digit-year ordinal date or datetime ("26074.",
                # "26074 10:30:00.", "26074 10 AM.", "26-074.", in
                # both spellings and with marker or zone suffixes,
                # weekday-prefixed included) has its single trailing
                # period dropped first, so it governs the same way;
                # a double period ("26074..") is not admitted by
                # the guard and quarantines; an impossible
                # two-digit-year ordinal datetime ("26366 10:00:00
                # AM"), an out-of-range time ("26-074 25:60:00"),
                # a malformed suffix ("26074 10:30:00+99:99"), an
                # unknown zone ("26074 10:30:00 XYZ"), or a
                # malformed marker ("26074 10:30:00 XM") is left
                # untouched so the gates quarantine it normally;
                # the quality gates stay strict and see only the
                # normalized value. This closes the gap the Nov 17
                # 3:05 PM run noted: two-digit-year ordinal dates
                # quarantined while the four-digit forms governed
                # (verified by probe before the fix — 0 of 18 forms
                # governed) — the guard had no two-digit-year
                # ordinal alternatives, so the values never reached
                # the parsers.
                ordinal_date = re.sub(
                    r"^(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                    r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                    r"Thu|Fri|Sat|Sun)[,\s]+", "", date,
                    flags=re.IGNORECASE)
                # Trailing period after the year (or after the
                # time): "26074." or "26074 10:30:00.", the way
                # a date copied out of a sentence carries its
                # sentence-final period — strptime reads "26074"
                # but not "26074.", so every such form
                # quarantined until now (verified by probe before
                # the fix: 0 of 16 valid forms governed). A single
                # trailing period is dropped; a double period
                # ("26074..") is not admitted by the guard, so it
                # never reaches the branch and quarantines, and a
                # period followed by anything else ("26074.10:30:00")
                # is not trailing and is left untouched. This runs
                # first in the two-digit-year ordinal branch —
                # before the AM/PM and timezone strips — so a period
                # after a marker or a suffix ("26074 10:30:00 AM.",
                # "26074 10:30:00 GMT.") leaves the marker and the
                # suffix at the end again and they strip normally;
                # an impossible "26366." date still fails every
                # format and quarantines normally.
                ordinal_date = re.sub(r"\.$", "", ordinal_date)
                # AM/PM timezone-suffixed two-digit-year ordinal
                # datetime: "26074 10:30:00 AM Z" or
                # "26-074T09:00:00 PM -04:00" — the suffix trailing
                # the marker is dropped first so the marker strips
                # normally below; the suffix-before-marker order
                # ("26074 10:30:00Z AM") governs too, via the
                # suffix strip after the marker strip further down.
                # A malformed suffix ("10:30:00 AM +99:99") or an
                # unknown zone ("10:30:00 AM XYZ") is not stripped,
                # so the marker does not strip either and the gates
                # quarantine it normally.
                ordinal_date = re.sub(
                    r"((?:AM|PM))\s+(Z|[+-](?:0\d|1[0-4]):?[0-5]\d|UT|"
                    r"GMT|UTC|EST|EDT|CST|CDT|MST|MDT|PST|PDT)$",
                    r"\1", ordinal_date, flags=re.IGNORECASE)
                # Hour-only AM/PM two-digit-year ordinal datetime:
                # "26074 10 AM" or "26074T10 AM", the way
                # human-written exports write an ordinal datetime
                # with only the hour on a 12-hour clock — the hour
                # is rewritten to a minutes-bearing time ("10:00
                # AM") so the marker strip below and the %H:%M
                # formats then govern it the same way; only the
                # date part governs, so the hour itself needs no
                # conversion. The separator before the hour must
                # be a space or a T, so a minutes component
                # ("10:30 AM") is never rewritten — the digits
                # there follow a colon, not a space or T — and a
                # timezone suffix before the marker ("10Z AM",
                # "10 +05:30 AM", "10 GMT AM") is kept with the
                # hour, with its spacing preserved, so the
                # timezone strip further down still drops it; the
                # marker-before-suffix order ("10 AM Z") already
                # reaches here stripped by the step above. A
                # malformed marker ("10 XM"), an unknown zone
                # ("10 AM XYZ"), or an impossible hour ("25 AM",
                # rewritten to "25:00 AM" and then failing %H)
                # still quarantines normally, as does an impossible
                # date carrying a valid hour-only time ("26366
                # 10 AM").
                ordinal_date = re.sub(
                    r"([ T])(\d{1,2})(\s*)(Z|[+-](?:0\d|1[0-4]):?"
                    r"[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|"
                    r"MDT|PST|PDT)?(\s*)(AM|PM)$",
                    r"\1\2:00\3\4\5\6", ordinal_date,
                    flags=re.IGNORECASE)
                # AM/PM two-digit-year ordinal datetime: "26074
                # 10:30:00 AM" — the marker (spaced or attached,
                # either case) is dropped and the remainder parses
                # as an ordinal datetime; only the date part governs,
                # so the hour itself needs no conversion. A malformed
                # marker ("10:30:00 XM") is not stripped, so parsing
                # fails and the gates quarantine it normally.
                ordinal_date = re.sub(
                    r"\s*(?:AM|PM)$", "", ordinal_date,
                    flags=re.IGNORECASE).rstrip()
                # A lowercase "z" reads as "Z" here, so
                # "26-074 10:30:00z" governs the same way.
                if ordinal_date.endswith(("Z", "z")):
                    ordinal_date = ordinal_date[:-1]
                else:
                    suffix = re.search(
                        r"([+-](?:0\d|1[0-4]):?[0-5]\d)$",
                        ordinal_date)
                    if suffix is not None:
                        ordinal_date = ordinal_date[:-len(
                            suffix.group(1))]
                    else:
                        named = re.search(
                            r"\s+(?:UT|GMT|UTC|EST|EDT|CST|"
                            r"CDT|MST|MDT|PST|PDT)$",
                            ordinal_date, flags=re.IGNORECASE)
                        if named is not None:
                            ordinal_date = ordinal_date[:-len(
                                named.group(0))]
                # A space-separated suffix ("26074 10:30:00
                # +05:00") leaves a trailing space behind after
                # the strip above, which strptime rejects, so the
                # space goes with the suffix.
                ordinal_date = ordinal_date.rstrip()
                ordinal_year = datetime.strptime(
                    ordinal_date[:2], "%y").year
                parsed = None
                # A colon-less basic ISO time ("26074T103000",
                # the basic ISO 8601 datetime form on a
                # two-digit-year ordinal date) normalizes the same
                # way — the time part is dropped and only the date
                # part governs — as do no-seconds,
                # fractional-second, timezone-suffixed (already
                # stripped above), space-separated, and AM/PM
                # (already stripped above) forms, in both ordinal
                # spellings; every colon form governed until now
                # while the colon-less form quarantined (verified
                # by probe before the fix) — the guard had no
                # colon-less alternative, so the value never reached
                # the parsers. The year check below rejects a
                # day-of-year that rolls into the next year
                # ("26366" in 2026) the same way it does for the
                # colon forms.
                for fmt in ("%y%j", "%y-%j"):
                    try:
                        candidate_parsed = datetime.strptime(
                            ordinal_date, fmt)
                        if candidate_parsed.year == ordinal_year:
                            parsed = candidate_parsed
                        break
                    except ValueError:
                        continue
                if parsed is None:
                    for fmt in ("%y%j %H:%M:%S.%f",
                                "%y%jT%H:%M:%S.%f",
                                "%y-%j %H:%M:%S.%f",
                                "%y-%jT%H:%M:%S.%f",
                                "%y%j T%H:%M:%S.%f",
                                "%y-%j T%H:%M:%S.%f",
                                "%y%j %H:%M:%S", "%y%j %H:%M",
                                "%y%jT%H:%M:%S", "%y%jT%H:%M",
                                "%y-%j %H:%M:%S", "%y-%j %H:%M",
                                "%y-%jT%H:%M:%S", "%y-%jT%H:%M",
                                "%y%j T%H:%M:%S", "%y%j T%H:%M",
                                "%y-%j T%H:%M:%S", "%y-%j T%H:%M",
                                "%y%jT%H%M%S.%f",
                                "%y%j %H%M%S.%f",
                                "%y%j T%H%M%S.%f",
                                "%y-%jT%H%M%S.%f",
                                "%y-%j %H%M%S.%f",
                                "%y-%j T%H%M%S.%f",
                                "%y%jT%H%M%S", "%y%j %H%M%S",
                                "%y%jT%H%M", "%y%j %H%M",
                                "%y%j T%H%M%S", "%y%j T%H%M",
                                "%y-%jT%H%M%S", "%y-%j %H%M%S",
                                "%y-%jT%H%M", "%y-%j %H%M",
                                "%y-%j T%H%M%S", "%y-%j T%H%M"):
                        try:
                            candidate_parsed = datetime.strptime(
                                ordinal_date, fmt)
                            if candidate_parsed.year == ordinal_year:
                                parsed = candidate_parsed
                            break
                        except ValueError:
                            continue
                if parsed is not None:
                    cleaned["service_date"] = parsed.strftime("%Y-%m-%d")
            elif isinstance(date, str) and date.isdigit() and (
                    len(date) in (9, 10, 12, 13, 15, 16, 18, 19)):
                # Unix epoch timestamps: a bare nine- or
                # ten-digit count of seconds since 1970-01-01 UTC
                # ("1710460800"), a twelve- or thirteen-digit
                # count of milliseconds ("1710460800000"), a
                # fifteen- or sixteen-digit count of microseconds
                # ("1710460800000000"), or an eighteen- or
                # nineteen-digit count of nanoseconds
                # ("1710460800000000000"), the way API and database
                # exports write timestamps — converts to its UTC
                # date (YYYY-MM-DD) and governs instead of
                # quarantining as unparseable_date. Only epochs
                # whose UTC date falls in 2000-01-01..2100-01-01
                # are accepted, so an epoch outside that window
                # ("9999999999999999999" reads as 2286,
                # "0000000000000000000" as 1970) is left untouched
                # so the gates quarantine it normally, as is a
                # bare number of any other length ("1234"), which
                # no branch claims — a five-digit bare number is
                # not one of them: the two-digit-year ordinal
                # branch above claims it as a YYDDD date, so
                # "12345" governs as 2012-12-10 and never reaches
                # this branch. An eleven-digit bare number is
                # ambiguous — seconds past 2100 or milliseconds
                # before 2001 — so it is left untouched too, as is
                # a fourteen-digit bare number, which can only be
                # microseconds before 2000, and a seventeen-digit
                # bare number, which can only be nanoseconds
                # before 2000. A non-midnight epoch
                # still governs as its UTC date part; the time of
                # day needs no conversion.
                seconds = int(date)
                if len(date) in (12, 13):
                    seconds //= 1000
                elif len(date) in (15, 16):
                    seconds //= 1000000
                elif len(date) in (18, 19):
                    seconds //= 1000000000
                if 946684800 <= seconds <= 4102444800:
                    cleaned["service_date"] = datetime.fromtimestamp(
                        seconds, tz=timezone.utc).strftime("%Y-%m-%d")
            elif isinstance(date, str) and re.fullmatch(
                    r"\d+\.\d+", date) and len(
                        date.split(".", 1)[0]) in (
                            9, 10, 12, 13, 15, 16, 18, 19):
                # Fractional-second Unix epoch timestamps: a bare
                # epoch count carrying a fractional part
                # ("1710460800.5", "1710460800.123"), the way
                # high-resolution API and database exports write
                # timestamps as a float — converts to its UTC date
                # (YYYY-MM-DD) and governs instead of
                # quarantining as unparseable_date. The fractional
                # part is below one second, so it is dropped and
                # only the whole count is scaled: nine or ten
                # digits are seconds, twelve or thirteen are
                # milliseconds ("1710460800000.5"), fifteen or
                # sixteen are microseconds, eighteen or nineteen
                # are nanoseconds. The same window as the bare
                # epoch branch applies — only epochs whose UTC
                # date falls in 2000-01-01..2100-01-01 are
                # accepted, so a fractional epoch outside that
                # window ("710460800.5" reads as 1992) is left
                # untouched so the gates quarantine it normally,
                # as is a fractional number whose whole part has
                # an ambiguous length ("17104608000.5", eleven
                # digits — seconds past 2100 or milliseconds
                # before 2001), a fourteen- or seventeen-digit
                # whole part (microseconds or nanoseconds before
                # 2000 only), or a value that is not a plain
                # digits-dot-digits number ("1710460800.",
                # "1710460800.5x", ".5") — the fullmatch keeps
                # those out of this branch. A non-midnight
                # fractional epoch still governs as its UTC date
                # part; the time of day needs no conversion.
                whole = date.split(".", 1)[0]
                seconds = int(whole)
                if len(whole) in (12, 13):
                    seconds //= 1000
                elif len(whole) in (15, 16):
                    seconds //= 1000000
                elif len(whole) in (18, 19):
                    seconds //= 1000000000
                if 946684800 <= seconds <= 4102444800:
                    cleaned["service_date"] = datetime.fromtimestamp(
                        seconds, tz=timezone.utc).strftime("%Y-%m-%d")
            elif isinstance(date, str) and (" " in date or "T" in date
                                         or "t" in date):
                candidate = date
                # Weekday-prefixed ISO form: "Sunday, 2026-03-15"
                # or "Mon, 2026-03-16 10:30:00", the way
                # email-style timestamps write dates — the
                # weekday label is dropped (it is not validated
                # against the date) and the remainder parses as
                # an ISO date or datetime. A bogus weekday label
                # ("Funday, 2026-03-15") is not stripped, so
                # parsing fails and the gates quarantine it
                # normally, as does an impossible weekday-
                # prefixed date ("Monday, 2026-02-30"). This
                # branch is only reached by values no earlier
                # branch claimed, so weekday-prefixed month-name
                # dates still take the month-name branch above.
                weekday_stripped = re.sub(
                    r"^(?:Monday|Tuesday|Wednesday|Thursday|Friday|"
                    r"Saturday|Sunday|Mon|Tues|Tue|Wed|Thurs|Thur|"
                    r"Thu|Fri|Sat|Sun)[,\s]+", "", candidate,
                    flags=re.IGNORECASE)
                if weekday_stripped != candidate:
                    candidate = weekday_stripped
                # Trailing period after the year (or after the
                # time): "2026-03-15 10:30:00." or
                # "2026-03-15 10:30:00Z.", the way a timestamp
                # copied out of a sentence carries its
                # sentence-final period — strptime reads "2026"
                # but not "2026.", so every such form quarantined
                # until now (verified by probe before the fix: 0
                # of 26 valid forms governed). A single trailing
                # period is dropped; a double period
                # ("2026-03-15 10:30:00..") drops to a
                # single-period form that still fails every format
                # and quarantines, and a period followed by
                # anything else ("2026-03-15.10:30:00",
                # "2026-03-15. XYZ") is not trailing and is left
                # untouched. This runs first in this branch —
                # before the space-separated rewrites and the
                # AM/PM and timezone strips — so a period after a
                # marker or a suffix ("2026-03-15 10:30:00 AM.",
                # "2026-03-15 10:30:00 GMT.") leaves the marker
                # and the suffix at the end again and they strip
                # normally, and a space-separated form
                # ("2026 03 15.") rewrites normally; an impossible
                # "2026-02-30 10:00:00." date still fails every
                # format and quarantines normally. A bare ISO date
                # ("2026-03-15.") never reaches this branch — no
                # space, "T", or "t" — so it is handled by the
                # dedicated branch below.
                candidate = re.sub(r"\.$", "", candidate)
                # Space-separated ISO date: "2026 03 15", the
                # way some exports write a year-first date
                # with spaces instead of hyphens — the two
                # spaces between the components are rewritten
                # to hyphens so the remainder parses as an ISO
                # date or datetime below; the rewrite runs
                # before the timezone and AM/PM steps so a
                # space-separated ISO datetime ("2026 03 15
                # 10:30:00", fractional, timezone-suffixed,
                # named-zone, AM/PM, and weekday-prefixed
                # forms included) normalizes to its date part
                # the same way. Only a four-digit year-first
                # form is rewritten, and only when the day is
                # followed by the end of the value, a space, or
                # a "T", so "2026 03 15abc" is left untouched;
                # an impossible space-separated date ("2026
                # 02 30") still fails every format and the
                # gates quarantine it normally. Single-digit
                # month and day ("2026 3 5") rewrite the same
                # way, since strptime accepts them unpadded.
                candidate = re.sub(
                    r"^(\d{4}) (\d{1,2}) (\d{1,2})(?=[\sTt]|$)",
                    r"\1-\2-\3", candidate)
                # Two-digit-year and non-year-first space-separated
                # forms: "03 15 26" or "15 03 26" (two-digit
                # year last), and "03 15 2026" or "15 03 2026"
                # (four-digit year last), the way legacy exports
                # write dates with spaces instead of hyphens —
                # the three components are reordered into ISO
                # form so the remainder parses as an ISO date or
                # datetime below; the rewrite runs before the
                # timezone and AM/PM steps so datetimes
                # ("03 15 26 10:30:00", fractional,
                # timezone-suffixed, named-zone, AM/PM, and
                # weekday-prefixed forms included) normalize
                # to their date part the same way. The US form
                # is tried first, so only an unambiguous
                # day-first date reaches the day-first order; a
                # leading component above 12 therefore reads
                # day-first ("26 03 15" governs as 2015-03-26,
                # "15 03 26" as 2026-03-15) and there is no
                # separate year-first two-digit form — the same
                # convention as the two-digit-year dot and
                # underscore forms. A two-digit year follows
                # Python's strptime %y pivot (00-68 read as
                # 2000-2068, 69-99 as 1969-1999), so "03 15 99"
                # governs as 1999-03-15 and "03 15 68" as
                # 2068-03-15. Only a form whose third component
                # is a two- or four-digit year is rewritten, and
                # only when the year is followed by the end of
                # the value, a space, or a "T", so "03 15 26abc"
                # is left untouched; an impossible date
                # ("02 30 26", "13 15 26" — the day-first read
                # gives month 15) still fails every format and
                # the gates quarantine it normally.
                _space_ymd = re.match(
                    r"^(\d{1,2}) (\d{1,2}) (\d{2}|\d{4})(?=[\sTt]|$)",
                    candidate)
                if _space_ymd is not None:
                    _first, _second, _year_text = _space_ymd.groups()
                    if int(_first) > 12:
                        _month_text, _day_text = _second, _first
                    else:
                        _month_text, _day_text = _first, _second
                    if len(_year_text) == 2:
                        _year_num = int(_year_text)
                        _year = (2000 + _year_num if _year_num <= 68
                                 else 1900 + _year_num)
                    else:
                        _year = int(_year_text)
                    candidate = (
                        f"{_year:04d}-{int(_month_text):02d}-"
                        f"{int(_day_text):02d}"
                        + candidate[_space_ymd.end():])
                # A timezone suffix trailing the AM/PM marker:
                # "2026-03-15 10:30:00 AM Z" or
                # "2026-03-15T09:00:00 PM -04:00", the way
                # exports write a zoned 12-hour timestamp — the
                # suffix is dropped first so the marker below
                # is at the end again and strips normally; a
                # named RFC 2822 zone ("2026-03-15 10:30:00
                # AM GMT", the way email headers write zoned
                # 12-hour timestamps) strips the same way, as
                # does a plain named-zone suffix with no marker
                # ("2026-03-15 10:30:00 GMT") — the step runs
                # before the marker strip either way. Only the
                # RFC 2822 obsolete-zone list plus UTC is
                # accepted — UT, GMT, UTC, EST, EDT, CST, CDT,
                # MST, MDT, PST, PDT — so an unknown zone
                # ("AM XYZ") is left in place and the gates
                # quarantine it normally; a malformed suffix
                # ("AM +99:99") is not a well-formed
                # designator or offset, so it stays and
                # parsing fails and the gates quarantine
                # the value normally. A lowercase "z" reads
                # as "Z" here, so "2026-03-15t10:30:00 am z"
                # strips the same way.
                if candidate.endswith(("Z", "z")):
                    candidate = candidate[:-1].rstrip()
                else:
                    _ampm_suffix = re.search(
                        r"([+-](?:0\d|1[0-4]):?[0-5]\d)$", candidate)
                    if _ampm_suffix is not None:
                        candidate = candidate[
                            :-len(_ampm_suffix.group(1))].rstrip()
                    else:
                        _ampm_named = re.search(
                            r"\s+(?:UT|GMT|UTC|EST|EDT|CST|CDT|"
                            r"MST|MDT|PST|PDT)$", candidate,
                            flags=re.IGNORECASE)
                        if _ampm_named is not None:
                            candidate = candidate[
                                :-len(_ampm_named.group(0))].rstrip()
                # Hour-only AM/PM ISO datetime: "2026-03-15 10 AM"
                # or "2026-03-15T10 AM", the way human-written
                # exports write a ISO datetime with only the
                # hour on a 12-hour clock — the hour is rewritten to
                # a minutes-bearing time ("10:00 AM") so the marker
                # strip below and the %H:%M formats then govern it
                # the same way; only the date part governs, so the
                # hour itself needs no conversion. The separator
                # before the hour must be a space or a T, so a
                # minutes component ("10:30 AM") is never rewritten
                # — the digits there follow a colon, not a space or
                # T — and a timezone suffix before the marker ("10Z
                # AM", "10 +05:30 AM", "10 GMT AM") is kept with
                # the hour, with its spacing preserved, so the
                # timezone strip further down still drops it; the
                # marker-before-suffix order ("10 AM Z") already
                # reaches here stripped by the step above. A
                # malformed marker ("10 XM"), an unknown zone
                # ("10 AM XYZ"), or an impossible hour ("25 AM",
                # rewritten to "25:00 AM" and then failing %H)
                # still quarantines normally, as does an impossible
                # date carrying a valid hour-only time ("2026-02-30
                # 10 AM").
                candidate = re.sub(
                    r"([ T])(\d{1,2})(\s*)(Z|[+-](?:0\d|1[0-4]):?"
                    r"[0-5]\d|UT|GMT|UTC|EST|EDT|CST|CDT|MST|"
                    r"MDT|PST|PDT)?(\s*)(AM|PM)$",
                    r"\1\2:00\3\4\5\6", candidate,
                    flags=re.IGNORECASE)
                # AM/PM ISO datetime: "2026-03-15 10:30:00 AM" or
                # "2026-03-15T09:00:00 PM", the way exports write
                # ISO datetimes on a 12-hour clock — the marker
                # (spaced or attached, either case) is dropped
                # and the remainder parses as an ISO datetime;
                # only the date part governs, so the hour itself
                # needs no conversion. A malformed marker
                # ("10:30:00 XM") is not stripped, so parsing
                # fails and the gates quarantine it normally, as
                # does an impossible AM/PM datetime
                # ("2026-02-30 10:00:00 AM").
                candidate = re.sub(
                    r"\s*(?:AM|PM)$", "", candidate,
                    flags=re.IGNORECASE).rstrip()
                # Strip a timezone suffix before parsing: a trailing
                # "Z", or a well-formed numeric offset (hours 00-14,
                # minutes 00-59, colon optional). A named RFC 2822
                # zone ("2026-03-15 10:30:00 GMT", the way email
                # headers write zoned ISO timestamps) strips the
                # same way — this step is what catches the
                # suffix-before-marker order ("2026-03-15
                # 10:30:00 GMT AM"), where the marker strip above
                # runs first and leaves the zone at the end. A
                # numeric offset in the same order ("2026-03-15
                # 10:30:00 +05:30 AM") strips the same way, and
                # its separating space goes with it — stripping
                # the offset alone leaves a trailing space that
                # strptime rejects, so the space-separated
                # numeric-offset form quarantined until now while
                # the attached form governed (verified by probe
                # before the fix). Only
                # the RFC 2822 obsolete-zone list plus UTC is
                # accepted, so an unknown zone ("2026-03-15
                # 10:30:00 XYZ") is left in place so parsing
                # fails and the gates quarantine the value
                # normally. Anything else is left in place so
                # parsing fails and the gates quarantine the
                # value normally. A lowercase "z" reads as "Z"
                # here, so "2026-03-15t10:30:00z" strips the
                # same way.
                if candidate.endswith(("Z", "z")):
                    candidate = candidate[:-1]
                else:
                    suffix = re.search(
                        r"([+-](?:0\d|1[0-4]):?[0-5]\d)$", candidate)
                    if suffix is not None:
                        candidate = candidate[:-len(
                            suffix.group(1))].rstrip()
                    else:
                        named = re.search(
                            r"\s+(?:UT|GMT|UTC|EST|EDT|CST|CDT|"
                            r"MST|MDT|PST|PDT)$", candidate,
                            flags=re.IGNORECASE)
                        if named is not None:
                            candidate = candidate[
                                :-len(named.group(0))].rstrip()
                parsed = None
                for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",
                            "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M",
                            "%Y-%m-%d %H:%M:%S.%f",
                            "%Y-%m-%dT%H:%M:%S.%f",
                            "%Y-%m-%d T%H%M%S.%f",
                            "%Y-%m-%d T%H%M%S", "%Y-%m-%d T%H%M",
                            "%Y-%m-%d T%H:%M:%S.%f",
                            "%Y-%m-%d T%H:%M:%S", "%Y-%m-%d T%H:%M",
                            "%Y-%m-%d"):
                    try:
                        parsed = datetime.strptime(candidate, fmt)
                        break
                    except ValueError:
                        continue
                if parsed is not None:
                    cleaned["service_date"] = parsed.strftime("%Y-%m-%d")
                # else: not a real datetime: gates quarantine it
            elif isinstance(date, str) and re.fullmatch(
                    r"\d{4}-\d{1,2}-\d{1,2}\.", date):
                # Trailing period after the year on a bare ISO date:
                # "2026-03-15.", the way a date copied out of a
                # sentence carries its sentence-final period — the
                # quality gates read "%Y-%m-%d" but not
                # "%Y-%m-%d.", so every such form quarantined until
                # now (verified by probe before the fix: 0 of 26
                # valid forms governed). A single trailing period
                # is dropped and the remainder parses as an ISO
                # date; a double period ("2026-03-15..") does not
                # match the fullmatch and is left untouched so the
                # gates quarantine it normally, as is an impossible
                # date ("2026-02-30."). Datetime forms never reach
                # this branch — a space or "T" sends them to the
                # branch above, whose own trailing-period strip
                # covers them.
                try:
                    cleaned["service_date"] = datetime.strptime(
                        date[:-1], "%Y-%m-%d").strftime("%Y-%m-%d")
                except ValueError:
                    pass
            elif isinstance(date, str) and re.fullmatch(
                    r"\d{4}-\d{1,2}-\d{1,2}", date):
                # Bare ISO date with a single-digit month or day:
                # "2026-3-15" or "2026-03-5", the way exports
                # write an ISO date without zero-padding — the
                # gates read "%Y-%m-%d" leniently, so every such
                # form governed until now but with the unpadded
                # string as its service_date ("2026-3-15"), not
                # the canonical "2026-03-15" every other branch
                # produces (verified by probe before the fix).
                # It is parsed and re-formatted here so the
                # governed value is canonical; a padded bare ISO
                # date ("2026-03-15") parses to itself, so it
                # still governs unchanged. Datetime forms never
                # reach this branch — a space or "T" sends them
                # to the branch above, whose strptime formats
                # already read single-digit components — and an
                # impossible single-digit date ("2026-2-30")
                # fails the parse and is left untouched so the
                # gates quarantine it normally.
                try:
                    cleaned["service_date"] = datetime.strptime(
                        date, "%Y-%m-%d").strftime("%Y-%m-%d")
                except ValueError:
                    pass
            # strftime("%Y") does not zero-pad years below 1000,
            # so a normalized date in year 112 comes out as
            # "112-03-15" and the gates — which need exactly four
            # year digits — quarantine it. Pad a short year back
            # to four digits here, once, for every branch, so
            # "01120315" governs as 0112-03-15. Only a value
            # shaped like a short-year ISO date is touched; the
            # gates still validate the calendar date afterwards,
            # so an impossible date still quarantines.
            date = cleaned.get("service_date") or ""
            parts = date.split("-")
            if (len(parts) == 3 and parts[0].isdigit()
                    and len(parts[0]) < 4
                    and len(parts[1]) == 2 and parts[1].isdigit()
                    and len(parts[2]) == 2 and parts[2].isdigit()):
                cleaned["service_date"] = (parts[0].zfill(4) + "-"
                                           + parts[1] + "-" + parts[2])
            if tabbed_date is not None:
                # The tab-as-space reading only stands if it
                # normalized to a real ISO calendar date;
                # otherwise restore the original tabbed value
                # untouched so the gates quarantine it as it
                # arrived.
                normalized = cleaned.get("service_date") or ""
                try:
                    datetime.strptime(normalized, "%Y-%m-%d")
                    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",
                                        normalized):
                        raise ValueError(normalized)
                except ValueError:
                    cleaned["service_date"] = tabbed_date
            if cleaned and any(value not in (None, "")
                               for value in cleaned.values()):
                rows.append(cleaned)
        return rows


def write_governed_csv(path, governed):
    """Write governed records as a de-identified CSV.

    Columns are exactly GOVERNED_COLUMNS; any other key in a record
    (including a raw identifier) is dropped, never written out.
    Records from a year-only run (service_year, no service_date)
    write GOVERNED_YEAR_ONLY_COLUMNS instead, so no full date can
    reach the file. A list mixing the two shapes raises ValueError
    rather than guessing. An empty governed list still writes the
    (full-mode) header row. Safe Harbor extra columns
    (GOVERNED_SAFE_HARBOR_EXTRA_COLUMNS, already generalized) are
    appended when any record carries them; every other key is
    still dropped.
    """
    governed = list(governed)
    year_only = ["service_year" in r and "service_date" not in r
                 for r in governed]
    if any(year_only) and not all(year_only):
        raise ValueError(
            "governed records mix service_date and service_year; "
            "refusing to write an ambiguous governed CSV")
    columns = list(GOVERNED_YEAR_ONLY_COLUMNS
                   if governed and all(year_only) else GOVERNED_COLUMNS)
    columns += [col for col in GOVERNED_SAFE_HARBOR_EXTRA_COLUMNS
                if any(col in r for r in governed)]
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(columns))
        writer.writeheader()
        for record in governed:
            row = {col: record.get(col, "") for col in columns}
            # Defense in depth: a hand-built governed record that
            # bypassed the pipeline gates still cannot export an
            # identifier hiding in diagnosis_code.
            row["diagnosis_code"] = (
                safe_diagnosis_code(row.get("diagnosis_code", "")) or "")
            writer.writerow(row)


def _quarantine_safe_harbor_extras(record):
    """Generalized optional fields for a safe_harbor quarantine row.

    Per-field, fail-closed to blank: a quarantined record often
    failed precisely because a field is malformed, so an optional
    field that cannot be generalized (bad ZIP/age/date, or a state
    value that is identifier-shaped) exports as "" — never as the
    raw value — while its well-formed neighbours still export
    generalized (ZIP-3 incl. restricted prefixes, "90+", year-only
    admission/discharge/birth years). Already-generalized values
    (ZIP-3, "90+", a four-digit *_year) pass through, so the export
    is idempotent. Conflicting birth years (dob vs date_of_birth)
    export blank rather than guessing.
    """
    extras = {}
    if not isinstance(record, dict):
        return extras

    def _blank(value):
        # Whitespace-only is blank, as in safe_harbor_record: the
        # CSV reader trims values to "", so a padded direct-API
        # record must not export a verbatim padded state or a
        # blank-but-present column its CSV twin would not have.
        return value is None or (
            isinstance(value, str) and not value.strip())

    state = record.get("state", "")
    if not _blank(state):
        if isinstance(state, str):
            state = state.strip()
        extras["state"] = ("" if find_identifier_values(
            {"state": str(state)}) else state)
    for field in ("zip_code", "postal_code", "zip"):
        value = record.get(field, "")
        if _blank(value):
            continue
        text = str(value).strip()
        if re.fullmatch(r"\d{3}", text):
            extras[field] = text
        else:
            try:
                extras[field] = generalize_zip(text)
            except ValueError:
                extras[field] = ""
    age = record.get("age", "")
    if not _blank(age):
        if str(age).strip() == "90+":
            extras["age"] = "90+"
        else:
            try:
                extras["age"] = generalize_age(age)
            except ValueError:
                extras["age"] = ""
    for raw_field, year_field in (("admission_date", "admission_year"),
                                  ("discharge_date", "discharge_year")):
        value = record.get(raw_field, "")
        if _blank(value):
            value = record.get(year_field, "")
            if _blank(value):
                continue
            text = str(value).strip()
            extras[year_field] = int(text) if re.fullmatch(
                r"\d{4}", text) else ""
        else:
            try:
                extras[year_field] = date_to_year(value)
            except ValueError:
                extras[year_field] = ""
    birth_years = set()
    birth_seen = False
    for raw_field in ("dob", "date_of_birth"):
        value = record.get(raw_field, "")
        if _blank(value):
            continue
        birth_seen = True
        try:
            birth_years.add(date_to_year(value))
        except ValueError:
            pass
    if not birth_seen and not _blank(record.get("birth_year")):
        birth_seen = True
        text = str(record["birth_year"]).strip()
        if re.fullmatch(r"\d{4}", text):
            birth_years.add(int(text))
    if birth_seen:
        extras["birth_year"] = (birth_years.pop()
                                if len(birth_years) == 1 else "")
    return extras


def write_quarantine_csv(path, quarantined, date_mode="full",
                         export_mode="standard"):
    """Write quarantined (record, reason) pairs, de-identified.

    Columns are exactly QUARANTINE_COLUMNS. Each raw record is
    reduced to its member hash (or "" when the record has no
    member ID, e.g. a missing-field failure) plus its non-identifier
    fields and the quarantine reason — patient names and raw member
    IDs are never written out, so a quarantine report is safe to
    share with a reviewer. An empty list still writes the header.

    date_mode="year_only" writes QUARANTINE_YEAR_ONLY_COLUMNS
    instead: service_year replaces the full service_date, for
    sharing the report outside the pipeline boundary. Only a
    calendar-valid ISO date contributes its year; a missing or
    unparseable date (often the very reason the record quarantined)
    writes "" — the raw value is never passed through, since it
    could still carry a full date in some other format. Any other
    date_mode raises ValueError before anything is written.

    export_mode="safe_harbor" gives the export the same shape as a
    governed safe_harbor record: service_year always (it overrides
    date_mode — the more restrictive shape wins), plus the optional
    state / ZIP / age / admission / discharge / birth fields when
    present, generalized per-field (ZIP-3, "90+", year-only dates;
    see _quarantine_safe_harbor_extras). A field that cannot be
    generalized exports blank, never raw, and every other key on
    the raw record (names, city, contact details, ...) is dropped.
    Any other export_mode raises ValueError before writing.
    """
    if date_mode not in ("full", "year_only"):
        raise ValueError(
            "date_mode must be 'full' or 'year_only'")
    if export_mode not in ("standard", "safe_harbor"):
        raise ValueError(
            "export_mode must be 'standard' or 'safe_harbor'")
    quarantined = list(quarantined)
    safe_harbor = export_mode == "safe_harbor"
    year_only = safe_harbor or date_mode == "year_only"
    extras = [_quarantine_safe_harbor_extras(record)
              if safe_harbor else {}
              for record, _reason in quarantined]
    columns = list(QUARANTINE_YEAR_ONLY_COLUMNS
                   if year_only else QUARANTINE_COLUMNS)
    if safe_harbor:
        extra_columns = [col for col in
                         QUARANTINE_SAFE_HARBOR_EXTRA_COLUMNS
                         if any(col in e for e in extras)]
        columns = columns[:-1] + extra_columns + columns[-1:]
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(columns))
        writer.writeheader()
        for (record, reason), extra in zip(quarantined, extras):
            if not isinstance(record, dict):
                record = {}
            member_id = record.get("member_id", "")
            try:
                member_hash = (hash_member_id(member_id)
                               if member_id else "")
            except ValueError:
                member_hash = ""
            row = {
                "member_hash": member_hash,
                "claim_amount": record.get("claim_amount", ""),
                # Blank, never raw, when the code is unusable or
                # identifier-shaped: the quarantine report is
                # claimed share-safe in every export mode.
                "diagnosis_code": (
                    safe_diagnosis_code(
                        record.get("diagnosis_code", "")) or ""),
                "reason": reason,
            }
            row.update(extra)
            if year_only:
                try:
                    row["service_year"] = date_to_year(
                        record.get("service_date", ""))
                except ValueError:
                    row["service_year"] = ""
            else:
                row["service_date"] = record.get("service_date", "")
            writer.writerow({col: row.get(col, "") for col in columns})

def write_audit_csv(path, audit_log):
    """Export an AuditLog's trail to CSV for reviewers.

    Columns are exactly AUDIT_COLUMNS. Each row is one trail entry
    (timestamp, action, member hash or "redacted", reason). The
    trail stores only hashes and "redacted" markers, so the export
    contains no raw identifiers. An empty or missing trail still
    writes the header row.
    """
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(AUDIT_COLUMNS))
        writer.writeheader()
        for entry in audit_log.entries():
            writer.writerow({col: entry.get(col, "") or ""
                             for col in AUDIT_COLUMNS})


def write_summary_json(path, summary):
    """Write a run summary dict to JSON.

    summary is expected to be the plain dict from summarize_run:
    counts, quarantine rate, and per-reason tallies — no record
    data, so the file is safe to file or share. Keys are sorted
    for stable, diff-friendly output.
    """
    with open(path, "w") as f:
        json.dump(summary, f, indent=2, sort_keys=True)
        f.write("\n")
