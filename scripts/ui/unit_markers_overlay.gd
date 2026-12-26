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

	var attackable_set: Dictionary = {}
	if _engine.phase == "squad" and _engine.mission_status == "active":
		for ap_t: Vector2i in _engine.get_attackable_tiles():
			attackable_set[ap_t] = true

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
			"in_range": attackable_set.has(opos),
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
			"h": 44.0 if bool(e.get("is_boss", false)) else (40.0 if is_exec else 28.0),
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
			"h": 24.0,
			"unit": h,
			"slot_num": i + 1,
			"is_sel": (i == _engine.selected_hero_index)
		})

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
				if absf(sp_i.x - sp_j.x) < 82.0:
					var min_gap: float = maxf(24.0, (h_i + h_j) * 0.52)
					if sp_i.y > sp_j.y - min_gap and sp_i.y <= sp_j.y + min_gap:
						sp_i.y = sp_j.y - min_gap
			sp_i.y = maxf(88.0, sp_i.y)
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
				_draw_structure_hp_bar(sp, "%s %d/%d" % [label_raw, hp, max_hp], hp, max_hp, bool(item["is_bombed"]), bool(item.get("in_range", false)))
				if bool(item["is_bombed"]):
					_draw_melta_badge(sp + Vector2(0.0, -34.0), int(item["bomb_turns"]))
			"enemy":
				_draw_enemy_marker(sp, item["unit"] as Dictionary, item["intent"] as Dictionary)
			"hero":
				_draw_hero_marker(sp, item["unit"] as Dictionary, int(item["slot_num"]), bool(item["is_sel"]))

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

	# Chaos Gate Overhead Target Preview Card
	_draw_floating_combat_preview(cam)

	# Destination AP floating badge when moving on hovered tile
	_draw_move_cursor_badge(cam)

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


func _draw_move_cursor_badge(cam: Camera3D) -> void:
	if _engine.phase != "squad" or _engine.mission_status != "active" or _engine.action_mode != "move":
		return
	var hov: Vector2i = _engine.hovered_tile
	if not TacticalPathfinder.is_inside(hov):
		return
	var path: Array[Vector2i] = _engine.get_preview_path(hov)
	if path.size() <= 1:
		return
	var wp: Vector3 = _grid_to_world_pos(hov) + Vector3(0.0, 0.65, 0.0)
	if cam.is_position_behind(wp):
		return
	var sp: Vector2 = cam.unproject_position(wp)
	draw_circle(sp, 12.0, Color(0.04, 0.22, 0.32, 0.94))
	draw_arc(sp, 12.0, 0.0, TAU, 24, GothicStyle.ICE_CYAN_BRIGHT, 1.8)
	draw_string(_header_font, sp + Vector2(-4.0, 4.5), "1", HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color(0.95, 1.0, 1.0))


