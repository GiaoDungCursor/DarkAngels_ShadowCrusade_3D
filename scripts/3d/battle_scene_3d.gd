class_name BattleScene3D
extends Node3D

var engine: BattleEngine = null
var diorama: DioramaBuilder = null
var camera_rig: TacticalCamera = null
var overlay: TacticalOverlay3D = null
var vfx: VfxManager3D = null
var actors_root: Node3D = null
var hud: CanvasLayer = null
var markers: Control = null

var actors: Dictionary = {} # uid -> UnitActor3D

var _right_dragging: bool = false
var _middle_dragging: bool = false
var _last_mouse_pos: Vector2 = Vector2.ZERO
var _qa_capture_active: bool = false
var _enemy_turn_running: bool = false
var _auto_select_serial: int = 0
var _prev_selected_hero_uid: String = ""
var _prev_selected_hero_ap: int = -1


func _ready() -> void:
	engine = BattleEngine.new()
	engine.name = "BattleEngine"
	add_child(engine)

	diorama = DioramaBuilder.new()
	diorama.name = "DioramaBuilder"
	add_child(diorama)

	camera_rig = TacticalCamera.new()
	camera_rig.name = "TacticalCamera"
	add_child(camera_rig)

	overlay = TacticalOverlay3D.new()
	overlay.name = "TacticalOverlay3D"
	add_child(overlay)

	actors_root = Node3D.new()
	actors_root.name = "Actors"
	add_child(actors_root)

	vfx = VfxManager3D.new()
	vfx.name = "VfxManager3D"
	vfx.camera_rig = camera_rig
	add_child(vfx)

	# Connect engine signals
	engine.state_changed.connect(_on_state_changed)
	engine.unit_moved.connect(_on_unit_moved)
	engine.vfx_triggered.connect(_on_vfx_triggered)
	engine.phase_changed.connect(_on_phase_changed)
	engine.mission_ended.connect(_on_mission_ended)
	if engine.has_signal("action_rejected"):
		engine.connect("action_rejected", _on_action_rejected)
	if engine.has_signal("unit_executed"):
		engine.connect("unit_executed", _on_unit_executed)
	if engine.has_signal("pod_activated"):
		engine.connect("pod_activated", _on_pod_activated)

	var qa_mode: bool = "--qa-capture" in OS.get_cmdline_user_args()

	# Read pending mission settings from CampaignManager (with Scout default)
	var mission_idx: int = 0
	var active_ids: Array = ["azrael_varro", "iolan", "marek", "rusk"]
	var reserve_ids: Array = ["soren", "galen"]
	var drop_zone: Vector2i = Vector2i(2, 6)
	var diff: String = "scout"
	var cm: Node = get_node_or_null("/root/CampaignManager")
	if cm != null:
		mission_idx = int(cm.get("pending_mission_index"))
		var pa: Variant = cm.get("pending_active_hero_ids")
		if pa is Array and not (pa as Array).is_empty():
			active_ids = (pa as Array).duplicate()
		var pr: Variant = cm.get("pending_reserve_hero_ids")
		if pr is Array:
			reserve_ids = (pr as Array).duplicate()
		var pdz: Variant = cm.get("pending_drop_zone")
		if pdz is Vector2i:
			drop_zone = pdz as Vector2i
		var st: Dictionary = cm.get("settings") as Dictionary
		if st != null:
			diff = str(st.get("difficulty", "scout"))

	# Force Op I (Ashen Landing) during QA captures to showcase Warboss Grimjaw & magma chasm ramps
	if qa_mode:
		mission_idx = 0
		active_ids = ["azrael_varro", "iolan", "marek", "rusk"]
		drop_zone = Vector2i(2, 6)

	engine.start_mission(mission_idx, active_ids, reserve_ids, drop_zone, diff, cm)
	diorama.build_diorama(engine.map_data, engine.tile_overrides)
	_sync_actors()
	diorama.sync_dynamic_props(engine)
	overlay.refresh(engine)

	# Instantiate Track 4 UI layers gracefully
	if ResourceLoader.exists("res://scripts/ui/unit_markers_overlay.gd"):
		var markers_script: Script = load("res://scripts/ui/unit_markers_overlay.gd") as Script
		if markers_script != null:
			var ml: CanvasLayer = CanvasLayer.new()
			ml.layer = 2
			add_child(ml)
			markers = markers_script.new() as Control
			markers.set_anchors_preset(Control.PRESET_FULL_RECT)
			markers.mouse_filter = Control.MOUSE_FILTER_IGNORE
			ml.add_child(markers)
			if markers.has_method("setup"):
				markers.call("setup", engine, camera_rig, actors)

	if ResourceLoader.exists("res://scripts/ui/battle_hud.gd"):
		var hud_script: Script = load("res://scripts/ui/battle_hud.gd") as Script
		if hud_script != null:
			hud = hud_script.new() as CanvasLayer
			hud.layer = 5
			add_child(hud)
			if hud.has_method("setup"):
				hud.call("setup", engine, camera_rig)

	_play_sfx("play_battle_music")
	_record_selected_hero_ap()
	_publish_playtest_state()

	if qa_mode:
		_qa_capture_active = true
		call_deferred("_run_qa_capture")


