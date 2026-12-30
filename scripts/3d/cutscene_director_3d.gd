class_name CutsceneDirector3D
extends Node

signal cutscene_started(kind: String)
signal cutscene_finished(kind: String)
signal _shot_advance_signal

var is_playing: bool = false
var _overlay: CutsceneOverlay = null
var _camera_rig: TacticalCamera = null
var _play_serial: int = 0
var _active_kind: String = ""
var _drift_yaw_rate: float = 0.0
var _drift_zoom_rate: float = 0.0
var _zoom_target: float = 24.0
var _restore_pivot: Vector3 = Vector3.ZERO
var _restore_dist: float = 24.0
var _restore_pitch: float = deg_to_rad(-42.0)
var _restore_yaw: float = deg_to_rad(30.0)


func _ready() -> void:
	_overlay = CutsceneOverlay.new()
	_overlay.name = "CutsceneOverlay"
	_overlay.skip_requested.connect(skip)
	_overlay.next_requested.connect(_on_next_requested)
	add_child(_overlay)


func _process(dt: float) -> void:
	if not is_playing or _camera_rig == null:
		return
	if absf(_drift_yaw_rate) > 0.0001:
		_camera_rig.target_yaw += _drift_yaw_rate * dt
	if absf(_drift_zoom_rate) > 0.0001:
		var next_d: float = _camera_rig.target_distance + _drift_zoom_rate * dt
		if (_drift_zoom_rate < 0.0 and next_d < _zoom_target) or (_drift_zoom_rate > 0.0 and next_d > _zoom_target):
			next_d = _zoom_target
			_drift_zoom_rate = 0.0
		_camera_rig.target_distance = clampf(next_d, 9.0, 48.0)


func get_overlay() -> CutsceneOverlay:
	return _overlay


func _on_next_requested() -> void:
	if not is_playing or _overlay == null:
		return
	if _overlay.is_typing():
		_overlay.finish_typing_immediately()
	else:
		_shot_advance_signal.emit()


func skip() -> void:
	if not is_playing:
		return
	_play_serial += 1
	_shot_advance_signal.emit()
	_finish_cleanly(true)


func _finish_cleanly(instant_bars: bool = false) -> void:
	var finished_kind: String = _active_kind
	is_playing = false
	_active_kind = ""
	_drift_yaw_rate = 0.0
	_drift_zoom_rate = 0.0
	if _overlay != null:
		_overlay.close_bars(instant_bars)
	if _camera_rig != null:
		_camera_rig.cinema_mode = false
		_camera_rig.target_pivot = _restore_pivot
		_camera_rig.target_distance = _restore_dist
		_camera_rig.target_pitch = _restore_pitch
		_camera_rig.target_yaw = _restore_yaw
		_camera_rig = null
	cutscene_finished.emit(finished_kind)


func _play_sfx(method_name: String) -> void:
	if method_name.is_empty():
		return
	var am: Node = get_node_or_null("/root/AudioManager")
	if am != null and am.has_method(method_name):
		am.call(method_name)


func _await_shot_duration(dur: float, serial: int) -> void:
	var state: Dictionary = {"done": false}
	var on_adv := func() -> void:
		state["done"] = true
	_shot_advance_signal.connect(on_adv, CONNECT_ONE_SHOT)
	var elapsed: float = 0.0
	while elapsed < dur and not bool(state["done"]) and serial == _play_serial and is_inside_tree():
		await get_tree().process_frame
		elapsed += get_process_delta_time()
	if _shot_advance_signal.is_connected(on_adv):
		_shot_advance_signal.disconnect(on_adv)


func _find_actor_by_kind(actors: Dictionary, is_boss_only: bool, hero_flag: bool) -> UnitActor3D:
	for a_var: Variant in actors.values():
		var a: UnitActor3D = a_var as UnitActor3D
		if a != null and is_instance_valid(a):
			if is_boss_only and a.is_boss:
				return a
			if hero_flag and a.is_hero:
				return a
	return null