func _draw_floating_combat_preview(cam: Camera3D) -> void:
	if _engine.phase != "squad" or _engine.mission_status != "active":
		return
	var hov: Vector2i = _engine.hovered_tile
	if not TacticalPathfinder.is_inside(hov):
		return
	var preview: Dictionary = _engine.preview_attack(hov)
	if preview.is_empty():
		return
	var target_e: Dictionary = _engine.get_enemy_at(hov)
	var head_wp: Vector3 = _get_unit_head_pos(target_e, false) if not target_e.is_empty() else (_grid_to_world_pos(hov) + Vector3(0.0, 3.65, 0.0))
	if cam.is_position_behind(head_wp):
		return
	var anchor_sp: Vector2 = cam.unproject_position(head_wp)

	var is_exec_preview: bool = bool(preview.get("can_execute", false))
	var card_w: float = 228.0
	var card_h: float = 64.0
	var lift_y: float = 32.0 if not target_e.is_empty() else 54.0
	var cx: float = clampf(anchor_sp.x - card_w * 0.5, 196.0, size.x - card_w - 196.0)
	var cy: float = clampf(anchor_sp.y - card_h - lift_y, 96.0, size.y - card_h - 140.0)

	var target_hp: int = 9999
	var target_max_hp: int = 9999
	var target_arm: int = 0
	var is_boss_target: bool = false
	if not target_e.is_empty():
		target_hp = maxi(1, int(target_e.get("hp", 100)))
		target_max_hp = maxi(target_hp, int(target_e.get("max_hp", 100)))
		target_arm = int(target_e.get("armor", 0))
		is_boss_target = bool(target_e.get("is_boss", false))
	elif _engine.base_hp.has(hov):
		target_hp = maxi(1, int(_engine.base_hp[hov]))
		target_max_hp = maxi(target_hp, BattleEngine.BASE_HP_MAX)
		for obj: Dictionary in _engine.objectives:
			if obj.get("pos", Vector2i(-99, -99)) == hov:
				target_max_hp = maxi(target_hp, int(obj.get("max_hp", BattleEngine.BASE_HP_MAX)))
				break
	else:
		for obj: Dictionary in _engine.objectives:
			if not bool(obj.get("completed", false)) and obj.get("pos", Vector2i(-99, -99)) == hov:
				target_hp = maxi(1, int(obj.get("hp", 100)))
				target_max_hp = maxi(target_hp, int(obj.get("max_hp", 100)))
				break

	var min_d: int = int(preview.get("min_dmg", 0))
	var max_d: int = int(preview.get("max_dmg", 0))
	var crit: int = int(preview.get("crit_chance", 0))
	var stun_d: int = int(preview.get("stun_damage", 0))
	var is_lethal: bool = min_d >= target_hp

	var border_col: Color = GothicStyle.GOLD_BRIGHT if (is_exec_preview or is_lethal) else GothicStyle.TOXIC_GREEN
	var bg_col: Color = Color(0.05, 0.08, 0.04, 0.94) if not is_exec_preview else Color(0.14, 0.10, 0.02, 0.96)

	# Chamfered card body + downward pointer triangle
	var rect: Rect2 = Rect2(cx, cy, card_w, card_h)
	draw_rect(rect, bg_col, true)
	draw_rect(rect, border_col, false, 2.0)
	var tri_x: float = clampf(anchor_sp.x, cx + 18.0, cx + card_w - 18.0)
	var tri_pts: PackedVector2Array = PackedVector2Array([
		Vector2(tri_x - 8.0, cy + card_h),
		Vector2(tri_x + 8.0, cy + card_h),
		Vector2(tri_x, cy + card_h + 10.0)
	])
	draw_colored_polygon(tri_pts, border_col)

	if is_exec_preview:
		draw_string(_header_font, Vector2(cx + 12.0, cy + 23.0), "EXECUTE!", HORIZONTAL_ALIGNMENT_LEFT, -1, 15, GothicStyle.GOLD_BRIGHT)
		var eff_txt: String = ("%d TRUE DMG" % BattleEngine.EXECUTE_BOSS_DAMAGE) if is_boss_target else "INSTANT KILL"
		draw_string(_font, Vector2(cx + 12.0, cy + 42.0), "%s  •  +1 SQUAD AP  •  +1 CP" % eff_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 10, GothicStyle.IVORY)
		return

	# Left red circular armor badge
	var arm_c: Vector2 = Vector2(cx + 22.0, cy + 22.0)
	draw_circle(arm_c, 12.0, Color(0.46, 0.08, 0.08, 0.96))
	draw_arc(arm_c, 12.0, 0.0, TAU, 20, Color(1.0, 0.36, 0.28), 1.6)
	draw_string(_header_font, arm_c + Vector2(-4.0, 4.5), str(target_arm), HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color(1.0, 0.95, 0.90))

	# Center HP bar with pulsing red projected damage chunk
	var bar_x: float = cx + 42.0
	var bar_y: float = cy + 16.0
	var bar_w: float = card_w - 100.0
	var bar_h: float = 11.0
	draw_rect(Rect2(bar_x, bar_y, bar_w, bar_h), Color(0.08, 0.12, 0.06, 0.98), true)
	var cur_frac: float = clampf(float(target_hp) / float(target_max_hp), 0.0, 1.0)
	var avg_d: int = int(round((float(min_d) + float(max_d)) * 0.5))
	var rem_hp: int = maxi(0, target_hp - avg_d)
	var rem_frac: float = clampf(float(rem_hp) / float(target_max_hp), 0.0, cur_frac)
	draw_rect(Rect2(bar_x, bar_y, bar_w * rem_frac, bar_h), GothicStyle.TOXIC_GREEN, true)
	var pulse_r: float = 0.65 + 0.35 * sin(_pulse_time * 8.5)
	draw_rect(Rect2(bar_x + bar_w * rem_frac, bar_y, bar_w * (cur_frac - rem_frac), bar_h), Color(1.0, 0.20, 0.16, pulse_r), true)
	draw_rect(Rect2(bar_x, bar_y, bar_w, bar_h), Color(0.0, 0.0, 0.0, 0.6), false, 1.0)

	# Right remaining HP number
	var rem_txt: String = "KILL" if is_lethal else str(rem_hp)
	draw_string(_header_font, Vector2(bar_x + bar_w + 8.0, cy + 25.5), rem_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, GothicStyle.GOLD_BRIGHT if is_lethal else Color(0.95, 1.0, 0.86))

	# Compact tactical line underneath
	var info_line: String = "DMG %d-%d  •  100%%  •  CRIT %d%%  •  STN +%d" % [min_d, max_d, crit, stun_d]
	draw_string(_font, Vector2(cx + 12.0, cy + 43.0), info_line, HORIZONTAL_ALIGNMENT_LEFT, -1, 9, Color(0.88, 0.96, 0.90))

	var tag_txt: String = ""
	if bool(preview.get("high_ground", false)):
		tag_txt += "HIGH GROUND  "
	if bool(preview.get("is_flanking", false)):
		tag_txt += "FLANKED"
	elif str(preview.get("cover_label", "")) == "In Cover":
		tag_txt += "COVER -40%"
	else:
		tag_txt += "OPEN"
	var t_col: Color = GothicStyle.GOLD_BRIGHT if bool(preview.get("high_ground", false)) else (GothicStyle.ICE_CYAN_BRIGHT if bool(preview.get("is_flanking", false)) else Color(0.70, 0.82, 0.78))
	draw_string(_font, Vector2(cx + 12.0, cy + 56.0), tag_txt.strip_edges(), HORIZONTAL_ALIGNMENT_LEFT, -1, 8, t_col)