func _play_sfx(method_name: String) -> void:
	var am: Node = get_node_or_null("/root/AudioManager")
	if am != null and am.has_method(method_name):
		am.call(method_name)


func _play_deny_sfx() -> void:
	var am: Node = get_node_or_null("/root/AudioManager")
	if am == null:
		return
	if am.has_method("play_deny"):
		am.call("play_deny")
	elif am.has_method("play_click"):
		am.call("play_click")


func _record_selected_hero_ap() -> void:
	if engine == null:
		_prev_selected_hero_uid = ""
		_prev_selected_hero_ap = -1
		return
	var hero: Dictionary = engine.get_selected_hero()
	if hero.is_empty():
		_prev_selected_hero_uid = ""
		_prev_selected_hero_ap = -1
		return
	_prev_selected_hero_uid = str(hero.get("uid", ""))
	_prev_selected_hero_ap = int(hero.get("ap", 0))


func _schedule_auto_select_next_hero() -> void:
	if _qa_capture_active or _enemy_turn_running or engine == null:
		return
	if not engine.has_method("select_next_ready_hero"):
		return
	_auto_select_serial += 1
	var serial: int = _auto_select_serial
	await get_tree().create_timer(0.32).timeout
	if not is_inside_tree() or serial != _auto_select_serial:
		return
	if engine == null or _qa_capture_active or _enemy_turn_running:
		return
	if engine.phase != "squad" or engine.mission_status != "active":
		return
	var cur: Dictionary = engine.get_selected_hero()
	var needs_advance: bool = cur.is_empty() or not bool(cur.get("alive", false)) or bool(cur.get("extracted", false)) or int(cur.get("ap", 0)) <= 0
	if needs_advance:
		engine.call("select_next_ready_hero")


func request_end_turn() -> void:
	if _enemy_turn_running or engine == null:
		return
	if engine.phase != "squad" or engine.mission_status != "active":
		return
	_enemy_turn_running = true
	_auto_select_serial += 1
	_prev_selected_hero_uid = ""
	_prev_selected_hero_ap = -1

	if engine.has_method("begin_enemy_turn") and engine.has_method("step_single_enemy") and engine.has_method("finish_enemy_turn"):
		var order_var: Variant = engine.call("begin_enemy_turn")
		var order: Array = order_var if order_var is Array else []
		for idx_var: Variant in order:
			if not is_inside_tree() or engine == null or engine.mission_status != "active":
				break
			var idx: int = int(idx_var)
			if idx >= 0 and idx < engine.enemies.size():
				var e: Dictionary = engine.enemies[idx]
				if bool(e.get("alive", false)) and camera_rig != null:
					var epos: Vector2i = e.get("pos", Vector2i.ZERO) as Vector2i
					var ew: Vector3 = GameData.grid_to_world(epos, engine.get_tile_elevation(epos))
					var blended: Vector3 = camera_rig.target_pivot.lerp(ew, 0.42)
					camera_rig.focus_world(blended)
			var acted: bool = bool(engine.call("step_single_enemy", idx))
			if acted and is_inside_tree():
				await get_tree().create_timer(0.38).timeout
		if is_inside_tree() and engine != null:
			engine.call("finish_enemy_turn")
	else:
		engine.end_squad_turn()

	_enemy_turn_running = false
	if is_inside_tree() and engine != null:
		_record_selected_hero_ap()
		if hud != null and hud.has_method("update_all"):
			hud.call("update_all")


func _on_action_rejected(reason: String, tile: Vector2i) -> void:
	if _qa_capture_active:
		return
	if hud != null and hud.has_method("show_action_toast"):
		hud.call("show_action_toast", reason, true)
	if is_inside_tree() and markers != null and markers.has_method("spawn_floating_text") and TacticalPathfinder.is_inside(tile):
		var tw: Vector3 = GameData.grid_to_world(tile, engine.get_tile_elevation(tile))
		markers.call("spawn_floating_text", tw + Vector3(0.0, 1.9, 0.0), reason, Color(1.0, 0.72, 0.22), false)
	_play_deny_sfx()


