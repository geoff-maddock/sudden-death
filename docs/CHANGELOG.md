# Changelog

Milestones from development, newest first. The game was built in claude.ai and published as an artifact after each step; this is the record of what landed when.

## Rival club (issue #127)
- **A rival club for the run (phase 1).** Every run is given a rival club, one of the eight other than your own, drawn from the run's seed by a hash that takes nothing from the run's streams (a daily gives everyone the same rival). Each act's rival room fields that club: the act's elite in its colours and under its name ("Ironmaw Gorlak the Fastballer"), its captain's line in the fight log, and its motto said once the banner is down. The map legend, the rival room's label and tip, and the run bar's Act tooltip name the club (review 1: a stat of its own wrapped the bar from the first room). A run saved before it is given one when resumed (a game in progress keeps the look it was saved with). The Realm gives none and reads none. The fight itself is unchanged: seeded rival fights in every act and 200 seeded bot runs come out the same before and after, and the bot wins 15% and 20.5% of 200-run batches before, 21% and 20% after (`test/rival.py`).
- **They remember the last game (phase 2).** After each rivalry game the club keeps what happened on the scoreboard: the sport, the score, who won the game, your player of the game and the card that hurt them most (a boxing knockout and its round too). Before the next one the banner says "Rematch", with the series and the last result, and the captain says it in the club's voice ("Last time you beat us 5–1 on the diamond. Horn had a big game, and Gore hurt us most. Not again." or "We won the game last time, 2–0 on the pitch. Your scoreboard still says so."). The rivalry banner now goes last, so a sport perk's banner no longer covers it (the perk is named in it: "Rivalry game: Gallowmere Banshees · Clutch"); a long line wraps in its speech bubble. Three rivalry games make a series, counted on the scoreboard (a draw, or a fight won and the game lost, is theirs): the reward panel says "Series 1–0 against Gallowmere", then "Series won 2–1" or "Series lost 1–2", and the season log shows it, and each rivalry game with the count after it. How to play says so. The fight itself is unchanged (the same seeded fights and bot runs).
- **Review 1.** A fight's enemies and anything it summons wear the colours it started with (`B.foeTeam`), so an old save resumed in the middle of a rival game no longer brings on summons in the new rival club's colours; How to play's words hold for Free Agents (the rival is any of the eight but your own).
- **The series prize and the adjustment (phase 3).** The third rivalry game settles the series, once: sweep it and you win the Series Pennant, a trophy of its own (every game opens with you a score ahead, in sports that keep score; never offered anywhere else); win it 2–1 for 60 gold; 1–2 or 0–3 pays nothing. The reward panel says what it paid. And they adjust: when a rematch's lineup draws a sport perk (at the usual odds), it is the one that answers how you won last time (a stopper after a knockout or a big win, an ace after a shutout, a head start after a close one, a stopper where the next game keeps no score), and the captain says why. **Balance** (bot): 200 paired seeded runs win 53 with both off (the same runs as phase 2), 52 with the prize, 54 with the adjustment, 53 with both; `lab.py 200` twice a side: off 17.5% and 15%, prize 21.5% and 17%, adjustment 18% and 20%, both 18.5% and 15.5%, all within noise. About one bot run in 22 finishes a series (sweeps 3 and 2–1s 4 in 200). Skipping the rival room (`test/policy.py`'s new `norival` route) makes no measurable difference: 300 paired runs win 72 balanced and 66 never taking it (71 and 66 before), and `policy.py 200` has 0.18 and 0.17. The pennant measured on its own (the phase 3 review, paired seeded runs): held from act 3, as it is won, 60 → 62 and 48 → 46 wins of 300 (no difference); held all run, 60 → 90 (about +10 points). It is strong in each fight, but won after the third rivalry game it has only act 3's last few fights and the boss to act in. The difficulty table is unchanged.
- **Review 2.** A rival bowling game struck too late (a rival room is one pin, so its kill is always a strike, but only one by frame 4 wins) is remembered with its frame, and the captain says the strike came too late instead of that there was none. A past season in Records keeps its rivalry games' club, so the season view shows the series and the "Rivalry, series" rows. A hole in one is "1 stroke". A rematch's banner counts the series from the club's memory should the season's games hold no rivalry game.
- **Review 3.** The adjustment answers only with a perk that works in the next game's sport: Stopper raises the bars that curling (scored from Block) and bowling (from pins) never read, so a curling rematch gets Hot start or Ace by the same reading of the last game, and a bowling rematch, where no perk does anything, keeps the perk it drew and the captain says nothing about it. The Series Pennant is said at the start of each game it lifts ("Series Pennant: you start 1 up", the last opening banner, naming a sport perk when the lineup has one); How to play adds that with it a game where nobody else scores is a 1–0 win.

