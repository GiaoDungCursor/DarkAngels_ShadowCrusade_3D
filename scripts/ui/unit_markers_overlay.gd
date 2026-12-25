class_name UnitMarkersOverlay
extends Control

const STATUS_TAGS: Dictionary = {
	"burning": {"tag": "BRN", "col": Color(1.0, 0.50, 0.16)},
	"stunned": {"tag": "STN", "col": Color(0.42, 0.82, 1.0)},
	"suppressed": {"tag": "SUP", "col": Color(1.0, 0.78, 0.24)},
	"hexed": {"tag": "HEX", "col": Color(0.76, 0.40, 1.0)},
	"overwatch": {"tag": "OW", "col": Color(0.98, 0.86, 0.36)},
	"litany": {"tag": "LIT", "col": Color(0.98, 0.80, 0.28)},
	"stimm": {"tag": "STM", "col": Color(0.42, 1.0, 0.68)}
}

var _engine: BattleEngine = null
var _camera_rig: Node = null
var _camera_direct: Camera3D = null
var _actors: Dictionary = {}
var _floating_texts: Array[Dictionary] = []
var _pulse_time: float = 0.0
var _font: Font = null
var _header_font: Font = null


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)
	_font = GothicStyle.get_ui_font()
	_header_font = GothicStyle.get_header_font()


func setup(engine: BattleEngine, camera_rig: Node, actors: Dictionary = {}) -> void:
	_engine = engine
	_camera_rig = camera_rig
	_camera_direct = camera_rig as Camera3D if camera_rig is Camera3D else null
	_actors = actors
	queue_redraw()


func update_markers() -> void:
	queue_redraw()


func set_actors(actors: Dictionary) -> void:
	_actors = actors


func spawn_floating_text(world_pos: Vector3, text: String, color: Color, is_crit: bool = false) -> void:
	var stack_index: int = 0
	for existing: Dictionary in _floating_texts:
		var ep: Vector3 = existing.get("world_pos", Vector3.ZERO)
		if ep.distance_to(world_pos) < 2.2:
			stack_index += 1
	_floating_texts.append({
		"world_pos": world_pos + Vector3(randf_range(-0.18, 0.18), 0.35 + stack_index * 0.85, randf_range(-0.12, 0.12)),
		"text": text,
		"color": color,
		"is_crit": is_crit,
		"age": 0.0,
		"duration": 1.35 if is_crit else 1.15
	})


func _get_camera() -> Camera3D:
	if _camera_direct != null and is_instance_valid(_camera_direct):
		return _camera_direct
	if _camera_rig != null and is_instance_valid(_camera_rig):
		if _camera_rig.has_method("get_camera_3d"):
			return _camera_rig.call("get_camera_3d") as Camera3D
	return get_viewport().get_camera_3d()


func _process(delta: float) -> void:
	_pulse_time += delta
	var keep: Array[Dictionary] = []
	for ft: Dictionary in _floating_texts:
		var age: float = float(ft["age"]) + delta
		if age < float(ft["duration"]):
			ft["age"] = age
			keep.append(ft)
	_floating_texts = keep
	if visible and _engine != null:
		queue_redraw()


func _grid_to_world_pos(pos: Vector2i) -> Vector3:
	var elev: int = _engine.get_tile_elevation(pos) if _engine != null else 0
	var base: Vector3 = Vector3((float(pos.x) - 8.5) * 2.0, float(elev) * 0.95, (float(pos.y) - 6.5) * 2.0)
	var gd: Node = get_node_or_null("/root/GameData")
	if gd != null and gd.has_method("grid_to_world"):
		base = gd.call("grid_to_world", pos, elev) as Vector3
	return base