func _sync_actors() -> void:
	var alive_uids: Dictionary = {}
	var sel_hero: Dictionary = engine.get_selected_hero()
	var sel_uid: String = str(sel_hero.get("uid", ""))

	for h: Dictionary in engine.squad:
		if not bool(h.get("alive", false)) or not bool(h.get("deployed", false)) or bool(h.get("extracted", false)):
			continue
		var uid: String = str(h.get("uid", ""))
		alive_uids[uid] = true
		if not actors.has(uid):
			var actor: UnitActor3D = UnitActor3D.new()
			actor.build(h, true)
			actors_root.add_child(actor)
			var pos: Vector2i = h["pos"] as Vector2i
			var hw: Vector3 = GameData.grid_to_world(pos, engine.get_tile_elevation(pos))
			actor.set_grid_position_immediate(pos, engine.get_tile_elevation(pos))
			actor.face_world(hw + Vector3(1.0, 0.0, 0.0))
			actors[uid] = actor
		var a_node: UnitActor3D = actors[uid] as UnitActor3D
		a_node.set_selected(uid == sel_uid)

	for e: Dictionary in engine.enemies:
		if not bool(e.get("alive", false)):
			continue
		var euid: String = str(e.get("uid", ""))
		alive_uids[euid] = true
		if not actors.has(euid):
			var ea: UnitActor3D = UnitActor3D.new()
			ea.build(e, false)
			actors_root.add_child(ea)
			var epos: Vector2i = e["pos"] as Vector2i
			var ew: Vector3 = GameData.grid_to_world(epos, engine.get_tile_elevation(epos))
			ea.set_grid_position_immediate(epos, engine.get_tile_elevation(epos))
			ea.face_world(ew + Vector3(-1.0, 0.0, 0.0))
			actors[euid] = ea
		var e_node: UnitActor3D = actors[euid] as UnitActor3D
		if e_node != null and is_instance_valid(e_node) and e_node.has_method("set_stunned"):
			e_node.call("set_stunned", engine.is_enemy_executable(e))

	for uid_key: Variant in actors.keys().duplicate():
		var k: String = str(uid_key)
		if not alive_uids.has(k):
			var dead_actor: UnitActor3D = actors[k] as UnitActor3D
			actors.erase(k)
			if dead_actor != null and is_instance_valid(dead_actor):
				dead_actor.play_death_anim()

	if markers != null and markers.has_method("update_markers"):
		markers.call("update_markers")


func _on_state_changed() -> void:
	_sync_actors()
	diorama.sync_dynamic_props(engine)
	overlay.refresh(engine)
	if hud != null and hud.has_method("update_all"):
		hud.call("update_all")
	_publish_playtest_state()

	if not _qa_capture_active and not _enemy_turn_running and engine != null and engine.phase == "squad" and engine.mission_status == "active":
		var hero: Dictionary = engine.get_selected_hero()
		var cur_uid: String = str(hero.get("uid", "")) if not hero.is_empty() else ""
		var cur_ap: int = int(hero.get("ap", 0)) if not hero.is_empty() else 0
		if cur_uid != _prev_selected_hero_uid:
			_auto_select_serial += 1
		elif not cur_uid.is_empty() and _prev_selected_hero_ap > 0 and cur_ap <= 0:
			_schedule_auto_select_next_hero()
		_prev_selected_hero_uid = cur_uid
		_prev_selected_hero_ap = cur_ap
	else:
		_prev_selected_hero_uid = ""
		_prev_selected_hero_ap = -1


func _on_unit_moved(unit_id: String, path: Array, _is_hero: bool) -> void:
	if actors.has(unit_id):
		var a: UnitActor3D = actors[unit_id] as UnitActor3D
		if a != null and is_instance_valid(a):
			a.walk_path(path, engine.map_data)


