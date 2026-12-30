class_name StoryScript
extends RefCounted

const BG_MAIN_MENU: String = "res://assets/images/backgrounds/bg_main_menu.png"
const BG_WAR_ROOM: String = "res://assets/images/backgrounds/bg_war_room.png"

const P_VARRO: String = "res://assets/images/portraits/azrael_varro.png"
const P_IOLAN: String = "res://assets/images/portraits/iolan.png"
const P_MAREK: String = "res://assets/images/portraits/marek.png"
const P_RUSK: String = "res://assets/images/portraits/rusk.png"
const P_SOREN: String = "res://assets/images/portraits/soren.png"
const P_GALEN: String = "res://assets/images/portraits/galen.png"
const P_GRIMJAW: String = "res://assets/images/portraits/boss_grimjaw.png"
const P_PATRIARCH: String = "res://assets/images/portraits/boss_patriarch.png"
const P_MALAKOR: String = "res://assets/images/portraits/boss_malakor.png"

const COL_GOLD: Color = Color(0.95, 0.80, 0.34)
const COL_CYAN: Color = Color(0.35, 0.91, 1.00)
const COL_EMERALD: Color = Color(0.32, 0.94, 0.60)
const COL_SAGE: Color = Color(0.56, 0.91, 0.69)
const COL_VIOLET: Color = Color(0.75, 0.53, 1.00)
const COL_EMBER: Color = Color(1.00, 0.50, 0.16)
const COL_TOXIC: Color = Color(0.32, 0.96, 0.42)
const COL_CRIMSON: Color = Color(0.96, 0.28, 0.30)
const COL_WARP: Color = Color(0.92, 0.31, 0.91)

const VALID_SFX: Array[String] = [
	"", "play_turn_horn", "play_explosion", "play_orbital_drop", "play_psychic",
	"play_heal", "play_plasma", "play_bolter", "play_melee", "play_victory", "play_defeat"
]

const VALID_VFX: Array[String] = [
	"", "explosion", "psychic", "drop_pod", "heal",
	"orbital_lance", "plasma_shot", "bolter_burst", "thermal_vent"
]

const THEATER_ORDER: Array[String] = [
	"prologue",
	"op1_intro", "op1_mid_bases", "op1_victory",
	"op2_intro", "op2_mid_beacon", "op2_victory",
	"op3_intro", "op3_mid_cipher", "op3_victory",
	"op4_intro", "op4_mid_relays", "op4_victory",
	"epilogue"
]


static func _sb_shot(
	speaker: String, role: String, portrait: String, color: Color, text: String,
	bg_path: String, bg_tint: Color, dur: float, sfx: String = ""
) -> Dictionary:
	return {
		"speaker": speaker, "role": role, "portrait": portrait, "color": color, "text": text,
		"bg": bg_path, "bg_tint": bg_tint, "dur": dur, "sfx": sfx, "vfx": "", "actor_anim": ""
	}


static func _shot_3d(
	focus: String, yaw: float, pitch: float, dist: float, zoom_to: float, drift: float, dur: float,
	speaker: String, role: String, portrait: String, color: Color, text: String,
	sfx: String = "", vfx: String = "", actor_anim: String = "", shake: float = 0.0
) -> Dictionary:
	return {
		"focus": focus, "yaw": yaw, "pitch": pitch, "dist": dist, "zoom_to": zoom_to,
		"drift": drift, "dur": dur,
		"speaker": speaker, "role": role, "portrait": portrait, "color": color, "text": text,
		"sfx": sfx, "vfx": vfx, "actor_anim": actor_anim, "shake": shake
	}