func _get_unit_head_pos(unit: Dictionary, is_hero: bool) -> Vector3:
	var uid: String = str(unit.get("uid", ""))
	if _actors.has(uid):
		var actor: Variant = _actors[uid]
		if actor != null and is_instance_valid(actor) and actor is Node:
			if (actor as Node).has_method("get_head_world_pos"):
				return (actor as Node).call("get_head_world_pos") as Vector3
			if actor is Node3D:
				return (actor as Node3D).global_position + Vector3(0.0, 3.25 if bool(unit.get("is_boss", false)) else 2.45, 0.0)
	var pos: Vector2i = unit.get("pos", Vector2i.ZERO)
	var base: Vector3 = _grid_to_world_pos(pos)
	var height: float = 3.25 if (not is_hero and bool(unit.get("is_boss", false))) else 2.45
	return base + Vector3(0.0, height, 0.0)


func _draw() -> void:
	if _engine == null:
		return
	var cam: Camera3D = _get_camera()
	if cam == null:
		return
	if _font == null:
		_font = GothicStyle.get_ui_font()
	if _header_font == null:
		_header_font = GothicStyle.get_header_font()

	var show_intents: bool = true
	if is_inside_tree() and has_node("/root/CampaignManager"):
		var s: Dictionary = get_node("/root/CampaignManager").get("settings") as Dictionary
		show_intents = bool(s.get("show_intents", true))

	var intent_by_uid: Dictionary = {}
	if show_intents:
		for intent: Dictionary in _engine.enemy_intents:
			intent_by_uid[str(intent.get("enemy_uid", ""))] = intent

	var bombed_turns: Dictionary = {}
	for b_var: Variant in _engine.planted_bombs:
		if not (b_var is Dictionary):
			continue
		var bomb: Dictionary = b_var as Dictionary
		var bpos_var: Variant = bomb.get("pos", null)
		if not (bpos_var is Vector2i):
			continue
		var bpos: Vector2i = bpos_var as Vector2i
		var tl: int = maxi(1, int(bomb.get("turns_left", 1)))
		if not bombed_turns.has(bpos) or tl < int(bombed_turns[bpos]):
			bombed_turns[bpos] = tl

	# Collect all screen-space markers to resolve overlaps cleanly!
	var items: Array[Dictionary] = []
	var drawn_bomb_tiles: Dictionary = {}

	for obj: Dictionary in _engine.objectives:
		if bool(obj.get("completed", false)):
			continue
		var obj_type: String = str(obj.get("type", ""))
		if obj_type != "base" and obj_type != "destroy_structure":
			continue
		var opos_var: Variant = obj.get("pos", null)
		if not (opos_var is Vector2i):
			continue
		var opos: Vector2i = opos_var as Vector2i
		var wp: Vector3 = _grid_to_world_pos(opos) + Vector3(0.0, 3.65, 0.0)
		if cam.is_position_behind(wp):
			continue
		var sp: Vector2 = cam.unproject_position(wp)
		if sp.x < -120.0 or sp.x > size.x + 120.0 or sp.y < -120.0 or sp.y > size.y + 120.0:
			continue
		var is_bombed: bool = bombed_turns.has(opos)
		if is_bombed:
			drawn_bomb_tiles[opos] = true
		items.append({
			"kind": "structure",
			"sp": sp,
			"h": 34.0,
			"obj": obj,
			"is_bombed": is_bombed,
			"bomb_turns": int(bombed_turns.get(opos, 1))
		})

	for e: Dictionary in _engine.enemies:
		if not bool(e.get("alive", false)):
			continue
		var wp: Vector3 = _get_unit_head_pos(e, false)
		if cam.is_position_behind(wp):
			continue
		var sp: Vector2 = cam.unproject_position(wp)
		if sp.x < -80.0 or sp.x > size.x + 80.0 or sp.y < -80.0 or sp.y > size.y + 80.0:
			continue
		var e_uid: String = str(e.get("uid", ""))
		var is_exec: bool = _engine.is_enemy_executable(e)
		items.append({
			"kind": "enemy",
			"sp": sp,
			"h": 46.0 if bool(e.get("is_boss", false)) else (42.0 if is_exec else 32.0),
			"unit": e,
			"intent": intent_by_uid.get(e_uid, {})
		})

	for i: int in range(_engine.squad.size()):
		var h: Dictionary = _engine.squad[i]
		if not bool(h.get("alive", false)) or not bool(h.get("deployed", false)) or bool(h.get("extracted", false)):
			continue
		var wp: Vector3 = _get_unit_head_pos(h, true)
		if cam.is_position_behind(wp):
			continue
		var sp: Vector2 = cam.unproject_position(wp)
		if sp.x < -80.0 or sp.x > size.x + 80.0 or sp.y < -80.0 or sp.y > size.y + 80.0:
			continue
		items.append({
			"kind": "hero",
			"sp": sp,
			"h": 28.0,
			"unit": h,
			"slot_num": i + 1,
			"is_sel": (i == _engine.selected_hero_index)
		})

	# 2-pass bottom-to-top vertical de-overlap so HP bars & base headers never collide!
	items.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		return (a["sp"] as Vector2).y > (b["sp"] as Vector2).y
	)
	for _pass: int in range(2):
		for i: int in range(items.size()):
			var sp_i: Vector2 = items[i]["sp"] as Vector2
			var h_i: float = float(items[i]["h"])
			for j: int in range(i):
				var sp_j: Vector2 = items[j]["sp"] as Vector2
				var h_j: float = float(items[j]["h"])
				if absf(sp_i.x - sp_j.x) < 88.0:
					var min_gap: float = maxf(28.0, (h_i + h_j) * 0.56)
					if sp_i.y > sp_j.y - min_gap and sp_i.y <= sp_j.y + min_gap:
						sp_i.y = sp_j.y - min_gap
			# Clamp inside safe HUD play area so top bar doesn't hide pushed-up markers
			sp_i.y = maxf(76.0, sp_i.y)
			items[i]["sp"] = sp_i

	for item: Dictionary in items:
		var sp: Vector2 = item["sp"] as Vector2
		match str(item["kind"]):
			"structure":
				var obj: Dictionary = item["obj"] as Dictionary
				var hp: int = maxi(0, int(obj.get("hp", 0)))
				var max_hp: int = maxi(1, int(obj.get("max_hp", 1)))
				var label_raw: String = str(obj.get("label", "BASE" if str(obj.get("type", "")) == "base" else "NODE")).to_upper()
				if label_raw.contains("BEACON"):
					label_raw = "BEACON"
				var bar_title: String = "%s  %d/%d" % [label_raw, hp, max_hp]
				_draw_structure_hp_bar(sp, bar_title, hp, max_hp, bool(item["is_bombed"]))
				if bool(item["is_bombed"]):
					_draw_melta_badge(sp + Vector2(0.0, -34.0), int(item["bomb_turns"]))
			"enemy":
				_draw_enemy_marker(sp, item["unit"] as Dictionary, item["intent"] as Dictionary)
			"hero":
				_draw_hero_marker(sp, item["unit"] as Dictionary, int(item["slot_num"]), bool(item["is_sel"]))

	# Non-objective Melta bomb badges
	for bpos_key: Variant in bombed_turns.keys():
		var bpos: Vector2i = bpos_key as Vector2i
		if drawn_bomb_tiles.has(bpos):
			continue
		var wp_b: Vector3 = _grid_to_world_pos(bpos) + Vector3(0.0, 2.75, 0.0)
		if cam.is_position_behind(wp_b):
			continue
		var sp_b: Vector2 = cam.unproject_position(wp_b)
		if sp_b.x < -100.0 or sp_b.x > size.x + 100.0 or sp_b.y < -100.0 or sp_b.y > size.y + 100.0:
			continue
		_draw_melta_badge(sp_b, int(bombed_turns[bpos]))

	# Floating combat preview card next to hovered attack target
	_draw_floating_combat_preview(cam)

	# Floating combat numbers
	for ft: Dictionary in _floating_texts:
		var age: float = float(ft["age"])
		var dur: float = maxf(0.01, float(ft["duration"]))
		var t: float = clampf(age / dur, 0.0, 1.0)
		var is_crit: bool = bool(ft["is_crit"])
		var rise: float = 1.65 * (1.0 - pow(1.0 - t, 2.2))
		var wp: Vector3 = (ft["world_pos"] as Vector3) + Vector3(0.0, rise, 0.0)
		if cam.is_position_behind(wp):
			continue
		var sp: Vector2 = cam.unproject_position(wp)
		var col: Color = ft["color"] as Color
		var alpha: float = 1.0 if t < 0.65 else clampf(1.0 - (t - 0.65) / 0.35, 0.0, 1.0)
		var pop: float = 1.0
		if t < 0.16:
			pop = lerpf(1.45 if is_crit else 1.18, 1.0, t / 0.16)
		var fsize: int = int(round((22.0 if is_crit else 16.0) * pop))
		var txt: String = str(ft["text"])
		var txt_size: Vector2 = _header_font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize)
		var draw_pos: Vector2 = Vector2(sp.x - txt_size.x * 0.5, sp.y)
		draw_string(_header_font, draw_pos + Vector2(1.5, 1.5), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize, Color(0, 0, 0, alpha * 0.92))
		draw_string(_header_font, draw_pos, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize, Color(col.r, col.g, col.b, alpha))


