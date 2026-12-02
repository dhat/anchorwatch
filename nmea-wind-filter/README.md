# nmea-wind-filter v2

Sits between the raw Airmar stream (port 23000) and everything that uses wind,
and serves a cleaned stream on port 23001. Raw port 23000 and the raw logs in
~/airmar-data are untouched, so "filtered vs raw" is just a choice of port.
Every connected client gets every sentence (a fan-out, like remserial).

## Install / upgrade on vega
    sudo install -m 755 nmea_wind_filter.py /usr/local/bin/
    sudo install -m 644 nmea-wind-filter.service /etc/systemd/system/    # first install only
    sudo systemctl daemon-reload
    sudo systemctl enable --now nmea-wind-filter     # upgrade: sudo systemctl restart nmea-wind-filter
    journalctl -u nmea-wind-filter -f

## What changed in v3 (after the Dec 2 false gusts)
- anchorwatch's own main loop (nmea_gps_source.py) was still reading the raw
  23000 port, not this filter's 23001 -- it was never actually in the loop
  for the live alarm, only for the separate nmea_parser.py/SignalK side.
  Fixed in anchorwatch itself (nmea_gps_source.py's default port).
- Closed a gap in the jump filter itself: the per-sentence-type cadence
  scaling (up to 4x --jump after a timing gap) could let a single glitchy
  reading be accepted as truth outright, with no rejection even logged --
  completely bypassing --hard-jump, which used to only apply after a
  reading had already been rejected. A post-storm dropout did exactly this
  on Dec 2, reading as a 70+ kn gust while true wind stayed near dead air.
  --hard-jump is now an absolute ceiling on the scaled acceptance window
  too, not just on whether a rejected reading gets ramped or held. Confirmed
  against the real `journalctl -u nmea-wind-filter` log from that day: the
  output visibly jumped tens of kn between log lines with no rejection
  logged in between, which could only happen via this exact bypass.
- A drop in reading is no longer filtered at all -- the Dec 2 log (and every
  prior tuning run) only ever showed fake spikes going UP, never fake lulls,
  and a real drop can legitimately happen fast with no safety downside to
  letting it through immediately (a low reading can't trigger a false
  high-wind alarm). Removed `--hold-down` along with it -- nothing holds a
  drop anymore, so there's nothing for it to time out.

## What changed in v2 (after the Nov 16 alarms)
- $WIMDA is now filtered. The Airmar repeats wind speed in that sentence and it
  was passing through unfiltered (66 kn at 20:15 on Nov 16). Only the wind fields
  are replaced; pressure and temperature in it stay live.
- $WIVWT is covered too, if a sensor sends it.
- Each sentence type's own rhythm is learned (MDA arrives every 2 s, the others
  every 1 s), so the 12 kn limit means the same thing for all of them.
- Ramp mode (default). Instead of repeating the old value, the output moves 3 kn
  per sentence toward the new reading, so a real change is followed within
  seconds and a short spike does little harm. A jump bigger than 15 kn is held
  (not ramped): real wind did not do that in the data so far.
- Quieter log: at most one "rejecting wind" line per 10 s, with a count.

## Options
    --mode ramp|hold|drop   --jump 12   --ramp-step 3   --hard-jump 15
    --hold-max 120   --bind 127.0.0.1   --port 23001   --src-port 23000
`--mode hold` gives the v1 behaviour. Use --bind 0.0.0.0 if another machine
reads the filtered port (and allow it in iptables). All of the above only
ever apply to a RISE in reading -- a drop always passes through immediately,
unconditionally, with nothing to configure for it.

## Tested on
Raw Airmar logs of the 13 Nov storm and the evening of 16 Nov (200,000+
sentences): nothing outside the artifact periods is altered; all repaired
sentences have valid checksums; non-wind sentences are byte-for-byte unchanged.
Tuned on three artifact events, so watch the log and adjust.
Not yet tested underway.