static func _build_scenes() -> Dictionary:
	return {
		"prologue": {
			"id": "prologue",
			"act_label": "PROLOGUE • SWORDFALL",
			"title": "THE ECHO OF CALIBAN",
			"subtitle": "STRIKE CRUISER SWORDFALL • BRIDGE ARCHIVE",
			"mode": "storyboard",
			"kind": "storyboard",
			"mission_idx": 0,
			"accent_color": COL_GOLD,
			"synopsis": "Strike Cruiser Swordfall intercepts an ancient First Legion cipher screaming from the fractured Caliban Echo Sector.",
			"speakers": ["Azrael Varro", "Galen", "Marek", "Rusk", "Soren"],
			"shots": [
				_sb_shot("Azrael Varro", "Strike Force Master", P_VARRO, COL_GOLD,
					"Caliban Echo Sector — dead border space, yet its astropathic choir screams our oldest cipher. Every brother seals his vox.",
					BG_WAR_ROOM, Color(0.10, 0.20, 0.24, 0.30), 4.2, "play_turn_horn"),
				_sb_shot("Codicier Galen", "Librarian of Interromancy", P_GALEN, COL_VIOLET,
					"I feel iron and ash behind that signal, Captain. A First Legion oath-key, twisted by warp-static and blood.",
					BG_WAR_ROOM, Color(0.24, 0.10, 0.34, 0.36), 4.0, "play_psychic"),
				_sb_shot("Apothecary Marek", "Inner Circle", P_MAREK, COL_EMERALD,
					"If even one traitor wears the dark plate of Caliban, the Chapter's secrets bleed into the dark. We answer alone.",
					BG_MAIN_MENU, Color(0.06, 0.18, 0.12, 0.30), 4.0, ""),
				_sb_shot("Sergeant Rusk", "Ravenwing Shadowblade", P_RUSK, COL_CYAN,
					"Ork scrap-fleets already swarm the outer ridge at Ashen Landing. They are digging too deep for greenskins.",
					BG_MAIN_MENU, Color(0.24, 0.10, 0.06, 0.32), 3.8, ""),
				_sb_shot("Brother Soren", "Heavy Intercessor", P_SOREN, COL_SAGE,
					"Then let our heavy bolters clear the gate. Drop pods are armed, Captain — say the word and Swordfall strikes.",
					BG_WAR_ROOM, Color(0.18, 0.16, 0.08, 0.32), 4.0, "play_orbital_drop"),
			]
		},
		"op1_intro": {
			"id": "op1_intro",
			"act_label": "ACT I • ASHEN LANDING",
			"title": "OPERATION I • ASHEN LANDING",
			"subtitle": "CALIBAN ECHO SECTOR • MAGMA RIDGE",
			"mode": "3d",
			"kind": "intro",
			"mission_idx": 0,
			"accent_color": COL_EMBER,
			"synopsis": "The strike team drops onto the magma ridge facing Warboss Grimjaw and three fortified Ork bastions.",
			"speakers": ["Azrael Varro", "Iolan", "Warboss Grimjaw", "Rusk"],
			"shots": [
				_shot_3d("overview", 36.0, -38.0, 27.5, 25.0, -0.07, 3.0,
					"Azrael Varro", "Strike Force Master", P_VARRO, COL_CYAN,
					"Ashen Landing confirmed. Three fortified Ork bastions choke the magma ridge — breach the bridges and shatter their line.",
					"play_turn_horn"),
				_shot_3d("hero:iolan", 52.0, -24.0, 12.8, 11.4, -0.05, 2.8,
					"Brother Iolan", "Hellblaster Purifier", P_IOLAN, COL_CYAN,
					"Heat signatures spiking across the chasm. Plasma coils singing green — say when, Captain, and I'll melt their scrap!",
					"play_plasma", "plasma_shot", "shoot"),
				_shot_3d("boss", -38.0, -24.0, 12.6, 10.8, 0.07, 3.3,
					"Warboss Grimjaw", "Ork Warlord", P_GRIMJAW, COL_EMBER,
					"WAAAGH! Shiny beakies dropped straight into da furnace! Da black-armored git paid good teef for dis ridge — crump 'em all!",
					"play_explosion", "explosion", "melee", 0.30),
				_shot_3d("landmark", -36.0, -26.0, 14.5, 13.2, 0.06, 2.9,
					"Sergeant Rusk", "Ravenwing Shadowblade", P_RUSK, COL_CYAN,
					"Did you hear him? 'Black-armored git.' Focus those fuel bastions first — break their supply and cut Grimjaw off!",
					"play_bolter", "bolter_burst"),
				_shot_3d("squad", 48.0, -25.0, 13.2, 11.8, -0.05, 2.8,
					"Azrael Varro", "Strike Force Master", P_VARRO, COL_GOLD,
					"Sons of the Lion — hold discipline and take the high ground. No mercy, no retreat!",
					"play_orbital_drop", "drop_pod"),
			]
		},
		"op1_mid_bases": {
			"id": "op1_mid_bases",
			"act_label": "ACT I • TURNING POINT",
			"title": "THE BLACK-ARMORED PAYMASTER",
			"subtitle": "MID-BATTLE INTERCEPT • ASHEN LANDING",
			"mode": "3d",
			"kind": "mid",
			"mission_idx": 0,
			"accent_color": COL_EMBER,
			"synopsis": "As the Ork ridge crumbles, Grimjaw inadvertently reveals a hooded traitor bribed his WAAAGH!",
			"speakers": ["Warboss Grimjaw", "Marek", "Azrael Varro"],
			"shots": [
				_shot_3d("boss", -118.0, -21.0, 12.8, 11.0, 0.08, 3.2,
					"Warboss Grimjaw", "Ork Warlord", P_GRIMJAW, COL_EMBER,
					"Grr! My proppa burna-forts! Dat sneaky hood-boy promised his dark-steel shiny shootas would fry yer tin-cans!",
					"play_explosion", "explosion", "melee", 0.28),
				_shot_3d("hero:marek", 44.0, -23.0, 12.6, 11.4, -0.05, 2.9,
					"Apothecary Marek", "Inner Circle", P_MAREK, COL_EMERALD,
					"Hooded... dark steel. Captain, that is no rogue merchant. An agent of the Fallen supplied this WAAAGH!",
					"play_heal", "heal", "cast"),
				_shot_3d("hero:azrael_varro", 50.0, -24.0, 12.4, 11.2, 0.05, 2.7,
					"Azrael Varro", "Strike Force Master", P_VARRO, COL_GOLD,
					"Then silence the brute before another word slips into open vox. Break Grimjaw and seize his ridge!",
					"play_turn_horn"),
			]
		},
		"op1_victory": {
			"id": "op1_victory",
			"act_label": "ACT I • AFTERMATH",
			"title": "ASHEN RIDGE PURGED",
			"subtitle": "OPERATION I COMPLETE",
			"mode": "3d",
			"kind": "victory",
			"mission_idx": 0,
			"accent_color": COL_GOLD,
			"synopsis": "Grimjaw falls and the ridge is secured — until cold xenos clicks echo upward from Sub-Sector IX.",
			"speakers": ["Azrael Varro", "Iolan"],
			"shots": [
				_shot_3d("squad", 44.0, -22.0, 12.5, 11.2, 0.12, 3.1,
					"Azrael Varro", "Strike Force Master", P_VARRO, COL_GOLD,
					"Grimjaw is dust and the ash ridge burns under our banner. Swordfall confirms the surface perimeter clear.",
					"play_victory", "heal", "cast"),
				_shot_3d("hero:iolan", 54.0, -24.0, 12.2, 11.0, -0.08, 3.0,
					"Brother Iolan", "Hellblaster Purifier", P_IOLAN, COL_CYAN,
					"Bad news beneath the grates, Captain — cold xenos clicks rising from Sub-Sector IX. We're dropping into the Hive Catacombs.",
					"play_psychic"),
			]
		},
		"op1_defeat": {
			"id": "op1_defeat",
			"act_label": "ACT I • FALLEN",
			"title": "RIDGE LOST",
			"subtitle": "OPERATION I FAILED",
			"mode": "3d",
			"kind": "defeat",
			"mission_idx": 0,
			"accent_color": COL_CRIMSON,
			"synopsis": "Warboss Grimjaw claims the magma ridge.",
			"speakers": ["Warboss Grimjaw"],
			"shots": [
				_shot_3d("squad", 28.0, -48.0, 30.0, 32.0, -0.06, 3.6,
					"Warboss Grimjaw", "Ork Warlord", P_GRIMJAW, COL_CRIMSON,
					"Ha! Too slow, beakies! Da magma ridge stays red for da WAAAGH!",
					"play_defeat", "explosion"),
			]
		},
		"op2_intro": {
			"id": "op2_intro",
			"act_label": "ACT II • HIVE CATACOMBS",
			"title": "OPERATION II • HIVE CATACOMBS",
			"subtitle": "SUB-SECTOR IX • TOXIC CONDUITS",
			"mode": "3d",
			"kind": "intro",
			"mission_idx": 1,
			"accent_color": COL_TOXIC,
			"synopsis": "Below the ash ridge, acid catwalks lead straight into a Genestealer brood nest guarded by the Patriarch.",
			"speakers": ["Iolan", "Marek", "Broodlord Patriarch", "Rusk"],
			"shots": [
				_shot_3d("overview", 38.0, -36.0, 27.0, 24.5, -0.07, 2.9,
					"Brother Iolan", "Hellblaster Purifier", P_IOLAN, COL_CYAN,
					"Acid vents boiling beneath the catwalks, bio-slime thick on the steel. Stay tight — these shadows hunt in packs.",
					"play_turn_horn"),
				_shot_3d("hero:marek", 46.0, -24.0, 12.6, 11.4, 0.05, 2.8,
					"Apothecary Marek", "Inner Circle", P_MAREK, COL_EMERALD,
					"My narthecium flags Imperial promethium mixed inside the spore haze. This infestation didn't arrive by accident.",
					"play_heal", "heal", "cast"),
				_shot_3d("boss", -132.0, -22.0, 13.8, 11.8, 0.08, 3.2,
					"Broodlord Patriarch", "Hive Apex", P_PATRIARCH, COL_TOXIC,
					"...Old iron, fresh gene-seed... The master in black promised us a feast beneath the vaulted dark...",
					"play_psychic", "psychic", "cast", 0.22),
				_shot_3d("hero:rusk", 52.0, -24.0, 12.8, 11.6, -0.05, 2.7,
					"Sergeant Rusk", "Ravenwing Shadowblade", P_RUSK, COL_CYAN,
					"Brood-kin flanking every narrow span. Guard your corners and keep sightlines down the grates.",
					"play_bolter", "bolter_burst"),
				_shot_3d("squad", 48.0, -25.0, 13.0, 11.6, -0.05, 2.8,
					"Brother Iolan", "Hellblaster Purifier", P_IOLAN, COL_TOXIC,
					"Shatter that Synaptic Beacon and roast the Patriarch. Coils hot — purge the hive clean!",
					"play_plasma", "thermal_vent"),
			]
		},
		"op2_mid_beacon": {
			"id": "op2_mid_beacon",
			"act_label": "ACT II • TURNING POINT",
			"title": "CALIBANITE RUNES",
			"subtitle": "MID-BATTLE INTERCEPT • HIVE CATACOMBS",
			"mode": "3d",
			"kind": "mid",
			"mission_idx": 1,
			"accent_color": COL_TOXIC,
			"synopsis": "Pre-Heresy Calibanite runes inside the Synaptic Beacon prove the xenos were lured as a living shield.",
			"speakers": ["Marek", "Broodlord Patriarch", "Azrael Varro"],
			"shots": [
				_shot_3d("landmark", -34.0, -25.0, 13.5, 12.0, 0.07, 3.0,
					"Apothecary Marek", "Inner Circle", P_MAREK, COL_EMERALD,
					"By the Lion — the Synaptic Beacon core is wired with pre-Heresy Calibanite runes! A human hand built this lure!",
					"play_psychic", "psychic"),
				_shot_3d("boss", -128.0, -22.0, 12.8, 11.2, -0.08, 2.8,
					"Broodlord Patriarch", "Hive Apex", P_PATRIARCH, COL_TOXIC,
					"...The leash snaps! Tear their bone-white armor from their backs!",
					"play_psychic", "psychic", "cast", 0.24),
				_shot_3d("hero:azrael_varro", 46.0, -24.0, 12.4, 11.2, 0.05, 2.8,
					"Azrael Varro", "Strike Force Master", P_VARRO, COL_GOLD,
					"It was a living shield protecting the Basilica above. Sever the Patriarch now and take the upper stairs!",
					"play_turn_horn"),
			]
		},
		"op2_victory": {
			"id": "op2_victory",
			"act_label": "ACT II • AFTERMATH",
			"title": "BROOD-LINK SEVERED",
			"subtitle": "OPERATION II COMPLETE",
			"mode": "3d",
			"kind": "victory",
			"mission_idx": 1,
			"accent_color": COL_EMERALD,
			"synopsis": "With the Patriarch dead, Marek traces the beacon's carrier signal up into the Gothic Basilica.",
			"speakers": ["Iolan", "Marek"],
			"shots": [
				_shot_3d("squad", 44.0, -22.0, 12.6, 11.2, 0.12, 3.0,
					"Brother Iolan", "Hellblaster Purifier", P_IOLAN, COL_GOLD,
					"The brood-link shatters and the shriek goes quiet. These catacombs will burn sterile by dawn.",
					"play_victory", "thermal_vent"),
				_shot_3d("hero:marek", 52.0, -24.0, 12.4, 11.2, -0.06, 3.0,
					"Apothecary Marek", "Inner Circle", P_MAREK, COL_EMERALD,
					"Carrier wave isolated — the rune-signal terminates directly inside the Gothic Basilica's high altar.",
					"play_turn_horn", "heal"),
			]
		},
		"op2_defeat": {
			"id": "op2_defeat",
			"act_label": "ACT II • FALLEN",
			"title": "CONSUMED BY THE HIVE",
			"subtitle": "OPERATION II FAILED",
			"mode": "3d",
			"kind": "defeat",
			"mission_idx": 1,
			"accent_color": COL_CRIMSON,
			"synopsis": "The Broodlord reclaims Sub-Sector IX.",
			"speakers": ["Broodlord Patriarch"],
			"shots": [
				_shot_3d("squad", 28.0, -48.0, 30.0, 32.0, -0.06, 3.6,
					"Broodlord Patriarch", "Hive Apex", P_PATRIARCH, COL_CRIMSON,
					"...Biomass reclaimed. The catacombs belong to the Hive...",
					"play_defeat", "psychic"),
			]
		},
		"op3_intro": {
			"id": "op3_intro",
			"act_label": "ACT III • GOTHIC BASILICA",
			"title": "OPERATION III • GOTHIC BASILICA",
			"subtitle": "GRAND NAVE • FALLEN CIPHER",
			"mode": "3d",
			"kind": "intro",
			"mission_idx": 2,
			"accent_color": COL_GOLD,
			"synopsis": "Ascend the marble nave past Heretic Astartes pickets to recover the Fallen Cipher from the high altar.",
			"speakers": ["Marek", "Rusk", "Soren", "Azrael Varro"],
			"shots": [
				_shot_3d("overview", 34.0, -36.0, 27.0, 24.5, -0.06, 2.9,
					"Apothecary Marek", "Inner Circle", P_MAREK, COL_GOLD,
					"The Grand Nave. Dust, shattered saints, and the Fallen Cipher waiting upon the high altar above those stairs.",
					"play_turn_horn"),
				_shot_3d("hero:rusk", 50.0, -24.0, 12.6, 11.4, -0.06, 2.8,
					"Sergeant Rusk", "Ravenwing Shadowblade", P_RUSK, COL_CYAN,
					"Heretic Astartes entrenched across both flanks — Havocs watching the center aisle. Smoke and speed keep us breathing.",
					"play_bolter", "bolter_burst"),
				_shot_3d("hero:soren", 44.0, -24.0, 12.8, 11.6, 0.05, 2.7,
					"Brother Soren", "Heavy Intercessor", P_SOREN, COL_SAGE,
					"Give me the marble colonnades and I'll anchor the nave. Nothing crosses my firing lane alive.",
					"play_bolter"),
				_shot_3d("landmark", -34.0, -26.0, 14.5, 12.8, 0.07, 2.9,
					"Azrael Varro", "Strike Force Master", P_VARRO, COL_VIOLET,
					"Whoever left that reliquary wants our brothers to read it. Stay sharp — it smells like a trap woven from regret.",
					"play_psychic", "psychic"),
				_shot_3d("squad", 48.0, -25.0, 13.0, 11.6, -0.05, 2.7,
					"Azrael Varro", "Strike Force Master", P_VARRO, COL_GOLD,
					"Take the Cipher and fight straight to the extraction pads. Two brothers clear seals our prize!",
					"play_orbital_drop"),
			]
		},
		"op3_mid_cipher": {
			"id": "op3_mid_cipher",
			"act_label": "ACT III • REVELATION",
			"title": "THE NAME OF THE TRAITOR",
			"subtitle": "MID-BATTLE INTERCEPT • FALLEN CIPHER",
			"mode": "3d",
			"kind": "mid",
			"mission_idx": 2,
			"accent_color": COL_GOLD,
			"synopsis": "Decrypting the Fallen Cipher unveils the mastermind hiding inside the Warp Sanctum: Malakor.",
			"speakers": ["Marek", "Azrael Varro", "Rusk"],
			"shots": [
				_shot_3d("hero:marek", 44.0, -22.0, 12.4, 11.0, 0.06, 3.0,
					"Apothecary Marek", "Inner Circle", P_MAREK, COL_GOLD,
					"Cipher unlocked! Read that name, Captain... Malakor. Veteran Sergeant of the old Order on Caliban.",
					"play_psychic", "heal", "cast"),
				_shot_3d("hero:azrael_varro", 52.0, -23.0, 12.4, 11.0, -0.05, 2.9,
					"Azrael Varro", "Strike Force Master", P_VARRO, COL_GOLD,
					"Malakor survived the breaking... and built the Warp Sanctum to broadcast our shame across the sector.",
					"play_turn_horn"),
				_shot_3d("hero:rusk", 48.0, -24.0, 12.8, 11.6, 0.07, 2.7,
					"Sergeant Rusk", "Ravenwing Shadowblade", P_RUSK, COL_CYAN,
					"Save the eulogy for Swordfall! Heretics closing from the arches — sprint to the extraction pad now!",
					"play_bolter", "bolter_burst"),
			]
		},
		"op3_victory": {
			"id": "op3_victory",
			"act_label": "ACT III • AFTERMATH",
			"title": "CIPHER EXTRACTED",
			"subtitle": "OPERATION III COMPLETE",
			"mode": "3d",
			"kind": "victory",
			"mission_idx": 2,
			"accent_color": COL_GOLD,
			"synopsis": "With the Cipher sealed aboard Swordfall, orbital drop coordinates lock onto the Rift Heart.",
			"speakers": ["Marek", "Azrael Varro"],
			"shots": [
				_shot_3d("squad", 44.0, -22.0, 12.4, 11.2, 0.12, 3.0,
					"Apothecary Marek", "Inner Circle", P_MAREK, COL_GOLD,
					"Cipher sealed in triple-warded lead. The Chapter's honor leaves this basilica unbroken.",
					"play_victory", "heal"),
				_shot_3d("hero:azrael_varro", 52.0, -24.0, 12.2, 11.0, -0.06, 3.0,
					"Azrael Varro", "Strike Force Master", P_VARRO, COL_CYAN,
					"Coordinates decoded — the Warp Sanctum awaits. Swordfall, plot final orbital insertion over the Rift Heart.",
					"play_turn_horn"),
			]
		},
		"op3_defeat": {
			"id": "op3_defeat",
			"act_label": "ACT III • FALLEN",
			"title": "NAVE OVERRUN",
			"subtitle": "OPERATION III FAILED",
			"mode": "3d",
			"kind": "defeat",
			"mission_idx": 2,
			"accent_color": COL_CRIMSON,
			"synopsis": "The strike team is forced back from the Gothic Basilica.",
			"speakers": ["Rusk"],
			"shots": [
				_shot_3d("squad", 28.0, -48.0, 30.0, 32.0, -0.06, 3.6,
					"Sergeant Rusk", "Ravenwing Shadowblade", P_RUSK, COL_CRIMSON,
					"Fall back... the nave is overrun. Seal the crypt — we return with orbital fire.",
					"play_defeat"),
			]
		},
		"op4_intro": {
			"id": "op4_intro",
			"act_label": "ACT IV • WARP SANCTUM",
			"title": "OPERATION IV • WARP SANCTUM",
			"subtitle": "THE RIFT HEART • FINAL RECKONING",
			"mode": "3d",
			"kind": "intro",
			"mission_idx": 3,
			"accent_color": COL_WARP,
			"synopsis": "Across obsidian spans over the screaming abyss, Azrael Varro confronts Fallen Lord Malakor.",
			"speakers": ["Galen", "Fallen Lord Malakor", "Azrael Varro", "Soren"],
			"shots": [
				_shot_3d("overview", 34.0, -36.0, 27.0, 24.5, -0.06, 2.9,
					"Codicier Galen", "Librarian of Interromancy", P_GALEN, COL_VIOLET,
					"The veil is ripping open above the obsidian spans! Shatter both Warp Relays before the Rift swallows this world.",
					"play_turn_horn"),
				_shot_3d("boss", -128.0, -21.0, 13.6, 11.4, 0.08, 3.3,
					"Fallen Lord Malakor", "Lord of Betrayal", P_MALAKOR, COL_WARP,
					"At last, my 'brothers' climb out of the dark to kneel. Do you still guard the lie they carved on Caliban?",
					"play_psychic", "psychic", "cast", 0.25),
				_shot_3d("hero:azrael_varro", 48.0, -23.0, 12.6, 11.2, -0.05, 3.0,
					"Azrael Varro", "Strike Force Master", P_VARRO, COL_GOLD,
					"The only lie here is your treason, Malakor. Ten thousand years of hiding end upon this bridge.",
					"play_orbital_drop", "orbital_lance", "", 0.28),
				_shot_3d("hero:soren", 46.0, -24.0, 12.8, 11.6, 0.05, 2.7,
					"Brother Soren", "Heavy Intercessor", P_SOREN, COL_SAGE,
					"Both Relay pylons locked in crossfire range. Feed the plasma, break his shields, hold the stones!",
					"play_bolter", "bolter_burst"),
				_shot_3d("squad", 48.0, -24.0, 12.8, 11.4, -0.05, 2.9,
					"Azrael Varro", "Strike Force Master", P_VARRO, COL_GOLD,
					"For the Lion and the Unforgiven — purge the relays, and EXECUTE THE BETRAYER!",
					"play_turn_horn"),
			]
		},
		"op4_mid_relays": {
			"id": "op4_mid_relays",
			"act_label": "ACT IV • CLIMAX",
			"title": "THE SILENCE OF THE LION",
			"subtitle": "MID-BATTLE CLIMAX • WARP SANCTUM",
			"mode": "3d",
			"kind": "mid",
			"mission_idx": 3,
			"accent_color": COL_WARP,
			"synopsis": "Malakor cries out over Caliban's ruin; Galen and Varro answer with Interromancy and cold steel.",
			"speakers": ["Fallen Lord Malakor", "Galen", "Azrael Varro"],
			"shots": [
				_shot_3d("boss", -124.0, -20.0, 12.6, 10.8, 0.08, 3.2,
					"Fallen Lord Malakor", "Lord of Betrayal", P_MALAKOR, COL_WARP,
					"Enough! Our world shattered while your golden Lion slept! Why do you forgive silence and condemn truth?",
					"play_psychic", "psychic", "melee", 0.30),
				_shot_3d("hero:galen", 46.0, -22.0, 12.4, 11.0, -0.06, 2.9,
					"Codicier Galen", "Librarian of Interromancy", P_GALEN, COL_VIOLET,
					"Because truth without duty is merely poison! Feel the weight of Interromancy, traitor!",
					"play_psychic", "psychic", "cast"),
				_shot_3d("hero:azrael_varro", 52.0, -23.0, 12.2, 10.8, 0.06, 2.7,
					"Azrael Varro", "Strike Force Master", P_VARRO, COL_GOLD,
					"Your judgment is not absolution, Malakor. It is steel. Finish him, brothers!",
					"play_melee"),
			]
		},
		"op4_victory": {
			"id": "op4_victory",
			"act_label": "ACT IV • JUDGMENT",
			"title": "THE RIFT COLLAPSES",
			"subtitle": "OPERATION IV COMPLETE",
			"mode": "3d",
			"kind": "victory",
			"mission_idx": 3,
			"accent_color": COL_GOLD,
			"synopsis": "Malakor falls silent and the Warp Rift collapses inward over the obsidian sanctum.",
			"speakers": ["Azrael Varro", "Galen"],
			"shots": [
				_shot_3d("squad", 44.0, -22.0, 12.2, 11.0, 0.12, 3.2,
					"Azrael Varro", "Strike Force Master", P_VARRO, COL_GOLD,
					"Malakor falls silent and the screaming rift collapses inward. Every echo of treason is extinguished.",
					"play_victory", "orbital_lance", "execute", 0.25),
				_shot_3d("hero:galen", 52.0, -24.0, 12.4, 11.2, -0.08, 3.0,
					"Codicier Galen", "Librarian of Interromancy", P_GALEN, COL_VIOLET,
					"The warp storm clears over the bridges. Swordfall awaits above the ash — take us home, Captain.",
					"play_heal", "heal"),
			]
		},
		"op4_defeat": {
			"id": "op4_defeat",
			"act_label": "ACT IV • FALLEN",
			"title": "CLAIMED BY THE WARP",
			"subtitle": "OPERATION IV FAILED",
			"mode": "3d",
			"kind": "defeat",
			"mission_idx": 3,
			"accent_color": COL_CRIMSON,
			"synopsis": "Fallen Lord Malakor prevails inside the Rift Heart.",
			"speakers": ["Fallen Lord Malakor"],
			"shots": [
				_shot_3d("squad", 28.0, -48.0, 30.0, 32.0, -0.06, 3.6,
					"Fallen Lord Malakor", "Lord of Betrayal", P_MALAKOR, COL_CRIMSON,
					"The Lion sleeps... and the screaming Warp claims his blind sons!",
					"play_defeat", "psychic"),
			]
		},
		"epilogue": {
			"id": "epilogue",
			"act_label": "EPILOGUE • SWORDFALL",
			"title": "FOR TOMORROW YOU DIE",
			"subtitle": "CAMPAIGN FINALE • CALIBAN ECHO ARCHIVE",
			"mode": "storyboard",
			"kind": "storyboard",
			"mission_idx": 3,
			"accent_color": COL_GOLD,
			"synopsis": "Aboard Swordfall, the Cipher enters the vaults of The Rock — and the First Legion returns to the shadows.",
			"speakers": ["Azrael Varro", "Marek", "Galen", "Iolan"],
			"shots": [
				_sb_shot("Azrael Varro", "Strike Force Master", P_VARRO, COL_GOLD,
					"The Caliban Echo Sector falls quiet once more. No Imperial chart shall record what burned upon those obsidian bridges.",
					BG_WAR_ROOM, Color(0.18, 0.14, 0.06, 0.34), 4.2, "play_victory"),
				_sb_shot("Apothecary Marek", "Inner Circle", P_MAREK, COL_EMERALD,
					"Malakor's Cipher enters the Rock's vaults tonight. The gene-seed of every fallen brother returns whole to the Inner Circle.",
					BG_WAR_ROOM, Color(0.06, 0.18, 0.14, 0.32), 4.0, ""),
				_sb_shot("Codicier Galen", "Librarian of Interromancy", P_GALEN, COL_VIOLET,
					"Yet I hear other chimes beyond the Great Rift — faint, fractured, waiting for dark green armor to answer.",
					BG_MAIN_MENU, Color(0.18, 0.08, 0.28, 0.36), 4.0, "play_psychic"),
				_sb_shot("Brother Iolan", "Hellblaster Purifier", P_IOLAN, COL_CYAN,
					"Let them wait in the dark. Repent — for tomorrow you die. Swordfall, break orbit. The Lion's crusade never ends.",
					BG_MAIN_MENU, Color(0.06, 0.16, 0.22, 0.28), 4.6, "play_turn_horn"),
			]
		}
	}


