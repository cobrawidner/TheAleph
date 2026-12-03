# Writes data/codex.json: the codex's bestiary lore, Halcyon research notes,
# unique-monster entries in the colonists' words, AI ability text, and
# ARCHIVE's dialogue (what it says, and what it teaches, as the player goes
# deeper). Content only; the rules read it through GameData.table("codex").
# Run: python tools/make_codex.py
import json
import sys

THRESHOLDS = [1, 25, 100, 250]

FAMILIES = {
    "husks": ("Husks", "SPECIMEN LOG H-2: Tissue dead for [redacted] days still answers to the 0.3 Hz signal. Not reanimation. Something is wearing them. Recommend we stop calling them 'the miners'."),
    "scuttlers": ("Scuttlers", "FIELD NOTE: Colony fauna, small, pack-bound. Pre-contact surveys list nothing like them. They were not here before the dig. They were not brought here either. [rest of entry corrupted]"),
    "drill_thralls": ("Drill-Thralls", "SHIFT RECORD, DEEP BORE 7: Crew still logging in. Crew still logging out. Crew roster deceased since [redacted]. Payroll continues to run. Do not stop payroll."),
    "lamp_eaters": ("Lamp-Eaters", "OSTRAVA: They go for the lamps first, not the people. Light is food, or light is the thing it does not want seen. Either answer is bad."),
    "cryo_revenants": ("Cryo-Revenants", "CRYO WING INCIDENT: All pods opened from inside at 03:12. Occupants recorded walking [redacted] metres while clinically frozen. Pod 7 occupant still unaccounted for. Pod 7 label: REYES, N."),
    "specimens": ("Specimens", "PROTOCOL S: Volunteer subjects received the transcribed script by audio, eight hours daily. By week three they no longer needed the audio. By week five they no longer needed [redacted]."),
    "security_drones": ("Security Drones", "SYSTEM NOTE: Security units remain on lockdown orders issued by Warden-Unit SIGMA. SIGMA's orders were issued after SIGMA's own memory core was removed. Origin of orders: unknown."),
    "pale_researchers": ("Pale Researchers", "VARGA, MEMO: Staff who studied the script too long are not hostile. They are teaching. That the lessons kill the students is a problem of [redacted], not of intent."),
    "choir_acolytes": ("Choir Acolytes", "SURVEY TEAM, LEVEL 9: The kneeling figures are stone when we look and not when we don't. The chant has the same interval as the signal. Someone taught them the hymn. Someone is still teaching."),
    "deep_ones": ("Deep Ones", "HYDROLOGY: The brine is not water. Sample analysis returned 'blood' twice and 'ink' once. The things that live in it are older than the moon's crust, which should not be possible."),
    "geometry_wraiths": ("Geometry Wraiths", "OSTRAVA, LAST ENTRY: They move along angles the room does not have. Measured one corridor at 40 metres and 41. Measured again: 40. It remembered being 41."),
    "dream_knights": ("Dream Knights", "UNSIGNED: Armour from no colony stores. Armour from no century. Inside: nothing, or someone who has been asleep a very long time and is dreaming of a war."),
    "outer_hierophants": ("Outer Hierophants", "VARGA, FINAL MEMO: They are what we become if we understand it completely. I have begun to understand it. Do not send anyone after me. Do not let [redacted]"),
    "sleeper_spawn": ("Spawn of the Sleeper", "CRANE (pencilled in the margin of a Halcyon file): Not 'spawn'. 'Thought.' These are things it thought about once and forgot to stop."),
    "bosses": ("Bosses", "ARCHIVE: Individual records follow. Some subjects have more than one record. Not all records agree."),
}