func _on_vfx_triggered(event: Dictionary) -> void:
	var ev_type: String = str(event.get("type", ""))
	var from_p: Vector2i = event.get("from", Vector2i.ZERO) as Vector2i
	var to_p: Vector2i = event.get("to", Vector2i.ZERO) as Vector2i
	var from_w: Vector3 = GameData.grid_to_world(from_p, engine.get_tile_elevation(from_p))
	var to_w: Vector3 = GameData.grid_to_world(to_p, engine.get_tile_elevation(to_p))
	var col: Color = event.get("color", Color.WHITE) as Color
	var txt: String = str(event.get("text", ""))
	var is_crit: bool = bool(event.get("is_crit", false))

	match ev_type:
		"bolter_shot", "bolter_barrage", "enemy_shot":
			var attacker: UnitActor3D = _find_actor_at(from_p)
			var muzzle: Vector3 = attacker.get_muzzle_world_pos() if attacker != null else Vector3.INF
			vfx.spawn_bolter_burst(from_w, to_w, col, muzzle)
			if attacker != null:
				attacker.play_shoot_anim(to_w)
			_play_sfx("play_bolter")
		"plasma_bolt", "plasma_explosion":
			var attacker_p: UnitActor3D = _find_actor_at(from_p)
			var muzzle_p: Vector3 = attacker_p.get_muzzle_world_pos() if attacker_p != null else Vector3.INF
			var is_aoe_p: bool = (ev_type == "plasma_explosion")
			vfx.spawn_plasma_blast(from_w, to_w, col, is_aoe_p, muzzle_p)
			if attacker_p != null:
				attacker_p.play_shoot_anim(to_w)
			_play_sfx("play_explosion" if is_aoe_p else "play_plasma")
		"melee_slash", "enemy_melee":
			vfx.spawn_melee_slash(from_w, to_w, col)
			_trigger_attacker_anim(from_p, to_w, true)
			_play_sfx("play_melee")
		"orbital_lance":
			vfx.spawn_orbital_lance(to_w, col)
			var caster_p_ol: Vector2i = event.get("caster_pos", from_p) as Vector2i
			_trigger_caster_anim(caster_p_ol, to_w)
			_play_sfx("play_explosion")
		"drop_pod":
			vfx.spawn_drop_pod(to_w)
			_play_sfx("play_orbital_drop")
		"heal_beam":
			vfx.spawn_heal_beam(to_w, col)
			_trigger_caster_anim(from_p, to_w)
			_play_sfx("play_heal")
		"buff_pulse", "aura_pulse":
			vfx.spawn_heal_beam(to_w, col)
			_trigger_caster_anim(from_p, to_w)
			_play_sfx("play_heal")
		"psychic_beam", "psychic_pulse":
			vfx.spawn_psychic_wave(to_w, col)
			_trigger_caster_anim(from_p, to_w)
			_play_sfx("play_psychic")
		"thermal_vent":
			vfx.spawn_thermal_vent(to_w)
			var caster_p_tv: Vector2i = event.get("caster_pos", from_p) as Vector2i
			_trigger_caster_anim(caster_p_tv, to_w)
			_play_sfx("play_explosion")
		"shadow_leap":
			vfx.spawn_psychic_wave(to_w, col)
			_trigger_attacker_anim(to_p, to_w, true)
			_play_sfx("play_melee")
		"boss_slam":
			vfx.spawn_explosion(to_w, col, true)
			if bool(event.get("is_psychic", false)):
				_trigger_caster_anim(from_p, to_w)
			else:
				_trigger_attacker_anim(from_p, to_w, true)
			_play_sfx("play_explosion")
		"melta_explosion":
			vfx.spawn_explosion(to_w, col, true)
			_trigger_attacker_anim(from_p, to_w, true)
			_play_sfx("play_explosion")
		"execution":
			vfx.spawn_explosion(to_w, Color(1.0, 0.86, 0.22), true)
			_play_sfx("play_melee")
		"pillar_shatter":
			vfx.spawn_explosion(to_w, col, false)
			diorama.destroy_pillar(to_p)
			_play_sfx("play_explosion")
		"damage_number":
			_trigger_hit_flash(to_p)

	if not txt.is_empty() and markers != null and markers.has_method("spawn_floating_text"):
		markers.call("spawn_floating_text", to_w + Vector3(0, 2.35, 0), txt, col, is_crit)


func _find_actor_at(pos: Vector2i) -> UnitActor3D:
	for a_var: Variant in actors.values():
		var a: UnitActor3D = a_var as UnitActor3D
		if a != null and is_instance_valid(a) and a.grid_pos == pos:
			return a
	return null


func _trigger_attacker_anim(from_p: Vector2i, target_w: Vector3, is_melee: bool) -> void:
	var a: UnitActor3D = _find_actor_at(from_p)
	if a != null:
		a.play_attack_anim(target_w, is_melee)


func _trigger_caster_anim(from_p: Vector2i, target_w: Vector3) -> void:
	var a: UnitActor3D = _find_actor_at(from_p)
	if a != null:
		a.play_cast_anim(target_w)


func _trigger_hit_flash(pos: Vector2i) -> void:
	var a: UnitActor3D = _find_actor_at(pos)
	if a != null:
		a.play_hit_flash()


func _on_unit_executed(hero_uid: String, target_pos: Vector2i, _is_kill: bool) -> void:
	var target_w: Vector3 = GameData.grid_to_world(target_pos, engine.get_tile_elevation(target_pos))
	if actors.has(hero_uid):
		var a: UnitActor3D = actors[hero_uid] as UnitActor3D
		if a != null and is_instance_valid(a) and a.has_method("play_execute_anim"):
			a.call("play_execute_anim", target_w)
	vfx.spawn_explosion(target_w, Color(1.0, 0.86, 0.22), true)
	_play_sfx("play_melee")


func _on_pod_activated(_pod_id: int, _enemy_count: int) -> void:
	if not _qa_capture_active:
		_play_sfx("play_turn_horn")