func _find_hero_actor(actors: Dictionary, hero_id: String) -> UnitActor3D:
	for a_var: Variant in actors.values():
		var a: UnitActor3D = a_var as UnitActor3D
		if a != null and is_instance_valid(a) and a.is_hero and (a.unit_kind == hero_id or a.unit_id == hero_id):
			return a
	return _find_actor_by_kind(actors, false, true)


func _find_enemy_front(actors: Dictionary, squad_pos: Vector3) -> UnitActor3D:
	var best: UnitActor3D = null
	var best_d: float = 999999.0
	for a_var: Variant in actors.values():
		var a: UnitActor3D = a_var as UnitActor3D
		if a != null and is_instance_valid(a) and not a.is_hero:
			var d: float = a.global_position.distance_squared_to(squad_pos)
			if d < best_d:
				best_d = d
				best = a
	return best


func _get_squad_center(actors: Dictionary) -> Vector3:
	var sum: Vector3 = Vector3.ZERO
	var cnt: int = 0
	for a_var: Variant in actors.values():
		var a: UnitActor3D = a_var as UnitActor3D
		if a != null and is_instance_valid(a) and a.is_hero:
			sum += a.global_position
			cnt += 1
	if cnt > 0:
		return sum / float(cnt)
	return Vector3(-6.0, 0.5, 0.0)


func _get_primary_landmark(engine: BattleEngine) -> Vector3:
	if engine != null:
		for obj: Dictionary in engine.objectives:
			if not bool(obj.get("completed", false)):
				var pv: Variant = obj.get("pos", null)
				if pv is Vector2i:
					var p: Vector2i = pv as Vector2i
					return GameData.grid_to_world(p, engine.get_tile_elevation(p))
		for bp: Vector2i in engine.active_bases:
			return GameData.grid_to_world(bp, engine.get_tile_elevation(bp))
	return Vector3(6.0, 0.5, 0.0)


func _resolve_shot_focus(focus_key: String, engine: BattleEngine, actors: Dictionary) -> Dictionary:
	var squad_pos: Vector3 = _get_squad_center(actors)
	var boss_actor: UnitActor3D = _find_actor_by_kind(actors, true, false)
	var boss_pos: Vector3 = boss_actor.global_position if boss_actor != null else _get_primary_landmark(engine)
	var landmark_pos: Vector3 = _get_primary_landmark(engine)
	var focus_actor: UnitActor3D = null
	var target_pt: Vector3 = Vector3(0.0, 0.5, 0.0)

	if focus_key.begins_with("hero:"):
		var hid: String = focus_key.substr(5)
		focus_actor = _find_hero_actor(actors, hid)
		target_pt = (focus_actor.global_position + Vector3(0.0, 0.95, 0.0)) if focus_actor != null else (squad_pos + Vector3(0.0, 0.95, 0.0))
	elif focus_key == "boss":
		focus_actor = boss_actor
		target_pt = boss_pos + Vector3(0.0, 1.05, 0.0)
	elif focus_key == "squad":
		focus_actor = _find_actor_by_kind(actors, false, true)
		target_pt = squad_pos + Vector3(0.4, 0.85, 0.0)
	elif focus_key == "landmark":
		target_pt = landmark_pos + Vector3(0.0, 0.9, 0.0)
	elif focus_key == "midpoint":
		target_pt = squad_pos.lerp(boss_pos, 0.5) + Vector3(0.0, 0.7, 0.0)
	elif focus_key == "enemy_front":
		var ef: UnitActor3D = _find_enemy_front(actors, squad_pos)
		focus_actor = ef
		target_pt = (ef.global_position + Vector3(0.0, 0.9, 0.0)) if ef != null else landmark_pos
	else:
		target_pt = squad_pos.lerp(landmark_pos, 0.45) + Vector3(0.0, 0.6, 0.0)

	return {
		"target_pt": target_pt,
		"focus_actor": focus_actor,
		"squad_pos": squad_pos,
		"boss_pos": boss_pos,
		"landmark_pos": landmark_pos
	}