func _draw_floating_combat_preview(cam: Camera3D) -> void:
	if _engine.phase != "squad" or _engine.mission_status != "active":
		return
	var hov: Vector2i = _engine.hovered_tile
	if not TacticalPathfinder.is_inside(hov):
		return
	var preview: Dictionary = _engine.preview_attack(hov)
	if preview.is_empty():
		return
	var wp: Vector3 = _grid_to_world_pos(hov) + Vector3(0.0, 2.2, 0.0)
	if cam.is_position_behind(wp):
		return
	var sp: Vector2 = cam.unproject_position(wp)
	var is_exec_preview: bool = bool(preview.get("can_execute", false))
	var card_w: float = 228.0 if is_exec_preview else 216.0
	var card_h: float = 68.0
	var cx: float = clampf(sp.x + 28.0, 218.0, size.x - card_w - 260.0)
	var cy: float = clampf(sp.y - 34.0, 70.0, size.y - card_h - 118.0)

	# Determine lethal / kill chance against enemy or structure
	var target_hp: int = 9999
	var is_boss_target: bool = false
	var e: Dictionary = _engine.get_enemy_at(hov)
	if not e.is_empty():
		target_hp = int(e.get("hp", 9999))
		is_boss_target = bool(e.get("is_boss", false))
	elif _engine.base_hp.has(hov):
		target_hp = int(_engine.base_hp[hov])
	else:
		for obj: Dictionary in _engine.objectives:
			if not bool(obj.get("completed", false)) and obj.get("pos", Vector2i(-99, -99)) == hov:
				target_hp = int(obj.get("hp", 9999))
				break
	var min_d: int = int(preview.get("min_dmg", 0))
	var max_d: int = int(preview.get("max_dmg", 0))
	var crit: int = int(preview.get("crit_chance", 0))
	var stun_d: int = int(preview.get("stun_damage", 0))
	var is_force: bool = bool(preview.get("force_strike", false))
	var is_lethal: bool = min_d >= target_hp
	var kill_chance: bool = (not is_lethal and max_d >= target_hp)

	var rect: Rect2 = Rect2(cx, cy, card_w, card_h)
	draw_rect(rect, Color(0.06, 0.04, 0.01, 0.95) if is_exec_preview else Color(0.03, 0.05, 0.06, 0.93), true)
	var border_col: Color = Color(1.0, 0.86, 0.20) if (is_exec_preview or is_lethal) else (GothicStyle.CYAN if is_force else GothicStyle.GOLD)
	draw_rect(rect, border_col, false, 2.2 if is_exec_preview else (1.8 if is_lethal else 1.2))

	if is_exec_preview:
		draw_string(_header_font, Vector2(cx + 10.0, cy + 21.0), "EXECUTE!", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(1.0, 0.90, 0.24))
		var eff_txt: String = ("%d TRUE DMG" % BattleEngine.EXECUTE_BOSS_DAMAGE) if is_boss_target else "INSTANT KILL"
		draw_string(_font, Vector2(cx + 10.0, cy + 40.0), "%s  •  +1 SQUAD AP" % eff_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 10, GothicStyle.IVORY)
		draw_string(_font, Vector2(cx + 10.0, cy + 57.0), "+1 CP  •  CLICK TO FINISH (1 AP)", HORIZONTAL_ALIGNMENT_LEFT, -1, 9, GothicStyle.CYAN)
		return

	var dmg_txt: String = "DMG %d–%d" % [min_d, max_d]
	draw_string(_header_font, Vector2(cx + 9.0, cy + 20.0), dmg_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color(1.0, 0.90, 0.28) if is_force else GothicStyle.AMBER)
	if is_lethal:
		draw_string(_font, Vector2(cx + card_w - 72.0, cy + 20.0), "LETHAL!", HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Color(1.0, 0.90, 0.30))
	elif is_force:
		draw_string(_font, Vector2(cx + card_w - 78.0, cy + 20.0), "FORCE +12", HORIZONTAL_ALIGNMENT_LEFT, -1, 9, GothicStyle.CYAN)
	elif kill_chance:
		draw_string(_font, Vector2(cx + card_w - 80.0, cy + 20.0), "KILL CHANCE", HORIZONTAL_ALIGNMENT_LEFT, -1, 9, Color(1.0, 0.62, 0.26))

	var meta_txt: String = "100%% HIT  •  CRIT %d%%  •  STUN +%d" % [crit, stun_d]
	draw_string(_font, Vector2(cx + 9.0, cy + 38.0), meta_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 10, GothicStyle.IVORY)

	var badges: String = ""
	if bool(preview.get("high_ground", false)):
		badges += "HIGH GROUND  "
	if bool(preview.get("is_flanking", false)):
		badges += "FLANKED"
	elif str(preview.get("cover_label", "")) == "In Cover":
		badges += "COVER -40%"
	else:
		badges += "OPEN"
	var b_col: Color = GothicStyle.GOLD_BRIGHT if bool(preview.get("high_ground", false)) else (GothicStyle.CYAN if bool(preview.get("is_flanking", false)) else GothicStyle.MUTED.lightened(0.2))
	draw_string(_font, Vector2(cx + 9.0, cy + 56.0), badges.strip_edges(), HORIZONTAL_ALIGNMENT_LEFT, -1, 9, b_col)