func _draw_hero_marker(sp: Vector2, h: Dictionary, _slot_num: int, is_sel: bool) -> void:
	# Minimal crisp Chaos Gate hero bar (cyan-blue + shield segment; chevron/AP only when selected)
	var bar_w: float = 56.0
	var bar_h: float = 6.0
	var x0: float = sp.x - bar_w * 0.5
	var y0: float = sp.y - 12.0

	if is_sel:
		var bob: float = sin(_pulse_time * 5.2) * 3.0
		var cy: float = y0 - 11.0 + bob
		var pts: PackedVector2Array = PackedVector2Array([
			Vector2(sp.x - 5.5, cy - 5.0),
			Vector2(sp.x + 5.5, cy - 5.0),
			Vector2(sp.x, cy + 2.0)
		])
		draw_colored_polygon(pts, GothicStyle.ICE_CYAN_BRIGHT)

	draw_rect(Rect2(x0 - 1.5, y0 - 1.5, bar_w + 3.0, bar_h + 3.0), Color(0.02, 0.05, 0.07, 0.90), true)
	draw_rect(Rect2(x0 - 1.5, y0 - 1.5, bar_w + 3.0, bar_h + 3.0), GothicStyle.ICE_CYAN_BRIGHT if is_sel else Color(0.28, 0.74, 0.90, 0.72), false, 1.2 if is_sel else 0.9)

	var hp: int = maxi(0, int(h.get("hp", 0)))
	var max_hp: int = maxi(1, int(h.get("max_hp", 100)))
	var shield: int = maxi(0, int(h.get("shield", 0)))
	var total_cap: float = float(max_hp + shield)
	var hp_ratio: float = clampf(float(hp) / total_cap, 0.0, 1.0)
	var sh_ratio: float = clampf(float(shield) / total_cap, 0.0, 1.0 - hp_ratio)

	draw_rect(Rect2(x0, y0, bar_w, bar_h), Color(0.04, 0.10, 0.14, 0.96), true)
	draw_rect(Rect2(x0, y0, bar_w * hp_ratio, bar_h), Color(0.18, 0.78, 0.98, 0.98), true)
	if shield > 0:
		draw_rect(Rect2(x0 + bar_w * hp_ratio, y0, bar_w * sh_ratio, bar_h), Color(0.76, 0.98, 1.0, 0.98), true)

	if is_sel:
		var ap: int = int(h.get("ap", 0))
		var max_ap: int = maxi(3, int(h.get("max_ap", 3)))
		var pip_count: int = maxi(ap, max_ap)
		var pip_y: float = y0 + bar_h + 5.0
		var start_x: float = sp.x - float(pip_count - 1) * 4.8
		for p_idx: int in range(pip_count):
			var px: float = start_x + float(p_idx) * 9.6
			var pip_col: Color = Color(0.16, 0.24, 0.28, 0.75)
			if p_idx < ap:
				pip_col = GothicStyle.GOLD_BRIGHT if p_idx >= max_ap else GothicStyle.ICE_CYAN_BRIGHT
			draw_circle(Vector2(px, pip_y), 2.8, pip_col)

	var sts: Dictionary = h.get("statuses", {}) as Dictionary
	if not sts.is_empty():
		_draw_status_chips(Vector2(x0, y0 - 15.0), sts)