## Boxing's knockout (issue #133)
- **A knockout counts.** The final whistle used to score the last round in the middle of the knockout card, before its points were added, so a first-turn knockout finished 0–0 and lost the boxing game. Now a card that drops the last of them adds its points to the round, takes that round whatever the margin, and wins the game outright, even when you are behind on rounds. A fight that ends any other way (the last of them runs, poison on their turn, a trophy, your pet) goes to the judges' cards as before. The Knockout highlight needs a real knockout too.
- **The words:** the knockout card is the play of the game ("a knockout", with its own Knockout banner in the replay), the season log says KO, and the reward panel says "Knockout in round N", "Won on the cards", or, after a points loss, "game lost on the cards". How to play's boxing rule says so (`test/boxing_ko.py`).
- **Balance** (bot, 3 × 200 runs a side): boxing's sports-win rate went from 82% to 97% of won fights; every other sport, the run win rate (18.8% and 19.7%) and the overall sports-win rate (54.6% and 54.8%) are unchanged within noise, and fans from sports wins went from 246 to 252 a run. Seeded fights in every other sport are identical.

## Instant replay (issue #126)
- **Every sport has a play of the game.** Field goals and curling stones (scored at the end of your turn) can be the play of the game now, credited to the card that got the ball in range or gave the most Block (a stone with no Block card that turn is "a stone in the house, swept in", credited to no card). A boxing round you win counts ("a close round won", "a round won clearly", or "a round won, and they're rocked", credited to its best punch), and so does a golf hole at or under par (a birdie, or an eagle for two or more under par, as the Eagle highlight counts it). A card that scores and hits hard keeps its score's name ("a goal", not "a 21-damage hit").
- **The play of the game keeps more:** the card's id and upgrade, the player, the target and the turn, as well as the name. A check (`test/potg.py`) plays each sport's best moment and asserts it becomes the play of the game.
- **The play of the game is recorded:** the field just before its card (the enemies, the player, the score and the sport's field state) and the events the card made, kept with the fight's save and on the reward panel, so a reload keeps it. It is capped in size, and the bots record nothing (`test/replay_rec.py`).
- **Instant replay:** after a won fight, the play of the game plays again on the field before the reward panel: the field as it stood, the card over your player, then the card with the fight's own animations, and a caption naming it. A field goal, a stone, a boxing round or a golf hole is shown after its card. A click, Space or Esc skips it (tap on a phone); it lasts about 4 seconds, and a reload during it plays it again (`test/replay.py`). The caption sits under the field, so it hides no player or HP bar.
- **The pause menu works during a replay:** P or the Pause button pauses it (it stands still), and Esc, Resume or a coach's note's buttons do their own job rather than skipping it.
- **Golf's play of the game agrees with the Eagle highlight:** both use the game's own count (free strokes included), two or more under par reads "an eagle", and the season log shows a count below 0 as 0 strokes. What a hole pays is unchanged.
- **A setting for it:** Settings has "Replay the play of the game", on by default; off, a win goes straight to the reward panel. How to play explains the replay with the play of the game.
- **The Realm's card matches replay too**, the same way; a loss (a blackout) never does, and a reload during the replay plays it again from Continue (`test/realm_replay.py`).

## Leftovers (issue #131)
- **The Star offers three different rare cards** (or each card once, if the pool has fewer).
- **A keeper's own offer stays in reach during a story step on the same word.** While the Fixed Game's baseball game is on, the Ballpark keeper's DIAMOND opens the story's card with their usual answer and a Diamond Cup button beneath it; Ma Gristle's BOUT does the same with her single bout during the Lost Charter. The answer is the one they would give without the story.
- **Story ball games say three innings,** as a Realm ball game is (the Fixed Game and Bosun Gale said nine).
- **The realm daily counts the same in the card game and on an engine:** in the region where you play it, for the day's club (the card game's daily now meets "beat <club>" contracts), and never as a game at a ground (an engine daily in a ground's town no longer meets that ground's contract).
- **CI on five shards,** split by fresh times from recent runs, about 9 minutes each.
- **The free-agent check is steady:** a won bot run now ends on the last act with the score the game records, as a won game does; it used to end past the last act, and the fight screen it left behind threw on its next frame (about one run in three).