func _draw_hero_marker(sp: Vector2, h: Dictionary, slot_num: int, is_sel: bool) -> void:
	var bar_w: float = 68.0
	var bar_h: float = 7.0
	var x0: float = sp.x - bar_w * 0.5
	var y0: float = sp.y - 16.0

	if is_sel:
		var bob: float = sin(_pulse_time * 5.2) * 3.0
		var cy: float = y0 - 11.0 + bob
		var pts: PackedVector2Array = PackedVector2Array([
			Vector2(sp.x - 6.0, cy - 5.0),
			Vector2(sp.x + 6.0, cy - 5.0),
			Vector2(sp.x, cy + 2.0)
		])
		draw_colored_polygon(pts, GothicStyle.GOLD_BRIGHT)

	var pill_rect: Rect2 = Rect2(x0 - 16.0, y0 - 3.0, bar_w + 20.0, bar_h + 12.0)
	draw_rect(pill_rect, Color(0.03, 0.05, 0.05, 0.86), true)
	draw_rect(pill_rect, GothicStyle.GOLD_BRIGHT if is_sel else GothicStyle.GOLD_DARK, false, 1.5 if is_sel else 1.0)

	var num_txt: String = str(slot_num)
	draw_rect(Rect2(x0 - 15.0, y0 - 2.0, 13.0, bar_h + 10.0), Color(0.09, 0.24, 0.15, 0.95), true)
	draw_string(_font, Vector2(x0 - 11.5, y0 + 8.5), num_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 9, GothicStyle.GOLD_BRIGHT)

	var hp: int = maxi(0, int(h.get("hp", 0)))
	var max_hp: int = maxi(1, int(h.get("max_hp", 100)))
	var shield: int = maxi(0, int(h.get("shield", 0)))
	var total_cap: float = float(max_hp + shield)
	var hp_ratio: float = clampf(float(hp) / total_cap, 0.0, 1.0)
	var sh_ratio: float = clampf(float(shield) / total_cap, 0.0, 1.0 - hp_ratio)

	draw_rect(Rect2(x0 + 1.0, y0, bar_w - 2.0, bar_h), Color(0.08, 0.11, 0.10, 0.95), true)
	draw_rect(Rect2(x0 + 1.0, y0, (bar_w - 2.0) * hp_ratio, bar_h), Color(0.22, 0.82, 0.44, 0.96), true)
	if shield > 0:
		draw_rect(Rect2(x0 + 1.0 + (bar_w - 2.0) * hp_ratio, y0, (bar_w - 2.0) * sh_ratio, bar_h), GothicStyle.CYAN, true)

	var ap: int = int(h.get("ap", 0))
	var max_ap: int = maxi(3, int(h.get("max_ap", 3)))
	var pip_count: int = maxi(ap, max_ap)
	var pip_y: float = y0 + bar_h + 4.0
	for p_idx: int in range(pip_count):
		var px: float = x0 + 5.0 + float(p_idx) * 9.5
		var diamond: PackedVector2Array = PackedVector2Array([
			Vector2(px, pip_y - 3.0),
			Vector2(px + 3.2, pip_y),
			Vector2(px, pip_y + 3.0),
			Vector2(px - 3.2, pip_y)
		])
		var pip_col: Color = Color(0.22, 0.24, 0.22, 0.72)
		if p_idx < ap:
			pip_col = Color(0.32, 0.96, 1.0) if p_idx >= max_ap else GothicStyle.GOLD_BRIGHT
		draw_colored_polygon(diamond, pip_col)

	var sts: Dictionary = h.get("statuses", {}) as Dictionary
	if not sts.is_empty():
		_draw_status_chips(Vector2(x0 - 14.0, y0 - 15.0), sts)