func _draw_enemy_marker(sp: Vector2, e: Dictionary, intent: Dictionary) -> void:
	# Minimal crisp Chaos Gate enemy bar: toxic lime-green HP + red circular armor badge on LEFT
	var is_boss: bool = bool(e.get("is_boss", false))
	var is_charged: bool = bool(intent.get("is_charged", false))
	var bar_w: float = 92.0 if is_boss else 54.0
	var bar_h: float = 8.0 if is_boss else 6.0
	var x0: float = sp.x - bar_w * 0.5
	var y0: float = sp.y - (18.0 if is_boss else 12.0)

	if is_boss:
		var bname: String = str(e.get("name", "BOSS")).to_upper()
		var ns: Vector2 = _header_font.get_string_size(bname, HORIZONTAL_ALIGNMENT_LEFT, -1, 10)
		var tag_rect: Rect2 = Rect2(sp.x - ns.x * 0.5 - 7.0, y0 - 17.0, ns.x + 14.0, 15.0)
		draw_rect(tag_rect, Color(0.08, 0.04, 0.03, 0.92), true)
		draw_rect(tag_rect, GothicStyle.TOXIC_GREEN, false, 1.0)
		draw_string(_header_font, Vector2(sp.x - ns.x * 0.5, y0 - 5.5), bname, HORIZONTAL_ALIGNMENT_LEFT, -1, 10, GothicStyle.TOXIC_GREEN.lightened(0.32))

	draw_rect(Rect2(x0 - 1.5, y0 - 1.5, bar_w + 3.0, bar_h + 3.0), Color(0.03, 0.06, 0.02, 0.90), true)
	draw_rect(Rect2(x0 - 1.5, y0 - 1.5, bar_w + 3.0, bar_h + 3.0), GothicStyle.GOLD_BRIGHT if is_boss else Color(0.42, 0.68, 0.14, 0.85), false, 1.2 if is_boss else 0.9)

	var hp: int = maxi(0, int(e.get("hp", 0)))
	var max_hp: int = maxi(1, int(e.get("max_hp", 1)))
	var ratio: float = clampf(float(hp) / float(max_hp), 0.0, 1.0)
	draw_rect(Rect2(x0, y0, bar_w, bar_h), Color(0.08, 0.14, 0.05, 0.96), true)
	draw_rect(Rect2(x0, y0, bar_w * ratio, bar_h), Color(0.98, 0.34, 0.16) if is_boss else GothicStyle.TOXIC_GREEN, true)

	# Red circular armor badge anchored on the LEFT edge (Chaos Gate signature!)
	var arm: int = int(e.get("armor", 0))
	if arm > 0:
		var ac: Vector2 = Vector2(x0 - 8.0, y0 + bar_h * 0.5)
		draw_circle(ac, 7.5, Color(0.48, 0.07, 0.07, 0.96))
		draw_arc(ac, 7.5, 0.0, TAU, 16, Color(1.0, 0.34, 0.28), 1.3)
		draw_string(_font, ac + Vector2(-2.8, 3.3), str(arm), HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(1.0, 0.94, 0.90))

	# Thin amber Stun pips right beneath HP bar
	var max_stun: int = maxi(1, int(e.get("max_stun", 5 if is_boss else 2)))
	var stun_hp: int = maxi(0, int(e.get("stun_hp", max_stun)))
	var is_exec: bool = _engine.is_enemy_executable(e)
	var pip_y: float = y0 + bar_h + 2.5
	var pip_gap: float = 2.0
	var pip_w: float = (bar_w - pip_gap * float(max_stun - 1)) / float(max_stun)
	for s_idx: int in range(max_stun):
		var px: float = x0 + float(s_idx) * (pip_w + pip_gap)
		var p_col: Color = Color(0.16, 0.14, 0.08, 0.72)
		if is_exec:
			p_col = Color(1.0, 0.88, 0.20, 0.72 + 0.28 * sin(_pulse_time * 9.0))
		elif s_idx < stun_hp:
			p_col = Color(0.98, 0.76, 0.18, 0.94)
		draw_rect(Rect2(px, pip_y, pip_w, 2.5), p_col, true)

	if is_exec:
		var ex_pulse: float = 0.78 + 0.22 * sin(_pulse_time * 9.5)
		var ex_txt: String = "EXECUTE!"
		var ex_size: Vector2 = _header_font.get_string_size(ex_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 10)
		var ex_y: float = y0 - (34.0 if is_boss else 20.0)
		var ex_rect: Rect2 = Rect2(sp.x - ex_size.x * 0.5 - 7.0, ex_y, ex_size.x + 14.0, 16.0)
		draw_rect(ex_rect, Color(0.24, 0.14, 0.01, 0.94), true)
		draw_rect(ex_rect, Color(1.0, 0.88, 0.22, ex_pulse), false, 1.6)
		draw_string(_header_font, Vector2(sp.x - ex_size.x * 0.5, ex_y + 12.0), ex_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Color(1.0, 0.94, 0.42, 1.0))
	elif is_charged:
		var pulse: float = 0.65 + 0.35 * sin(_pulse_time * 8.5)
		var badge_rect: Rect2 = Rect2(sp.x - 20.0, y0 - (34.0 if is_boss else 18.0), 40.0, 13.0)
		draw_rect(badge_rect, Color(0.72, 0.08, 0.08, pulse), true)
		draw_rect(badge_rect, Color(1.0, 0.42, 0.24, 1.0), false, 1.2)
		draw_string(_font, badge_rect.position + Vector2(5.0, 10.0), "SLAM!", HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(1.0, 0.96, 0.80))

	var sts: Dictionary = e.get("statuses", {}) as Dictionary
	if not sts.is_empty():
		var sy: float = y0 - (49.0 if (is_boss and is_exec) else (29.0 if is_boss else (34.0 if is_exec else 14.0)))
		_draw_status_chips(Vector2(x0, sy), sts)