func _trigger_shot_fx(shot: Dictionary, ctx: Dictionary, vfx: VfxManager3D, camera_rig: TacticalCamera) -> void:
	var sfx_name: String = str(shot.get("sfx", ""))
	if not sfx_name.is_empty():
		_play_sfx(sfx_name)

	var target_pt: Vector3 = ctx["target_pt"] as Vector3
	var squad_pos: Vector3 = ctx["squad_pos"] as Vector3
	var boss_pos: Vector3 = ctx["boss_pos"] as Vector3
	var landmark_pos: Vector3 = ctx["landmark_pos"] as Vector3
	var focus_actor: UnitActor3D = ctx["focus_actor"] as UnitActor3D
	var col: Color = shot.get("color", GothicStyle.ICE_CYAN_BRIGHT) as Color
	var vfx_key: String = str(shot.get("vfx", ""))
	var anim_key: String = str(shot.get("actor_anim", ""))

	if focus_actor != null and is_instance_valid(focus_actor):
		var look_pt: Vector3 = squad_pos if not focus_actor.is_hero else boss_pos
		if look_pt.distance_squared_to(focus_actor.global_position) > 0.2:
			focus_actor.face_world(look_pt)
		match anim_key:
			"melee":
				focus_actor.play_melee_anim(look_pt)
			"cast":
				focus_actor.play_cast_anim(look_pt)
			"shoot":
				focus_actor.play_shoot_anim(look_pt)
			"execute":
				focus_actor.play_execute_anim(look_pt)

	if vfx != null:
		match vfx_key:
			"explosion":
				vfx.spawn_explosion(Vector3(target_pt.x, maxf(0.0, target_pt.y - 0.9), target_pt.z), col, false)
			"psychic":
				vfx.spawn_psychic_wave(Vector3(target_pt.x, maxf(0.0, target_pt.y - 0.9), target_pt.z), col)
			"drop_pod":
				vfx.spawn_drop_pod(squad_pos + Vector3(1.2, 0.0, 1.2))
			"heal":
				vfx.spawn_heal_beam(target_pt, col)
			"orbital_lance":
				var lance_tgt: Vector3 = landmark_pos if focus_actor != null and focus_actor.is_hero else boss_pos
				vfx.spawn_orbital_lance(lance_tgt, col)
			"plasma_shot":
				var muzzle: Vector3 = focus_actor.get_muzzle_world_pos() if focus_actor != null else squad_pos + Vector3(0.0, 1.3, 0.0)
				vfx.spawn_plasma_blast(squad_pos, boss_pos, col, false, muzzle)
			"bolter_burst":
				var from_b: Vector3 = focus_actor.global_position if focus_actor != null else squad_pos
				var mzl: Vector3 = focus_actor.get_muzzle_world_pos() if focus_actor != null else Vector3.INF
				vfx.spawn_bolter_burst(from_b, landmark_pos, col, mzl)
			"thermal_vent":
				vfx.spawn_thermal_vent(Vector3(target_pt.x, maxf(0.0, target_pt.y - 0.9), target_pt.z))

	var shake_val: float = float(shot.get("shake", 0.0))
	if camera_rig != null and shake_val > 0.0:
		camera_rig.shake(shake_val, 0.28)


func play_intro(mission_idx: int, engine: BattleEngine, camera_rig: TacticalCamera, actors: Dictionary, vfx: VfxManager3D) -> void:
	await play_scene_by_id(StoryScript.get_mission_scene_id(mission_idx, "intro"), mission_idx, engine, camera_rig, actors, vfx)