func _draw_enemy_marker(sp: Vector2, e: Dictionary, intent: Dictionary) -> void:
	var is_boss: bool = bool(e.get("is_boss", false))
	var is_charged: bool = bool(intent.get("is_charged", false))
	var show_warn: bool = (not intent.is_empty()) and (is_charged or (bool(intent.get("is_engaged", false)) and bool(intent.get("can_attack_now", false))))

	var bar_w: float = 104.0 if is_boss else 58.0
	var bar_h: float = 9.0 if is_boss else 6.0
	var x0: float = sp.x - bar_w * 0.5
	var y0: float = sp.y - (20.0 if is_boss else 14.0)

	if is_boss:
		var bname: String = str(e.get("name", "BOSS")).to_upper()
		var ns: Vector2 = _header_font.get_string_size(bname, HORIZONTAL_ALIGNMENT_LEFT, -1, 10)
		var tag_rect: Rect2 = Rect2(sp.x - ns.x * 0.5 - 7.0, y0 - 16.0, ns.x + 14.0, 15.0)
		draw_rect(tag_rect, Color(0.12, 0.03, 0.04, 0.92), true)
		draw_rect(tag_rect, GothicStyle.GOLD, false, 1.0)
		draw_string(_header_font, Vector2(sp.x - ns.x * 0.5, y0 - 4.5), bname, HORIZONTAL_ALIGNMENT_LEFT, -1, 10, GothicStyle.GOLD_BRIGHT)

	var pill_rect: Rect2 = Rect2(x0 - 3.0, y0 - 2.0, bar_w + 6.0, bar_h + 4.0)
	draw_rect(pill_rect, Color(0.07, 0.03, 0.03, 0.88), true)
	draw_rect(pill_rect, GothicStyle.GOLD_BRIGHT if is_boss else Color(0.65, 0.18, 0.16, 0.92), false, 1.5 if is_boss else 1.0)

	var hp: int = maxi(0, int(e.get("hp", 0)))
	var max_hp: int = maxi(1, int(e.get("max_hp", 1)))
	var ratio: float = clampf(float(hp) / float(max_hp), 0.0, 1.0)
	draw_rect(Rect2(x0, y0, bar_w, bar_h), Color(0.16, 0.05, 0.05, 0.95), true)
	draw_rect(Rect2(x0, y0, bar_w * ratio, bar_h), Color(0.92, 0.24, 0.18, 0.98) if not is_boss else Color(0.98, 0.34, 0.16, 0.98), true)

	# Chaos Gate Stun Pips bar directly below HP bar
	var max_stun: int = maxi(1, int(e.get("max_stun", 5 if is_boss else 2)))
	var stun_hp: int = maxi(0, int(e.get("stun_hp", max_stun)))
	var is_exec: bool = _engine.is_enemy_executable(e)
	var pip_y: float = y0 + bar_h + 3.0
	var pip_gap: float = 2.0
	var pip_w: float = (bar_w - pip_gap * float(max_stun - 1)) / float(max_stun)
	for s_idx: int in range(max_stun):
		var px: float = x0 + float(s_idx) * (pip_w + pip_gap)
		var p_col: Color = Color(0.20, 0.16, 0.08, 0.78)
		if is_exec:
			var epulse: float = 0.72 + 0.28 * sin(_pulse_time * 9.0)
			p_col = Color(1.0, 0.88, 0.20, epulse)
		elif s_idx < stun_hp:
			p_col = Color(0.98, 0.76, 0.18, 0.94)
		draw_rect(Rect2(px, pip_y, pip_w, 3.0), p_col, true)

	var arm: int = int(e.get("armor", 0))
	if arm > 0:
		var ar_x: float = x0 + bar_w + 5.0
		draw_rect(Rect2(ar_x, y0 - 2.0, 15.0, bar_h + 4.0), Color(0.10, 0.11, 0.13, 0.90), true)
		draw_rect(Rect2(ar_x, y0 - 2.0, 15.0, bar_h + 4.0), Color(0.65, 0.68, 0.72, 0.75), false, 1.0)
		draw_string(_font, Vector2(ar_x + 4.0, y0 + bar_h + 0.5), str(arm), HORIZONTAL_ALIGNMENT_LEFT, -1, 9, GothicStyle.IVORY)

	if is_exec:
		var ex_pulse: float = 0.78 + 0.22 * sin(_pulse_time * 9.5)
		var ex_txt: String = "EXECUTE!"
		var ex_size: Vector2 = _header_font.get_string_size(ex_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 10)
		var ex_y: float = y0 - (34.0 if is_boss else 20.0)
		var ex_rect: Rect2 = Rect2(sp.x - ex_size.x * 0.5 - 7.0, ex_y, ex_size.x + 14.0, 16.0)
		draw_rect(ex_rect, Color(0.24, 0.14, 0.01, 0.94), true)
		draw_rect(ex_rect, Color(1.0, 0.88, 0.22, ex_pulse), false, 1.6)
		draw_string(_header_font, Vector2(sp.x - ex_size.x * 0.5, ex_y + 12.0), ex_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Color(1.0, 0.94, 0.42, 1.0))

	if is_charged:
		var pulse: float = 0.65 + 0.35 * sin(_pulse_time * 8.5)
		var badge_rect: Rect2 = Rect2(x0 - 44.0, y0 - 3.0, 40.0, 14.0)
		draw_rect(badge_rect, Color(0.72, 0.08, 0.08, pulse), true)
		draw_rect(badge_rect, Color(1.0, 0.42, 0.24, 1.0), false, 1.2)
		draw_string(_font, Vector2(x0 - 39.0, y0 + 8.0), "SLAM!", HORIZONTAL_ALIGNMENT_LEFT, -1, 9, Color(1.0, 0.96, 0.80, 1.0))
	elif show_warn and not is_exec:
		var pulse2: float = 0.65 + 0.35 * sin(_pulse_time * 7.5)
		var wx: float = x0 - 14.0
		var wy: float = y0 + bar_h * 0.5
		draw_circle(Vector2(wx, wy), 6.5, Color(0.86, 0.12, 0.12, pulse2))
		draw_string(_font, Vector2(wx - 2.2, wy + 4.0), "!", HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Color(1.0, 0.96, 0.80, 1.0))

	var sts: Dictionary = e.get("statuses", {}) as Dictionary
	if not sts.is_empty():
		var sy: float = y0 - (49.0 if (is_boss and is_exec) else (29.0 if is_boss else (34.0 if is_exec else 14.0)))
		_draw_status_chips(Vector2(x0, sy), sts)