func _on_phase_changed(phase: String, _turn: int, banner_text: String) -> void:
	if phase == "enemies":
		_auto_select_serial += 1
		_prev_selected_hero_uid = ""
		_prev_selected_hero_ap = -1
	else:
		_record_selected_hero_ap()
	if _qa_capture_active:
		return
	_play_sfx("play_turn_horn")
	if hud != null and hud.has_method("show_phase_banner"):
		hud.call("show_phase_banner", banner_text, phase == "enemies")
	_publish_playtest_state()


func _on_mission_ended(victory: bool, summary: Dictionary) -> void:
	_play_sfx("play_victory" if victory else "play_defeat")
	if hud != null and hud.has_method("show_mission_result"):
		hud.call("show_mission_result", victory, summary)
	_publish_playtest_state()


func _publish_playtest_state() -> void:
	if not OS.has_feature("web") or engine == null:
		return
	var sel: Dictionary = engine.get_selected_hero()
	var hp_pos: Vector2i = sel.get("pos", Vector2i(-1, -1)) as Vector2i
	var alive_enemies: int = 0
	var boss_hp: int = 0
	for e: Dictionary in engine.enemies:
		if bool(e.get("alive", false)):
			alive_enemies += 1
			if bool(e.get("is_boss", false)):
				boss_hp = int(e.get("hp", 0))
	var payload: String = JSON.stringify({
		"scene": "battlefield",
		"mission_id": str(engine.map_data.get("id", "")),
		"turn": engine.turn_number,
		"phase": engine.phase,
		"cp": engine.command_points,
		"action_mode": engine.action_mode,
		"selected_hero": str(sel.get("id", "")),
		"hero_ap": int(sel.get("ap", 0)),
		"hero_pos": [hp_pos.x, hp_pos.y],
		"enemies_alive": alive_enemies,
		"bases_left": engine.active_bases.size(),
		"boss_hp": boss_hp,
		"mission_status": engine.mission_status
	})
	JavaScriptBridge.eval("window.__OHMYGAME_PLAYTEST__ = () => (%s);" % payload)


func _process(dt: float) -> void:
	if _qa_capture_active or camera_rig == null:
		return

	var pan: Vector2 = Vector2.ZERO
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		pan.y += 1.0
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		pan.y -= 1.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		pan.x += 1.0
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		pan.x -= 1.0
	if pan != Vector2.ZERO:
		camera_rig.pan_local(pan.normalized(), dt)

	if Input.is_key_pressed(KEY_Z):
		camera_rig.orbit(-1.5 * dt)
	if Input.is_key_pressed(KEY_X):
		camera_rig.orbit(1.5 * dt)


func _unhandled_input(event: InputEvent) -> void:
	if _qa_capture_active or engine == null or camera_rig == null:
		return

	if event is InputEventMouseButton:
		var mb: InputEventMouseButton = event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_RIGHT:
			_right_dragging = mb.pressed
			_last_mouse_pos = mb.position
		elif mb.button_index == MOUSE_BUTTON_MIDDLE:
			_middle_dragging = mb.pressed
			_last_mouse_pos = mb.position
		elif mb.button_index == MOUSE_BUTTON_WHEEL_UP and mb.pressed:
			camera_rig.zoom(-2.4)
		elif mb.button_index == MOUSE_BUTTON_WHEEL_DOWN and mb.pressed:
			camera_rig.zoom(2.4)
		elif mb.button_index == MOUSE_BUTTON_LEFT and mb.pressed:
			if _enemy_turn_running:
				return
			var gp: Vector2i = camera_rig.screen_to_grid(mb.position, engine.map_data, engine.tile_overrides)
			if TacticalPathfinder.is_inside(gp):
				_play_sfx("play_click")
				engine.handle_tile_tap(gp)

	elif event is InputEventMouseMotion:
		var mm: InputEventMouseMotion = event as InputEventMouseMotion
		if _right_dragging:
			var delta: Vector2 = mm.position - _last_mouse_pos
			_last_mouse_pos = mm.position
			camera_rig.orbit(-delta.x * 0.007, -delta.y * 0.005)
		elif _middle_dragging:
			var delta_m: Vector2 = mm.position - _last_mouse_pos
			_last_mouse_pos = mm.position
			camera_rig.pan_local(Vector2(-delta_m.x * 0.08, delta_m.y * 0.08), 1.0, 1.0)
		else:
			var hov: Vector2i = camera_rig.screen_to_grid(mm.position, engine.map_data, engine.tile_overrides)
			if hov != engine.hovered_tile:
				engine.set_hovered_tile(hov)
				_sync_hover_actor(hov)

	elif event is InputEventKey and event.pressed and not event.echo:
		var ke: InputEventKey = event as InputEventKey
		match ke.keycode:
			KEY_1:
				engine.select_hero(0)
			KEY_2:
				engine.select_hero(1)
			KEY_3:
				engine.select_hero(2)
			KEY_4:
				engine.select_hero(3)
			KEY_TAB:
				engine.cycle_hero()
			KEY_M:
				engine.set_action_mode("move")
			KEY_F:
				engine.set_action_mode("attack")
			KEY_Q:
				_trigger_skill_hotkey(0)
			KEY_E:
				_trigger_skill_hotkey(1)
			KEY_R:
				_trigger_skill_hotkey(2)
			KEY_O:
				engine.set_overwatch()
			KEY_T:
				engine.use_aegis_shield()
			KEY_K:
				engine.toggle_force_strike()
			KEY_G:
				engine.use_med_stim()
			KEY_U:
				engine.undo_last_move()
			KEY_V:
				engine.set_action_mode("deploy_beacon")
			KEY_B:
				engine.set_action_mode("plant_bomb")
			KEY_SPACE:
				request_end_turn()
			KEY_C, KEY_HOME:
				camera_rig.reset_overview()
			KEY_H:
				if hud != null and hud.has_method("toggle_help"):
					hud.call("toggle_help")
			KEY_ESCAPE:
				if engine.action_mode != "move":
					engine.cancel_action()
				elif hud != null and hud.has_method("toggle_pause"):
					hud.call("toggle_pause")