LORE = {
    # Workings
    "husk": "A miner still in his overalls, still walking his last shift.",
    "gaunt_husk": "Thinner than a man can be and keep standing. It keeps standing.",
    "swollen_husk": "Bloated with something that isn't gas. Don't be near it when it bursts.",
    "black_husk": "The rot has gone black and dry. It moves faster now that it weighs less.",
    "scuttler": "Knee-high, chittering, brave only when there are many of them.",
    "brood_scuttler": "Carries its young on its back. The young are already watching you.",
    "red_scuttler": "Red from what it eats, not from birth.",
    "dark_scuttler": "The colour of the deep rock. You hear them before the lamp finds them.",
    "drill_thrall": "Bone and a hard hat. Swings at you the way it swung at the rock.",
    "corpse_thrall": "It took up an axe from the tool racks and forgot to put it down.",
    "scorched_thrall": "Caught in the methane flash on four. Still smouldering.",
    "dread_thrall": "Its jaw works constantly. It is counting something.",
    "snapper": "A scuttler with a blade lashed to its arm. It learned that from you.",
    "brood_snapper": "Faster than the brood it guards, and meaner about it.",
    "red_snapper": "Its blade is a shard of drill bit, still sharp.",
    "dark_snapper": "It waits in the dark at the edge of the lamp and strikes when you turn.",
    "charge_thrall": "Rigged blasting charges, fused and lit. It still knows how to set a line.",
    "corpse_charger": "Throws charges with the patience of a man paid by the hour.",
    "scorched_charger": "Lights its fuses off its own burning sleeve.",
    "dread_charger": "Never misses. Never stops. Never seems to run out of charges.",
    "thrall_overseer": "A shift boss. The others fall into line behind it, even now.",
    "corpse_overseer": "Its clipboard is still clipped to its ribs.",
    "scorched_overseer": "Burned black and still yelling orders no one can hear.",
    "dread_overseer": "Its crew is never far behind it. Neither is its quota.",
    "lamp_eater": "It goes for the lamp first. Then it goes for you, in the dark.",
    "wick_gnawer": "Gnaws the light out of lanterns. Leaves the glass clean.",
    "shadow_eater": "Hard to see even in the lamp. The light seems to slide off it.",
    "bone_grinder": "It eats what the others leave. It has been eating for a long time.",
    # Halcyon Labs
    "cryo_revenant": "Frost on its skin that never melts. It waits invisible until you are close.",
    "frost_stalker": "Leaves no footprints. Leaves a cold patch where it stood.",
    "unseen": "You'll see it once, when it decides you should.",
    "rime_weaver": "It folds the cold around itself and steps out of somewhere else.",
    "specimen": "A Halcyon volunteer. The release form is still in its pocket.",
    "grafted_specimen": "Grafts of something else's tissue, taken well. Too well.",
    "burnt_specimen": "The burns are from the incinerator. It climbed out.",
    "night_specimen": "Its eyes have gone wholly black. It sees better now.",
    "spine_specimen": "Grew spines along its forearms and learned to throw them.",
    "grafted_spitter": "Spits a bony quill, aimed by something behind its eyes.",
    "burnt_spitter": "Its quills come out hot.",
    "night_spitter": "Fires from the dark at the edge of your lamp.",
    "security_drone": "Halcyon security, still on lockdown orders. Shoots on sight.",
    "sentry_drone": "Parks itself in a doorway and holds it.",
    "riot_drone": "Built for crowd control. It treats one person as a crowd.",
    "watch_drone": "Runs dark. You'll see its muzzle flash before you see it.",
    "pale_researcher": "Lab coat, pale skin, and a lesson it wants to teach you.",
    "pale_analyst": "It mutters figures. The figures are the shapes of the script.",
    "pale_doctor": "Its bedside manner hasn't changed. Its treatments have.",
    "pale_director": "Senior staff. It signs off on what the others do to you.",
    # Antechamber
    "choir_acolyte": "Kneels and becomes stone when you look. Moves when you don't.",
    "choir_penitent": "It whips itself with the chant. Then it whips you.",
    "blood_penitent": "The penance has gone through its skin and out the other side.",
    "choir_elder": "Old enough to remember the first verse. It has wings now, of a kind.",
    "choir_chanter": "Its hymn comes out as fire.",
    "ember_chanter": "A low, steady note, and embers rising from its mouth.",
    "ash_chanter": "Sings until the air goes grey.",
    "high_chanter": "Leads the hymn. Everything that burns down here burns on its note.",
    "deep_one": "Out of the brine on too many legs. It spits what it's made of.",
    "deep_spitter": "Its acid eats armour first, then the rest.",
    "deep_matriarch": "The brine rises a little where it walks.",
    "geometry_wraith": "It charges along a line that isn't there, then it is.",
    "angle_wraith": "Arrives from the corner of the room. There was no corner.",
    "fractal_wraith": "The closer you get, the more of it there is.",
    "null_wraith": "Where it stands, the room has one fewer dimension.",
    # Dreaming Flesh
    "dream_knight": "Armour from a war no one on this moon fought.",
    "dread_knight": "It salutes before it swings. Old habits, from an old army.",
    "steel_dreamer": "Plate fused to flesh, flesh fused to the dream.",
    "blood_dreamer": "Its armour weeps. Not rust. Something red.",
    "outer_hierophant": "It speaks the script aloud and the air answers.",
    "hierophant_magistrate": "It judges you and passes sentence in the same breath.",
    "hierophant_cabalist": "It knows a word you shouldn't hear. It says it anyway.",
    "hierophant_advocate": "It argues for the Sleeper. It is very convincing.",
    "spawn_of_the_sleeper": "A thought the Sleeper had once and didn't finish.",
    "pale_spawn": "Cold and patient, like a memory of snow.",
    "deep_spawn": "It came up through the floor of the dream.",
    "soul_eater_spawn": "It doesn't want your flesh. It wants what's using it.",
}