func _draw_structure_hp_bar(sp: Vector2, title: String, hp: int, max_hp: int, is_bombed: bool) -> void:
	var bar_w: float = 96.0
	var bar_h: float = 8.0
	var fsize: int = 9
	var ts: Vector2 = _font.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize)
	var frame_w: float = maxf(bar_w + 8.0, ts.x + 14.0)
	var x0: float = sp.x - bar_w * 0.5
	var y0: float = sp.y - 8.0

	var border_col: Color = Color(1.0, 0.24, 0.20, 0.98) if is_bombed else Color(1.0, 0.62, 0.18, 0.96)
	var fill_col: Color = Color(0.96, 0.28, 0.18, 0.98) if is_bombed else Color(0.98, 0.56, 0.14, 0.96)
	var txt_col: Color = Color(1.0, 0.88, 0.62, 1.0)

	var title_rect: Rect2 = Rect2(sp.x - frame_w * 0.5, y0 - 15.0, frame_w, 14.0)
	draw_rect(title_rect, Color(0.08, 0.05, 0.02, 0.90), true)
	draw_rect(title_rect, border_col, false, 1.0)
	draw_string(_font, Vector2(sp.x - ts.x * 0.5 + 1.0, y0 - 4.0), title, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize, Color(0, 0, 0, 0.85))
	draw_string(_font, Vector2(sp.x - ts.x * 0.5, y0 - 4.5), title, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize, txt_col)

	var bar_rect: Rect2 = Rect2(x0 - 2.0, y0 - 1.0, bar_w + 4.0, bar_h + 3.0)
	draw_rect(bar_rect, Color(0.06, 0.04, 0.02, 0.92), true)
	draw_rect(bar_rect, border_col, false, 1.2)
	var ratio: float = clampf(float(hp) / float(maxi(1, max_hp)), 0.0, 1.0)
	draw_rect(Rect2(x0, y0 + 0.5, bar_w, bar_h), Color(0.18, 0.10, 0.04, 0.95), true)
	draw_rect(Rect2(x0, y0 + 0.5, bar_w * ratio, bar_h), fill_col, true)