func play_mid_battle(beat_id: String, mission_idx: int, engine: BattleEngine, camera_rig: TacticalCamera, actors: Dictionary, vfx: VfxManager3D) -> void:
	await play_scene_by_id(beat_id, mission_idx, engine, camera_rig, actors, vfx)


func play_outro(victory: bool, mission_idx: int, engine: BattleEngine, camera_rig: TacticalCamera, actors: Dictionary, vfx: VfxManager3D) -> void:
	await play_scene_by_id(StoryScript.get_mission_scene_id(mission_idx, "victory" if victory else "defeat"), mission_idx, engine, camera_rig, actors, vfx)


func play_storyboard(scene_id: String) -> void:
	if _overlay == null:
		return
	var data: Dictionary = StoryScript.get_scene(scene_id)
	if data.is_empty():
		return
	_play_serial += 1
	var serial: int = _play_serial
	is_playing = true
	_active_kind = "storyboard"
	_camera_rig = null
	_drift_yaw_rate = 0.0
	_drift_zoom_rate = 0.0

	cutscene_started.emit(_active_kind)
	_overlay.set_storyboard_mode(true)
	_overlay.open_bars()
	_overlay.show_title_card(str(data.get("title", "")), str(data.get("subtitle", "")), 2.5)

	var shots: Array = data.get("shots", []) as Array
	var act_label: String = str(data.get("act_label", "ARCHIVE"))
	var scene_accent: Color = data.get("accent_color", GothicStyle.GOLD_BRIGHT) as Color
	for i: int in range(shots.size()):
		if serial != _play_serial or not is_inside_tree():
			return
		var s: Dictionary = shots[i] as Dictionary
		var dur: float = float(s.get("dur", 3.8))
		_overlay.set_shot_meta(act_label, i + 1, shots.size(), s.get("color", scene_accent) as Color)
		_overlay.show_storyboard_bg(str(s.get("bg", StoryScript.BG_WAR_ROOM)), s.get("bg_tint", Color(0.08, 0.14, 0.20, 0.32)) as Color, dur)
		_play_sfx(str(s.get("sfx", "")))
		_overlay.show_shot(
			str(s.get("speaker", "")),
			str(s.get("role", "")),
			str(s.get("text", "")),
			str(s.get("portrait", "")),
			s.get("color", scene_accent) as Color,
			minf(1.45, dur * 0.50)
		)
		await _await_shot_duration(dur, serial)

	if serial == _play_serial and is_inside_tree():
		_finish_cleanly(false)


func play_scene_by_id(scene_id: String, _mission_idx: int, engine: BattleEngine, camera_rig: TacticalCamera, actors: Dictionary, vfx: VfxManager3D) -> void:
	var data: Dictionary = StoryScript.get_scene(scene_id)
	if data.is_empty():
		return
	if str(data.get("mode", "3d")) == "storyboard" or camera_rig == null:
		await play_storyboard(scene_id)
		return
	if _overlay == null:
		return

	_play_serial += 1
	var serial: int = _play_serial
	is_playing = true
	_active_kind = str(data.get("kind", "intro"))
	_camera_rig = camera_rig

	_restore_pivot = camera_rig.target_pivot
	_restore_dist = camera_rig.target_distance
	_restore_pitch = camera_rig.target_pitch
	_restore_yaw = camera_rig.target_yaw

	cutscene_started.emit(_active_kind)
	_overlay.set_storyboard_mode(false)
	_overlay.open_bars()
	_overlay.show_title_card(str(data.get("title", "")), str(data.get("subtitle", "")), 2.4)

	var shots: Array = data.get("shots", []) as Array
	var act_label: String = str(data.get("act_label", "OPERATION"))
	var scene_accent: Color = data.get("accent_color", GothicStyle.ICE_CYAN_BRIGHT) as Color

	for i: int in range(shots.size()):
		if serial != _play_serial or not is_inside_tree():
			return
		var s: Dictionary = shots[i] as Dictionary
		var ctx: Dictionary = _resolve_shot_focus(str(s.get("focus", "overview")), engine, actors)
		var dist: float = float(s.get("dist", 20.0))
		var dur: float = float(s.get("dur", 2.8))
		var zoom_to: float = float(s.get("zoom_to", dist))

		camera_rig.set_cinema_shot(
			ctx["target_pt"] as Vector3,
			deg_to_rad(float(s.get("yaw", 32.0))),
			deg_to_rad(float(s.get("pitch", -30.0))),
			dist,
			i == 0
		)
		_drift_yaw_rate = float(s.get("drift", 0.0))
		_zoom_target = zoom_to
		_drift_zoom_rate = (zoom_to - dist) / maxf(0.1, dur)

		_trigger_shot_fx(s, ctx, vfx, camera_rig)
		_overlay.set_shot_meta(act_label, i + 1, shots.size(), s.get("color", scene_accent) as Color)
		_overlay.show_shot(
			str(s.get("speaker", "")),
			str(s.get("role", "")),
			str(s.get("text", "")),
			str(s.get("portrait", "")),
			s.get("color", scene_accent) as Color,
			minf(1.35, dur * 0.52)
		)
		await _await_shot_duration(dur, serial)

	if serial == _play_serial and is_inside_tree():
		_finish_cleanly(false)