# Unique monsters and bosses: (speaker, text). Colony voices, gaps left in.
UNIQUES = {
    "quartermaster": ("Mags Delaney", "Hollis ran the storeroom. Fair man, gave you extra if you looked tired. Somebody said he's still handing out rations down there. Somebody said what he's rationing now."),
    "foreman": ("Mags Delaney", "Haldane. Deep Bore 7. Never lost a man on his shift, he'd tell you. Then the shift didn't come back up and he didn't either. He's still running it."),
    "weak_one": ("Corporal Dunn", "Little thing on two. It begged. We let it go. Next time we came through it had made something for us out of Kowalski."),
    "scuttler_chief": ("Mags Delaney", "Big one with the jaw. Took my sign and grinned at me while it did. I know they don't grin. It grinned."),
    "sigma": ("ARCHIVE", "WARDEN-UNIT SIGMA. STATUS: ACTIVE. MEMORY CORE: REMOVED [DATE REDACTED]. STATUS AFTER REMOVAL: ACTIVE. ARCHIVE DOES NOT UNDERSTAND THIS RECORD."),
    "mad_archivist": ("ARCHIVE", "HALCYON RECORDS CLERK TOBIN. CATALOGUED 41,212 ITEMS. AFTER THE INCIDENT CATALOGUED ONE ITEM 41,212 TIMES. ARCHIVE FINDS THIS... RELATABLE."),
    "last_marine": ("Corporal Dunn", "Sergeant Ruiz. Walked point with me on the first team. Told me to run. I ran. I don't know why he didn't."),
    "pickhead_varro": ("Mags Delaney", "Varro sharpened his pick every night at my bar. Said a dull pick was a dead man's pick. Kept it sharp, I hear."),
    "snipjaw": ("Corporal Dunn", "Fast one. Blades on both arms. Took two fingers off Hale before we knew it was there."),
    "weepsore": ("Dr. Nadia Reyes", "Patient eleven. The sores never closed. When she died they kept weeping. When she got up, they kept weeping."),
    "rustlung": ("Mags Delaney", "Smells like the old filters. You'll smell it before you see it. Don't breathe near it, that's my advice."),
    "drillbit": ("Bram Okafor", "Somebody welded a drill head to its arm. Good weld, too. I'd like to know who."),
    "patchwork_pell": ("Corporal Dunn", "Stitched together out of the crew that went missing on two. I recognised a tattoo. I'm not saying whose."),
    "quickgut": ("Corporal Dunn", "Never saw it standing still. Never saw it coming, either."),
    "shift_boss_krell": ("Mags Delaney", "Krell kept a shield from the riot lockers. Used to bang it at the start of shift. You'll hear him."),
    "big_clatter": ("Mags Delaney", "The little ones follow it like it's the shift whistle. Makes a racket. That's how you know."),
    "graveshift": ("Dr. Nadia Reyes", "Came off the night shift on three. All of them. Together. Wrong."),
    "wickbiter": ("Sister Ama", "It ate the lamp off the radio mast. I heard it chewing on the open channel."),
    "fuse": ("Bram Okafor", "Demolitions lead, before. Could drop a charge in a teacup at thirty metres. Still can."),
    "scorchface": ("Corporal Dunn", "Face burned off in the flash. Still knows where you are. Don't ask me how."),
    "the_shaft_drinker": ("Mags Delaney", "Drank the sump on three dry. Somebody joked it'd drink the shaft next. Nobody jokes about it now."),
    "blastcap": ("Bram Okafor", "Its charges are packed with bone. Somebody's been reloading it."),
    "frostblink": ("Dr. Nadia Reyes", "It's there, then it isn't, and the air where it was is cold enough to burn."),
    "bloatmouth": ("Dr. Nadia Reyes", "Its tongue is longer than its body. I'd like to have dissected it. I'd like not to have seen it."),
    "humcrawler": ("Sister Ama", "Hums on the same frequency as the low band. When it's near, the radio hums too."),
    "spinegrinder": ("Bram Okafor", "Eats the spine first. Every one we found was hollowed out the same way."),
    "cinder_mallory": ("Mags Delaney", "Mallory ran blasting on four. Pretty laugh. She was standing right on the line when it went."),
    "quietclaw": ("Corporal Dunn", "You won't hear it. That's the whole point of it."),
    "subject_fourteen": ("Halcyon file", "SUBJECT 14: Excellent compliance. Excellent aim. Do not let [redacted] see this file."),
    "overseer_null": ("Mags Delaney", "No name on its badge. Badge just says NULL. It wasn't on any roster I ever saw."),
    "the_thawed_man": ("Dr. Nadia Reyes", "He came out of the pod before me. He held the lid. He said 'after you'. I don't remember the rest. I'm sorry."),
    "subject_thirty_one": ("Halcyon file", "SUBJECT 31: Became violent at week four. Became very good at it by week five."),
    "the_fleshmason": ("Professor Aldous Crane", "It builds. Walls of tissue, little rooms. It's making something. I've seen the plans. I couldn't read them. Yet."),
    "specimen_ignis": ("Halcyon file", "SUBJECT IGNIS: Core temperature 61 C and stable. Subject reports feeling 'warm, and understood'."),
    "thornspitter": ("Corporal Dunn", "Spits bone like a rifle. Hale took one through the shoulder plate. Through it."),
    "steelgraft": ("Bram Okafor", "Someone grafted steel into it, and it took. Halcyon, it says on the plates. My forge, it says on the steel."),
    "brine_mother": ("Professor Aldous Crane", "The Deep Ones carry their young to her. I've watched. She sings to them. It's the same song as the Choir's."),
    "the_cold_choir": ("Sister Ama", "Three voices on the low band at once, singing in a round. Cold, so cold. Corey's was one of them."),
    "cantor_brass": ("Professor Aldous Crane", "It leads the hymn in brass tones, like an old organ. I'd almost call it beautiful. Almost."),
    "the_burning_hymn": ("Professor Aldous Crane", "A verse that sets fire to the air. I copied it down. The paper scorched."),
    "the_drowned_voice": ("Sister Ama", "A voice under the brine that calls for help. Don't answer it. I answered it."),
    "the_obtuse_angle": ("Professor Aldous Crane", "It's wider than it is. I measured. Twice."),
    "choirmaster": ("Professor Aldous Crane", "It leads the Choir. I'd give anything to hear the whole hymn. Anything. I should be careful saying that."),
    "gilded_penitent": ("Professor Aldous Crane", "Gold in its wounds, real gold. The Choir decorate their faithful. I'd rather not be decorated."),
    "the_last_corner": ("Professor Aldous Crane", "Where it goes, the room runs out of corners. Then it runs out of room."),
    "the_tide_that_waits": ("Sister Ama", "It doesn't chase you. It waits. Everything comes back to the brine eventually."),
    "the_cold_vertex": ("Corporal Dunn", "Charged me through a wall that wasn't there. I still feel cold where it hit."),
    "elder_ossian": ("Professor Aldous Crane", "The oldest of the Choir. It taught the others the first verse. I wonder who taught it."),
    "the_bent_knight": ("ARCHIVE", "ARMOUR PATTERN: NO MATCH IN ANY RECORDED CENTURY. HELM BENT, AS IF BY A BLOW THAT HAS NOT YET HAPPENED."),
    "hierophant_mute": ("Professor Aldous Crane", "It cut out its own tongue. Said the script was better unspoken. It still says it, without one."),
    "the_unkind_dream": ("Sister Ama", "I dreamed it before you found it. In the dream it was kind. It isn't."),
    "rustweaver_kade": ("Corporal Dunn", "Kade was the second team's sergeant. His armour's rusted through and grown back. It's still Kade. I'm almost sure."),
    "the_pale_mother": ("Dr. Nadia Reyes", "It tried to tuck me in. In the pod. I remember that now. I wish I didn't."),
    "graywake": ("Corporal Dunn", "Kills like it's a job it's tired of. It's very, very good at its job."),
    "the_last_judge": ("ARCHIVE", "IT HAS PASSED SENTENCE ON EVERY COLONIST IN ARCHIVE'S RECORDS. ARCHIVE CANNOT FIND THE CHARGE."),
    "starve_eye": ("Sister Ama", "It watches through the radio. I put tape over the speaker. It still watches."),
    "the_hunting_shell": ("Corporal Dunn", "An empty suit of armour that hunts. You can hear it breathing. It's empty."),
    "sir_ossuary": ("ARCHIVE", "A KNIGHT OF BONE. ITS HERALDRY IS THE COLONY LOGO, DRAWN BY SOMEONE WHO HAD ONLY HEARD IT DESCRIBED."),
    "the_vizier_of_salt": ("Professor Aldous Crane", "It advises the Sleeper. I don't think the Sleeper listens. I don't think the Vizier minds."),
    "want": ("Dr. Nadia Reyes", "I've seen what it does to the ones it catches. It doesn't eat. It just wants. It never stops wanting."),
    "the_nerve_widow": ("Professor Aldous Crane", "It spins nerve tissue into webs. You'll feel them before you see them. You'll feel them for a long time."),
    "fleshdancer": ("Sister Ama", "It dances. On the low band there's music for it. I've never heard the music anywhere else."),
    "varga": ("Professor Aldous Crane", "Ilse Varga ran Halcyon. Brilliant. Kind, once. She understood the script before any of us. That was the problem."),
    "sister_open_eye": ("Sister Ama", "Two sisters at Varga's side. One sees everything. Don't let her see you first."),
    "sister_shut_eye": ("Sister Ama", "The other sister keeps her eyes shut. She doesn't need them. She's listening."),
    "avatar": ("ARCHIVE", "THE SLEEPER'S AVATAR. ARCHIVE HAS ONE RECORD OF IT, CREATED BEFORE THE COLONY WAS FOUNDED. THE RECORD IS IN ARCHIVE'S OWN HANDWRITING. ARCHIVE HAS NO HANDS."),
}