## Quests and story (the Realm, issue #129)
- **Quests nobody could start can be started:** Old Wenna's BERRIES, Ysolde Wrack's KELP, Tull Brandt's PEPPERS, Ash Peregrine's SURVEY and Sister Ilka's MINT are said aloud now; Herald Pim mentions his LETTER; Grit Halloway names the Deep SEAM (and Ember Annie sends you to him), so the Glass Heart, Annie's cellar, the Cindermane egg and the Seam Wyrm are reachable again.
- **The Fixed Game:** a dockhand points you to Orla Vantage about the LEAGUE; Marco names the three places to look (a MARKED ball, the docks, Referee Dunmore's CALLS), Dunmore says to tell Foss about the FIXING, and Foss's verdict sends you to Herald Pim for the FINAL, all said aloud rather than only in the journal. The Marigold's captain says PIP aloud too.
- **Easier to find:** Halvard's BELL, Ingrith's MAP, Hermit Oak's ELDER and the innkeepers' RUMOURS are links now.
- **A check** (`test/realm_talk_reach.py`) that every quest, sideplot and adventure step can be started from words the player sees.
- **The bell's answer pays:** striking the Frozen Chapel bell after dark brings down Vela, one of the Aurora Matriarch's young, who joins at the team's level (or waits at camp).
- **A hatched prospect is never lost:** turned down on a full roster, they wait at camp like a quest recruit. A quest recruit or prospect whose card is open is already at camp, so closing the tab doesn't lose them, and one waiting at camp counts for the Hydra's feat.
- **Sudden Death's events give what they say:** the Deck of Many Fates' double draw keeps both rewards (a rare pick and a trophy, or two different trophies, or gold for the second when only one trophy is left; The Key pays gold when no trophy is left at all), and Run cuts always sends two basics home.
- **Engine games count:** a win on any of the ten engines (a fixture, a cup game, a game at a ground) meets notice-board contracts in its sport, including "beat Apex Athletic" at the Charter Court, and counts for players' "win N matches" quests.
- **Engine games count for who played, where they were played:** a game on a ground's own map counts at that ground, a cup game counts at its ground and in its region wherever you start it, baseball credits the nine (not the card starters), the bench that never came on in football, basketball, hockey and soccer gets no quest credit, and a baseball game that runs past dusk is no longer judged a night game.
- **The GAME card at an engine ground** says its squad warning is about the Friendly and the Challenge, so it no longer contradicts a playable league fixture.
- **The home-ground sale** says the Ballpark hosts no league fixtures.
- **Text that points the right way:** the Umbral's Seal is won from Hollow Aurelia in the Hollow Coliseum (the herald names AURELIA and the COLISEUM), and the Road to Nowhere is east of the Roost everywhere; Sudden Death's win screen names the Act 3 boss you beat; each keeper's sport topic says it is the card game's rule and names the topic for a real match there; Halla Frost's hello keeps its hints after the league table; Halvard's SNOW and Liss Varo's SOCCER are played in the blizzard they wait for; the rare eggs name their alphas, the Kraken's feat the Frostspire Cup, and quest reward lines their cards; the journal names the towns of those who keep your rewards; a forfeited daily reads "Forfeited"; the map no longer promises a rival every act.
- **Night in the Umbral:** by day, a lantern offers to rest until dark, for the two champions who play only after dark (otherwise about 390 steps of walking on their grounds).
- **Said right:** a groundskeeper's real-match line gives the true length (a ball game is three innings) and no longer says "the card game" twice; Ma Gristle asks for a fight CARD. The win screen names the last boss by a short name ("beat Vharokk at the bottom of the Pit"), and the title, its art's label and How to play no longer name one of the three as the boss waiting there.
- **A saved ball game counts and pays for who played it,** even if the Nine tab changed before it was resumed: full XP and the player of the game's bonus go to the nine in the box.
- **More checks:** every event option's cards and trophies exist and come whole; a quick sweep of every keeper's offers, where no card's alert contradicts a button you can press (engine cards' squad alerts now say they are about club games).