static func get_scene(scene_id: String) -> Dictionary:
	var all_scenes: Dictionary = _build_scenes()
	if all_scenes.has(scene_id):
		return (all_scenes[scene_id] as Dictionary).duplicate(true)
	return {}


static func get_all_scene_ids() -> Array[String]:
	var ids: Array[String] = []
	for k: Variant in _build_scenes().keys():
		ids.append(str(k))
	return ids


static func get_theater_catalog() -> Array[Dictionary]:
	var all_scenes: Dictionary = _build_scenes()
	var list: Array[Dictionary] = []
	for sid: String in THEATER_ORDER:
		if all_scenes.has(sid):
			var sc: Dictionary = all_scenes[sid] as Dictionary
			list.append({
				"id": sid,
				"act_label": str(sc.get("act_label", "")),
				"title": str(sc.get("title", "")),
				"subtitle": str(sc.get("subtitle", "")),
				"mode": str(sc.get("mode", "3d")),
				"mission_idx": int(sc.get("mission_idx", 0)),
				"synopsis": str(sc.get("synopsis", "")),
				"speakers": (sc.get("speakers", []) as Array).duplicate(),
				"accent_color": sc.get("accent_color", COL_GOLD),
				"shot_count": (sc.get("shots", []) as Array).size()
			})
	return list