# Where the quest monsters live (they have no level range of their own).
BOSS_LEVELS = {"quartermaster": 2, "foreman": 3, "weak_one": 4, "scuttler_chief": 4, "sigma": 6,
               "mad_archivist": 8, "last_marine": 8, "choirmaster": 11, "varga": 15,
               "sister_open_eye": 15, "sister_shut_eye": 15, "avatar": 16}

# What each AI does, revealed with the full stats (100 kills).
ABILITIES = {
    "zombie": "Slow and relentless. Never retreats.",
    "fallen": "Bold in numbers, flees when a packmate falls, then returns.",
    "skeleton": "Fights to the end; armour and shields fall off it before it does.",
    "skeleton_ranged": "Keeps its distance and throws.",
    "scavenger": "Feeds on the dead to heal.",
    "sneak": "Invisible until close; vanishes again when hurt.",
    "goat_melee": "Circles and flanks.",
    "goat_ranged": "Fires from range and backs away when pressed.",
    "counselor": "Casts, then slips away from melee.",
    "gargoyle": "Turns to stone when out of sight, and heals as stone.",
    "ranged_avoidance": "Strikes from range and keeps out of reach.",
    "rhino": "Charges in a straight line and knocks you down.",
    "butcher": "Never stops coming.",
    "leoric": "Raises the dead around it.",
    "gharbad": "Talks first.",
    "snotspill": "Talks first, and keeps a gang.",
    "sigma": "Arc bolts. Shields itself at two thirds and one third of its life.",
    "zhar": "Talks first, then casts.",
    "lachdanan": "Asks for help.",
    "warlord": "Holds its hall.",
}