## Soccer at the Hoarfrost Pitch (the Realm's tenth engine)
- **Real soccer:** eleven a side on the snow at Rimewatch, two halves on a running clock, extra time (a golden goal), then penalties. Passing with through balls, crosses and the move, shots wound up and aimed at a corner, keepers a moment late, tackles, slides, fouls and cards, offside at the pass, every restart.
- **By hand, managed or simulated:** play the player on the ball, or manage from the bar: four formations, three tactics (Press high, Sit deep, Counter), changes from the bench, the set pieces' card, and a team sheet that reads the other side.
- **Your eleven:** soccer ratings for every player, the Pitch tab, call-ups to fill the side, stamina and pressure.
- **Powers, gear and potions:** two attacking and two defending powers for every kind, curses and the physio, an ultimate the terrace sings up, situation powers; Spiked Boots to the Keeper's Mittens; Hogline's Hot Cider, the Steadying Tonic and Boot Grease.
- **The Pitch's own ways:** snow that falls and lies, drifts and patches of ice.
- **The superstars,** with powers of their own; **the Frost Boot,** a weekly cup; league fixtures at the Pitch played on the engine.
- **The Umbral's pitch:** the Rimed Pitch, Ingrid Hale and the Frozen Whistle, soccer's hexes and its Lich. The Seal of the Crown has eleven pieces now (an Umbral opened before keeps its own count).
- **The feel:** the kick, the net, the whistle, the abbey bell and the terrace; the Pitch's own music; coach's notes, six medals, and a Quick start.

## After jousting (the Realm)
- **A reload never takes back a result** in golf, bowling or curling: the match is saved as each shot, frame or stone settles, and a match decided just before a reload is settled as the page loads.
- **Bowling's wins count again.** Matches played by hand or managed were all recorded as losses; wins, the Gutter Cup, fixtures, medals and the Umbral's bowling piece now count right.
- **Each ground's own music** on its match screen, calm before the match and lifting at a knockdown's count or the tilt for the crown.
- **An older Umbral counts nine pieces** of the Seal, and says so everywhere; a new journey says ten.
- **Every jousting mount is the best pick somewhere:** the Charger for a steady lance in a short heat, the Destrier for a lance that sways, and the Courser for a good rider in a long heat (it sways less the better its rider, and hits a little softer).

## Jousting at the Tilting Lists (the Realm's ninth engine)
- **A tourney:** two clubs, two riders and two squires each, two heats of three courses (five in Settings), a lance broken on the shield or body for 1, on the helm for 2, an unhorsing for 3, and a tilt for the crown when it's level.
- **Ride every course:** pick your aim, guard, pace and line, then spur with the hoofbeats, couch at the mark, steer the tip onto your mark and lean to keep your seat. On a phone, tap, hold, drag and the Lean buttons. The herald's card shows the other rider's habits.
- **Or manage, or simulate.** The CPU rides a mix of plans no fixed plan can beat; an Archmage reads your habits.
- **Your four:** jousting ratings for every player, riders, squires and mounts from Sir Ruddock's stable on the Lists tab, and squires who tend the mount, steady the rider or tighten the girth between courses.
- **Powers, gear and potions:** a lance and a shield power for every kind, curses a squire can lift, an ultimate the gallery cheers up, situation powers; gear and potions for the Lists.
- **The Lists' own ways:** the churned sand of the rut and the pennant wind.
- **The superstars,** riding with powers of their own; **the Gilded Lance,** a weekly cup; league fixtures at the Lists played on the engine.
- **The Umbral's lists:** a Nadir champion of its own, and the Seal of the Crown takes ten pieces.
- **The feel:** hoofbeats, lance cracks, the herald's trumpet and the gallery; the Lists' own music, coach's notes, five medals and a Quick start.

## Powers parity (the Realm)
- **Every engine sport has the same set:** picks of powers kept on each player, a team resource, a crowd meter, an ultimate, situation powers, gear, potions and Auto powers, each in that sport's own way.
- **Baseball:** the engine's magic bats and balls are gear now, with three new pieces and four potions; a pick on the Nine tab between a kind's magic and its plain skill; situation powers (Bases Loaded, Last Licks, Extra Innings, Full Count); and a crowd that lifts a cast.
- **Boxing:** situation powers (Off the Canvas, the Last Round, Saved by the Bell) and curses, washed off by the cut-man.
- **Football:** the roar, which lifts a cast.
- **The grounds' own ways** at the Ash Bowl, the Anvil Ring and Graftonbury Ballpark.

## The frozen deep (the Curling Shed)
- **Old Grey,** a great pike under the Shed's ice, turns up in about one wild club match in three. The ice near him is keen (stones slide further and curl less), and after each stone he swims on and nudges any stone resting near his next spot, which is always shown.
- A Knight reads his keen ice; an Archmage reads where his nudges will leave the stones. Never in a cup, a fixture or the Umbral.