func stage_shot_instant(scene_id: String, shot_idx: int, engine: BattleEngine, camera_rig: TacticalCamera, actors: Dictionary, vfx: VfxManager3D) -> void:
	"""Stages an exact shot instantly for deterministic visual QA captures."""
	var data: Dictionary = StoryScript.get_scene(scene_id)
	if data.is_empty() or _overlay == null:
		return
	var shots: Array = data.get("shots", []) as Array
	if shots.is_empty():
		return
	var idx: int = clampi(shot_idx, 0, shots.size() - 1)
	var s: Dictionary = shots[idx] as Dictionary
	var scene_accent: Color = data.get("accent_color", GothicStyle.GOLD_BRIGHT) as Color
	var is_sb: bool = (str(data.get("mode", "3d")) == "storyboard") or camera_rig == null

	is_playing = true
	_active_kind = str(data.get("kind", "intro"))
	_overlay.visible = true
	_overlay.set_storyboard_mode(is_sb)
	_overlay.set_shot_meta(str(data.get("act_label", "")), idx + 1, shots.size(), s.get("color", scene_accent) as Color)
	_overlay._top_bar.offset_top = 0.0
	_overlay._top_bar.offset_bottom = CutsceneOverlay.TOP_BAR_HEIGHT
	_overlay._bot_bar.offset_top = -CutsceneOverlay.BAR_HEIGHT
	_overlay._bot_bar.offset_bottom = 0.0
	_overlay.show_title_card(str(data.get("title", "")), str(data.get("subtitle", "")), 5.0)
	_overlay._title_panel.modulate.a = 1.0
	_overlay._title_panel.visible = true

	if is_sb:
		_overlay.show_storyboard_bg(str(s.get("bg", StoryScript.BG_WAR_ROOM)), s.get("bg_tint", Color(0.08, 0.14, 0.20, 0.30)) as Color, 6.0)
	else:
		var ctx: Dictionary = _resolve_shot_focus(str(s.get("focus", "overview")), engine, actors)
		camera_rig.set_cinema_shot(
			ctx["target_pt"] as Vector3,
			deg_to_rad(float(s.get("yaw", 32.0))),
			deg_to_rad(float(s.get("pitch", -24.0))),
			float(s.get("dist", 14.0)),
			true
		)
		_trigger_shot_fx(s, ctx, vfx, null)

	_overlay.show_shot(
		str(s.get("speaker", "")),
		str(s.get("role", "")),
		str(s.get("text", "")),
		str(s.get("portrait", "")),
		s.get("color", scene_accent) as Color,
		0.35
	)
	_overlay.finish_typing_immediately()