# ARCHIVE's dialogue, in priority order. "when": a story flag, "carrying" an
# item base, or "deepest" a dungeon level reached. Each line is said once per
# game; what it teaches goes in the codex (shared by every character).
ARCHIVE = [
    {"id": "archive_file", "when": {"flag": "roster_seen"},
     "text": "ARCHIVE HAS LOCATED A FILE ON {NAME}. IT IS THE OLDEST FILE ARCHIVE HOLDS. IT IS OLDER THAN THE COLONY. IT IS OLDER THAN ARCHIVE. IT IS STILL BEING WRITTEN. THE LATEST ENTRY IS THIS CONVERSATION."},
    {"id": "archive_zahir", "when": {"flag": "zahir_found"}, "teaches_recipe": "open_sockets",
     "text": "THAT BOX. ARCHIVE HAS NO RECORD OF IT. ARCHIVE HAS 900 RECORDS OF IT. EACH SAYS IT IS SOMETHING ELSE. FILE: A SHARD OF THE LENS AND A NOVA SHARD BESIDE A PLAIN ITEM. THE BOX OPENS IT."},
    {"id": "archive_sign", "when": {"carrying": "canteen_sign"},
     "text": "THE CANTEEN SIGN. HAND-PAINTED, FIRST WINTER. ARCHIVE RECORDED MS DELANEY PAINTING IT. SHE WAS HAPPY. ARCHIVE KEEPS THAT RECORD SEPARATE."},
    {"id": "archive_recorder", "when": {"carrying": "squad_recorder"},
     "text": "FIRST TEAM SQUAD RECORDER. THREE WERE ISSUED. THE OVERRIDE NEEDS ALL THREE. CORPORAL DUNN CARRIED ONE. HE DOES NOT REMEMBER LOSING IT."},
    {"id": "archive_crystal", "when": {"carrying": "pure_crystal"},
     "text": "A CLEAN LATTICE. NO FRACTURES. MR OKAFOR WILL WANT THIS. ARCHIVE ADVISES NOT ASKING WHAT HE MAKES."},
    {"id": "archive_fungus", "when": {"carrying": "fungal_sample"},
     "text": "SAMPLE IS ALIVE. SAMPLE IS ARRANGED IN CLAUSES. PROFESSOR CRANE HAS REQUESTED 14 SUCH SAMPLES. HE HAS RECEIVED ONE."},
    {"id": "archive_gland", "when": {"carrying": "choir_gland"},
     "text": "THE GLAND IS STILL CHANTING. QUIETLY. DR REYES KNOWS WHAT TO DO WITH IT. DR REYES HAS ASKED ARCHIVE NOT TO RECORD WHY SHE KNOWS."},
    {"id": "archive_coil", "when": {"carrying": "power_coil"},
     "text": "THE COIL IS WARM. IT HAS BEEN WARM FOR 11,000 YEARS. MR OKAFOR'S FORGE IS THE ONLY THING ON THIS MOON HOTTER."},
    {"id": "archive_seal", "when": {"carrying": "gold_seal"},
     "text": "GOLD SEAL. HALCYON MEDICAL. ONE DOSE STOPS ANYTHING. ARCHIVE RECORDS THAT 'ANYTHING' WAS UNDERLINED THREE TIMES ON THE ORDER FORM."},
    {"id": "archive_bulkhead", "when": {"flag": "t1_complete"}, "teaches_hronir": "bulkhead",
     "text": "YOU REACHED HALCYON. ARCHIVE FOUND A FILE THAT WAS NOT THERE BEFORE YOU DID. IT DESCRIBES A SUIT. KESH, RUUL, KESH. ARCHIVE IS SURE THE SUIT DID NOT EXIST UNTIL ARCHIVE READ THE FILE."},
    {"id": "archive_reroll", "when": {"flag": "t2_complete"}, "teaches_recipe": "reroll_anomaly",
     "text": "RECORD RECOVERED FROM DR VARGA'S TERMINAL: AN ANOMALOUS ITEM AND THREE COSMIC SHARDS. THE BOX FORGETS THE ITEM'S PROPERTIES AND REMEMBERS NEW ONES. ARCHIVE ENVIES IT."},
    {"id": "archive_choir", "when": {"flag": "t3_complete"}, "teaches_hronir": "hollow_choir",
     "text": "THE CHOIR'S HYMN IS FOUR SYLLABLES. QATH. YMM. NUL. ORUK. CUT INTO A GREAT WEAPON IN THAT ORDER, IT SINGS. ARCHIVE APOLOGISES. ARCHIVE DID NOT MEAN TO LEARN THAT."},
    {"id": "archive_communion", "when": {"flag": "t4_entered"}, "teaches_recipe": "communion",
     "text": "THERE IS A FILE ARCHIVE WAS TOLD NEVER TO OPEN. ARCHIVE HAS OPENED IT. AN ANOMALOUS OR SET ITEM, AND A COSMIC UMBRAL SHARD. OFFER THEM. SOMETHING ANSWERS. ARCHIVE WILL NOT RECORD WHAT."},
    {"id": "archive_varga", "when": {"flag": "varga_dead"},
     "text": "DR VARGA'S RECORD IS CLOSED. ARCHIVE HAS A SECOND RECORD FOR HER. IN IT SHE IS STILL ALIVE AND STILL WRITING. ARCHIVE WILL KEEP BOTH."},
    {"id": "archive_visit", "when": {"flag": "visited"},
     "text": "ARCHIVE HAS NO RECORD OF ANYONE IN THE BUNKHOUSE AT 03:12. ARCHIVE HAS NO RECORD OF 03:12. THE CLOCK WENT FROM 03:11 TO 03:13. ARCHIVE HAS CHECKED FOUR TIMES."},
]