## The Umbral Realm
- **After the Crown, the dark mirror opens:** an eclipse at noon, a portal at the end of the Road to Nowhere, and a dark copy of the world and its towns, with dark shops that take fans or XP, lanterns to rest by and no inns.
- **Tier U:** every match on the dark side is harder than tier 3, against a CPU above the Archmage (the Lich) and dark hexes announced before each game.
- **Nine Nadir champions,** one for each way to play, hold the pieces of the Seal of the Crown. Win them back, past the cold, the guards and the gates, and forge the Seal to close the door. Some play only after dark, and some want it won by two.
- **The Dread** grows with the pieces you hold: hungry shadows that hunt you (keep to the lanterns' light), spikes and pits, and the corrupted Kraken, Phoenix and Frost Wyrm as optional world bosses whose shards take a hex off the Seal.
- **Feats:** a piece won well (meet its champion's feat, or win at the first try) is a stronger boon on the dark side and an easier round of the Seal.
- **The dark land** drawn in ash, ichor, dead trees and salt, its own sounds, and a chapter in the journal. Forge the Seal and the champion you beat cleanest asks to join you as a superstar.

## Fixes (both games)
- A card never hangs mid-drag, even when it's let go outside the page, and a second finger is ignored while a touch drag is on.
- One Escape closes one window, and Escape with a card picked no longer opens the pause menu too.
- In the Realm, click-to-walk squeezes past a townsperson who wanders into a narrow gap.

## Pets (the Realm)
- **A small monster at your side in card matches,** from the SRD or myth: a trait, powers that open as your bond grows, and a trick once a match.
- **A kennel at camp** of up to six, one at your side, each with weekly upkeep; a hungry pet is weaker but never lost.
- **Hatch them** at each region's hatching place, buy them from three pet shops (each opened by a town quest) or from two keepers with pets found nowhere else.
- **Every rival club brings a pet of its own** across the table.

## Curling at the Curling Shed (the Realm's eighth engine)
- **Real curling in Saltmere:** four a side, two stones each an end, six ends (four or eight in Settings). Call the shot or take your skip's, put the broom down, pick the handle, set the weight, then hold Space to sweep as the skip calls it.
- **Or manage, or simulate.** The CPU reads the ice as it wears and plays the hammer and the free guard zone; an Archmage looks a stone ahead.
- **The Shed's own ways:** the day's cold, frost along the boards late on, frost sprites, and a re-pebble at the half. Tilda Spindle reads the ice for you, and sweeps for you once you've won there.
- **Powers, gear and potions,** the superstars, **the Brass Broom** (a weekly cup), league fixtures at the Shed, sounds, coach's notes, medals and a Quick start.

## Bowling at the Saltmere Lanes (the Realm's seventh engine)
- **Five a side in the Baker format,** ten frames (five in Settings), a roll-off if level, an oil pattern that wears as you bowl and a tide under the floor. The pins are real physics.
- **Bowl by hand** (your feet and arrow, then a three-press meter, or a drag on a phone), manage the line, tempo and ball, or simulate.
- **Everything the other engines have:** ratings, your five and their order on the Lanes tab, powers and ultimates, gear and potions, the superstars, **the Gutter Cup** (a best-of-three final) and league fixtures at the Lanes.
- **The look and feel:** your bowler drawn as their own monster, an alley with brine in the gutters, and a pixel cartoon after every ball (STRIKE, TURKEY, SPARE, SPLIT, GUTTER BALL); the roll, the crash, the sea under the floor, coach's notes, medals and a Quick start.

## Golf at Mossgate Links (the Realm's sixth engine)
- **Captain's choice match play** for your four, on a nine with tees, fairways, rough, sand, moss bog, water, trees and sloping greens, plus wild nines.
- **By hand:** pick the hitter, the club, the shape, the height and the spin, aim with the ring, and swing on a three-press meter (or drag back on a phone); putt with a read line and the grain. Or manage, or simulate.
- **Your four:** golf ratings for every player, roles from the tee to the green, focus and nerve; the line before every shot, stances, and the caddie's word.
- **The wood's own ways:** the day's weather, the bees and the gallery, and the enchanted course: fairy rings, a mimic bunker, the troll bridge, wisps, walking trees and more, each sparing one kind. Point at anything on the course to see what it does.
- **Powers, gear and potions,** the superstars, **the Divot Cup,** and league fixtures at the Links.
- **Quick start** for every sport you can play by hand: a few steps with screenshots, the keys, and a button on every sport's bar.

## Places (the Realm)
- **Every city looks like itself:** brick and slate in Graftonbury, log and thatch in Mossgate, white boards in Saltmere, basalt in Cinderhold, stone under snow in Rimewatch, marble at the Coliseum, with signs, awnings and lanterns that say what each building is.
- **Landmarks you can use:** the Charter Clock and a wishing well, a mushroom ring that heals, pier-end fishing, the forge stack that rests tired legs, and more.
- **Dungeons with their own ground,** and each place with its own mark on the world map.

## Your following (the Realm)
- **Fans do something.** They are your following, in four steps: a few regulars (100 fans), a supporters' club (400), a travelling army (900) and a household name (1,500). The Team screen shows where you stand; the log and the journal note each step.
- **Hold them:** a gate at every card match at a ground, win or lose; a lift at the start of any match away from home (Block in the card game; spirit or mana in hockey, basketball, football and boxing), and again when you are behind late; cheaper free agents, no cup entry fees and bigger bids at the top. The stands are as full as your following.
- **Or spend them** at the Supporters' Stand (your home ground, or Imelda Foss until you have one): Open training, a Whip-round, a Fan favourite, a Mascot, the supporters' coach and a testimonial. The fans you spend leave your total.
- Two coach's notes and two medals.

## Hockey at the Pond Rink (the Realm's fifth engine)
- **After the first games by hand:** quicker skating that follows a player's speed more; a closer camera that follows the puck, and a larger picture; a longer face-off with the words on the ring and a line saying how your timing was; stronger powers with more mana, a glow under a side with one going; Speed (1, 2, 4 or 8 times) in Watch and Manage.
- **Black Ice:** real hockey on the pond at Rimewatch, five skaters and a goalie a side. Skating with glide, a puck that is loose a lot, wrist shots, slap shots and one-timers, a goalie who follows the puck a moment late, pokes and body checks, face-offs and icing. Nobody goes home level: sudden death at three a side, then a shootout played out on the ice.
- **Penalties and power plays:** the box, the delayed penalty, five on three, and pulling the goalie for an extra skater.
- **By hand, managed or simulated:** skate your six yourself (aim by the way you steer), or coach them: systems with and without the puck, power-play and penalty-kill setups, Tempo and Edge, line changes, the timeout.
- **Your six:** hockey ratings for every player, the Rink tab, stamina and shifts, a bench that comes over the boards.
- **Powers, gear and potions:** a puck power and a checking power for every kind, ultimates that mark the ice, the bank's roar; Sharp Skates to a Bone Mask; Antifreeze, Hot Cider and Tove's Liniment.
- **The pond's own ways:** snow that builds through a period, old boards that are dead or lively, ice that cracks under a big hit.
- **The Pond Kettle:** a weekly cup, and league fixtures at the Rink played on the ice.

## A graphics pass on the Realm's sports
- **Basketball's camera** pushes in on the half court while the play is there and swings back out with the ball.
- **One page layout** for football and basketball, crowds, torches and braziers in the stands, clearer meters and bigger scores, and a scoreboard strip on phones.

## Basketball at the Charter Court (the Realm's fourth engine)
- **Five a side** in four quarters with a shot clock, 2s and 3s, fouls and free throws, foul-outs, and up to three overtimes.
- **By hand:** move, shoot on a release meter, pass, set picks, crossover and spin; on defense swipe, block and box out. Picks and rolls, lobs and alley-oops, the hot hand and fast breaks.
- **Or coach:** six sets and five defenses, stances, timeouts and subs.
- **Your five:** basketball ratings for every player, the Court tab, stamina, and a Basketball view on the Stats tab.
- **Powers, gear and potions,** the superstars, **the Charter Net** (a weekly cup), league fixtures at the Court, sounds, coach's notes and medals.

## Gear, potions and second powers (the Realm)
- **Gear:** one piece per player for each sport, found and bought, never crafted, and **potions** for the match bag, given between rounds or plays.
- **A second boxing special for every kind,** chosen on the Ring tab, and **spirit,** a meter that fills from clean punches and punishment and pays for specials and the ultimate.
- **A second football power each way for every kind,** chosen on the Seven tab, and **situation powers** (Goal-line Wall, Two-minute Drill, Fourth-down Gamble).
- **The superstars' second powers** in both.
- **The tale of the tape** before every bout: both fighters' ratings, records, natures and powers side by side.

## The daily
- **Seeded runs:** a seed plays the same run for everyone, however you played the rooms before.
- **The daily challenge:** one seeded run a day, the same for everyone, with its difficulty by weekday, one of eight twists, one go, a day streak and a table of every day.
- **The Realm daily:** one match a day, the same for everyone, harder through the week.
- **A shared board** for each daily on claude.ai: everyone's result for the day, yours marked.

## Adventures (the Realm)
- **Long stories across the Realm,** in chapters: talk, travel, win games with conditions and make choices. Progress belongs to the profile and carries from one journey to the next; a pinnacle step warns that it can't be retried.
- **Three stories:** The Lost Charter, The Marigold's Crew and The Fixed Game, each with a character who joins you and rewards you keep.
- Innkeepers' rumours and the notice boards point the way, and optional map markers show where to go next.

## Superstars (the Realm)
- **Six superstars,** the Phoenix, the Kraken, the Behemoth, the Djinn, the Hydra and the Frost Wyrm, each unlocked by a feat and kept across journeys. Meet one in the world and sign it.
- **Each is its own kind** in the card game, baseball, football and boxing, with its own powers and an ultimate, balanced to be clearly better than an ordinary player but never a journey on its own.
- **The Stars tab** shows each one, locked or not, with its feat and progress.
- **Fix:** in a fight, a very full hand squeezes into its space and never covers End turn.

## Boxing at the Anvil Ring (the Realm's third engine)
- **One fighter against one,** on a clock: jabs, hooks, body shots, the guard, slips and clinches, with reach and the ropes. Stamina, health and a ceiling that falls with each big shot; three judges who each score differently.
- **Your corner:** a plan for each round, the cut-man between rounds, and three modes: watch, corner, or box the rounds yourself.
- **A card** of three bouts against a club, with knockdowns and counts, specials and ultimates for every kind, and **the Anvil Belt.**
- **The Ring tab** for your boxers' ratings and records, and a Boxing view on the Stats tab.

## Music out in the Realm
- **Slow, ambient music** that follows the place, the time, the weather, your team's state and nearby threats, with its own sound for every region, town, dungeon, special place and ground. It gets tenser as danger rises.
- **Fix:** reaching a lair counts as seeing it, so Surveying the Roost can be finished.

## Football at the Ash Bowl (the Realm's second engine)
- **Cinder Gridiron:** seven a side on its own engine, the same seven both ways. Runs, short and deep passes and screens against the blitz, the deep zone and man to man, settled live on the field.
- **Games from the world:** play your offense by hand, call the plays, or simulate, against the local side or a rival club, with rewards, box scores, and save and resume.
- **Monster powers** on the field, **the Cinder Cup** (a weekly cup), and league fixtures at the Bowl played on the engine.
- **Then:** a full-width field with a zoom on big plays and banners, the bench, potions, stances (Safe, Balanced, Risky) and fumbles.

## Eggs and prospects (the Realm)
- **Eggs in the nests,** one kind per region, that cook into strong dishes; one egg from every region makes the Grand Tour.
- **Rare eggs** from the alphas' nests and the Road to Nowhere hatch at Pell's incubator into **prospects:** level 1 players with a card nobody else has and double XP.

## Deck tools and maps (the Realm)
- **Retire a card** at your home ground once a week, for energy; every card on offer, in both games, shows how many copies you have.
- **A fog-of-war map of every place,** the world, each city, ground and dungeon, filled in as you walk.
- **T switches Play and Manage** on the diamond, and the bar follows.

## Soccer, the tenth sport
- **Pass and move:** every card you play is a pass. An Attack with 3+ passes behind it is a shot, +1 damage per pass (up to 6), and 10+ on one enemy is a goal. An enemy hit with 5+ through your Block is their goal; block every hit in their turn and it is a goal prevented, and your next turn starts with a pass.
- **Highlights:** golazo, clean sheet, brick wall (three saves), and the hat trick.
- **On the schedule like a major sport** (2, 2 and 3 across the acts), with five archetype cards, a set play (One-Touch), a snow pitch, the ball working up the pitch with each pass, and a constellation, The Net.
- **The Realm:** the Rimewatch Sheet, the second curling ground, is the Hoarfrost Pitch, so every ground has its own sport. The Frostspire plays hockey and soccer. Eleven a side, five of your own.

## The living league (the Realm)
- **Notice boards** with weekly contracts, **tired legs** for starters, **a captain** whose kind gives the team a bonus, **weather** that changes open-air matches, **your name** in each region (Known, Liked, Loved), the touring **Barnstormers,** and places to spend your gold.
- **Gate money** for a win at a ground, more as your name grows, and **a map of the realm,** drawn in ink, that fills in as you explore.

## Champions of the Realm
- **An open-world RPG on Sudden Death,** shipped beside it: your adventuring party is your sports team. Five regions, towns, dungeons, keyword talk, road events, day and night, seasons and championship week.
- **Every fight is a match;** losing wakes you at your last inn, and Hardcore ends the save.
- **The team:** up to eight players, three starters, each with their own cards, XP and levels, recruited at taverns, after games and on quests.
- **Cups, rivals and the Crown final;** dungeons with magic gear; cooking and enchanting; a home ground, camping, quests, bonds, the league table and a journal.
- **Baseball** on the Brimstone Diamond engine, with your own nine.

## Trouble, profiles and achievements
- **Enemy sport perks:** Ace, Stopper, Hot start and Clutch, shown as gold tags over enemies. Rare in brawls, common among elites, rivals and bosses.
- **High-stakes rooms** on the map (red badge): Grudge match, Hot-headed ref, Bloodsport and Side bet. They settle on the reward screen.
- **Local player profiles:** Guest is the no-login mode. Each profile keeps its own run, records, careers, achievements and coach's notes. The current player is shown in the header, and switching mid-run is safe.
- **18 achievements** with bronze, silver and gold, counted across runs per profile, with toasts and a record book section.
- **Season goals are three-tier ladders:** finish one and it climbs to a harder target with a bigger payout.
- **Global difficulty retune** after teaching the bot to spend the newer rewards. Contender went from about 47% to about 23% bot win rate, and fan and goal payouts were trimmed.
- **Fixes:**
  - Forfeit (and profile delete) did nothing on claude.ai because the browser's `confirm()` is blocked there. They now use an in-game dialog.
  - Switching profiles mid-fight saved the fight into the wrong profile.

## Sports punch-up
- **Published schedule:** every fight room shows its sport, each act has a home sport, and card rewards lean toward upcoming sports.
- **Practice (★),** a second upgrade track that improves a card at the game, with a different effect in each sport.
- **25 archetype cards** for golf, bowling, jousting, curling and boxing, plus "fits" glyphs on every card.
- **Scoring animations** for every sport, and the play of the game on the reward screen.
- **Season goals and fans,** with a fan stand at the pro shop.

## Difficulty
- Tougher Act 1 enemies and one fewer warm-up fight.
- **Four difficulty levels:** Rookie, Contender, All-Star, Hall of Fame (draw 4). Each run keeps its level, has a score multiplier, and gets a record book tag.

## Saving
- **Pause menu** (`Esc`/`P`).
- **Save and quit mid-fight:** the whole battle is snapshotted and resumes on the same turn with the same hand. It autosaves each turn, after each card, and when the page closes.

## Refactor pass
- **Damage breakdown** strip for the selected attack.
- **Coach's notes** (one-time tips).
- **Clearer sport rules**, and rebalanced hockey and bowling.
- **Hooks registry** for trophies (`TROPHY_FX`).
- **Creature sprite cache**, about 3.5–4× faster frames.
- **Elite scouting reports** (traits with risk and pay).
- **Fixes:**
  - Tooltips were broken by a name collision; the build now rejects duplicate globals.
  - Mountain Boots' Block was being wiped on turn 1.
- **Docs and tooling:** `ARCHITECTURE.md`, a portable build, and `test/all.sh`.

## Hardening
- **Arena blur:** the canvas now refits when its displayed size changes, and the drawing context is reset every frame.

## Run meta
- **Eight clubs** with styles and unique trophies, and the open draft class of free agents.
- **Moon phases and constellations** on a shared tick, with small kind and sport bonuses.
- **Procedural music** per act with an "exciting" version near elimination, and separate music and sound settings.
- **Records:** a season log of every game, per-player stats and careers with charts, and the treasure trunk scene.

## Sports layer
- Scoring for all nine sports, momentum, highlights, sports wins, the Highlight Reel, field visuals and the crowd.

## Core game
- **Cards:** the card engine, extra costs and keywords, set plays, gear and Hall of Fame cards.
- **Creatures and bosses:** 18 creature kinds, nine bosses with brains and phases, and the VFX layer.
- **Run structure:** map generation with route repair and rival nodes, events, the shop and the locker room.