static func get_mission_scene_id(mission_idx: int, kind: String) -> String:
	var idx: int = clampi(mission_idx, 0, 3) + 1
	match kind:
		"intro":
			return "op%d_intro" % idx
		"mid":
			match idx:
				1: return "op1_mid_bases"
				2: return "op2_mid_beacon"
				3: return "op3_mid_cipher"
				_: return "op4_mid_relays"
		"victory":
			return "op%d_victory" % idx
		"defeat":
			return "op%d_defeat" % idx
		_:
			return "op%d_intro" % idx


static func get_debrief(mission_idx: int, victory: bool) -> Dictionary:
	if victory:
		match mission_idx:
			0:
				return {
					"speaker": "AZRAEL VARRO",
					"quote": "\"The magma ridge is silent — yet Grimjaw's talk of a hooded paymaster changes everything.\"",
					"next_hook": "NEXT LEAD: Sub-Sector IX — Hive Catacombs",
					"color": COL_EMBER
				}
			1:
				return {
					"speaker": "APOTHECARY MAREK",
					"quote": "\"Those Calibanite runes inside the Synaptic Beacon point straight up into the Gothic Basilica.\"",
					"next_hook": "NEXT LEAD: Grand Nave — Recover the Fallen Cipher",
					"color": COL_TOXIC
				}
			2:
				return {
					"speaker": "AZRAEL VARRO",
					"quote": "\"The Cipher bears one name: Malakor. Ten thousand years of hiding end inside the Warp Sanctum.\"",
					"next_hook": "FINAL TARGET: The Rift Heart — Fallen Lord Malakor",
					"color": COL_GOLD
				}
			_:
				return {
					"speaker": "AZRAEL VARRO",
					"quote": "\"Malakor is silenced, the rift collapses, and Caliban's secret returns safely to the vaults of The Rock.\"",
					"next_hook": "CRUSADE COMPLETE — FOR THE LION!",
					"color": COL_GOLD
				}
	else:
		match mission_idx:
			0:
				return {
					"speaker": "WARBOSS GRIMJAW",
					"quote": "\"Ha! Too slow, beakies! Da ridge burns red for da WAAAGH!\"",
					"next_hook": "TACTICAL NOTE: Shatter bases & focus Stun Executions for +1 Squad AP.",
					"color": COL_CRIMSON
				}
			1:
				return {
					"speaker": "BROODLORD PATRIARCH",
					"quote": "\"...Biomass reclaimed. The catacombs belong to the Hive...\"",
					"next_hook": "TACTICAL NOTE: Hold chokepoints with Overwatch & Mind Worm.",
					"color": COL_CRIMSON
				}
			2:
				return {
					"speaker": "SERGEANT RUSK",
					"quote": "\"Fall back... the nave is overrun. We return with orbital fire.\"",
					"next_hook": "TACTICAL NOTE: Use Shroud Smoke & extract two brothers once Cipher is claimed.",
					"color": COL_CRIMSON
				}
			_:
				return {
					"speaker": "FALLEN LORD MALAKOR",
					"quote": "\"The Lion sleeps... and the screaming Warp claims his blind sons!\"",
					"next_hook": "TACTICAL NOTE: Break both Warp Relays and chain Aversion Hex + Force Strike.",
					"color": COL_CRIMSON
				}