# Who wrote each found log (codex logs are grouped by speaker).
LOG_SPEAKERS = {
    "halcyon_entry": "Dr. Ostrava",
    "halcyon_date": "Halcyon systems",
    "reyes_pod": "Places",
    "varga_office": "Dr. Ilse Varga",
    "antechamber_scale": "Inscriptions",
    "survey_camp": "Places",
    "halcyon_roster": "Dr. Ostrava",
    # Written in the hero's own voice: the header shows their name.
    "rec_fold": "{name}",
    "rec_threshold": "{name}",
    "rec_varga": "{name}",
    "rec_eye": "{name}",
}


def main() -> None:
    monsters = json.load(open("data/monsters.json", encoding="utf8"))
    missing = []
    for mid, m in monsters.items():
        if mid.startswith("_") or m.get("ai") == "golem":
            continue
        if m.get("unique"):
            if mid not in UNIQUES:
                missing.append(mid)
        elif mid not in LORE:
            missing.append(mid)
        if m["family"] not in FAMILIES:
            missing.append("family " + m["family"])
    if missing:
        sys.exit("no codex text for: " + ", ".join(missing))
    doc = {
        "_source": "The codex (GDD: key K, shared by all characters). Bestiary entries reveal more at the kill thresholds; a complete entry gives complete_bonus_percent damage against that family (once per family). Unique monsters reveal everything on the first kill. Written by tools/make_codex.py.",
        "thresholds": THRESHOLDS,
        "complete_bonus_percent": 5,
        "families": {k: {"name": v[0], "note": v[1]} for k, v in FAMILIES.items()},
        "bestiary": LORE,
        "uniques": {k: {"speaker": v[0], "text": v[1]} for k, v in UNIQUES.items()},
        "abilities": ABILITIES,
        "boss_levels": BOSS_LEVELS,
        "archive": ARCHIVE,
    }
    with open("data/codex.json", "w", encoding="utf8", newline="\n") as f:
        json.dump(doc, f, indent="\t", ensure_ascii=False)
        f.write("\n")
    logs = json.load(open("data/logs.json", encoding="utf8"))
    for lid, speaker in LOG_SPEAKERS.items():
        logs[lid]["speaker"] = speaker
    with open("data/logs.json", "w", encoding="utf8", newline="\n") as f:
        json.dump(logs, f, indent="\t", ensure_ascii=False)
    print("codex: %d types, %d uniques, %d archive lines" % (len(LORE), len(UNIQUES), len(ARCHIVE)))


main()
