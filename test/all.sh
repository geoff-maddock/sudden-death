#!/bin/bash
# Quick suite: build both pages once, then the checks, several at a time.
#   ./test/all.sh                       every check
#   ./test/all.sh realm_smoke realm_music  just those
#   JOBS=1 ./test/all.sh                one at a time (JOBS defaults to half the cores, at least 2)
# Each check's output goes to /tmp/sd-<check>.log; the summary prints in list order once they're all done, with each
# check's last lines, any failures, and the slowest checks. Checks start slowest first (from the last run's times,
# kept in build/test-times.txt), so the long ones aren't left until the end. The checks don't rebuild (SD_BUILT=1,
# test/paths.py). Works on macOS and Linux. Uses the project venv if present. Each check has 240 seconds (a few
# slow ones more, below): through GNU timeout on Linux, gtimeout from `brew install coreutils` on macOS, or perl's
# alarm otherwise, so a stuck check fails rather than holding up the suite. Ctrl-C stops the checks that are running too.
cd "$(dirname "$0")/.."
PY=python3; [ -x .venv/bin/python ] && PY=.venv/bin/python
if command -v timeout >/dev/null 2>&1; then TO=timeout
elif command -v gtimeout >/dev/null 2>&1; then TO=gtimeout
else TO=perl; fi
CHECKS="smoke seeded daily daily_board tipcheck tooltip fuzz handfit sprites hooks traits sports boxing_ko rival stats why tips free chest fitcheck pausesave difficulty_ui practice pops season_goals potg replay_rec replay profiles trouble forfeit realm_audit realm_tiles realm_smoke realm_match realm_save realm_party realm_road realm_town realm_dungeon realm_cups realm_bot realm_polish realm_feel realm_ground realm_ways realm_camp realm_stats realm_bonds realm_league realm_diamond_source realm_journal realm_diamond realm_diamond_ratings realm_diamond_nine realm_diamond_game realm_diamond_cup realm_diamond_feel realm_diamond_kit realm_diamond_powers realm_diamond_ground realm_click realm_grounds realm_gmatch realm_cities realm_spots realm_fixtures realm_home realm_gfeel realm_notices realm_legs realm_captain realm_weather realm_name realm_tour realm_sinks realm_defend realm_legends realm_gate realm_settings realm_map soccer realm_soccer realm_retire indeck realm_eggs realm_prospects realm_engines realm_gridiron realm_gridiron_game realm_gridiron_play realm_gridiron_seven realm_gridiron_playbook realm_gridiron_world realm_gridiron_powers realm_gridiron_cup realm_gridiron_fixes realm_gridiron_feel realm_gridiron_view realm_gridiron_bench realm_gridiron_stance realm_gridiron_crowd realm_gridiron_ash realm_music realm_ring realm_ring_hands realm_ring_card realm_ring_powers realm_ring_game realm_ring_cup realm_ring_feel realm_ring_tab realm_ring_tape realm_court realm_court_hands realm_court_five realm_court_calls realm_court_world realm_court_powers realm_court_kit realm_court_stars realm_court_cup realm_court_feel realm_court_cam realm_sportbar realm_sportpage realm_rink realm_rink_hands realm_rink_special realm_rink_six realm_rink_calls realm_rink_world realm_rink_powers realm_rink_kit realm_rink_stars realm_rink_kettle realm_rink_feel realm_figures realm_bracket realm_fans realm_fans_gate realm_fans_lift realm_fans_stand realm_fans_fame realm_stars realm_phoenix realm_kraken realm_behemoth realm_djinn realm_hydra realm_frostwyrm realm_adventure realm_adventure_charter realm_adventure_crew realm_adventure_fixed realm_daily realm_gear realm_ring_kit realm_grid_kit realm_ring_spirit realm_ring_curses realm_grid_powers2 realm_star_powers2 realm_places realm_links realm_links_nine realm_links_hands realm_links_four realm_links_call realm_links_world realm_links_powers realm_links_enchant realm_links_kit realm_links_stars realm_links_cup realm_links_feel realm_links_look realm_lanes realm_lanes_game realm_lanes_hands realm_lanes_five realm_lanes_call realm_lanes_world realm_lanes_powers realm_lanes_kit realm_lanes_stars realm_lanes_cup realm_lanes_feel realm_shed realm_shed_game realm_shed_hands realm_shed_four realm_shed_call realm_shed_world realm_shed_powers realm_shed_kit realm_shed_stars realm_shed_cup realm_shed_feel realm_shed_tilda realm_shed_deep realm_lists realm_lists_sim realm_lists_plans realm_lists_plans_arch realm_lists_policy realm_lists_word realm_lists_hands realm_lists_four realm_lists_mounts realm_lists_mounts_destrier realm_lists_mounts_courser realm_lists_call realm_lists_game realm_lists_world realm_lists_powers realm_lists_kit realm_lists_ground realm_lists_cup realm_lists_stars realm_lists_feel realm_pets_rules realm_pets_battle realm_pets_own realm_pets_eggs realm_pets_shops realm_pets_bond realm_pets_ctx realm_pets_rivals realm_pets_feel realm_older_bugs realm_umbral_core realm_umbral_event realm_umbral_world realm_umbral_monsters realm_umbral_grounds realm_umbral_baseball realm_umbral_boxing realm_umbral_basketball realm_umbral_golf realm_umbral_hockey realm_umbral_curling realm_umbral_bowling realm_umbral_finale realm_umbral_rewards realm_umbral_feel realm_umbral_football realm_umbral_conds realm_umbral_dread realm_umbral_market realm_umbral_fixes realm_umbral_land realm_umbral_gauntlet realm_umbral_forms realm_umbral_feats realm_umbral_legends realm_umbral_redeemed realm_quickstart realm_ring_anvil realm_powers_parity realm_umbral_jousting realm_umbral_soccer realm_pitch_feel realm_ground_music realm_reload_links realm_reload_lanes realm_reload_shed realm_pitch realm_pitch_live realm_pitch_hands realm_pitch_eleven realm_pitch_tactics realm_pitch_world realm_pitch_powers realm_pitch_kit realm_pitch_ground realm_pitch_stars realm_pitch_cup realm_talk_reach realm_rewards events realm_engine_ends text_points realm_text_points realm_keeper_sweep realm_replay share_meta"
[ $# -gt 0 ] && CHECKS="$*"
CORES=$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 4)
JOBS=${JOBS:-$(( CORES / 2 > 2 ? CORES / 2 : 2 ))}
case "$JOBS" in ''|*[!0-9]*) echo "JOBS must be a whole number, at least 1 (got '$JOBS')" >&2; exit 2 ;; esac
[ "$JOBS" -ge 1 ] || { echo "JOBS must be at least 1 (0 would start every check at once)" >&2; exit 2; }
T0=$(date +%s)
./build.sh || exit 1
./build.sh src/realm/manifest.txt || exit 1
export SD_BUILT=1 PY TO
mkdir -p build/test-status; rm -f build/test-status/*
TIMES=build/test-times.txt; touch "$TIMES"

# one check: its log, then "<exit code> <seconds>" in build/test-status/<check>
run_one() {
  local t="$1" s=$(date +%s) code lim=240 nc=0
  # (passes alone in under 90s, but with four other heavy checks beside it has run past 240)
  [ "$t" = realm_gridiron_bench ] && lim=420
  # (nine champions through every engine, about 80 Simulated games: under 30s alone, past 240 beside other heavy checks)
  [ "$t" = realm_umbral_redeemed ] && lim=420
  # (whole curling games in Play: about 30s alone, 182s on CI beside other heavy checks, and past 240 on a slow shard)
  [ "$t" = realm_shed_game ] && lim=420
  # (superstars through the basketball engine: 164s on average on CI, and past 240 on a five-shard run (PR #132))
  [ "$t" = realm_court_stars ] && lim=420
  if [ "$TO" = perl ]; then perl -e 'alarm shift @ARGV; exec @ARGV' $lim nice -n $nc "$PY" "test/$t.py" > "/tmp/sd-$t.log" 2>&1
  else "$TO" --foreground -k 10 $lim nice -n $nc "$PY" "test/$t.py" > "/tmp/sd-$t.log" 2>&1; fi; code=$?
  echo "$code $(( $(date +%s) - s ))" > "build/test-status/$t"
}
export -f run_one
# slowest first: by the last run's seconds (a check with no time yet goes first)
order=$(for t in $CHECKS; do echo "$(awk -v t="$t" '$1 == t { s = $2 } END { print (s == "" ? 99999 : s) }' "$TIMES") $t"; done | sort -rn | awk '{ print $2 }')
echo "$(echo $CHECKS | wc -w | tr -d ' ') checks, $JOBS at a time"
# Ctrl-C (or a kill) takes the running checks down with the suite, rather than leaving them to finish on their own
# (xargs runs in the background and the suite waits on it: bash runs a trap only between commands, and waiting is one)
# (only the suite's own processes: xargs and everything under it; it may share a process group with whatever started it)
kill_tree() { local c; for c in $(pgrep -P "$1"); do kill_tree "$c"; done; kill -TERM "$1" 2>/dev/null; }
printf '%s\n' $order | xargs -P "$JOBS" -I{} bash -c 'run_one "$1"' _ {} &
XARGS=$!
trap 'trap - INT TERM; kill_tree $XARGS; echo; echo "stopped"; exit 130' INT TERM
wait $XARGS
trap - INT TERM

fail=0; slow=""
for t in $CHECKS; do
  # a check with no status didn't run (or was stopped): a failure, and no time kept for it
  if [ -f "build/test-status/$t" ]; then read -r code secs < "build/test-status/$t"; slow="$slow$secs $t"$'\n'; else code="didn't run"; secs='-'; fi
  echo "== $t (${secs}s)"
  [ "$code" = 0 ] || { echo "   FAILED (exit $code), see /tmp/sd-$t.log"; fail=1
    # (what failed, not only the last lines: CI keeps no logs)
    [ -f "/tmp/sd-$t.log" ] && grep -E '^FAIL|Error|Traceback' "/tmp/sd-$t.log" | head -8 | cut -c1-400 | sed 's/^/   > /'; }
  [ -f "/tmp/sd-$t.log" ] && tail -3 "/tmp/sd-$t.log"
done
# keep the times for next time's order: the checks that ran this time get their new time, and every other keeps its old one
ran=$(printf '%s' "$slow" | awk 'NF == 2 { print $2 }' | tr '\n' ' ')
{ printf '%s' "$slow" | awk 'NF == 2 { print $2, $1 }'; awk -v seen="$ran" 'BEGIN { split(seen, a, " "); for (i in a) s[a[i]] = 1 } !($1 in s)' "$TIMES"; } > "$TIMES.new" && mv "$TIMES.new" "$TIMES"
echo "slowest: $(printf '%s' "$slow" | sort -rn | head -5 | awk '{ printf "%s %ss  ", $2, $1 }')"
echo "total $(( $(date +%s) - T0 ))s, $JOBS at a time"
[ $fail = 0 ] && echo "all passed" || echo "SOME FAILED"
exit $fail