func _draw_melta_badge(sp: Vector2, turns_left: int) -> void:
	var pulse: float = 0.72 + 0.28 * sin(_pulse_time * 8.5)
	var txt: String = "MELTA %dT!" % maxi(1, turns_left)
	var fsize: int = 10
	var ts: Vector2 = _font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize)
	var pad_x: float = 8.0
	var rect: Rect2 = Rect2(sp.x - ts.x * 0.5 - pad_x, sp.y - 9.0, ts.x + pad_x * 2.0, 17.0)
	draw_rect(rect, Color(0.58, 0.05, 0.06, 0.88 + 0.10 * pulse), true)
	draw_rect(rect, Color(1.0, 0.34, 0.24, pulse), false, 1.8)
	draw_string(_font, Vector2(sp.x - ts.x * 0.5 + 1.0, sp.y + 4.0), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize, Color(0, 0, 0, 0.90))
	draw_string(_font, Vector2(sp.x - ts.x * 0.5, sp.y + 3.2), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize, Color(1.0, 0.96, 0.82, 1.0))


func _draw_status_chips(origin: Vector2, statuses: Dictionary) -> void:
	var cx: float = origin.x
	for k_var: Variant in statuses.keys():
		var key: String = str(k_var).to_lower()
		var info: Dictionary = STATUS_TAGS.get(key, {"tag": key.left(3).to_upper(), "col": GothicStyle.MUTED})
		var tag: String = str(info["tag"])
		var col: Color = info["col"] as Color
		var w: float = float(tag.length()) * 6.5 + 6.0
		draw_rect(Rect2(cx, origin.y, w, 12.0), Color(0.04, 0.05, 0.06, 0.90), true)
		draw_rect(Rect2(cx, origin.y, w, 12.0), col, false, 1.0)
		draw_string(_font, Vector2(cx + 3.0, origin.y + 9.5), tag, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, col.lightened(0.25))
		cx += w + 3.0