func _draw_structure_hp_bar(sp: Vector2, title: String, hp: int, max_hp: int, is_bombed: bool, in_range: bool = false) -> void:
	# Tethered leader-line circular icon medallion + compact bar with non-overlapping text below
	var bar_w: float = 82.0
	var bar_h: float = 6.0
	var x0: float = sp.x - bar_w * 0.5
	var y0: float = sp.y - 6.0
	var med_c: Vector2 = Vector2(x0 + bar_w + 18.0, y0 - 22.0)
	var pulse_r: float = 0.6 + 0.4 * sin(_pulse_time * 8.5)
	var border_col: Color = Color(1.0, 0.26, 0.20, 0.98) if is_bombed else (Color(1.0, 0.34, 0.20, pulse_r).lerp(GothicStyle.GOLD_BRIGHT, 0.35 * pulse_r) if in_range else GothicStyle.GOLD_BRIGHT)
	var fill_col: Color = Color(0.96, 0.28, 0.18, 0.98) if is_bombed else Color(0.98, 0.58, 0.16, 0.96)
	draw_line(Vector2(x0 + bar_w + 1.0, y0 + 2.0), med_c + Vector2(-7.0, 7.0), Color(1.0, 0.55, 0.35, 0.85) if in_range else Color(0.92, 0.96, 1.0, 0.72), 1.5 if in_range else 1.3)
	draw_circle(med_c, 10.5 if in_range else 10.0, Color(0.18, 0.04, 0.03, 0.96) if in_range else Color(0.04, 0.08, 0.10, 0.94))
	draw_arc(med_c, 10.5 if in_range else 10.0, 0.0, TAU, 20, border_col, 2.0 if in_range else 1.6)
	draw_string(_header_font, med_c + Vector2(-3.8, 3.8), "!" if is_bombed else ("+" if in_range else "X"), HORIZONTAL_ALIGNMENT_LEFT, -1, 10, border_col)

	draw_rect(Rect2(x0 - 1.5, y0 - 1.5, bar_w + 3.0, bar_h + 3.0), Color(0.05, 0.04, 0.02, 0.92), true)
	draw_rect(Rect2(x0 - 1.5, y0 - 1.5, bar_w + 3.0, bar_h + 3.0), border_col, false, 1.8 if in_range else 1.1)
	var ratio: float = clampf(float(hp) / float(maxi(1, max_hp)), 0.0, 1.0)
	draw_rect(Rect2(x0, y0, bar_w, bar_h), Color(0.16, 0.10, 0.04, 0.95), true)
	draw_rect(Rect2(x0, y0, bar_w * ratio, bar_h), fill_col, true)
	var disp_title: String = (title + " [TARGET]") if (in_range and not is_bombed) else title
	var ts: Vector2 = _font.get_string_size(disp_title, HORIZONTAL_ALIGNMENT_LEFT, -1, 8)
	draw_rect(Rect2(sp.x - ts.x * 0.5 - 4.0, y0 + bar_h + 2.5, ts.x + 8.0, 11.0), Color(0.14, 0.04, 0.02, 0.88) if in_range else Color(0.04, 0.04, 0.03, 0.78), true)
	draw_string(_font, Vector2(sp.x - ts.x * 0.5, y0 + bar_h + 11.0), disp_title, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(1.0, 0.84, 0.36) if in_range else Color(1.0, 0.92, 0.72))


func _draw_melta_badge(sp: Vector2, turns_left: int) -> void:
	var pulse: float = 0.72 + 0.28 * sin(_pulse_time * 8.5)
	var txt: String = "MELTA %dT!" % maxi(1, turns_left)
	var fsize: int = 10
	var ts: Vector2 = _font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize)
	var pad_x: float = 8.0
	var rect: Rect2 = Rect2(sp.x - ts.x * 0.5 - pad_x, sp.y - 9.0, ts.x + pad_x * 2.0, 17.0)
	draw_rect(rect, Color(0.58, 0.05, 0.06, 0.88 + 0.10 * pulse), true)
	draw_rect(rect, Color(1.0, 0.34, 0.24, pulse), false, 1.8)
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