func _trigger_skill_hotkey(idx: int) -> void:
	var hero: Dictionary = engine.get_selected_hero()
	if hero.is_empty():
		return
	var skills: Array = hero.get("skills", [])
	if idx >= 0 and idx < skills.size():
		var sk: Dictionary = skills[idx] as Dictionary
		engine.select_skill(str(sk.get("id", "")))


func _sync_hover_actor(hov: Vector2i) -> void:
	for a_var: Variant in actors.values():
		var a: UnitActor3D = a_var as UnitActor3D
		if a != null and is_instance_valid(a):
			a.set_hovered(TacticalPathfinder.is_inside(hov) and a.grid_pos == hov)


func _refresh_actor_facings() -> void:
	for a_var: Variant in actors.values():
		var a: UnitActor3D = a_var as UnitActor3D
		if a != null and is_instance_valid(a):
			var target_dir: Vector3 = Vector3(1.0, 0.0, 0.0) if a.is_hero else Vector3(-1.0, 0.0, 0.0)
			a.face_world_dir(target_dir)


func _qa_switch_mission(mission_idx: int) -> void:
	for old_a: Variant in actors.values():
		var oa: UnitActor3D = old_a as UnitActor3D
		if oa != null and is_instance_valid(oa):
			oa.queue_free()
	actors.clear()

	var cm: Node = get_node_or_null("/root/CampaignManager")
	engine.start_mission(mission_idx, ["azrael_varro", "iolan", "marek", "rusk"], ["soren", "galen"], Vector2i(2, 6), "scout", cm)
	diorama.build_diorama(engine.map_data, engine.tile_overrides)
	_sync_actors()
	diorama.sync_dynamic_props(engine)
	overlay.refresh(engine)
	if hud != null and hud.has_method("update_all"):
		hud.call("update_all")
	if markers != null and markers.has_method("update_markers"):
		markers.call("update_markers")