static func get_codex_story_chapters() -> Array[Dictionary]:
	return [
		{
			"badge": "ACT I",
			"title": "Ashen Landing — The Black-Armored Paymaster",
			"color": COL_EMBER,
			"body": "Summoned by a First Legion cipher echoing across Caliban Echo Sector, Strike Cruiser Swordfall launches its Fourth Company vanguard onto Ashen Landing. Warboss Grimjaw's three fuel bastions fall to plasma and boltfire — revealing that a hooded warrior in dark plate bribed the Ork WAAAGH! to bury something below."
		},
		{
			"badge": "ACT II",
			"title": "Hive Catacombs — The Living Shield",
			"color": COL_TOXIC,
			"body": "Descending into acid-choked Sub-Sector IX, Brother Iolan and Apothecary Marek shatter the Hive's Synaptic Beacon and slay the Broodlord Patriarch. Embedded inside the alien spire lie pre-Heresy Calibanite runes: the Tyranid swarm was deliberately lured as a shield beneath the Basilica."
		},
		{
			"badge": "ACT III",
			"title": "Gothic Basilica — The Fallen Cipher",
			"color": COL_GOLD,
			"body": "Against Heretic Astartes and Havoc crossfire, the squad ascends the marble Grand Nave to claim the Fallen Cipher. Decrypting it unveils the ghost behind the sector's ruin — Malakor, a veteran of shattered Caliban waiting inside the Rift Heart."
		},
		{
			"badge": "ACT IV",
			"title": "Warp Sanctum — Judgment at the Rift Heart",
			"color": COL_WARP,
			"body": "Across obsidian spans hanging above the Warp abyss, Codicier Galen tears down the Twin Relays while Azrael Varro meets Fallen Lord Malakor blade to blade. With Malakor silenced and the Cipher sealed inside The Rock's vaults, Swordfall breaks orbit into the Imperium Nihilus."
		}
	]