func _run_qa_capture() -> void:
	var out_dir: String = "C:/Users/Admin/.gemini/antigravity-cli/brain/90440371-bba1-487b-a83c-8b028a14e066/scratch/qa_captures"
	DirAccess.make_dir_recursive_absolute(out_dir)

	# 1. Op I: Ashen Landing full diorama overview (3D models + 3D Ork Bastion + Scout HUD)
	if hud != null and hud.has_method("hide_phase_banner"):
		hud.call("hide_phase_banner")
	camera_rig.reset_overview()
	camera_rig.snap_to_targets()
	_refresh_actor_facings()
	for _i: int in range(20):
		await get_tree().process_frame
	var img1: Image = get_viewport().get_texture().get_image()
	var path1: String = out_dir + "/qa_3d_op1_overview.png"
	img1.save_png(path1)
	print("QA_SAVED: ", path1)

	# 2. Close-up front 3/4 view of the 4 full-3D Dark Angels heroes
	var hero_center: Vector3 = Vector3.ZERO
	var hero_count: int = 0
	for a_var: Variant in actors.values():
		var a: UnitActor3D = a_var as UnitActor3D
		if a != null and is_instance_valid(a) and a.is_hero:
			hero_center += a.global_position
			hero_count += 1
	if hero_count > 0:
		hero_center /= float(hero_count)
	camera_rig.focus_world(hero_center + Vector3(0.15, 0.90, 0.0), 10.6)
	camera_rig.target_yaw = deg_to_rad(52.0)
	camera_rig.target_pitch = deg_to_rad(-18.0)
	camera_rig.snap_to_targets()
	if markers != null:
		markers.visible = false
	if hud != null:
		hud.visible = false
	for _h: int in range(18):
		await get_tree().process_frame
	var img_h: Image = get_viewport().get_texture().get_image()
	var path_h: String = out_dir + "/qa_3d_heroes_closeup.png"
	img_h.save_png(path_h)
	print("QA_SAVED: ", path_h)

	# 3. Rear/side 3D orbit proving full 360° backs, backpacks, capes, pauldrons & weapons
	camera_rig.focus_world(hero_center + Vector3(0.10, 0.90, 0.0), 9.2)
	camera_rig.target_yaw = deg_to_rad(-152.0)
	camera_rig.target_pitch = deg_to_rad(-24.0)
	camera_rig.snap_to_targets()
	for _r: int in range(18):
		await get_tree().process_frame
	var img_r: Image = get_viewport().get_texture().get_image()
	var path_r: String = out_dir + "/qa_3d_heroes_rear_orbit.png"
	img_r.save_png(path_r)
	print("QA_SAVED: ", path_r)

	# 3b. Combat animations close-up of the 4 deployed heroes (mid-action poses + slash/plasma/heal VFX)
	camera_rig.focus_world(hero_center + Vector3(0.55, 0.90, 0.0), 12.0)
	camera_rig.target_distance = 11.4
	camera_rig.target_yaw = deg_to_rad(52.0)
	camera_rig.target_pitch = deg_to_rad(-18.0)
	camera_rig.snap_to_targets()
	_refresh_actor_facings()
	var hero_by_kind: Dictionary = {}
	for a_var: Variant in actors.values():
		var a: UnitActor3D = a_var as UnitActor3D
		if a != null and is_instance_valid(a) and a.is_hero:
			hero_by_kind[a.unit_kind] = a
	var az: UnitActor3D = hero_by_kind.get("azrael_varro") as UnitActor3D
	if az != null:
		var az_tgt: Vector3 = az.global_position + Vector3(1.8, 0.0, 0.0)
		az.play_melee_anim(az_tgt)
		vfx.spawn_melee_slash(az.global_position, az_tgt, Color(1.0, 0.80, 0.24))
	var io: UnitActor3D = hero_by_kind.get("iolan") as UnitActor3D
	if io != null:
		var io_tgt: Vector3 = io.global_position + Vector3(3.6, 0.0, 0.0)
		io.play_shoot_anim(io_tgt)
		vfx.spawn_plasma_blast(io.global_position, io_tgt, Color(0.24, 0.94, 1.0), false, io.get_muzzle_world_pos())
	var ma: UnitActor3D = hero_by_kind.get("marek") as UnitActor3D
	if ma != null:
		ma.play_cast_anim(ma.global_position + Vector3(1.6, 0.0, 0.0))
		vfx.spawn_heal_beam(ma.global_position, Color(0.24, 1.0, 0.56))
	var ru: UnitActor3D = hero_by_kind.get("rusk") as UnitActor3D
	if ru != null:
		var ru_tgt: Vector3 = ru.global_position + Vector3(1.8, 0.0, 0.0)
		ru.play_melee_anim(ru_tgt)
		vfx.spawn_melee_slash(ru.global_position, ru_tgt, Color(0.42, 0.88, 1.0))
	for _ca: int in range(10):
		await get_tree().process_frame
	var img_ca: Image = get_viewport().get_texture().get_image()
	var path_ca: String = out_dir + "/qa_3d_combat_anims.png"
	img_ca.save_png(path_ca)
	print("QA_SAVED: ", path_ca)

	# 3c. Op I Orks close-up: Warboss Grimjaw + Ork Nob / Loota / Boy (hud & markers hidden)
	var ork_center: Vector3 = Vector3.ZERO
	var ork_count: int = 0
	for a_var: Variant in actors.values():
		var a: UnitActor3D = a_var as UnitActor3D
		if a != null and is_instance_valid(a) and not a.is_hero:
			if a.unit_kind in ["ork_warboss", "ork_nob", "ork_boy", "ork_loota"] and a.grid_pos.y >= 2 and a.grid_pos.y <= 8:
				ork_center += a.global_position
				ork_count += 1
	if ork_count > 0:
		ork_center /= float(ork_count)
	else:
		ork_center = Vector3(9.0, 1.2, -2.5)
	camera_rig.focus_world(ork_center + Vector3(0.0, 0.70, 0.0), 15.5)
	camera_rig.target_yaw = deg_to_rad(-124.0)
	camera_rig.target_pitch = deg_to_rad(-20.0)
	camera_rig.snap_to_targets()
	for _oc: int in range(16):
		await get_tree().process_frame
	var img_oc: Image = get_viewport().get_texture().get_image()
	var path_oc: String = out_dir + "/qa_3d_op1_orks_closeup.png"
	img_oc.save_png(path_oc)
	print("QA_SAVED: ", path_oc)

	if markers != null:
		markers.visible = true
	if hud != null:
		hud.visible = true

	# 4. Op II: Hive Catacombs — 3D Genestealers, Broodlord Patriarch, Cultists & Synaptic Beacon
	_qa_switch_mission(1)
	if hud != null and hud.has_method("hide_phase_banner"):
		hud.call("hide_phase_banner")
	camera_rig.reset_overview()
	camera_rig.focus_world(Vector3(3.4, 0.9, 0.2), 25.0)
	camera_rig.target_yaw = deg_to_rad(28.0)
	camera_rig.target_pitch = deg_to_rad(-30.0)
	camera_rig.snap_to_targets()
	_refresh_actor_facings()
	for _k: int in range(22):
		await get_tree().process_frame
	var img3: Image = get_viewport().get_texture().get_image()
	var path3: String = out_dir + "/qa_3d_op2_tyranids.png"
	img3.save_png(path3)
	print("QA_SAVED: ", path3)

	# 5. Op IV: Warp Sanctum — 3D Heretic Astartes, Chaos Havocs, Fallen Lord Malakor & Warp Relays
	_qa_switch_mission(3)
	if hud != null and hud.has_method("hide_phase_banner"):
		hud.call("hide_phase_banner")
	camera_rig.reset_overview()
	camera_rig.focus_world(Vector3(4.2, 1.0, 0.0), 24.0)
	camera_rig.target_yaw = deg_to_rad(30.0)
	camera_rig.target_pitch = deg_to_rad(-28.0)
	camera_rig.snap_to_targets()
	_refresh_actor_facings()
	for _m: int in range(22):
		await get_tree().process_frame
	var img4: Image = get_viewport().get_texture().get_image()
	var path4: String = out_dir + "/qa_3d_op4_chaos.png"
	img4.save_png(path4)
	print("QA_SAVED: ", path4)

	# 5b. Op IV Chaos close-up: Fallen Lord Malakor + Chaos Havoc + Heretic Astartes (hud & markers hidden)
	var chaos_center: Vector3 = Vector3.ZERO
	var chaos_count: int = 0
	for a_var: Variant in actors.values():
		var a: UnitActor3D = a_var as UnitActor3D
		if a != null and is_instance_valid(a) and not a.is_hero:
			if a.unit_kind in ["fallen_lord", "chaos_havoc", "heretic_astartes"] and a.grid_pos.x >= 10 and a.grid_pos.y >= 5 and a.grid_pos.y <= 8:
				chaos_center += a.global_position
				chaos_count += 1
	if chaos_count > 0:
		chaos_center /= float(chaos_count)
	else:
		chaos_center = Vector3(6.3, 1.3, -0.3)
	if markers != null:
		markers.visible = false
	if hud != null:
		hud.visible = false
	camera_rig.focus_world(chaos_center + Vector3(0.0, 0.70, 0.0), 17.5)
	camera_rig.target_yaw = deg_to_rad(-42.0)
	camera_rig.target_pitch = deg_to_rad(-22.0)
	camera_rig.snap_to_targets()
	for _cc: int in range(16):
		await get_tree().process_frame
	var img_cc: Image = get_viewport().get_texture().get_image()
	var path_cc: String = out_dir + "/qa_3d_op4_chaos_closeup.png"
	img_cc.save_png(path_cc)
	print("QA_SAVED: ", path_cc)
	if markers != null:
		markers.visible = true
	if hud != null:
		hud.visible = true

	# 6. Op I: Kneeling STUNNED 3D Ork + golden Stun Halo + EXECUTE! badge + Warboss Grimjaw + 3D Ork Bastion + Orbital Lance VFX
	_qa_switch_mission(0)
	if hud != null and hud.has_method("hide_phase_banner"):
		hud.call("hide_phase_banner")
	camera_rig.focus_world(Vector3(6.8, 1.0, 0.4), 17.5)
	camera_rig.target_yaw = deg_to_rad(28.0)
	camera_rig.target_pitch = deg_to_rad(-24.0)
	camera_rig.snap_to_targets()
	_refresh_actor_facings()
	for _w: int in range(10):
		await get_tree().process_frame
	engine.trigger_qa_combat_demo()
	for _j: int in range(14):
		await get_tree().process_frame
	var img2: Image = get_viewport().get_texture().get_image()
	var path2: String = out_dir + "/qa_3d_execution_demo.png"
	img2.save_png(path2)
	print("QA_SAVED: ", path2)

	get_tree().quit(0)
